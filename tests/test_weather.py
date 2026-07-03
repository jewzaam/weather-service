import pytest

from weather_service import weather


class Impl(weather.Weather):
    def get_forecast_implementation(self, latitude, longitude, parameters={}):
        return {
            "metadata": {},
            "data": {"2026-01-01 00:00:00+00:00": {"dt": 1735689600}},
            "status": {"success": "true"},
        }


class Req(weather.Weather):
    def get_required_paramters(self):
        return ["apikey"]


class TestConversions:
    def test_f_to_c(self):
        assert weather.Weather().convert_F_to_C(32) == 0

    def test_hg_to_millibars(self):
        assert round(weather.Weather().convert_Hg_to_millibars(1), 3) == 33.864

    def test_normalized_uom(self):
        w = weather.Weather()
        assert w.normalized_uom("C") == "celsius"
        assert w.normalized_uom("m") == "meters"
        assert w.normalized_uom("kph") == "kph"


class TestValidateOutput:
    def test_valid(self):
        w = weather.Weather()
        ok, errors = w.validate_output(
            {
                "metadata": {},
                "data": {"d": {"dt": 1, "temperature": {"value": 1, "uom": "celsius"}}},
                "status": {},
            }
        )
        assert ok is True
        assert errors == []

    def test_missing_sections(self):
        ok, errors = weather.Weather().validate_output({"data": {}})
        assert ok is False
        assert "missing metadata" in errors
        assert "missing status" in errors

    def test_unexpected_key(self):
        ok, _ = weather.Weather().validate_output(
            {"metadata": {}, "data": {"d": {"dt": 1, "bogus": 1}}, "status": {}}
        )
        assert ok is False

    def test_missing_dt(self):
        ok, _ = weather.Weather().validate_output(
            {"metadata": {}, "data": {"d": {"temperature": {"value": 1}}}, "status": {}}
        )
        assert ok is False


class TestGetForecast:
    def test_missing_required_param_raises(self):
        r = Req()
        r.set_source("req")
        with pytest.raises(ValueError):
            r.get_forecast("40.0", "-74.0", {})

    def test_success_path(self):
        i = Impl()
        i.set_source("impl")
        out = i.get_forecast("40.0", "-74.0", {"foo": "bar"})
        assert out["status"]["success"] == "true"
        assert "2026-01-01 00:00:00+00:00" in out["data"]
