from decimal import Decimal

import pandas as pd
import pytest

from core.contracts.trading import OrderIntent
from integrations.paper.broker import PaperBroker
from research.backtesting.workflow.account import Simulator
from research.backtesting.workflow.config import Costs
from research.backtesting.workflow.engine import run
from research.backtesting.workflow.report import write_reports
from research.backtesting.workflow.specs import spec_for
from tests.unit.backtest_support import config, make_frame


def causal_signals(prepared: pd.DataFrame) -> list[str]:
    return [
        "BUY" if row["close"] > row["ema_slow_opt"] else "SELL" for _, row in prepared.iterrows()
    ]


def test_repeated_runs_are_deterministic_and_reports_match(tmp_path):
    frame = make_frame(420)
    cfg = config()
    first = run(cfg, frame=frame, signal_fn=causal_signals)
    second = run(cfg, frame=frame, signal_fn=causal_signals)
    assert first.metrics == second.metrics
    assert first.trades == second.trades
    assert first.snapshots == second.snapshots
    left = write_reports(first, "crypto", name="left", output_dir=tmp_path)
    right = write_reports(second, "crypto", name="right", output_dir=tmp_path)
    for key in ("report", "equity", "drawdown", "trades"):
        assert open(left[key]).read() == open(right[key]).read()


def test_future_bars_cannot_change_past_trades_or_equity():
    frame = make_frame(420)
    cfg = config()
    cutoff = 330
    baseline = run(cfg, frame=frame, signal_fn=causal_signals)
    mutated = frame.copy()
    mutated.loc[cutoff + 1 :, ["open", "high", "low", "close"]] *= 3
    changed = run(cfg, frame=mutated, signal_fn=causal_signals)
    past_trades = [t for t in baseline.trades if t.exit_bar <= cutoff]
    assert past_trades
    assert past_trades == [t for t in changed.trades if t.exit_bar <= cutoff]
    assert [s for s in baseline.snapshots if s["bar"] <= cutoff] == [
        s for s in changed.snapshots if s["bar"] <= cutoff
    ]


def test_short_history_is_rejected():
    with pytest.raises(ValueError, match="Need more than"):
        run(config(), frame=make_frame(20), signal_fn=causal_signals)


def test_entry_fills_at_next_bar_open_not_signal_close():
    frame = make_frame(220)
    actions = ["HOLD"] * len(frame)
    actions[180] = "BUY"
    result = run(config(), frame=frame, signal_fn=lambda prepared: actions)
    trade = result.trades[0]
    assert trade.entry_bar == 181
    assert trade.entry_price == pytest.approx(frame.loc[181, "open"])


def test_backtest_fills_match_paper_broker_for_the_same_quote_path():
    cfg = config()
    sim = Simulator(cfg, spec_for("BTCUSD"))
    position = sim.open_position(
        request_id="parity",
        side="BUY",
        volume=0.01,
        raw_price=100.0,
        sl=95.0,
        tp=110.0,
        time="2025-01-01T00:00:00+00:00",
        bar=1,
        equity=10000.0,
    )
    assert position is not None
    broker = PaperBroker(balance=10000)
    broker.quote("BTCUSD", bid=100.0, ask=100.0)
    intent = OrderIntent(
        "parity", "ensemble", "BTCUSD", "BUY", Decimal("0.01"), Decimal("95"), Decimal("110")
    )
    assert broker.submit(intent).status == "accepted"
    assert sim.positions[0].entry_price == broker.positions()[0]["price"] == 100.0
    sim.open_position(
        request_id="parity",
        side="BUY",
        volume=0.01,
        raw_price=100.0,
        sl=95.0,
        tp=110.0,
        time="2025-01-01T00:00:00+00:00",
        bar=1,
        equity=10000.0,
    )
    assert broker.submit(intent).status == "accepted"
    assert len(sim.positions) == len(broker.positions()) == 1
    sim.apply_bar(
        {
            "ts": "2025-01-01T01:00:00+00:00",
            "open": 100.0,
            "high": 101.0,
            "low": 94.0,
            "close": 95.0,
        },
        2,
    )
    broker.quote("BTCUSD", bid=95.0, ask=95.0)
    assert sim.trades[-1].exit_price == broker.history()[-1]["close_price"] == 95.0
    assert sim.trades[-1].pnl == pytest.approx(broker.history()[-1]["profit"])


def test_costs_reduce_equity_versus_frictionless_run():
    frame = make_frame(420)
    free = run(config(), frame=frame, signal_fn=causal_signals)
    charged = run(
        config(costs=Costs(spread=2.0, slippage_bps=5.0, commission_per_lot=1.0)),
        frame=frame,
        signal_fn=causal_signals,
    )
    assert charged.metrics["net_profit"] < free.metrics["net_profit"]
    assert charged.metrics["total_commission"] > 0
    assert charged.metrics["total_spread_cost"] > 0
    assert charged.metrics["total_slippage_cost"] > 0


def test_example_config_is_valid_and_retired_symbols_are_rejected():
    from research.backtesting.workflow.config import load_config

    example = load_config("research/backtesting/workflow/config.example.json")
    assert example.symbol == "BTCUSD"
    with pytest.raises(ValueError, match="Retired symbol"):
        config(symbol="BTCUSDm")
