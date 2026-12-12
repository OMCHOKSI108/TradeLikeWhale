from backend.services.strategy_activation_service import StrategyActivationService


def make_service():
    state = {}
    service = StrategyActivationService(
        read_state=lambda key, default: state.get(key, default),
        write_state=lambda key, value: state.__setitem__(key, value),
    )
    return service, state


def test_toggle_on_persists_starting_state_without_claiming_running():
    service, state = make_service()

    result = service.set_enabled("TrendlineBreakTrendVol", True, ["EURUSD"])

    assert result == {
        "strategy": "TrendlineBreakTrendVol",
        "desired_enabled": True,
        "status": "starting",
        "symbols": ["EURUSD"],
        "last_error": None,
    }
    assert state["strategy_activation:TrendlineBreakTrendVol"]["status"] == "starting"


def test_toggle_off_stops_new_entries_but_preserves_state_for_worker_reconciliation():
    service, _state = make_service()
    service.set_enabled("TrendlineBreakTrendVol", True, ["EURUSD"])

    result = service.set_enabled("TrendlineBreakTrendVol", False, ["EURUSD"])

    assert result["desired_enabled"] is False
    assert result["status"] == "stopping"
    assert result["symbols"] == ["EURUSD"]


def test_restart_state_is_not_reported_as_running():
    service, state = make_service()
    state["strategy_activation:TrendlineBreakTrendVol"] = {
        "desired_enabled": True,
        "status": "starting",
        "symbols": ["EURUSD"],
        "last_error": None,
    }

    assert service.get("TrendlineBreakTrendVol")["status"] == "starting"
    assert service.get("TrendlineBreakTrendVol")["status"] != "running"
