from backend.services.strategy_service import load_strategy, source_files


def test_strategy_service_exposes_only_linked_source_files():
    files = source_files("TrendlineBreakTrendVol")
    paths = {item["path"] for item in files}

    assert "strategies/TrendlineBreakTrendVol/implementation.py" not in paths
    assert "strategies/TrendlineBreakTrendVol/python/strategy_v1.py" in paths
    assert "strategies/TrendlineBreakTrendVol/pinescript/strategy_v1.pine" in paths
    assert "strategies/TrendlineBreakTrendVol/mql5/strategy_v1.mq5" in paths
    assert all(not path.startswith("pinescripts/") for path in paths)
    assert "strategies/TrendlineBreakTrendVol/pinescript/strategy_v1.pine" in paths
    assert all(".." not in path for path in paths)


def test_strategy_service_exposes_yaml_status_as_additive_metadata(monkeypatch):
    monkeypatch.setattr("backend.services.strategy_service.read_state", lambda _key, value: value)
    document = load_strategy("TrendlineBreakTrendVol")

    assert document["strategy_spec"]["status"] == "live"
    assert document["strategy_spec"]["implementation"] == "python/strategy_v1.py"
