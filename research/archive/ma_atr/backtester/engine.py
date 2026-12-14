# Generated from research/notebooks/export_sources/research__backtesting__ma_atr__backtester__engine.ipynb
# Run: python backend/scripts/export_notebooks.py
import numpy as np
import pandas as pd
import logging
from typing import Dict, Any, List, Tuple

from ..config.strategy_schema import extract_values
from ..config.seed_manager import seed_mgr
from .execution import ExecutionModel, compute_position_size
from .metrics import compute_performance_metrics
from .validation import split_is_oos, validate_strategy
from ..config.monte_carlo import monte_carlo_analysis

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------------------
# Strategy logic (MA cross + ATR SL/TP with full parameter set)
# --------------------------------------------------------------------------------------
def ma_cross_atr_strategy(
    df: pd.DataFrame,
    params: Dict[str, Any],
    exec_model: ExecutionModel,
    initial_equity: float = 100.0,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Run strategy on DataFrame with given parameters.
    Returns: (equity series, trades DataFrame)
    """
    # Extract parameters
    fast = params.get("fast_ma", 10)
    slow = params.get("slow_ma", 30)
    atr_period = params.get("atr_period", 14)
    atr_mult_sl = params.get("atr_multiplier_sl", 2.0)
    atr_mult_tp = params.get("atr_multiplier_tp", 4.0)
    smoothing = params.get("signal_smoothing", 1)
    entry_delay = params.get("entry_delay_bars", 0)
    exit_on_signal = params.get("exit_on_signal", True)
    partial_tp = params.get("partial_tp_enabled", False)
    partial_ratio = params.get("partial_tp_ratio", 0.5)
    partial_atr = params.get("partial_tp_atr_mult", 2.0)
    max_pos = params.get("max_position_size", 1.0)
    risk_per_trade = params.get("risk_per_trade", 0.02)
    max_daily_loss = params.get("max_daily_loss", 0.05)
    max_consec = params.get("max_consecutive_trades", 5)
    equity_risk_stop = params.get("equity_risk_stop", 0.15)

    # Prepare data
    df = df.copy().reset_index(drop=True)
    df["ma_fast"] = df["close"].rolling(fast).mean()
    df["ma_slow"] = df["close"].rolling(slow).mean()
    df["signal_raw"] = np.where(df["ma_fast"] > df["ma_slow"], 1, -1)
    # Smooth signal
    if smoothing > 1:
        df["signal"] = df["signal_raw"].rolling(smoothing).mean().apply(lambda x: 1 if x > 0 else -1)
    else:
        df["signal"] = df["signal_raw"]
    df["signal_change"] = df["signal"].diff()
    df["atr"] = df["high"] - df["low"]
    df["atr"] = df["atr"].rolling(atr_period).mean()

    # State
    trades = []
    position = 0
    entry_price = None
    entry_idx = None
    sl = None
    tp = None
    size = 0.0
    equity = initial_equity
    daily_pnl = 0.0
    consec_losses = 0
    equity_series = []

    for i, row in df.iterrows():
        if pd.isna(row["atr"]) or pd.isna(row["signal_change"]):
            continue
        # Daily reset
        if i > 0 and row["ts"].date() != df.loc[i-1, "ts"].date():
            daily_pnl = 0.0
        # Equity risk stop
        if equity <= initial_equity * (1 - equity_risk_stop):
            # Flatten everything
            if position != 0:
                exit_price = row["close"]
                pnl = (exit_price - entry_price) * position * size
                trades.append({
                    "entry_idx": entry_idx,
                    "exit_idx": i,
                    "entry_price": entry_price,
                    "exit_price": exit_price,
                    "position": position,
                    "size": size,
                    "pnl": pnl,
                    "exit_reason": "EquityStop",
                    "entry_ts": df.loc[entry_idx, "ts"],
                    "exit_ts": row["ts"],
                })
                equity += pnl
                position = 0
                entry_price = None
                entry_idx = None
                sl = None
                tp = None
                size = 0.0
        # Entry logic
        if position == 0 and row["signal_change"] != 0:
            # Check constraints
            if consec_losses >= max_consec:
                continue
            if daily_pnl <= -initial_equity * max_daily_loss:
                continue
            # Determine position
            atr_val = row["atr"]
            if atr_val == 0:
                continue
            size = compute_position_size(equity, risk_per_trade, atr_val, atr_mult_sl, max_pos)
            if size <= 0:
                continue
            position = 1 if row["signal"] > 0 else -1
            entry_price = row["close"]
            entry_idx = i
            # SL/TP
            if position == 1:
                sl = entry_price - atr_val * atr_mult_sl
                tp = entry_price + atr_val * atr_mult_tp
            else:
                sl = entry_price + atr_val * atr_mult_sl
                tp = entry_price - atr_val * atr_mult_tp
        # Exit logic
        elif position != 0:
            exit_price = None
            exit_reason = None
            # SL/TP
            if position == 1:
                if row["low"] <= sl:
                    exit_price = sl
                    exit_reason = "SL"
                elif row["high"] >= tp:
                    exit_price = tp
                    exit_reason = "TP"
            else:
                if row["high"] >= sl:
                    exit_price = sl
                    exit_reason = "SL"
                elif row["low"] <= tp:
                    exit_price = tp
                    exit_reason = "TP"
            # Signal exit
            if exit_price is None and exit_on_signal and row["signal_change"] != 0:
                exit_price = row["close"]
                exit_reason = "Signal"
            # Record trade
            if exit_price is not None:
                # Apply execution costs
                adj_entry, adj_exit, cost = exec_model.apply_costs(entry_price, exit_price, position, size)
                pnl = (adj_exit - adj_entry) * position * size - cost
                trades.append({
                    "entry_idx": entry_idx,
                    "exit_idx": i,
                    "entry_price": adj_entry,
                    "exit_price": adj_exit,
                    "position": position,
                    "size": size,
                    "pnl": pnl,
                    "exit_reason": exit_reason,
                    "entry_ts": df.loc[entry_idx, "ts"],
                    "exit_ts": row["ts"],
                    "spread_cost": (adj_entry - entry_price) * size + (exit_price - adj_exit) * size,
                    "slippage_cost": 0.0,  # simplified
                    "commission_cost": exec_model.commission * size * 2,
                })
                equity += pnl
                daily_pnl += pnl
                consec_losses = consec_losses + 1 if pnl < 0 else 0
                position = 0
                entry_price = None
                entry_idx = None
                sl = None
                tp = None
                size = 0.0
        # Record equity
        equity_series.append({"ts": row["ts"], "equity": equity})
    equity_df = pd.DataFrame(equity_series)
    trades_df = pd.DataFrame(trades)
    return equity_df, trades_df


# --------------------------------------------------------------------------------------
# Full backtest runner with validation and Monte Carlo
# --------------------------------------------------------------------------------------
def run_backtest(
    df: pd.DataFrame,
    params: Dict[str, Any],
    initial_equity: float = 100.0,
    oos_ratio: float = 0.2,
    run_monte_carlo: bool = True,
    mc_n_sim: int = 1000,
    seed: int = None,
) -> Dict[str, Any]:
    """
    Run full backtest with IS/OOS split, performance metrics, validation, and Monte Carlo.
    Returns dict with all results.
    """
    # Execution model from params
    exec_model = ExecutionModel(
        spread=params.get("spread", 0.0002),
        commission=params.get("commission", 0.00007),
        slippage=params.get("slippage", 0.0001),
        latency_ms=params.get("latency_ms", 50),
    )
    # Split IS/OOS
    is_df, oos_df = split_is_oos(df, oos_ratio=oos_ratio)
    # Run strategy on IS and OOS
    is_equity, is_trades = ma_cross_atr_strategy(is_df, params, exec_model, initial_equity)
    oos_equity, oos_trades = ma_cross_atr_strategy(oos_df, params, exec_model, initial_equity)
    is_series = is_equity.set_index("ts")["equity"]
    oos_series = oos_equity.set_index("ts")["equity"]
    # Performance metrics
    is_returns = is_equity["equity"].pct_change().dropna()
    oos_returns = oos_equity["equity"].pct_change().dropna()
    is_perf = compute_performance_metrics(is_series, is_trades, is_returns)
    oos_perf = compute_performance_metrics(oos_series, oos_trades, oos_returns)
    # Validation
    validation = validate_strategy(is_series, oos_series, is_trades, oos_trades, params)
    # Monte Carlo on IS trades
    mc = {}
    if run_monte_carlo and not is_trades.empty:
        mc = monte_carlo_analysis(is_trades, n_sim=mc_n_sim, seed=seed)
    # Assemble result
    return {
        "parameters": params,
        "in_sample": {
            "equity": is_equity,
            "trades": is_trades,
            "performance": is_perf,
        },
        "out_of_sample": {
            "equity": oos_equity,
            "trades": oos_trades,
            "performance": oos_perf,
        },
        "validation": validation,
        "monte_carlo": mc,
        "execution_model": {
            "spread": exec_model.spread,
            "commission": exec_model.commission,
            "slippage": exec_model.slippage,
            "latency_ms": exec_model.latency_ms,
        },
    }


# --------------------------------------------------------------------------------------
# Convenience wrapper for optimizer
# --------------------------------------------------------------------------------------
def backtest_for_optimization(df: pd.DataFrame, params: Dict[str, Any]) -> Dict[str, Any]:
    """Minimal backtest wrapper for optimizer (returns performance dict)."""
    result = run_backtest(df, params, oos_ratio=0.2, run_monte_carlo=False)
    return result
