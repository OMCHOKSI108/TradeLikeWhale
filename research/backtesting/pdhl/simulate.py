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

from research.backtesting.pdhl.execution import open_position as _open
from research.backtesting.pdhl.execution import update_trailing as _trail
from research.backtesting.pdhl.params import PdhParams
from research.backtesting.pdhl.signals import prepare
from strategies.TrendlineBreakTrendVol.python.bar import Bar as _Bar
from strategies.TrendlineBreakTrendVol.python.execution import close_position
from strategies.TrendlineBreakTrendVol.python.models import BacktestResult, OpenPosition, Trade
from strategies.TrendlineBreakTrendVol.python.stops import resolve_exit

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
