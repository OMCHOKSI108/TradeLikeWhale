"""Known-answer tests for Python/MT5 trade-list parity evaluation."""

from backtester.parity import compare_trades, load_parity_config


def test_parity_tolerances_are_loaded_from_versioned_yaml():
    config = load_parity_config()
    assert config["max_time_bars"] == 1
    assert config["price_ticks"] == 2
    assert config["pnl_pct"] == 3


def _trade(side="BUY", entry="2026-01-01T00:00:00+00:00", pnl=10.0):
    return {"side": side, "entry_time": entry, "entry_price": 100.0, "net_pnl": pnl}


def test_parity_passes_within_default_tolerances():
    result = compare_trades([_trade()], [_trade(entry="2026-01-01T00:14:00+00:00", pnl=10.2)])
    assert result["verdict"] == "PASS"
    assert result["matched_trades"] == 1


def test_parity_warns_for_small_trade_count_difference():
    result = compare_trades([_trade(), _trade(entry="2026-01-02T00:00:00+00:00")], [_trade()])
    assert result["verdict"] == "WARN"
    assert result["unmatched_python"] == 1


def test_parity_fails_for_large_price_difference():
    mt5 = _trade()
    mt5["entry_price"] = 101.0
    result = compare_trades([_trade()], [mt5], tick_size=0.01)
    assert result["verdict"] == "FAIL"
    assert result["matched_trades"] == 1
