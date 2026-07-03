import os
import sys
import hmac
import json
import logging
import argparse

import yaml

from flask import Flask
from flask import request
from flask import Response
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from weather_service import openweathermap
from weather_service import weathergov
from weather_service import utility

logger = logging.getLogger(__name__)

app = Flask(__name__)

# global config, loaded in main()
config = {}
sources = {}

# Endpoints that bypass the auth gate and rate limiting (probes / public help).
EXEMPT_ENDPOINTS = {"help", "healthz"}

# Valid gate keys the service checks the X-Api-Key header against. The set is
# the server-side copy of the shared secret(s), fed by a k8s Secret via env.
# Loaded at import and refreshed in main().
VALID_KEYS = []

# Rate limit applied per caller. Overridden in main() from env/config.
RATE_LIMIT = os.environ.get("WEATHER_RATE_LIMIT", "60/minute")


def _load_keys():
    raw = os.environ.get("WEATHER_API_KEYS", "")
    return [k for k in (part.strip() for part in raw.split(",")) if k]


VALID_KEYS = _load_keys()


def _caller_key():
    # Rate limit per gate key (per caller); fall back to client IP.
    key = request.headers.get("X-Api-Key")
    if key:
        return key
    return get_remote_address()


def _rate_limit():
    return RATE_LIMIT


limiter = Limiter(
    key_func=_caller_key,
    storage_uri="memory://",
)


@app.before_request
def require_api_key():
    # Auth gate: reject any request without a valid X-Api-Key, except the
    # exempt endpoints (help text and health probe). Fail closed when no
    # keys are configured.
    if request.endpoint in EXEMPT_ENDPOINTS:
        return None
    provided = request.headers.get("X-Api-Key", "")
    for key in VALID_KEYS:
        if hmac.compare_digest(provided, key):
            return None
    return "unauthorized", 401


@app.route("/")
def help():
    return "see http://github.com/jewzaam/weather-service for help"


@app.route("/healthz")
def healthz():
    return "ok", 200


@app.route("/forecast/<latitude>/<longitude>")
@limiter.limit(_rate_limit)
def forecast(latitude, longitude):
    source = request.args.get("source")
    code = 200
    try:
        if source not in sources:
            code = 400
            return "Invalid source", code
        # Caller's upstream key arrives in a header, never the URL, so it does
        # not leak into access logs, history, or metrics. Inject it into the
        # parameters the source implementation expects.
        params = dict(request.args)
        upstream_key = request.headers.get("X-OpenWeatherMap-Key")
        if upstream_key:
            params["apikey"] = upstream_key
        result = sources[source].get_forecast(latitude, longitude, params)
        return Response(json.dumps(result), mimetype="text/json"), code
    except ValueError as ve:
        code = 400
        return ve.args[0], code
    finally:
        # note including "source" could explode metrics if some bad actor
        # tries a lot of random strings, therefore source is not a label here
        utility.inc("weatherService_forecast_response", {"code": code})


# Initialize the limiter AFTER require_api_key is registered so the auth gate
# runs first: unauthenticated requests are rejected (401) without consuming any
# rate-limit budget.
limiter.init_app(app)


def main():
    global config, VALID_KEYS, RATE_LIMIT

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )

    parser = argparse.ArgumentParser(
        description="Service to get weather data from various sources."
    )
    parser.add_argument(
        "--config", type=str, help="configuration file", default="config.yaml"
    )
    args = parser.parse_args()

    # load config file
    with open(args.config, "r") as f:
        config = yaml.safe_load(f)

    # load gate keys; fail closed (and warn) when none are configured
    VALID_KEYS = _load_keys()
    if not VALID_KEYS:
        logger.critical(
            "WEATHER_API_KEYS is not set; all requests will be rejected with 401"
        )

    RATE_LIMIT = (
        os.environ.get("WEATHER_RATE_LIMIT") or config.get("ratelimit") or "60/minute"
    )

    # setup sources
    for source in config["sources"]:
        if source == "openweathermap":
            sources[source] = openweathermap.OpenWeatherMap()
        elif source == "weathergov":
            sources[source] = weathergov.WeatherGov()

    # Start the metrics server on its own (private) port. This is never exposed
    # on the public route; only in-cluster scrapers reach it.
    metrics_port = int(
        os.environ.get("WEATHER_METRICS_PORT") or config["metrics"]["port"]
    )
    utility.metrics(metrics_port)

    # start http server to listen for requests; bind all interfaces so the
    # container accepts traffic from outside the pod
    host = os.environ.get("WEATHER_HOST") or config["service"]["host"]
    port = int(os.environ.get("WEATHER_PORT") or config["service"]["port"])
    logger.info("starting weather-service on %s:%s", host, port)
    app.run(host=host, port=port)


if __name__ == "__main__":
    main()
