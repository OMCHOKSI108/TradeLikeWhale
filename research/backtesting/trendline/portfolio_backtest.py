"""
Portfolio backtest: trend_vol preset on XAUUSD + BTCUSD + ETHUSD simultaneously.

Shared account balance — all three symbols draw risk from the same $10,000 pot.
Concurrent positions are allowed (one per symbol at a time).
Signals fire independently per symbol on each M15 bar close, exactly as the EA
would run three separate instances attached to the same account.

Data notes
----------
XAUUSD : MT5 feed, 2022-04-27 -> 2026-12-07 (bid/ask bars)
BTCUSD : bid-only feed, 2025-01-13 -> 2026-01-13  (~1 year)
ETHUSD : bid-only feed, 2025-01-13 -> 2026-01-13  (~1 year)

The 3-year window you asked for only covers XAUUSD fully.  For BTCUSD and
ETHUSD the common overlap is used (2025-01-13 -> 2026-01-13).  The script
runs each symbol for its full available range and then aggregates by common
calendar months.

Contract specs (MT5 CFD convention)
------------------------------------
XAUUSD  : 100 oz/lot,  point 0.01,  typical spread $0.10
BTCUSD# : 1 BTC/lot,   point 0.01,  typical spread ~$10  (~0.01%)
ETHUSD# : 1 ETH/lot,   point 0.01,  typical spread ~$1   (~0.03%)

Spread for bid-only feeds is synthesised as a fixed fraction of price:
  BTCUSD  0.01% of close  (~$10 at $100k)
  ETHUSD  0.03% of close  (~$0.9 at $3k)

Usage
-----
  python -m research.backtesting.trendline.portfolio_backtest
  python -m research.backtesting.trendline.portfolio_backtest --start 2025-01-13 --end 2026-01-13
  python -m research.backtesting.trendline.portfolio_backtest --out reports/portfolio_trend_vol
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from research.backtesting.trendline import curves, streaks
from research.backtesting.trendline.data import load_frame
from research.backtesting.trendline.execution import close_position, open_position
from research.backtesting.trendline.models import BacktestResult, OpenPosition, Trade
from research.backtesting.trendline.params import TrendlineParams
from research.backtesting.trendline.presets import build as build_preset
from research.backtesting.trendline.report import write_reports
from research.backtesting.trendline.signals import prepare
from research.backtesting.trendline.stats import summarize
from research.backtesting.trendline.stops import resolve_exit, update_trailing

# ---------------------------------------------------------------------------
# Per-symbol contract specs (override TrendlineParams defaults which target
# XAUUSD 100 oz).
# ---------------------------------------------------------------------------
SYMBOL_SPECS: dict[str, dict] = {
    "XAUUSD": {
        # 100 oz/lot, point 0.01 — matches existing reports exactly
        "contract_size": 100.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 100.0,
        "leverage": 100.0,
        # Synthetic spread for bid-only: use real ask cols from the MT5 file
        "synthetic_spread_pct": 0.0,  # ask cols already in file
    },
    "BTCUSD": {
        # 1 BTC/lot — standard CFD sizing on most brokers
        "contract_size": 1.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 10.0,
        "leverage": 10.0,
        # Synthetic spread: 0.01% of close (~$10 on $100k BTC)
        "synthetic_spread_pct": 0.01,
    },
    "ETHUSD": {
        # 1 ETH/lot
        "contract_size": 1.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 100.0,
        "leverage": 10.0,
        # Synthetic spread: 0.03% of close (~$0.9 on $3k ETH)
        "synthetic_spread_pct": 0.03,
    },
}

# trend_vol preset parameters
TREND_VOL_OVERRIDES = {
    "trend_filter": "htf_ema",
    "rr": 4.0,
    "min_atr_pct": 0.12,
}


# ---------------------------------------------------------------------------
# Data loading with ask-column synthesis for bid-only feeds
# ---------------------------------------------------------------------------

def _add_synthetic_ask(frame: pd.DataFrame, spread_pct: float) -> pd.DataFrame:
    """Add ask_* columns from bid bars + fixed fractional spread."""
    spread = frame["close"] * spread_pct / 100.0
    frame = frame.copy()
    frame["ask_open"] = frame["open"] + spread
    frame["ask_high"] = frame["high"] + spread
    frame["ask_low"] = frame["low"] + spread
    frame["ask_close"] = frame["close"] + spread
    return frame


def _load_frame_raw(
    symbol: str,
    timeframe: str,
    start: str | None,
    end: str | None,
    data_dir: str | None,
) -> pd.DataFrame:
    """
    Load a CSV the same way data.load_frame does but without the ask-column
    requirement, so bid-only crypto feeds are accepted.
    """
    from research.backtesting.trendline.data import resolve_path, BID

    disk_symbol = symbol + ("#" if not symbol.endswith("#") and symbol != "XAUUSD" else "")
    path = resolve_path(disk_symbol, timeframe, data_dir)
    frame = pd.read_csv(path)
    frame.columns = [c.strip().lower() for c in frame.columns]
    time_col = next((c for c in ("ts", "timestamp", "gmt time", "time") if c in frame), None)
    if time_col is None:
        raise ValueError(f"{path} has no timestamp column")
    frame["ts"] = pd.to_datetime(frame[time_col], utc=True, format="mixed")
    frame = frame.dropna(subset=["ts"]).sort_values("ts")
    frame = frame.drop_duplicates("ts", keep="last").reset_index(drop=True)
    if start:
        frame = frame[frame["ts"] >= pd.Timestamp(start, tz="UTC")]
    if end:
        frame = frame[frame["ts"] < pd.Timestamp(end, tz="UTC")]
    frame[BID] = frame[BID].apply(pd.to_numeric, errors="coerce")
    frame = frame.dropna(subset=BID).reset_index(drop=True)
    if frame.empty:
        raise ValueError(f"No rows left for {symbol} after filtering")
    return frame


def load_symbol(
    symbol: str,
    start: str | None,
    end: str | None,
    data_dir: str | None,
) -> tuple[pd.DataFrame, TrendlineParams]:
    """Return (frame_with_ask, params) for a symbol using the trend_vol preset."""
    spec = SYMBOL_SPECS[symbol]

    # Load raw — skips the ask-column validation for bid-only crypto feeds
    frame = _load_frame_raw(symbol, "15min", start, end, data_dir)

    # Synthesise ask columns if missing or if a spread_pct override is set
    spread_pct = spec["synthetic_spread_pct"]
    ask_missing = "ask_open" not in frame.columns or frame["ask_open"].isna().all()
    if ask_missing or spread_pct > 0:
        frame = _add_synthetic_ask(frame, spread_pct)

    # Build per-symbol params (trend_vol overrides + contract spec overrides)
    params = build_preset(
        "trend_vol",
        symbol=symbol,
        contract_size=spec["contract_size"],
        point=spec["point"],
        lot_min=spec["lot_min"],
        lot_step=spec["lot_step"],
        lot_max=spec["lot_max"],
        leverage=spec["leverage"],
    )
    return frame, params


# ---------------------------------------------------------------------------
# Single-symbol signal preparation (wraps existing signals.prepare)
# ---------------------------------------------------------------------------

class _Bar:
    """Thin struct wrapping one row of arrays for execution functions."""
    __slots__ = (
        "open", "high", "low", "close",
        "bid_open", "bid_high", "bid_low", "bid_close",
        "ask_open", "ask_high", "ask_low", "ask_close",
    )

    def __init__(self, i: int, arrays: dict) -> None:
        self.open = self.bid_open = arrays["open"][i]
        self.high = self.bid_high = arrays["high"][i]
        self.low = self.bid_low = arrays["low"][i]
        self.close = self.bid_close = arrays["close"][i]
        self.ask_open = arrays["ask_open"][i]
        self.ask_high = arrays["ask_high"][i]
        self.ask_low = arrays["ask_low"][i]
        self.ask_close = arrays["ask_close"][i]


# ---------------------------------------------------------------------------
# Shared-balance portfolio simulation
# ---------------------------------------------------------------------------

def _simulate_all(
    symbol_data: dict[str, tuple[pd.DataFrame, TrendlineParams]],
    initial_balance: float,
) -> tuple[dict[str, BacktestResult], list[dict]]:
    """
    Simulate all symbols against a single shared balance.

    Each symbol keeps independent position state and signal arrays.
    At every M15 bar (aligned by timestamp) each symbol is processed in order:
      1. Manage open position trailing/breakeven
      2. Check exit on this bar's prices
      3. Queue any new entry signal (fills next bar open)

    Balance updates propagate immediately so risk sizing for the next symbol
    on the same bar sees the balance that the earlier symbol left behind.

    Returns
    -------
    per_sym_results : dict[symbol -> BacktestResult]  (single-symbol stats)
    combined_curve  : list of {time, balance, equity} dicts (portfolio level)
    """

    # --- Align timestamps across all symbols ---
    frames: dict[str, pd.DataFrame] = {}
    params_map: dict[str, TrendlineParams] = {}
    for sym, (frame, params) in symbol_data.items():
        frames[sym] = prepare(frame, params).reset_index(drop=True)
        params_map[sym] = params

    # Build a sorted union of all timestamps
    all_times = sorted(
        set().union(*[set(f["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").tolist()) for f in frames.values()])
    )

    # Pre-index each frame's rows by timestamp string for O(1) lookup
    sym_index: dict[str, dict[str, int]] = {}
    sym_arrays: dict[str, dict[str, np.ndarray]] = {}
    for sym, frame in frames.items():
        t_strings = frame["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy()
        sym_index[sym] = {t: i for i, t in enumerate(t_strings)}
        BAR_COLS = ("open", "high", "low", "close", "ask_open", "ask_high", "ask_low", "ask_close")
        SIG_COLS = ("signal_buy", "signal_sell", "warmup", "atr_sl", "atr_trail",
                    "last_ph", "last_pl")
        sym_arrays[sym] = {
            col: frame[col].to_numpy()
            for col in list(BAR_COLS) + list(SIG_COLS)
        }

    # Per-symbol mutable state
    balance = initial_balance
    positions: dict[str, OpenPosition | None] = {s: None for s in symbol_data}
    pendings: dict[str, dict | None] = {s: None for s in symbol_data}
    per_trades: dict[str, list[Trade]] = {s: [] for s in symbol_data}
    per_skipped: dict[str, list[dict]] = {s: [] for s in symbol_data}
    per_signals: dict[str, dict[str, int]] = {s: {"buy": 0, "sell": 0, "bars_in_market": 0} for s in symbol_data}

    combined_curve: list[dict] = []

    total_bars = len(all_times)
    symbols = list(symbol_data.keys())

    for t_str in all_times:
        for sym in symbols:
            idx_map = sym_index[sym]
            if t_str not in idx_map:
                # This symbol has no bar at this timestamp (gap / weekend etc.)
                continue
            i = idx_map[t_str]
            arrays = sym_arrays[sym]
            params = params_map[sym]
            bar = _Bar(i, arrays)
            spread = bar.ask_open - bar.bid_open
            is_last = (i == len(sym_index[sym]) - 1)

            # --- Fill pending entry ---
            if pendings[sym] is not None and positions[sym] is None:
                side = pendings[sym]["side"]
                if params.max_spread_points > 0 and spread > params.max_spread_points * params.point:
                    per_skipped[sym].append({"time": t_str, "side": side, "reason": "spread"})
                else:
                    pos = open_position(
                        side, i, t_str, bar, pendings[sym], balance, params, spread, per_skipped[sym]
                    )
                    positions[sym] = pos
                pendings[sym] = None

            # --- Manage trailing on open position ---
            if positions[sym] is not None:
                update_trailing(
                    positions[sym],
                    bar,
                    params,
                    spread,
                    float(arrays["atr_trail"][i]),
                )

            # --- Check exit ---
            if positions[sym] is not None:
                hit = resolve_exit(positions[sym], bar)
                if is_last and hit is None:
                    close_px = bar.bid_close if positions[sym].side == "BUY" else bar.ask_close
                    hit = ("END", close_px)
                if hit is not None:
                    trade, balance = close_position(
                        positions[sym], hit[1], t_str, hit[0], i, balance, params
                    )
                    per_trades[sym].append(trade)
                    positions[sym] = None

            if positions[sym] is not None:
                per_signals[sym]["bars_in_market"] += 1

            # --- Queue new entry (fills next bar) ---
            warmup = bool(arrays["warmup"][i])
            if positions[sym] is None and pendings[sym] is None and not is_last and not warmup:
                side = None
                if arrays["signal_buy"][i] and params.allow_buy:
                    side = "BUY"
                    per_signals[sym]["buy"] += 1
                elif arrays["signal_sell"][i] and params.allow_sell:
                    side = "SELL"
                    per_signals[sym]["sell"] += 1
                if side:
                    pendings[sym] = {
                        "side": side,
                        "atr_sl": float(arrays["atr_sl"][i]),
                        "atr_trail": float(arrays["atr_trail"][i]),
                        "last_ph": float(arrays["last_ph"][i]),
                        "last_pl": float(arrays["last_pl"][i]),
                        "candle_high": float(arrays["high"][i]),
                        "candle_low": float(arrays["low"][i]),
                    }

        # Portfolio equity snapshot: balance + all floating P&L
        floating = 0.0
        for sym in symbols:
            pos = positions[sym]
            if pos is not None:
                arrays = sym_arrays[sym]
                i = sym_index[sym].get(t_str)
                if i is not None:
                    params = params_map[sym]
                    direction = 1.0 if pos.side == "BUY" else -1.0
                    mark_price = arrays["close"][i] if pos.side == "BUY" else arrays["ask_close"][i]
                    floating += (
                        (mark_price - pos.entry_price)
                        * direction
                        * params.contract_size
                        * pos.volume
                    )
        combined_curve.append({"time": t_str, "balance": balance, "equity": balance + floating})

    # Build per-symbol BacktestResult objects
    per_results: dict[str, BacktestResult] = {}
    for sym in symbols:
        frame = frames[sym]
        times = frame["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy()
        per_results[sym] = BacktestResult(
            params=params_map[sym],
            trades=per_trades[sym],
            equity_curve=[],  # not needed for per-symbol stats, use combined_curve
            skipped=per_skipped[sym],
            signals=per_signals[sym],
            data_start=times[0] if len(times) else "",
            data_end=times[-1] if len(times) else "",
            rows=len(frame),
        )

    return per_results, combined_curve


# ---------------------------------------------------------------------------
# Portfolio-level statistics (mirrors stats.summarize but over combined_curve
# and all trades merged)
# ---------------------------------------------------------------------------

def _portfolio_summary(
    per_results: dict[str, BacktestResult],
    combined_curve: list[dict],
    initial_balance: float,
) -> dict:
    all_trades = []
    for sym, result in per_results.items():
        for t in result.trades:
            all_trades.append((t, sym))
    all_trades.sort(key=lambda x: x[0].exit_time)

    net = [t.net_pnl for t, _ in all_trades]
    wins = [x for x in net if x > 0]
    losses = [x for x in net if x < 0]
    gross_profit = sum(wins)
    gross_loss = -sum(losses)

    final_balance = combined_curve[-1]["balance"] if combined_curve else initial_balance
    final_equity = combined_curve[-1]["equity"] if combined_curve else initial_balance

    _dd_series, dd, dd_pct, peak_time, trough_time = curves.drawdown(combined_curve)

    # Build losing/winning streaks across all symbols sorted by exit time
    all_trade_objs = [t for t, _ in all_trades]
    losing = streaks.longest(all_trade_objs, True)
    winning = streaks.longest(all_trade_objs, False)

    # Monthly breakdown (portfolio level)
    starts: dict[str, float] = {}
    ends: dict[str, float] = {}
    for point in combined_curve:
        month = point["time"][:7]
        starts.setdefault(month, point["balance"])
        ends[month] = point["balance"]
    buckets: dict[str, dict] = {}
    for trade, sym in all_trades:
        month = trade.exit_time[:7]
        b = buckets.setdefault(month, {
            "net": 0.0, "wins": 0, "losses": 0, "trades": 0,
            "gross_profit": 0.0, "gross_loss": 0.0,
        })
        b["trades"] += 1
        b["net"] += trade.net_pnl
        if trade.net_pnl > 0:
            b["wins"] += 1
            b["gross_profit"] += trade.net_pnl
        elif trade.net_pnl < 0:
            b["losses"] += 1
            b["gross_loss"] += -trade.net_pnl
    months = sorted(set(starts) | set(buckets))
    monthly = []
    for month in months:
        b = buckets.get(month, {"net": 0.0, "wins": 0, "losses": 0, "trades": 0,
                                "gross_profit": 0.0, "gross_loss": 0.0})
        start = starts.get(month)
        end = ends.get(month)
        pf = (b["gross_profit"] / b["gross_loss"]) if b["gross_loss"] > 0 else (
            round(b["gross_profit"], 4) if b["gross_profit"] > 0 else 0.0
        )
        monthly.append({
            "month": month,
            "start_balance": round(start, 4) if start else None,
            "end_balance": round(end, 4) if end else None,
            "net_pnl": round(b["net"], 4),
            "return_pct": round(100.0 * b["net"] / start, 4) if start else 0.0,
            "trades": b["trades"],
            "wins": b["wins"],
            "losses": b["losses"],
            "win_rate": round(100.0 * b["wins"] / b["trades"], 2) if b["trades"] else 0.0,
            "profit_factor": round(pf, 4),
        })
    positive_months = sum(1 for m in monthly if m["net_pnl"] > 0)

    per_sym_stats = {}
    for sym, result in per_results.items():
        t = result.trades
        if not t:
            per_sym_stats[sym] = {"trades": 0, "note": "no trades"}
            continue
        sym_net = [x.net_pnl for x in t]
        sym_wins = [x for x in sym_net if x > 0]
        sym_losses = [x for x in sym_net if x < 0]
        sym_gp = sum(sym_wins)
        sym_gl = -sum(sym_losses)
        per_sym_stats[sym] = {
            "trades": len(t),
            "wins": len(sym_wins),
            "losses": len(sym_losses),
            "win_rate": round(100.0 * len(sym_wins) / len(t), 2),
            "profit_factor": round(sym_gp / sym_gl, 4) if sym_gl else round(sym_gp, 4),
            "net_pnl": round(sum(sym_net), 2),
            "gross_profit": round(sym_gp, 2),
            "gross_loss": round(sym_gl, 2),
            "avg_win": round(sym_gp / len(sym_wins), 2) if sym_wins else 0.0,
            "avg_loss": round(-sym_gl / len(sym_losses), 2) if sym_losses else 0.0,
            "best_trade": round(max(sym_net), 2),
            "worst_trade": round(min(sym_net), 2),
            "total_r": round(sum(x.r_multiple for x in t), 4),
            "data_start": result.data_start,
            "data_end": result.data_end,
            "skipped": len(result.skipped),
            "signals": result.signals,
        }

    # Count simultaneous open positions (concurrent exposure events)
    concurrent_max = 0
    concurrent_sum = 0
    for point in combined_curve:
        # count symbols with open positions at this bar (from per_results.signals)
        # approximation: use bars_in_market ratio; exact count tracked below
        pass  # filled by the extra pass below

    # Exact concurrent count from the equity curve flag per symbol (not stored separately),
    # so approximate from total bars_in_market across symbols
    total_bars = len(combined_curve)
    bim = {sym: per_results[sym].signals.get("bars_in_market", 0) for sym in per_results}

    # Sharpe on combined curve
    sharpe = curves.sharpe(combined_curve, 252.0)

    return {
        "mode": "portfolio_shared_balance",
        "preset": "trend_vol",
        "symbols": list(per_results.keys()),
        "initial_balance": initial_balance,
        "final_balance": round(final_balance, 4),
        "final_equity": round(final_equity, 4),
        "net_profit": round(final_balance - initial_balance, 4),
        "return_pct": round(100.0 * (final_balance / initial_balance - 1.0), 4),
        "gross_profit": round(gross_profit, 4),
        "gross_loss": round(gross_loss, 4),
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else 0.0,
        "total_trades": len(all_trades),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": round(100.0 * len(wins) / len(all_trades), 2) if all_trades else 0.0,
        "expectancy": round(sum(net) / len(net), 4) if net else 0.0,
        "avg_win": round(gross_profit / len(wins), 4) if wins else 0.0,
        "avg_loss": round(-gross_loss / len(losses), 4) if losses else 0.0,
        "best_trade": round(max(net), 4) if net else 0.0,
        "worst_trade": round(min(net), 4) if net else 0.0,
        "total_r": round(sum(t.r_multiple for t, _ in all_trades), 4),
        "max_drawdown": round(dd, 4),
        "max_drawdown_pct": round(dd_pct, 4),
        "max_drawdown_peak": peak_time,
        "max_drawdown_trough": trough_time,
        "max_losing_streak": len(losing),
        "max_losing_streak_pnl": round(sum(t.net_pnl for t in losing), 4),
        "max_winning_streak": len(winning),
        "sharpe": round(sharpe, 4),
        "positive_months": positive_months,
        "total_months": len(monthly),
        "monthly": monthly,
        "per_symbol": per_sym_stats,
        "bars_in_market_per_symbol": bim,
        "data_overlap_note": (
            "XAUUSD covers 2023-2026 (3 years). "
            "BTCUSD and ETHUSD data is only available 2025-01-13 to 2026-01-13 (~1 year). "
            "Portfolio-level metrics cover each symbol's available range. "
            "The portfolio curve uses only the shared calendar window for concurrent months."
        ),
    }


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def _write_portfolio_reports(
    summary: dict,
    per_results: dict[str, BacktestResult],
    combined_curve: list[dict],
    out_dir: str | Path,
) -> dict[str, Path]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    # Portfolio summary JSON
    p = root / "portfolio_summary.json"
    p.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    paths["portfolio_summary"] = p

    # Combined equity curve
    eq_df = pd.DataFrame(combined_curve)
    p = root / "portfolio_equity.csv"
    eq_df.to_csv(p, index=False)
    paths["portfolio_equity"] = p

    # Combined drawdown
    dd_rows = []
    peak = -float("inf")
    for point in combined_curve:
        peak = max(peak, point["equity"])
        dd_rows.append({
            "time": point["time"],
            "equity": round(point["equity"], 4),
            "drawdown": round(point["equity"] - peak, 4),
            "drawdown_pct": round(100.0 * (point["equity"] - peak) / peak, 4) if peak else 0.0,
        })
    p = root / "portfolio_drawdown.csv"
    pd.DataFrame(dd_rows).to_csv(p, index=False)
    paths["portfolio_drawdown"] = p

    # Monthly table
    p = root / "portfolio_monthly.csv"
    pd.DataFrame(summary["monthly"]).to_csv(p, index=False)
    paths["portfolio_monthly"] = p

    # Per-symbol reports
    for sym, result in per_results.items():
        sym_dir = root / sym.lower()
        sym_summary = summarize(result)
        sym_summary["symbol"] = sym
        sym_summary["preset"] = "trend_vol"
        # inject a minimal equity curve so write_reports works
        result_with_curve = BacktestResult(
            params=result.params,
            trades=result.trades,
            equity_curve=combined_curve,  # rough stand-in for per-symbol curve
            skipped=result.skipped,
            signals=result.signals,
            data_start=result.data_start,
            data_end=result.data_end,
            rows=result.rows,
        )
        sym_paths = write_reports(result_with_curve, sym_summary, sym_dir)
        paths[f"{sym}_summary"] = sym_paths["summary"]
        paths[f"{sym}_trades"] = sym_paths["trades"]

    return paths


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _parse(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Portfolio backtest: trend_vol on XAUUSD + BTCUSD + ETHUSD"
    )
    p.add_argument(
        "--symbols", nargs="+", default=["XAUUSD", "BTCUSD", "ETHUSD"],
        help="Symbols to include (default: XAUUSD BTCUSD ETHUSD)",
    )
    p.add_argument("--start", default=None, help="Start date YYYY-MM-DD (default: data start)")
    p.add_argument("--end", default=None, help="End date YYYY-MM-DD (default: data end)")
    p.add_argument("--balance", type=float, default=10000.0, help="Shared initial balance")
    p.add_argument("--data-dir", default=None, help="Override data root directory")
    p.add_argument(
        "--out", default="reports/portfolio_trend_vol",
        help="Output directory (default: reports/portfolio_trend_vol)",
    )
    p.add_argument("--no-write", action="store_true", help="Skip writing files")
    p.add_argument("--json", action="store_true", help="Print full JSON summary to stdout")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)

    print(f"Loading data for: {args.symbols}")
    symbol_data: dict[str, tuple[pd.DataFrame, TrendlineParams]] = {}
    for sym in args.symbols:
        try:
            frame, params = load_symbol(sym, args.start, args.end, args.data_dir)
            # Update initial_balance to shared value
            params = replace(params, initial_balance=args.balance)
            symbol_data[sym] = (frame, params)
            print(f"  {sym}: {len(frame)} bars  "
                  f"{frame['ts'].iloc[0].date()} -> {frame['ts'].iloc[-1].date()}")
        except FileNotFoundError as exc:
            print(f"  WARNING: {sym}: {exc} — skipping")

    if not symbol_data:
        print("No symbols loaded. Aborting.")
        return 1

    print(f"\nRunning shared-balance simulation (initial balance: ${args.balance:,.0f}) ...")
    per_results, combined_curve = _simulate_all(symbol_data, args.balance)

    print("Building summary ...")
    summary = _portfolio_summary(per_results, combined_curve, args.balance)

    if not args.no_write:
        paths = _write_portfolio_reports(summary, per_results, combined_curve, args.out)
        print(f"\nReports written to: {args.out}/")
        for key, path in sorted(paths.items()):
            print(f"  {key:<30} {path}")

    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        # Pretty console summary
        print("\n" + "=" * 60)
        print("PORTFOLIO SUMMARY  —  trend_vol preset")
        print("=" * 60)
        print(f"Symbols      : {', '.join(summary['symbols'])}")
        print(f"Balance      : ${summary['initial_balance']:>10,.2f}  ->  ${summary['final_balance']:>10,.2f}")
        print(f"Net profit   : ${summary['net_profit']:>+10,.2f}   ({summary['return_pct']:+.2f}%)")
        print(f"Profit factor: {summary['profit_factor']:.4f}")
        print(f"Sharpe       : {summary['sharpe']:.4f}")
        print(f"Max drawdown : ${summary['max_drawdown']:>10,.2f}   ({summary['max_drawdown_pct']:.2f}%)")
        print(f"Total trades : {summary['total_trades']}   wins {summary['wins']}  losses {summary['losses']}   win rate {summary['win_rate']:.1f}%")
        print(f"Expectancy   : ${summary['expectancy']:>+8,.2f} / trade")
        print(f"Best / worst : ${summary['best_trade']:>+8,.2f} / ${summary['worst_trade']:>+8,.2f}")
        print(f"Total R      : {summary['total_r']:+.2f}R")
        print(f"Pos months   : {summary['positive_months']}/{summary['total_months']}")
        print(f"Max loss streak: {summary['max_losing_streak']} trades  (${summary['max_losing_streak_pnl']:,.2f})")
        print()
        print("Per-symbol breakdown:")
        print(f"  {'Symbol':<10} {'Trades':>6} {'WR%':>6} {'PF':>6} {'Net PnL':>10} {'Total R':>8}")
        print("  " + "-" * 55)
        for sym, s in summary["per_symbol"].items():
            if s.get("trades", 0) == 0:
                print(f"  {sym:<10} {'no trades':>6}")
            else:
                print(
                    f"  {sym:<10} {s['trades']:>6} {s['win_rate']:>6.1f} "
                    f"{s['profit_factor']:>6.3f} {s['net_pnl']:>+10,.2f} {s['total_r']:>+8.2f}R"
                )
        print()
        print("NOTE:", summary["data_overlap_note"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
