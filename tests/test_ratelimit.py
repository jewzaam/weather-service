from tests.conftest import FakeSource


class TestRateLimit:
    def test_caller_is_limited(self, client, server_module):
        server_module.VALID_KEYS = ["ratekey"]
        server_module.sources["fake"] = FakeSource()
        server_module.RATE_LIMIT = "2/minute"
        server_module.limiter.enabled = True

        headers = {"X-Api-Key": "ratekey"}
        url = "/forecast/12.34/56.78?source=fake"

        assert client.get(url, headers=headers).status_code == 200
        assert client.get(url, headers=headers).status_code == 200
        # third call within the window is over the cap
        assert client.get(url, headers=headers).status_code == 429

    def test_healthz_not_limited(self, client, server_module):
        server_module.RATE_LIMIT = "1/minute"
        server_module.limiter.enabled = True
        for _ in range(5):
            assert client.get("/healthz").status_code == 200
