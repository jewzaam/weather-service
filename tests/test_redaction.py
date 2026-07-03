import json

from weather_service import openweathermap
from tests.conftest import FakeResponse

SECRET = "super-secret-owm-key"

HOURLY_PAYLOAD = {
    "hourly": [
        {
            "dt": 1735689600,
            "temp": 5.0,
            "feels_like": 3.0,
            "dew_point": 1.0,
            "humidity": 80,
            "clouds": 50,
            "wind_deg": 180,
            "wind_speed": 10.0,
            "wind_gust": 15.0,
            "pop": 0.5,
            "rain": {"1h": 1.2},
            "pressure": 1012,
            "visibility": 10000,
            "weather": [{"description": "light rain"}],
        },
        {
            "dt": 1735693200,
            "temp": 6.0,
            "snow": {"1h": 0.4},
        },
    ]
}


def _setup_owm(server_module, monkeypatch, response):
    server_module.sources["openweathermap"] = openweathermap.OpenWeatherMap()
    captured = {}

    def fake_get(url, params=None, **kwargs):
        captured["url"] = url
        captured["params"] = params
        return response

    monkeypatch.setattr(openweathermap.requests, "get", fake_get)
    return captured


class TestKeyRedaction:
    def test_key_sent_via_header_reaches_upstream(
        self, client, server_module, monkeypatch
    ):
        captured = _setup_owm(
            server_module, monkeypatch, FakeResponse(200, HOURLY_PAYLOAD)
        )
        resp = client.get(
            "/forecast/40.71/-74.01?source=openweathermap",
            headers={"X-Api-Key": "testkey", "X-OpenWeatherMap-Key": SECRET},
        )
        assert resp.status_code == 200
        # the upstream call carries the key in params, not the URL
        assert captured["params"]["appid"] == SECRET
        assert SECRET not in captured["url"]

    def test_key_absent_from_response_body(self, client, server_module, monkeypatch):
        _setup_owm(server_module, monkeypatch, FakeResponse(200, HOURLY_PAYLOAD))
        resp = client.get(
            "/forecast/40.71/-74.01?source=openweathermap",
            headers={"X-Api-Key": "testkey", "X-OpenWeatherMap-Key": SECRET},
        )
        body = resp.get_data(as_text=True)
        assert SECRET not in body
        assert "appid" not in body
        payload = json.loads(body)
        for url in payload["metadata"]["request_urls"]:
            assert "appid" not in url
            assert SECRET not in url

    def test_key_absent_from_error_response(self, client, server_module, monkeypatch):
        _setup_owm(server_module, monkeypatch, FakeResponse(401, {}))
        resp = client.get(
            "/forecast/40.71/-74.01?source=openweathermap",
            headers={"X-Api-Key": "testkey", "X-OpenWeatherMap-Key": SECRET},
        )
        body = resp.get_data(as_text=True)
        payload = json.loads(body)
        assert payload["status"]["success"] == "false"
        assert SECRET not in body
        assert "appid" not in payload["status"]["http_request_url"]

    def test_missing_owm_key_returns_400(self, client, server_module, monkeypatch):
        _setup_owm(server_module, monkeypatch, FakeResponse(200, HOURLY_PAYLOAD))
        # no X-OpenWeatherMap-Key header -> required param missing -> ValueError -> 400
        resp = client.get(
            "/forecast/40.71/-74.01?source=openweathermap",
            headers={"X-Api-Key": "testkey"},
        )
        assert resp.status_code == 400
