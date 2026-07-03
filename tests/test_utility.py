from weather_service import utility


class TestSorting:
    def test_sorted_keys_none_and_empty(self):
        assert utility.sorted_keys(None) is None
        assert utility.sorted_keys({}) is None

    def test_sorted_keys_and_values(self):
        assert utility.sorted_keys({"b": 1, "a": 2}) == ["a", "b"]
        assert utility.sorted_values({"b": 2, "a": 1}) == [1, 2]
        assert utility.sorted_values(None) is None


class TestEnrichLabels:
    def test_none(self):
        assert utility.enrichLabels(None) is None

    def test_adds_host(self):
        labels = {}
        utility.enrichLabels(labels)
        assert "host" in labels

    def test_keeps_existing_host(self):
        labels = {"host": "fixed"}
        utility.enrichLabels(labels)
        assert labels["host"] == "fixed"


class TestMetrics:
    def test_counter_inc(self):
        utility.inc("test_util_counter_total", {"label": "x"})
        # second call returns the cached counter (no duplicate registration)
        utility.inc("test_util_counter_total", {"label": "x"})
        assert "test_util_counter_total" in utility.counters

    def test_counter_inc_no_labels(self):
        utility.inc("test_util_counter_nolabel_total", {})
        assert "test_util_counter_nolabel_total" in utility.counters

    def test_gauge_set_and_add(self):
        utility.set("test_util_gauge", 5, {"label": "y"})
        utility.add("test_util_gauge", 2, {"label": "y"})
        assert "test_util_gauge" in utility.gauges

    def test_gauge_remove_with_none(self):
        utility.set("test_util_gauge_rm", 1, {"label": "z"})
        # value None removes the labeled series without error
        utility.set("test_util_gauge_rm", None, {"label": "z"})
