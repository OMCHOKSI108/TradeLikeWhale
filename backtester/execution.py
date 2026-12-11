"""Bar-event execution helpers shared by the deterministic engine loop."""

from __future__ import annotations

import pandas as pd

from backtester.config import BacktestConfig
from backtester.data import History, validate_frame
from research.backtesting.workflow.account import Simulator
from research.backtesting.workflow.sizing import fixed_volume, risk_volume, stop_distance


def memory_history(frame: pd.DataFrame, config: BacktestConfig) -> History:
    """Wrap an in-memory frame in the same history contract as a CSV dataset."""
    clean = validate_frame(frame)
    return History(
        frame=clean,
        symbol=config.symbol.upper(),
        resolved_symbol=config.symbol.upper(),
        timeframe=config.timeframe,
        path="<in-memory>",
        rows=len(clean),
        dropped_rows=0,
        start=clean["ts"].iloc[0],
        end=clean["ts"].iloc[-1],
    )


def schedule_order(
    config: BacktestConfig,
    pending: dict[int, list[dict]],
    due: int,
    side: str,
    atr: float,
    signal_bar: int,
    request_id: str,
) -> None:
    """Queue one fill for a future bar unless the request is already pending."""
    if any(item["request_id"] == request_id for items in pending.values() for item in items):
        return
    pending.setdefault(due, []).append(
        {"side": side, "atr": atr, "signal_bar": signal_bar, "request_id": request_id}
    )


def fill_order(
    sim: Simulator, config: BacktestConfig, order: dict, candle: dict, bar: int
) -> None:
    """Fill a queued order at the delayed bar, reversing any opposite position."""
    side = order["side"]
    raw = candle["open"]
    opposite = [p for p in sim.positions if p.side != side]
    for position in list(opposite):
        sim.close_position(position, raw, candle["ts"], bar, "REVERSAL")
    if any(p.side == side for p in sim.positions):
        return
    atr = order["atr"]
    distance = stop_distance(atr, config.risk.sl_atr)
    equity = sim.equity(raw)
    spec = sim.spec
    if config.sizing.mode == "risk_percent":
        volume = risk_volume(
            equity,
            config.sizing.risk_percent / 100,
            distance,
            spec.contract_size,
            step=spec.lot_step,
            minimum=spec.lot_min,
            maximum=spec.lot_max,
        )
    else:
        volume = fixed_volume(
            config.sizing.lot,
            step=spec.lot_step,
            minimum=spec.lot_min,
            maximum=spec.lot_max,
        )
    entry = sim.fill_price(side, raw, entering=True)
    target_distance = stop_distance(atr, config.risk.tp_atr)
    direction = 1 if side == "BUY" else -1
    sl = entry - direction * distance
    tp = entry + direction * target_distance
    sim.open_position(
        request_id=order["request_id"],
        side=side,
        volume=volume,
        raw_price=raw,
        sl=sl,
        tp=tp,
        time=candle["ts"],
        bar=bar,
        equity=equity,
    )
