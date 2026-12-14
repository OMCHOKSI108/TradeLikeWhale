#!/usr/bin/env python3
"""Standalone audit helper for the archived LuxAlgo MQL5 source."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass
class Position:
    side: str
    entry: float
    sl: float
    tp: float
    opened: pd.Timestamp


def atr_rma(r: pd.DataFrame, length: int) -> pd.Series:
    prev = r["close"].shift(1)
    tr = pd.concat(
        [r["high"] - r["low"], (r["high"] - prev).abs(), (r["low"] - prev).abs()],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1 / length, adjust=False, min_periods=length).mean()


def signals(r: pd.DataFrame, length: int, slope_mult: float) -> list[int]:
    """Return one signal per closed bar using the EA's single forward pass."""
    n = len(r)
    high = r["high"].to_numpy()
    low = r["low"].to_numpy()
    close = r["close"].to_numpy()
    atr = atr_rma(r, length)
    result = [0] * n
    upper = lower = slope_ph = slope_pl = 0.0
    have_ph = have_pl = False
    upos = dnos = upos_prev = dnos_prev = 0
    ph_val = pl_val = 0.0

    for i in range(n):
        slope = 0.0 if pd.isna(atr.iloc[i]) else float(atr.iloc[i]) / length * slope_mult
        is_ph = is_pl = False
        if i >= 2 * length:
            p = i - length
            is_ph = is_pl = True
            for k in range(1, length + 1):
                if high[p - k] > high[p] or high[p + k] >= high[p]:
                    is_ph = False
                if low[p - k] < low[p] or low[p + k] <= low[p]:
                    is_pl = False
            if is_ph:
                ph_val = float(high[p])
            if is_pl:
                pl_val = float(low[p])

        upos_prev, dnos_prev = upos, dnos
        if is_ph:
            slope_ph, upper, have_ph = slope, ph_val, True
        elif have_ph:
            upper -= slope_ph
        if is_pl:
            slope_pl, lower, have_pl = slope, pl_val, True
        elif have_pl:
            lower += slope_pl

        if is_ph:
            upos = 0
        elif have_ph and close[i] > upper - slope_ph * length:
            upos = 1
        if is_pl:
            dnos = 0
        elif have_pl and close[i] < lower + slope_pl * length:
            dnos = 1

        if upos > upos_prev:
            result[i] = 1
        elif dnos > dnos_prev:
            result[i] = -1
    return result


def run(
    df: pd.DataFrame, length: int, sl_points: float, tp_points: float, point: float
) -> pd.DataFrame:
    trades = []
    sigs = signals(df, length, 1.0)
    position: Position | None = None
    # The EA evaluates at the first tick of a new bar using the previous bar.
    ts = df.ts.to_numpy()
    op = df.open.to_numpy()
    hi = df.high.to_numpy()
    lo = df.low.to_numpy()
    cl = df.close.to_numpy()
    ask_op = df.ask_open.to_numpy() if "ask_open" in df else op
    for i in range(max(length * 4 + 10, 2 * length + 5), len(df) - 1):
        if position:
            hit_sl = (lo[i] <= position.sl) if position.side == "BUY" else (hi[i] >= position.sl)
            hit_tp = (hi[i] >= position.tp) if position.side == "BUY" else (lo[i] <= position.tp)
            # Conservative assumption when SL and TP occur in one OHLC bar.
            if hit_sl or hit_tp:
                exit_price = position.sl if hit_sl else position.tp
                pnl = (
                    (exit_price - position.entry)
                    if position.side == "BUY"
                    else (position.entry - exit_price)
                )
                trades.append(
                    {
                        "opened": position.opened,
                        "closed": ts[i],
                        "side": position.side,
                        "entry": position.entry,
                        "exit": exit_price,
                        "pnl_points": pnl / point,
                        "pnl_price": pnl,
                    }
                )
                position = None
                continue

        if position is not None:
            continue
        sig = sigs[i]
        if sig == 0:
            continue
        entry = float(ask_op[i + 1] if sig == 1 else op[i + 1])
        sl_dist, tp_dist = sl_points * point, tp_points * point
        if sig == 1:
            position = Position("BUY", entry, entry - sl_dist, entry + tp_dist, ts[i + 1])
        else:
            position = Position("SELL", entry, entry + sl_dist, entry - tp_dist, ts[i + 1])

    if position:
        exit_price = float(cl[-1])
        pnl = (
            (exit_price - position.entry)
            if position.side == "BUY"
            else (position.entry - exit_price)
        )
        trades.append(
            {
                "opened": position.opened,
                "closed": ts[-1],
                "side": position.side,
                "entry": position.entry,
                "exit": exit_price,
                "pnl_points": pnl / point,
                "pnl_price": pnl,
            }
        )
    return pd.DataFrame(trades)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/15min_time/XAUUSD_15min.csv")
    ap.add_argument("--start", default=None)
    ap.add_argument("--end", default=None)
    ap.add_argument("--length", type=int, default=14)
    ap.add_argument("--sl-points", type=float, default=10)
    ap.add_argument("--tp-points", type=float, default=12)
    ap.add_argument("--point", type=float, default=0.01)
    ap.add_argument("--trades-out", default=None)
    args = ap.parse_args()
    df = pd.read_csv(args.data, parse_dates=["ts"]).sort_values("ts").reset_index(drop=True)
    if args.start:
        df = df[df.ts >= pd.Timestamp(args.start)].reset_index(drop=True)
    if args.end:
        df = df[df.ts <= pd.Timestamp(args.end)].reset_index(drop=True)
    trades = run(df, args.length, args.sl_points, args.tp_points, args.point)
    if args.trades_out:
        Path(args.trades_out).parent.mkdir(parents=True, exist_ok=True)
        trades.to_csv(args.trades_out, index=False)
    if trades.empty:
        print(f"{df.ts.iloc[0]} -> {df.ts.iloc[-1]} bars={len(df)} trades=0")
        return
    wins = trades[trades.pnl_price > 0]
    losses = trades[trades.pnl_price < 0]
    gross_win, gross_loss = wins.pnl_price.sum(), -losses.pnl_price.sum()
    equity = trades.pnl_price.cumsum()
    drawdown = equity - equity.cummax()
    print(f"{df.ts.iloc[0]} -> {df.ts.iloc[-1]} bars={len(df)} trades={len(trades)}")
    print(f"buys={(trades.side == 'BUY').sum()} sells={(trades.side == 'SELL').sum()}")
    print(
        f"net_price={trades.pnl_price.sum():.2f} net_points={trades.pnl_points.sum():.1f} "
        f"win_rate={len(wins) / len(trades) * 100:.1f}% pf={(gross_win / gross_loss if gross_loss else float('inf')):.2f} "
        f"max_dd_price={drawdown.min():.2f}"
    )


if __name__ == "__main__":
    main()
