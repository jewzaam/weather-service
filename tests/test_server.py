import sys


class TestMain:
    def test_main_wires_config_and_starts(self, server_module, monkeypatch):
        started = {}
        monkeypatch.setattr(server_module.app, "run", lambda **kw: started.update(kw))
        monkeypatch.setattr(
            server_module.utility,
            "metrics",
            lambda port: started.update(metrics_port=port),
        )
        monkeypatch.setattr(sys, "argv", ["prog", "--config", "config.yaml"])
        monkeypatch.setenv("WEATHER_API_KEYS", "envkey1,envkey2")

        server_module.main()

        assert started["host"] == "0.0.0.0"
        assert started["port"] == 9213
        assert started["metrics_port"] == 8013
        assert "envkey1" in server_module.VALID_KEYS
        assert "envkey2" in server_module.VALID_KEYS
        assert "openweathermap" in server_module.sources
        assert "weathergov" in server_module.sources

    def test_main_env_overrides(self, server_module, monkeypatch):
        started = {}
        monkeypatch.setattr(server_module.app, "run", lambda **kw: started.update(kw))
        monkeypatch.setattr(server_module.utility, "metrics", lambda port: None)
        monkeypatch.setattr(sys, "argv", ["prog", "--config", "config.yaml"])
        monkeypatch.setenv("WEATHER_API_KEYS", "k")
        monkeypatch.setenv("WEATHER_HOST", "127.0.0.1")
        monkeypatch.setenv("WEATHER_PORT", "1234")
        monkeypatch.setenv("WEATHER_RATE_LIMIT", "5/second")

        server_module.main()

        assert started["host"] == "127.0.0.1"
        assert started["port"] == 1234
        assert server_module.RATE_LIMIT == "5/second"

    def test_main_empty_keys_fails_closed(self, server_module, monkeypatch):
        monkeypatch.setattr(server_module.app, "run", lambda **kw: None)
        monkeypatch.setattr(server_module.utility, "metrics", lambda port: None)
        monkeypatch.setattr(sys, "argv", ["prog", "--config", "config.yaml"])
        monkeypatch.delenv("WEATHER_API_KEYS", raising=False)

        server_module.main()

        assert server_module.VALID_KEYS == []
