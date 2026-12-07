from types import SimpleNamespace

import pandas as pd
import pytest

from research.backtesting.workflow.metrics import compute_metrics, periods_per_year


def snapshots() -> list[dict]:
    times = pd.date_range("2025-01-01", periods=4, freq="1h", tz="UTC")
    return [
        {
            "time": stamp.isoformat(),
            "bar": index,
            "balance": equity,
            "equity": equity,
            "open_positions": 0,
            "exposure": exposure,
            "margin_usage": exposure / 2,
        }
        for index, (stamp, equity, exposure) in enumerate(
            zip(times, [100.0, 110.0, 99.0, 120.0], [0.0, 0.1, 0.2, 0.3], strict=True)
        )
    ]


def trade(pnl: float) -> SimpleNamespace:
    return SimpleNamespace(
        pnl=pnl,
        gross_pnl=pnl,
        commission=1.0,
        spread_cost=0.5,
        slippage_cost=0.25,
        exit_reason="TP" if pnl > 0 else "SL",
    )


def test_known_metrics_are_reproducible():
    metrics, drawdown, daily, monthly = compute_metrics(
        snapshots(), [trade(10.0), trade(-5.0), trade(15.0)], 100.0, "1hr"
    )
    assert metrics["net_profit"] == pytest.approx(20.0)
    assert metrics["total_return_pct"] == pytest.approx(20.0)
    assert metrics["gross_profit"] == 25.0
    assert metrics["gross_loss"] == 5.0
    assert metrics["win_rate_pct"] == pytest.approx(66.666667)
    assert metrics["profit_factor"] == pytest.approx(5.0)
    assert metrics["expectancy"] == pytest.approx(6.66666667)
    assert metrics["average_win"] == pytest.approx(12.5)
    assert metrics["average_loss"] == pytest.approx(-5.0)
    assert metrics["best_trade"] == 15.0
    assert metrics["worst_trade"] == -5.0
    assert metrics["max_drawdown_pct"] == pytest.approx(10.0)
    assert metrics["sharpe"] is None
    assert metrics["sharpe_note"]
    assert metrics["total_commission"] == 3.0
    assert metrics["total_spread_cost"] == 1.5
    assert metrics["total_slippage_cost"] == 0.75
    assert metrics["exposure_avg_pct"] == pytest.approx(15.0)
    assert metrics["exposure_max_pct"] == pytest.approx(30.0)
    assert len(drawdown) == 4
    assert daily == []
    assert monthly == []


def test_sharpe_requires_enough_returns_and_variance():
    times = pd.date_range("2025-01-01", periods=40, freq="1h", tz="UTC")
    flat = [
        {
            "time": stamp.isoformat(),
            "bar": index,
            "balance": 100.0,
            "equity": 100.0,
            "open_positions": 0,
            "exposure": 0.0,
            "margin_usage": 0.0,
        }
        for index, stamp in enumerate(times)
    ]
    metrics, *_ = compute_metrics(flat, [], 100.0, "1hr")
    assert metrics["sharpe"] is None
    assert metrics["sharpe_note"]


def test_annualization_uses_the_candle_timeframe():
    assert periods_per_year("1hr", "crypto") == pytest.approx(365.25 * 24)
    assert periods_per_year("1day", "crypto") == pytest.approx(365.25)
    assert periods_per_year("1hr", "fx") == pytest.approx(252 * 24)


def test_empty_snapshots_are_rejected():
    with pytest.raises(ValueError, match="without equity snapshots"):
        compute_metrics([], [], 100.0, "1hr")
