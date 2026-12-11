import pandas as pd
import numpy as np
from itertools import combinations
from strategies.EnsembleBestStrategy.python.optimization.preparation import prepare_backtest_df
from strategies.EnsembleBestStrategy.python.optimization.simulation import run_backtest
from strategies.EnsembleBestStrategy.python.optimization.search import run_optimization

def run_master_optimization(load_data_fn, add_indicators_fn, symbols, timeframes, n_trials=50, n_candles=5000, progress_callback=None):
    """
    Optimize each symbol across all timeframes. Pick the best timeframe per symbol.

    Parameters
    ----------
    load_data_fn      : callable(symbol) -> dict of {timeframe: DataFrame}
    add_indicators_fn : callable(df) -> DataFrame
    symbols           : list of symbol strings
    timeframes        : list of timeframe strings
    n_trials          : trials per symbol/timeframe combo
    n_candles          : how many candles to use
    progress_callback : callable(phase, symbol, timeframe, trial_num, total_trials, best_score)

    Returns
    -------
    master_results : dict  {symbol: {best_timeframe, params, stats, equity, trials}}
    """
    master_results = {}
    total_combos = len(symbols) * len(timeframes)
    combo_idx = 0
    for symbol in symbols:
        best_score_sym = -99999
        best_config_sym = None
        raw_data = load_data_fn(symbol)
        for tf in timeframes:
            combo_idx += 1
            if tf not in raw_data:
                continue
            df = raw_data[tf].copy()
            if len(df) > n_candles:
                df = df.iloc[-n_candles:].reset_index(drop=True)
            df = add_indicators_fn(df)
            if len(df) < 100:
                continue

            def _inner_cb(trial_num, total, best_val, best_p):
                if progress_callback:
                    progress_callback('optimizing', symbol, tf, trial_num, total, best_val, combo_idx, total_combos)
            best_params, trial_history, study = run_optimization(df, n_trials=n_trials, callback=_inner_cb)
            df_final = prepare_backtest_df(df, best_params)
            stats, equity_curve, trade_log = run_backtest(df_final, best_params)
            if stats['profit'] > best_score_sym:
                best_score_sym = stats['profit']
                best_config_sym = {'best_timeframe': tf, 'params': best_params, 'stats': stats, 'equity': equity_curve, 'trades': trade_log, 'trials': trial_history}
        if best_config_sym:
            master_results[symbol] = best_config_sym
    return master_results
