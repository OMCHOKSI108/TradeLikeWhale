"""Bar-by-bar simulation of the TrendlineBreakEA on bid/ask M15 data."""

import pandas as pd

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


def run(frame: pd.DataFrame, params: TrendlineParams) -> BacktestResult:
    data = prepare(frame, params)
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
    }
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
            side = pending["side"]
            if params.max_spread_points > 0 and spread > params.max_spread_points * params.point:
                skipped.append({"time": signals["times"][i], "side": side, "reason": "spread"})
            else:
                position = open_position(
                    side, i, signals["times"][i], bar, pending, balance, params, spread, skipped
                )
            pending = None
        if position is not None:
            hit = resolve_exit(position, bar)
            if i == total - 1 and hit is None:
                close_px = bar.bid_close if position.side == "BUY" else bar.ask_close
                hit = ("END", close_px)
            if hit is not None:
                trade, balance = close_position(
                    position, hit[1], signals["times"][i], hit[0], i, balance, params
                )
                trades.append(trade)
                position = None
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
        curve.append(
            {
                "time": signals["times"][i],
                "balance": balance,
                "equity": balance + floating,
                "in_position": position is not None,
            }
        )
        if position is None and pending is None and i < total - 1 and not signals["warmup"][i]:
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
