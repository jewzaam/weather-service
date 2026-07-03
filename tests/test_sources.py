from weather_service import weathergov
from weather_service import openweathermap
from tests.conftest import FakeResponse

POINTS = {"properties": {"forecastGridData": "https://api.weather.gov/grid/X"}}

GRID = {
    "properties": {
        "temperature": {
            "uom": "wmoUnit:degC",
            "values": [{"validTime": "2026-01-01T00:00:00+00:00/PT1H", "value": 5.0}],
        },
        "windSpeed": {
            "uom": "wmoUnit:km_h-1",
            "values": [{"validTime": "2026-01-01T00:00:00+00:00/PT1H", "value": 10.0}],
        },
        "windDirection": {
            "uom": "wmoUnit:degree_(angle)",
            "values": [{"validTime": "2026-01-01T00:00:00+00:00/PT1H", "value": 180.0}],
        },
        "pressure": {
            "uom": "wmoUnit:inHg",
            "values": [{"validTime": "2026-01-01T00:00:00+00:00/PT1H", "value": 30.0}],
        },
        "weather": {
            "values": [
                {
                    "validTime": "2026-01-01T00:00:00+00:00/PT1H",
                    "value": [
                        {"coverage": "likely", "intensity": "light", "weather": "rain"}
                    ],
                }
            ],
        },
        "relativeHumidity": {
            "values": [{"validTime": "2026-01-01T00:00:00+00:00/PT1H", "value": 80}],
        },
        "ignored": {
            "values": [{"validTime": "2026-01-01T00:00:00+00:00/PT1H", "value": 1}],
        },
        "skyCover": {"note": "no values key"},
    }
}


class TestWeatherGov:
    def test_happy_path_parses_grid(self, monkeypatch):
        responses = iter([FakeResponse(200, POINTS), FakeResponse(200, GRID)])
        monkeypatch.setattr(
            weathergov.requests, "get", lambda url, **kw: next(responses)
        )
        gov = weathergov.WeatherGov()
        out = gov.get_forecast("40.71", "-74.01", {})
        assert out["status"]["success"] == "true"
        key = next(iter(out["data"]))
        hour = out["data"][key]
        assert hour["temperature"]["uom"] == "celsius"
        assert hour["windSpeed"]["uom"] == "kph"
        assert hour["windDirection"]["uom"] == "degrees"
        assert hour["pressure"]["uom"] == "millibars"
        assert "likely" in hour["weather"]["value"]

    def test_points_lookup_failure(self, monkeypatch):
        monkeypatch.setattr(
            weathergov.requests, "get", lambda url, **kw: FakeResponse(404, {})
        )
        gov = weathergov.WeatherGov()
        out = gov.get_forecast("40.71", "-74.01", {})
        assert out["status"]["success"] == "false"
        assert out["status"]["http_response_code"] == 404

    def test_grid_failure(self, monkeypatch):
        responses = iter([FakeResponse(200, POINTS), FakeResponse(500, {})])
        monkeypatch.setattr(
            weathergov.requests, "get", lambda url, **kw: next(responses)
        )
        gov = weathergov.WeatherGov()
        out = gov.get_forecast("40.71", "-74.01", {})
        assert out["status"]["success"] == "false"
        assert out["status"]["http_response_code"] == 500


class TestOpenWeatherMap:
    def test_required_param_enforced(self):
        owm = openweathermap.OpenWeatherMap()
        assert owm.get_required_paramters() == ["apikey"]
