import pytest

from apps.worker.monitoring.watchlist import DEFAULT_WATCHLIST, publish_watchlist
from apps.worker.trading.runtime import TradingRuntime
from shared.config.settings import Settings
from shared.persistence.migrate import migrate
from shared.persistence.repositories.config import load_config
from shared.persistence.repositories.save_config import save_config
from shared.persistence.state import read_state, write_state


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'watchlist_worker.db'}")
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    migrate()
    config = load_config()
    config.trading_mode = "paper"
    config.trading_enabled = True
    config.symbols_enabled = []
    save_config(config)
    return TradingRuntime(Settings.from_env({"TRADING_ENABLED": "true"}))


def test_publish_watchlist_persists_quotes_for_configured_symbols(runtime):
    write_state("watchlist", {"symbols": ["EURUSD", "BTCUSD#"]})
    runtime.broker.state["day_references"] = {"EURUSD": 1.10, "BTCUSD#": 100000.0}
    runtime.broker.quote("EURUSD", bid=1.111, ask=1.1112)
    runtime.broker.quote("BTCUSD#", bid=99000.0, ask=99020.0)

    publish_watchlist(runtime, force=True)

    snapshot = read_state("watchlist_quotes")
    assert snapshot["error"] is None
    assert snapshot["mode"] == "paper"
    assert [item["symbol"] for item in snapshot["items"]] == ["EURUSD", "BTCUSD#"]
    assert round(snapshot["items"][0]["change_percent"], 2) == 1.00
    assert round(snapshot["items"][1]["change_percent"], 2) == -1.00


def test_publish_watchlist_defaults_and_does_not_stop_gate_on_broker_error(runtime, monkeypatch):
    runtime.gate.activate(account_id="paper")
    assert runtime.gate.active

    def fail_quotes(symbols):
        assert symbols == DEFAULT_WATCHLIST
        raise RuntimeError("Gateway unreachable")

    monkeypatch.setattr(runtime.broker, "quotes", fail_quotes)
    publish_watchlist(runtime, force=True)

    assert runtime.gate.active
    snapshot = read_state("watchlist_quotes")
    assert snapshot["error"] == "Gateway unreachable"
