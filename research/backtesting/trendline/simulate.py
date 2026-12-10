"""Bar-by-bar simulation of the TrendlineBreakEA on bid/ask bars.

Single-symbol path. The shared-account portfolio lives in ``portfolio.py`` and
reuses the same signal, stop, sizing and broker helpers.
"""

import math

import numpy as np
import pandas as pd

from research.backtesting.trendline.breaker import DrawdownBreaker, next_monday
from research.backtesting.trendline.execution import close_position, open_position
from research.backtesting.trendline.models import BacktestResult, OpenPosition, Trade
from research.backtesting.trendline.params import TrendlineParams
from research.backtesting.trendline.signals import prepare
from research.backtesting.trendline.stops import resolve_exit, update_trailing

BARS = (
    "open",
    "high",
    "low",
    "close",
    "ask_open",
    "ask_high",
    "ask_low",
    "ask_close",
)


class _Bar:
    __slots__ = (
        "open",
        "high",
        "low",
        "close",
        "bid_open",
        "bid_high",
        "bid_low",
        "bid_close",
        "ask_open",
        "ask_high",
        "ask_low",
        "ask_close",
    )

    def __init__(self, i: int, a: dict) -> None:
        self.open, self.high, self.low, self.close = (
            a["open"][i],
            a["high"][i],
            a["low"][i],
            a["close"][i],
        )
        self.bid_open, self.bid_high = a["open"][i], a["high"][i]
        self.bid_low, self.bid_close = a["low"][i], a["close"][i]
        self.ask_open, self.ask_high = a["ask_open"][i], a["ask_high"][i]
        self.ask_low, self.ask_close = a["ask_low"][i], a["ask_close"][i]


def run(
    frame: pd.DataFrame,
    params: TrendlineParams,
    prepared: pd.DataFrame | None = None,
) -> BacktestResult:
    """Simulate the EA. ``prepared`` lets a parameter grid reuse the causal
    indicator frame, which depends on the signal/filter settings but not on
    anything in the execution layer (RR, stops, sizing)."""
    data = prepare(frame, params) if prepared is None else prepared
    arrays = {name: data[name].to_numpy() for name in BARS}
    ask_open = arrays["ask_open"]
    bid_open = arrays["open"]
    signals = {
        "buy": data["signal_buy"].to_numpy(),
        "sell": data["signal_sell"].to_numpy(),
        "warmup": data["warmup"].to_numpy(),
        "atr_sl": data["atr_sl"].to_numpy(),
        "atr_trail": data["atr_trail"].to_numpy(),
        "last_ph": data["last_ph"].to_numpy(),
        "last_pl": data["last_pl"].to_numpy(),
        "times": data["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy(),
        "stamps": pd.to_datetime(data["ts"], utc=True).to_numpy(),
    }
    balance = params.initial_balance
    position: OpenPosition | None = None
    pending: dict | None = None
    trades: list[Trade] = []
    curve: list[dict] = []
    skipped: list[dict] = []
    in_market = 0
    total = len(data)
    # UTC weekday numbers; the feed is labelled in UTC.
    weekday = pd.to_datetime(data["ts"], utc=True).dt.dayofweek.to_numpy()
    # No-trade weekdays block *new entries* only. An open position keeps its
    # stop/target through the zone: the user rule is "no new trade Sat/Sun",
    # not "be flat over the weekend".
    blocked = np.isin(weekday, params.no_trade_weekdays)
    # Circuit breaker: rolling equity peak, pause until next Monday.
    breaker = DrawdownBreaker(params)
    stamps = pd.DatetimeIndex(pd.to_datetime(data["ts"], utc=True))

    for i in range(total):
        bar = _Bar(i, arrays)
        spread = ask_open[i] - bid_open[i]
        stamp = stamps[i]
        stamp_ns = stamp.value
        breaker.clear_if_expired(stamp_ns)
        if pending is not None and position is None:
            side = pending["side"]
            if blocked[i]:
                skipped.append(
                    {"time": signals["times"][i], "side": side, "reason": "no-trade day"}
                )
            elif breaker.paused:
                skipped.append(
                    {"time": signals["times"][i], "side": side, "reason": "circuit_breaker"}
                )
            elif params.max_spread_points > 0 and spread > params.max_spread_points * params.point:
                skipped.append({"time": signals["times"][i], "side": side, "reason": "spread"})
            else:
                position = open_position(
                    side, i, signals["times"][i], bar, pending, balance, params, spread, skipped
                )
            pending = None
        if position is not None:
            hit = resolve_exit(position, bar)
            if hit is not None:
                trade, balance = close_position(
                    position, hit[1], signals["times"][i], hit[0], i, balance, params
                )
                trades.append(trade)
                position = None
            elif i == total - 1:
                close_px = bar.bid_close if position.side == "BUY" else bar.ask_close
                trade, balance = close_position(
                    position, close_px, signals["times"][i], "END", i, balance, params
                )
                trades.append(trade)
                position = None
        if position is not None and params.partial_close_r > 0 and not position.partial_done:
            leg = _maybe_partial(position, bar, i, signals["times"][i], params, balance)
            if leg is not None:
                trades.append(leg)
                balance += leg.net_pnl
        if position is not None:
            update_trailing(
                position,
                bar,
                params,
                arrays["ask_close"][i] - arrays["close"][i],
                float(signals["atr_trail"][i]),
            )
            in_market += 1
        floating = 0.0
        if position is not None:
            direction = 1.0 if position.side == "BUY" else -1.0
            mark = bar.bid_close if position.side == "BUY" else bar.ask_close
            floating = (
                (mark - position.entry_price) * direction * params.contract_size * position.volume
            )
        equity = balance + floating
        curve.append(
            {
                "time": signals["times"][i],
                "balance": balance,
                "equity": equity,
                "in_position": position is not None,
            }
        )
        # Rolling drawdown circuit breaker (no-op when disabled).
        breaker.update(stamp, stamp_ns, equity)
        if (
            position is None
            and pending is None
            and i < total - 1
            and not signals["warmup"][i]
            and not blocked[i]
            and not breaker.paused
        ):
            side = None
            if signals["buy"][i] and params.allow_buy:
                side = "BUY"
            elif signals["sell"][i] and params.allow_sell:
                side = "SELL"
            if side:
                pending = {
                    "side": side,
                    "atr_sl": float(signals["atr_sl"][i]),
                    "atr_trail": float(signals["atr_trail"][i]),
                    "last_ph": float(signals["last_ph"][i]),
                    "last_pl": float(signals["last_pl"][i]),
                    "candle_high": float(arrays["high"][i]),
                    "candle_low": float(arrays["low"][i]),
                }
    result = BacktestResult(
        params=params,
        trades=trades,
        equity_curve=curve,
        skipped=skipped,
        signals={"buy": int(signals["buy"].sum()), "sell": int(signals["sell"].sum())},
        data_start=signals["times"][0],
        data_end=signals["times"][-1],
        rows=total,
    )
    result.signals["bars_in_market"] = in_market
    return result


def _maybe_partial(
    pos: OpenPosition, bar, index: int, time: str, params, balance: float
) -> Trade | None:
    """Close part of the position at +partial_close_r R (min-lot aware)."""
    r_unit = abs(pos.tp - pos.entry_price) / params.rr
    if r_unit <= 0:
        return None
    trigger = (
        pos.entry_price + params.partial_close_r * r_unit
        if pos.side == "BUY"
        else pos.entry_price - params.partial_close_r * r_unit
    )
    reached = bar.bid_high >= trigger if pos.side == "BUY" else bar.ask_low <= trigger
    if not reached:
        return None
    step = params.lot_step
    want = pos.volume * params.partial_close_fraction
    lots = math.floor(want / step + 1e-9) * step
    lots = min(lots, pos.volume - params.lot_min)
    if lots < params.lot_min:
        pos.partial_done = True
        return None
    trade, _ = close_position(
        pos, trigger, time, "PARTIAL", index, balance, params, volume=round(lots, 8)
    )
    pos.volume = round(pos.volume - lots, 8)
    pos.partial_done = True
    if params.use_breakeven:
        be = pos.entry_price
        pos.sl = max(pos.sl, be) if pos.side == "BUY" else min(pos.sl, be)
    return trade


__all__ = ["run", "next_monday"]
