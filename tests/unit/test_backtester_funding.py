import pytest

from research.backtesting.workflow.account import Simulator
from research.backtesting.workflow.config import Costs
from research.backtesting.workflow.specs import spec_for
from tests.unit.backtest_support import config


def test_funding_is_charged_once_per_completed_day_and_recorded_on_trade():
    sim = Simulator(
        config(
            costs=Costs(
                spread=0.0, slippage_bps=0.0, commission_per_lot=0.0, funding_per_lot_per_day=10.0
            )
        ),
        spec_for("BTCUSD"),
    )
    position = sim.open_position(
        request_id="funding",
        side="BUY",
        volume=0.1,
        raw_price=100.0,
        sl=95.0,
        tp=110.0,
        time="2025-01-01T00:00:00+00:00",
        bar=1,
        equity=10000.0,
    )
    assert position is not None

    sim.apply_bar(
        {
            "ts": "2025-01-02T01:00:00+00:00",
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.0,
        },
        2,
    )
    assert sim.balance == pytest.approx(9999.0)

    trade = sim.close_position(position, 100.0, "2025-01-02T01:00:00+00:00", 2, "END")
    assert trade.funding_cost == pytest.approx(1.0)
    assert trade.pnl == pytest.approx(-1.0)


def test_funding_credit_can_be_negative():
    sim = Simulator(
        config(
            costs=Costs(
                spread=0.0, slippage_bps=0.0, commission_per_lot=0.0, funding_per_lot_per_day=-5.0
            )
        ),
        spec_for("BTCUSD"),
    )
    position = sim.open_position(
        request_id="credit",
        side="SELL",
        volume=0.1,
        raw_price=100.0,
        sl=105.0,
        tp=90.0,
        time="2025-01-01T00:00:00+00:00",
        bar=1,
        equity=10000.0,
    )
    assert position is not None
    trade = sim.close_position(position, 100.0, "2025-01-02T00:00:00+00:00", 2, "END")
    assert trade.funding_cost == pytest.approx(-0.5)
    assert sim.balance == pytest.approx(10000.5)
