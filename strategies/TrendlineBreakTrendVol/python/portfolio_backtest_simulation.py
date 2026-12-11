"""Shared-balance simulation for the legacy multi-symbol portfolio run."""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.TrendlineBreakTrendVol.python.bar import Bar
from strategies.TrendlineBreakTrendVol.python.execution import close_position, open_position
from strategies.TrendlineBreakTrendVol.python.models import BacktestResult, OpenPosition, Trade
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.signals import prepare
from strategies.TrendlineBreakTrendVol.python.stops import resolve_exit, update_trailing


def simulate_all(
    symbol_data: dict[str, tuple[pd.DataFrame, TrendlineParams]],
    initial_balance: float,
) -> tuple[dict[str, BacktestResult], list[dict]]:
    frames: dict[str, pd.DataFrame] = {}
    params_map: dict[str, TrendlineParams] = {}
    for symbol, (frame, params) in symbol_data.items():
        frames[symbol] = prepare(frame, params).reset_index(drop=True)
        params_map[symbol] = params
    all_times = sorted(
        set().union(*[set(frame["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").tolist()) for frame in frames.values()])
    )
    sym_index: dict[str, dict[str, int]] = {}
    sym_arrays: dict[str, dict[str, np.ndarray]] = {}
    for symbol, frame in frames.items():
        times = frame["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy()
        sym_index[symbol] = {stamp: index for index, stamp in enumerate(times)}
        bar_columns = ("open", "high", "low", "close", "ask_open", "ask_high", "ask_low", "ask_close")
        signal_columns = ("signal_buy", "signal_sell", "warmup", "atr_sl", "atr_trail", "last_ph", "last_pl")
        sym_arrays[symbol] = {column: frame[column].to_numpy() for column in [*bar_columns, *signal_columns]}
    balance = initial_balance
    positions: dict[str, OpenPosition | None] = {symbol: None for symbol in symbol_data}
    pendings: dict[str, dict | None] = {symbol: None for symbol in symbol_data}
    per_trades: dict[str, list[Trade]] = {symbol: [] for symbol in symbol_data}
    per_skipped: dict[str, list[dict]] = {symbol: [] for symbol in symbol_data}
    per_signals: dict[str, dict[str, int]] = {
        symbol: {"buy": 0, "sell": 0, "bars_in_market": 0} for symbol in symbol_data
    }
    combined_curve: list[dict] = []
    symbols = list(symbol_data.keys())
    for time_label in all_times:
        for symbol in symbols:
            if time_label not in sym_index[symbol]:
                continue
            index = sym_index[symbol][time_label]
            arrays = sym_arrays[symbol]
            params = params_map[symbol]
            bar = Bar(index, arrays)
            spread = bar.ask_open - bar.bid_open
            is_last = index == len(sym_index[symbol]) - 1
            pending = pendings[symbol]
            position = positions[symbol]
            if pending is not None and position is None:
                side = pending["side"]
                if params.max_spread_points > 0 and spread > params.max_spread_points * params.point:
                    per_skipped[symbol].append({"time": time_label, "side": side, "reason": "spread"})
                else:
                    positions[symbol] = open_position(
                        side, index, time_label, bar, pending, balance, params,
                        spread, per_skipped[symbol],
                    )
                pendings[symbol] = None
            position = positions[symbol]
            if position is not None:
                update_trailing(position, bar, params, spread, float(arrays["atr_trail"][index]))
            if position is not None:
                hit = resolve_exit(position, bar)
                if is_last and hit is None:
                    close_px = bar.bid_close if position.side == "BUY" else bar.ask_close
                    hit = ("END", close_px)
                if hit is not None:
                    trade, balance = close_position(
                        position, hit[1], time_label, hit[0], index, balance, params
                    )
                    per_trades[symbol].append(trade)
                    positions[symbol] = None
            position = positions[symbol]
            if position is not None:
                per_signals[symbol]["bars_in_market"] += 1
            if position is None and pendings[symbol] is None and not is_last and not bool(arrays["warmup"][index]):
                side = None
                if arrays["signal_buy"][index] and params.allow_buy:
                    side = "BUY"
                    per_signals[symbol]["buy"] += 1
                elif arrays["signal_sell"][index] and params.allow_sell:
                    side = "SELL"
                    per_signals[symbol]["sell"] += 1
                if side:
                    pendings[symbol] = {
                        "side": side, "atr_sl": float(arrays["atr_sl"][index]),
                        "atr_trail": float(arrays["atr_trail"][index]),
                        "last_ph": float(arrays["last_ph"][index]), "last_pl": float(arrays["last_pl"][index]),
                        "candle_high": float(arrays["high"][index]), "candle_low": float(arrays["low"][index]),
                    }
        floating = 0.0
        for symbol in symbols:
            position = positions[symbol]
            mark_index = sym_index[symbol].get(time_label)
            if position is not None and mark_index is not None:
                arrays = sym_arrays[symbol]
                params = params_map[symbol]
                direction = 1.0 if position.side == "BUY" else -1.0
                mark = arrays["close"][mark_index] if position.side == "BUY" else arrays["ask_close"][mark_index]
                floating += (mark - position.entry_price) * direction * params.contract_size * position.volume
        combined_curve.append({"time": time_label, "balance": balance, "equity": balance + floating})
    per_results: dict[str, BacktestResult] = {}
    for symbol in symbols:
        frame = frames[symbol]
        times = frame["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy()
        per_results[symbol] = BacktestResult(
            params=params_map[symbol], trades=per_trades[symbol], equity_curve=[],
            skipped=per_skipped[symbol], signals=per_signals[symbol],
            data_start=times[0] if len(times) else "", data_end=times[-1] if len(times) else "",
            rows=len(frame),
        )
    return per_results, combined_curve
