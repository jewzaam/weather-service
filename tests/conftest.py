import pytest

from weather_service import server


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload or {}
        self.content = b"error body"

    def json(self):
        return self._payload


class FakeSource:
    """Minimal source that returns a structurally valid forecast."""

    def __init__(self):
        self.calls = []

    def get_forecast(self, latitude, longitude, parameters):
        self.calls.append((latitude, longitude, dict(parameters)))
        return {"metadata": {}, "data": {}, "status": {"success": "true"}}


@pytest.fixture
def server_module():
    return server


@pytest.fixture(autouse=True)
def configure(server_module):
    # Known gate key, limiter off by default (individual tests enable it),
    # generous rate limit.
    server_module.VALID_KEYS = ["testkey"]
    server_module.RATE_LIMIT = "60/minute"
    server_module.limiter.enabled = False
    server_module.sources = {}
    yield
    server_module.limiter.enabled = False


@pytest.fixture
def client(server_module):
    server_module.app.config["TESTING"] = True
    return server_module.app.test_client()
