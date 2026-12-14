"""JPY-quoted pairs must account in USD, not yen.

The engine books profit, spread and margin in the contract's quote currency.
For USDJPY that is yen, so the simple backtester converts at the trade price the
same way the paper broker does.  Without it a USDJPY stop distance of one yen is
booked as a one-dollar gain and a 0.01-lot order needs 150x too much margin.
"""

from types import SimpleNamespace

import pandas as pd
import pytest

from backtester.simple.costs import zero_costs
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.ledger import usd_factor
from backtester.simple.models import Contract, EngineSettings

JPY_CONTRACT = Contract(
    size=100_000.0,
    point=0.001,
    lot_min=0.01,
    lot_step=0.01,
    lot_max=100.0,
    leverage=100.0,
    quote_is_jpy=True,
)
USD_CONTRACT = Contract(
    size=1.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=100.0
)
PARAMS = SimpleNamespace(use_breakeven=False, use_trailing=False)


class Scripted:
    strategy_id = "script"
    params = PARAMS

    def __init__(self, decisions: dict[int, Decision]) -> None:
        self.decisions = decisions

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        return frame.reset_index(drop=True)

    def at(self, prepared: pd.DataFrame, index: int) -> Decision:
        return self.decisions.get(index, Decision("HOLD"))


def frame(rows):
    return pd.DataFrame(
        {
            "ts": pd.date_range("2025-01-01", periods=len(rows), freq="1h", tz="UTC"),
            "open": [row[0] for row in rows],
            "high": [row[1] for row in rows],
            "low": [row[2] for row in rows],
            "close": [row[3] for row in rows],
        }
    )


def settings(contract, **overrides):
    values = {
        "symbol": "USDJPY",
        "timeframe": "1hr",
        "strategy_id": "script",
        "regime": "zero",
        "initial_balance": 100.0,
        "sizing_mode": "fixed",
        "lot": 0.01,
        "risk_percent": 1.0,
        "contract": contract,
        "min_history": 0,
    }
    values.update(overrides)
    return EngineSettings(**values)


def test_usd_factor_only_converts_jpy_quotes():
    assert usd_factor(JPY_CONTRACT, 150.0) == pytest.approx(1 / 150.0)
    assert usd_factor(USD_CONTRACT, 1.2) == 1.0


def test_minimum_lot_fits_a_hundred_dollar_balance_and_books_usd_pnl():
    rows = [
        (150.0, 150.2, 149.8, 150.0),
        (150.0, 150.5, 149.9, 150.2),
        (150.2, 152.2, 150.1, 152.0),
    ]
    result = run_simple(
        frame(rows),
        Scripted({0: Decision("BUY", atr=1.0, sl_distance=1.0, tp_distance=2.0)}),
        settings(JPY_CONTRACT),
        zero_costs(),
    )

    assert result.rejections == []
    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.quantity == 0.01
    assert trade.exit_price == 152.0
    assert trade.gross_pnl == pytest.approx(2.0 * 0.01 * 100_000 / 152.0)
    assert result.snapshots[-1]["equity"] == pytest.approx(100.0 + trade.gross_pnl)
