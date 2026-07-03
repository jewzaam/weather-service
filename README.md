# weather-service

A small HTTP proxy that returns hourly weather forecasts from OpenWeatherMap or
weather.gov in a normalized shape. Built to run as an authenticated,
rate-limited, internet-facing service in a k3s cluster.

## Authentication

Every request to `/forecast` must carry a shared gate key in the `X-Api-Key`
header. Missing or wrong key → `401`. The service validates the header against
the set in the `WEATHER_API_KEYS` env var (comma-separated; fed by a k8s
Secret). Mint several keys so a leak can be revoked per caller without rotating
all of them.

`/` (help) and `/healthz` (probe) are open.

## Calling the API

```
GET /forecast/<latitude>/<longitude>?source=<openweathermap|weathergov>
X-Api-Key: <gate-secret>
X-OpenWeatherMap-Key: <caller-owm-key>   # required only for source=openweathermap
```

The OpenWeatherMap key is sent in the `X-OpenWeatherMap-Key` header, **not** the
URL, so it never lands in access logs, browser history, or the response body.

Example:

```bash
curl -H "X-Api-Key: $GATE_KEY" \
     -H "X-OpenWeatherMap-Key: $OWM_KEY" \
     "http://localhost:9213/forecast/40.71/-74.01?source=openweathermap"
```

## Configuration

Non-secret settings live in `config.yaml`; env vars override them.

| Env var | Overrides | Default |
|---------|-----------|---------|
| `WEATHER_API_KEYS` | gate key set (required) | _none — fail closed_ |
| `WEATHER_HOST` | `service.host` | `0.0.0.0` |
| `WEATHER_PORT` | `service.port` | `9213` |
| `WEATHER_METRICS_PORT` | `metrics.port` | `8013` |
| `WEATHER_RATE_LIMIT` | `ratelimit` | `60/minute` |

If `WEATHER_API_KEYS` is empty the service logs CRITICAL and rejects every
request with `401` (fail closed).

## Metrics

Prometheus metrics are exposed on a **separate** port (`8013`), never on the
public service port. Scrape it in-cluster only; do not route it through the
public ingress. The rate limiter uses an in-memory store, so its counters are
per-replica — multiple replicas need a shared store (e.g. Redis).

## Run locally

```bash
make install-dev
WEATHER_API_KEYS=testkey python -m weather_service --config config.yaml
```

## Container

```bash
docker build -t weather-service .
docker run -e WEATHER_API_KEYS=testkey -p 9213:9213 weather-service
```

Or via the Makefile (uses docker, falls back to podman):

```bash
make build-image                       # build weather-service:<version>
make run-image WEATHER_API_KEYS=testkey  # run it locally on 127.0.0.1:9213
```

### Publish to GHCR

`make push-image` tags and pushes to `ghcr.io/jewzaam/weather-service`
(`:<version>` from `pyproject.toml` plus `:latest`). It is a manual, local push;
log in first with a classic PAT that has the `write:packages` scope:

```bash
echo "$GHCR_PAT" | docker login ghcr.io -u jewzaam --password-stdin
make push-image
```

## Develop

```bash
make check   # format check, lint, tests, coverage
make format  # auto-format with black
```
