import pandas as pd
import numpy as np
from itertools import combinations
from strategies.EnsembleBestStrategy.python.optimization.preparation import prepare_backtest_df
from strategies.EnsembleBestStrategy.python.optimization.simulation import run_backtest

def _objective(trial, df_base):
    """Optuna objective: suggest params -> prepare df -> backtest -> score."""
    ema_fast = trial.suggest_int('ema_fast', 10, 100)
    ema_slow = trial.suggest_int('ema_slow', 80, 400)
    rsi_period = trial.suggest_int('rsi_period', 5, 30)
    rsi_upper = trial.suggest_int('rsi_upper', 60, 90)
    rsi_lower = trial.suggest_int('rsi_lower', 10, 40)
    stoch_lower = trial.suggest_int('stoch_lower', 10, 35)
    stoch_upper = trial.suggest_int('stoch_upper', 65, 90)
    macd_fast = trial.suggest_int('macd_fast', 6, 18)
    macd_slow_p = trial.suggest_int('macd_slow', 18, 35)
    macd_sig = trial.suggest_int('macd_sig', 5, 14)
    bb_period = trial.suggest_int('bb_period', 10, 30)
    bb_std = trial.suggest_float('bb_std', 1.2, 3.0)
    adx_threshold = trial.suggest_int('adx_threshold', 10, 45)
    momentum_period = trial.suggest_int('momentum_period', 5, 20)
    momentum_threshold = trial.suggest_float('momentum_threshold', 0.0, 0.005)
    volume_period = trial.suggest_int('volume_period', 10, 30)
    volume_threshold = trial.suggest_float('volume_threshold', 1.0, 2.0)
    signal_threshold = trial.suggest_float('signal_threshold', 0.3, 1.5)
    w_trend = trial.suggest_float('w_trend', 0.0, 2.5)
    w_rsi = trial.suggest_float('w_rsi', 0.0, 2.5)
    w_stoch = trial.suggest_float('w_stoch', 0.0, 2.5)
    w_macd = trial.suggest_float('w_macd', 0.0, 2.5)
    w_bb = trial.suggest_float('w_bb', 0.0, 2.5)
    w_mom = trial.suggest_float('w_momentum', 0.0, 2.0)
    w_vol = trial.suggest_float('w_volume', 0.0, 1.5)
    use_mtf = trial.suggest_categorical('use_multitf_filter', [True, False])
    sl_atr = trial.suggest_float('sl_atr', 0.8, 5.0)
    tp_atr = trial.suggest_float('tp_atr', 1.0, 8.0)
    params = {'ema_fast': ema_fast, 'ema_slow': ema_slow, 'rsi_period': rsi_period, 'rsi_upper': rsi_upper, 'rsi_lower': rsi_lower, 'stoch_lower': stoch_lower, 'stoch_upper': stoch_upper, 'macd_fast': macd_fast, 'macd_slow': macd_slow_p, 'macd_sig': macd_sig, 'bb_period': bb_period, 'bb_std': bb_std, 'adx_threshold': adx_threshold, 'momentum_period': momentum_period, 'momentum_threshold': momentum_threshold, 'volume_period': volume_period, 'volume_threshold': volume_threshold, 'signal_threshold': signal_threshold, 'w_trend': w_trend, 'w_rsi': w_rsi, 'w_stoch': w_stoch, 'w_macd': w_macd, 'w_bb': w_bb, 'w_momentum': w_mom, 'w_volume': w_vol, 'use_multitf_filter': use_mtf, 'sl_atr': sl_atr, 'tp_atr': tp_atr}
    if len(df_base) < 50:
        return -1000
    try:
        df_trial = prepare_backtest_df(df_base, params)
        stats, _, _ = run_backtest(df_trial, params)
        profit = stats['profit']
        win_rate = stats['win_rate']
        trades = stats['total_trades']
        max_dd = stats['max_drawdown']
        trial.set_user_attr('profit', profit)
        trial.set_user_attr('win_rate', win_rate)
        trial.set_user_attr('trades', trades)
        trial.set_user_attr('max_drawdown', max_dd)
        if trades < 5:
            return -1000
        dd_penalty = max(0, max_dd - 30) * 10
        score = profit * (win_rate / 100.0) - dd_penalty
        return score
    except Exception:
        return -1000
