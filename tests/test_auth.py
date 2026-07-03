from tests.conftest import FakeSource


class TestAuthGate:
    def test_missing_key_is_rejected(self, client):
        resp = client.get("/forecast/40.71/-74.01?source=weathergov")
        assert resp.status_code == 401

    def test_wrong_key_is_rejected(self, client):
        resp = client.get(
            "/forecast/40.71/-74.01?source=weathergov",
            headers={"X-Api-Key": "nope"},
        )
        assert resp.status_code == 401

    def test_empty_keyset_fails_closed(self, client, server_module):
        server_module.VALID_KEYS = []
        resp = client.get(
            "/forecast/40.71/-74.01?source=weathergov",
            headers={"X-Api-Key": "testkey"},
        )
        assert resp.status_code == 401

    def test_valid_key_passes_gate(self, client, server_module):
        server_module.sources["fake"] = FakeSource()
        resp = client.get(
            "/forecast/40.71/-74.01?source=fake",
            headers={"X-Api-Key": "testkey"},
        )
        assert resp.status_code == 200

    def test_one_of_several_keys_works(self, client, server_module):
        server_module.VALID_KEYS = ["k1", "k2", "k3"]
        server_module.sources["fake"] = FakeSource()
        resp = client.get(
            "/forecast/40.71/-74.01?source=fake",
            headers={"X-Api-Key": "k2"},
        )
        assert resp.status_code == 200

    def test_healthz_is_open(self, client):
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.data == b"ok"

    def test_help_is_open(self, client):
        resp = client.get("/")
        assert resp.status_code == 200

    def test_invalid_source_after_auth(self, client, server_module):
        resp = client.get(
            "/forecast/40.71/-74.01?source=bogus",
            headers={"X-Api-Key": "testkey"},
        )
        assert resp.status_code == 400
