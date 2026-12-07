import pytest

from research.backtesting.workflow.account import Simulator
from research.backtesting.workflow.config import Costs
from research.backtesting.workflow.sizing import fixed_volume, risk_volume, stop_distance
from research.backtesting.workflow.specs import spec_for
from tests.unit.backtest_support import config


def simulator(**cost_kwargs) -> Simulator:
    values = {"spread": 0.0, "slippage_bps": 0.0, "commission_per_lot": 0.0}
    values.update(cost_kwargs)
    cfg = config(costs=Costs(**values))
    return Simulator(cfg, spec_for("BTCUSD"))


def open_long(sim: Simulator, request_id: str = "req-1"):
    return sim.open_position(
        request_id=request_id,
        side="BUY",
        volume=0.01,
        raw_price=100.0,
        sl=95.0,
        tp=110.0,
        time="2025-01-01T00:00:00+00:00",
        bar=1,
        equity=10000.0,
    )


def candle(open_=100.0, high=101.0, low=99.0, close=100.5) -> dict:
    return {
        "ts": "2025-01-01T01:00:00+00:00",
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
    }


def test_stop_loss_and_take_profit_exit_at_the_level():
    sim = simulator()
    assert open_long(sim) is not None
    closed = sim.apply_bar(candle(high=101, low=94), 2)
    assert closed[0].exit_reason == "SL"
    assert closed[0].exit_price == pytest.approx(95.0)
    assert closed[0].pnl < 0
    assert open_long(sim, "req-2") is not None
    closed = sim.apply_bar(candle(high=111, low=99), 3)
    assert closed[0].exit_reason == "TP"
    assert closed[0].exit_price == pytest.approx(110.0)
    assert closed[0].pnl > 0


def test_stop_is_assumed_first_when_both_levels_are_touched():
    sim = simulator()
    assert open_long(sim) is not None
    closed = sim.apply_bar(candle(high=111, low=94), 2)
    assert closed[0].exit_reason == "SL"
    assert closed[0].exit_price == pytest.approx(95.0)


def test_gapped_stop_fills_at_the_worse_open_price():
    sim = simulator()
    assert open_long(sim) is not None
    closed = sim.apply_bar(candle(open_=90, high=91, low=89), 2)
    assert closed[0].exit_reason == "SL"
    assert closed[0].exit_price == pytest.approx(90.0)


def test_short_stop_loss_executes_above_entry():
    sim = simulator()
    position = sim.open_position(
        request_id="short",
        side="SELL",
        volume=0.01,
        raw_price=100.0,
        sl=105.0,
        tp=90.0,
        time="2025-01-01T00:00:00+00:00",
        bar=1,
        equity=10000.0,
    )
    assert position is not None
    closed = sim.apply_bar(candle(open_=100, high=106, low=99), 2)
    assert closed[0].exit_reason == "SL"
    assert closed[0].exit_price == pytest.approx(105.0)
    assert closed[0].pnl < 0


def test_spread_and_slippage_are_always_adverse():
    sim = simulator(spread=2.0, slippage_bps=10)
    assert sim.fill_price("BUY", 100.0, entering=True) == pytest.approx(101.1)
    assert sim.fill_price("SELL", 100.0, entering=True) == pytest.approx(98.9)
    assert sim.fill_price("BUY", 100.0, entering=False) == pytest.approx(98.9)
    assert sim.fill_price("SELL", 100.0, entering=False) == pytest.approx(101.1)


def test_commission_is_charged_on_entry_and_exit():
    sim = simulator(commission_per_lot=5.0)
    position = sim.open_position(
        request_id="fee",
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
    assert sim.balance == pytest.approx(9999.5)
    trade = sim.close_position(position, 110.0, "2025-01-01T01:00:00+00:00", 2, "TP")
    assert trade.commission == pytest.approx(1.0)
    assert sim.balance == pytest.approx(9999.5 + (110 - 100) * 0.1 - 0.5)


def test_duplicate_request_id_never_executes_twice():
    sim = simulator()
    assert open_long(sim) is not None
    assert open_long(sim) is None
    assert len(sim.positions) == 1
    assert sim.rejections[-1]["reason"] == "duplicate request"


def test_multiple_positions_are_accounted_for_together():
    costs = Costs(spread=0.0, slippage_bps=0.0, commission_per_lot=0.0)
    cfg = config(costs=costs, max_positions=2, max_positions_per_symbol=2)
    sim = Simulator(cfg, spec_for("BTCUSD"))
    for request_id, price in (("first", 100.0), ("second", 110.0)):
        assert (
            sim.open_position(
                request_id=request_id,
                side="BUY",
                volume=0.01,
                raw_price=price,
                sl=price - 5,
                tp=price + 10,
                time="2025-01-01T00:00:00+00:00",
                bar=1,
                equity=10000.0,
            )
            is not None
        )
    assert len(sim.positions) == 2
    assert sim.used_margin() == pytest.approx(0.021)
    assert sim.unrealized(110.0) == pytest.approx(0.1)
    assert sim.equity(110.0) == pytest.approx(10000.1)
    closed = sim.apply_bar(candle(high=101.0, low=94.0), 2)
    assert [trade.ticket for trade in closed] == [1, 2]
    assert sim.positions == []


def test_risk_sizing_never_rounds_risk_up():
    assert risk_volume(10000, 0.01, 100, 1, step=0.01, minimum=0.01, maximum=100) == 1.0
    assert risk_volume(10000, 0.01, 105, 1, step=0.1, minimum=0.01, maximum=100) == 0.9
    assert risk_volume(100, 0.01, 1000, 1, step=0.01, minimum=0.01, maximum=100) == 0.0
    assert risk_volume(1_000_000, 0.1, 1, 1, step=0.01, minimum=0.01, maximum=100) == 100.0
    assert fixed_volume(0.019, step=0.01, minimum=0.01, maximum=100) == 0.01
    assert fixed_volume(0.005, step=0.01, minimum=0.01, maximum=100) == 0.0
    assert stop_distance(0, 1.5) == 0.0
