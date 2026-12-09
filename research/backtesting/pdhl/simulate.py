"""Bar-by-bar simulation of BoomingBulls PDHL on bid/ask M15 data.

Execution mirrors the trendline engine so results are comparable:

* one position at a time, signals while in a trade are ignored;
* entry at the next bar's open, ask for longs and bid for shorts, plus the
  configured slippage;
* SL/TP resolved intrabar on the correct side of the book, SL first when a bar
  touches both (conservative);
* trailing evaluated on bar close only - it never uses a price the bar had not
  printed yet, at the cost of not filling between closes;
* last bar closes any open position at the close ("END").
"""

import numpy as np
import pandas as pd

from research.backtesting.pdhl.params import PdhParams
from research.backtesting.pdhl.signals import prepare
from research.backtesting.trendline.execution import close_position
from research.backtesting.trendline.models import BacktestResult, OpenPosition, Trade
from research.backtesting.trendline.sizing import size_position
from research.backtesting.trendline.stops import resolve_exit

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


def _open(
    side: str,
    index: int,
    time: str,
    bar: _Bar,
    stop_price: float,
    atr: float,
    balance: float,
    params: PdhParams,
    spread: float,
    skipped: list,
) -> OpenPosition | None:
    slip = params.slippage
    entry = bar.ask_open + slip if side == "BUY" else bar.bid_open - slip
    sl = round(float(stop_price), params.digits)
    distance = abs(entry - sl)
    minimum = max(params.min_stop_points * params.point, spread)
    if distance < minimum:
        sl = round(entry - minimum if side == "BUY" else entry + minimum, params.digits)
        distance = minimum
    if distance <= 0:
        skipped.append({"time": time, "side": side, "reason": "invalid stop"})
        return None
    tp = round(
        entry + params.rr * distance if side == "BUY" else entry - params.rr * distance,
        params.digits,
    )
    if (side == "BUY" and not sl < entry < tp) or (side == "SELL" and not tp < entry < sl):
        skipped.append({"time": time, "side": side, "reason": "invalid levels"})
        return None
    volume = size_position(entry, sl, balance, params)
    if volume <= 0:
        skipped.append({"time": time, "side": side, "reason": "zero lot"})
        return None
    margin = volume * params.contract_size * entry / params.leverage
    if margin > balance * params.max_margin_usage:
        skipped.append({"time": time, "side": side, "reason": "margin"})
        return None
    return OpenPosition(
        side=side,
        entry_time=time,
        entry_price=entry,
        volume=volume,
        sl=sl,
        tp=tp,
        atr=atr,
        entry_bar=index,
        initial_risk=distance,
        sl_initial=sl,
        risk_money=distance * params.contract_size * volume,
    )


def _trail(pos: OpenPosition, bar: _Bar, params: PdhParams) -> None:
    """Lock 50% of the best profit, ratcheting the stop one way only."""
    r_unit = abs(pos.tp - pos.entry_price) / params.rr
    if r_unit <= 0:
        return
    mark = bar.bid_close if pos.side == "BUY" else bar.ask_close
    profit = (mark - pos.entry_price) if pos.side == "BUY" else (pos.entry_price - mark)
    if profit < params.trail_trigger_r * r_unit:
        return
    lock = profit * params.trail_lock
    candidate = pos.entry_price + lock if pos.side == "BUY" else pos.entry_price - lock
    candidate = round(candidate, params.digits)
    if pos.side == "BUY":
        if candidate <= pos.sl:
            return
        pos.sl = min(candidate, round(pos.tp - params.point, params.digits))
    else:
        if candidate >= pos.sl:
            return
        pos.sl = max(candidate, round(pos.tp + params.point, params.digits))


def run(frame: pd.DataFrame, params: PdhParams) -> BacktestResult:
    data = prepare(frame, params)
    arrays = {name: data[name].to_numpy() for name in BARS}
    side = data["signal_side"].to_numpy()
    stop = data["signal_stop"].to_numpy()
    atr = data["atr"].to_numpy()
    warmup = data["warmup"].to_numpy()
    times = data["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy()
    ask_open = arrays["ask_open"]
    bid_open = arrays["open"]

    balance = params.initial_balance
    position: OpenPosition | None = None
    pending: dict | None = None
    trades: list[Trade] = []
    curve: list[dict] = []
    skipped: list[dict] = []
    in_market = 0
    total = len(data)

    for i in range(total):
        bar = _Bar(i, arrays)
        spread = ask_open[i] - bid_open[i]
        if pending is not None and position is None:
            position = _open(
                pending["side"],
                i,
                times[i],
                bar,
                pending["stop"],
                pending["atr"],
                balance,
                params,
                spread,
                skipped,
            )
            pending = None
        if position is not None:
            hit = resolve_exit(position, bar)
            if i == total - 1 and hit is None:
                close_px = bar.bid_close if position.side == "BUY" else bar.ask_close
                hit = ("END", close_px)
            if hit is not None:
                trade, balance = close_position(
                    position, hit[1], times[i], hit[0], i, balance, params
                )
                trades.append(trade)
                position = None
        if position is not None:
            _trail(position, bar, params)
            in_market += 1

        floating = 0.0
        if position is not None:
            direction = 1.0 if position.side == "BUY" else -1.0
            mark = bar.bid_close if position.side == "BUY" else bar.ask_close
            floating = (
                (mark - position.entry_price) * direction * params.contract_size * position.volume
            )
        curve.append(
            {
                "time": times[i],
                "balance": balance,
                "equity": balance + floating,
                "in_position": position is not None,
            }
        )
        if position is None and pending is None and i < total - 1 and not warmup[i]:
            if side[i] != 0 and np.isfinite(stop[i]):
                pending = {
                    "side": "BUY" if side[i] > 0 else "SELL",
                    "stop": float(stop[i]),
                    "atr": float(atr[i]) if np.isfinite(atr[i]) else 0.0,
                }

    counts = data.attrs.get("signal_counts", {})
    signals = {
        "buy": int((side > 0).sum()),
        "sell": int((side < 0).sum()),
        "pdl_sweeps": int(counts.get("pdl_sweeps", 0)),
        "pdh_sweeps": int(counts.get("pdh_sweeps", 0)),
        "expired_setups": int(counts.get("expired", 0)),
    }
    result = BacktestResult(
        params=params,
        trades=trades,
        equity_curve=curve,
        skipped=skipped,
        signals=signals,
        data_start=times[0],
        data_end=times[-1],
        rows=total,
    )
    result.signals["bars_in_market"] = in_market
    return result
