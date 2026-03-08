"""
Shared Backtest Engine - Industry Grade
========================================
- 7-signal ensemble (Trend, RSI, Stochastic, MACD, BB, Momentum, Volume)
- 28+ optimizable parameters
- Time-indexed equity curves
- Master optimizer (all symbols x timeframes)
- Portfolio combination finder (best subset of symbols)
"""
import pandas as pd
import numpy as np
from itertools import combinations


# ═══════════════════════════════════════════════════════════════
# DATA PREPARATION
# ═══════════════════════════════════════════════════════════════

def prepare_backtest_df(df, params):
    """
    Calculate dynamic indicator columns for the ensemble signal.
    Call ONCE on the DataFrame before backtesting.
    """
    df = df.copy()

    # Dynamic EMAs
    ema_fast_period = int(params.get('ema_fast', 50))
    ema_slow_period = int(params.get('ema_slow', 200))
    df['ema_fast_opt'] = df['close'].ewm(span=ema_fast_period, adjust=False).mean()
    df['ema_slow_opt'] = df['close'].ewm(span=ema_slow_period, adjust=False).mean()

    # Dynamic RSI
    rsi_period = max(1, int(params.get('rsi_period', 14)))
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(window=rsi_period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_period).mean()
    rs = gain / loss
    df['rsi_opt'] = 100 - (100 / (1 + rs))

    # Dynamic MACD
    macd_fast = int(params.get('macd_fast', 12))
    macd_slow = int(params.get('macd_slow', 26))
    macd_sig  = int(params.get('macd_sig', 9))
    ema_f = df['close'].ewm(span=macd_fast).mean()
    ema_s = df['close'].ewm(span=macd_slow).mean()
    df['macd_opt'] = ema_f - ema_s
    df['macd_signal_opt'] = df['macd_opt'].ewm(span=macd_sig).mean()

    # Dynamic Bollinger Bands
    bb_period = max(1, int(params.get('bb_period', 20)))
    bb_std    = float(params.get('bb_std', 2.0))
    sma = df['close'].rolling(window=bb_period).mean()
    std = df['close'].rolling(window=bb_period).std()
    df['bb_upper_opt'] = sma + (std * bb_std)
    df['bb_lower_opt'] = sma - (std * bb_std)

    # Dynamic Momentum
    mom_period = max(1, int(params.get('momentum_period', 10)))
    df['momentum_opt'] = df['close'].diff(mom_period)

    # Dynamic Volume filter
    vol_period = max(1, int(params.get('volume_period', 20)))
    df['vol_sma_opt'] = df['volume'].rolling(window=vol_period).mean()
    df['vol_ratio_opt'] = df['volume'] / df['vol_sma_opt']

    df = df.dropna().reset_index(drop=True)
    return df


# ═══════════════════════════════════════════════════════════════
# SIGNAL ENGINE (7 signals)
# ═══════════════════════════════════════════════════════════════

def simulate_real_ensemble(row, params):
    """
    7-Signal Weighted Ensemble using REAL Technical Indicators.
    Returns  1 (BUY), -1 (SELL), or 0 (HOLD).
    """
    w_trend = params.get('w_trend', 1.0)
    w_rsi   = params.get('w_rsi', 1.0)
    w_stoch = params.get('w_stoch', 1.0)
    w_macd  = params.get('w_macd', 1.0)
    w_bb    = params.get('w_bb', 1.0)
    w_mom   = params.get('w_momentum', 0.0)
    w_vol   = params.get('w_volume', 0.0)

    # ADX Filter
    adx_val = row.get('adx', 0)
    adx_ok  = adx_val > params.get('adx_threshold', 25)

    # 1. Trend Signal (Dynamic EMA)
    sig_trend = 0
    if adx_ok:
        ema_fast = row.get('ema_fast_opt', 0)
        ema_slow = row.get('ema_slow_opt', 0)
        close    = row['close']
        if ema_fast > ema_slow and close > ema_fast:
            sig_trend = 1
        elif ema_fast < ema_slow and close < ema_fast:
            sig_trend = -1

    # 2. RSI
    sig_rsi = 0
    rsi = row.get('rsi_opt', 50)
    if rsi < params.get('rsi_lower', 30):
        sig_rsi = 1
    elif rsi > params.get('rsi_upper', 70):
        sig_rsi = -1

    # 3. Stochastic
    sig_stoch = 0
    stoch_k = row.get('stoch_k', 50)
    if stoch_k < params.get('stoch_lower', 20):
        sig_stoch = 1
    elif stoch_k > params.get('stoch_upper', 80):
        sig_stoch = -1

    # 4. MACD
    sig_macd = 0
    macd_val    = row.get('macd_opt', 0)
    macd_signal = row.get('macd_signal_opt', 0)
    if macd_val > macd_signal:
        sig_macd = 1
    elif macd_val < macd_signal:
        sig_macd = -1

    # 5. Bollinger Bands
    sig_bb = 0
    bb_upper = row.get('bb_upper_opt', 0)
    bb_lower = row.get('bb_lower_opt', 0)
    close = row['close']
    if close < bb_lower:
        sig_bb = 1
    elif close > bb_upper:
        sig_bb = -1

    # 6. Momentum
    sig_mom = 0
    mom = row.get('momentum_opt', 0)
    mom_thresh = params.get('momentum_threshold', 0)
    if mom > mom_thresh:
        sig_mom = 1
    elif mom < -mom_thresh:
        sig_mom = -1

    # 7. Volume Confirmation
    sig_vol = 0
    vol_ratio = row.get('vol_ratio_opt', 1.0)
    vol_thresh = params.get('volume_threshold', 1.2)
    if vol_ratio > vol_thresh:
        sig_vol = 1   # High volume confirms direction

    # Combined Score
    score = (sig_trend * w_trend) + \
            (sig_rsi   * w_rsi)   + \
            (sig_stoch * w_stoch) + \
            (sig_macd  * w_macd)  + \
            (sig_bb    * w_bb)    + \
            (sig_mom   * w_mom)   + \
            (sig_vol   * w_vol)

    # Multi-TF filter
    if params.get('use_multitf_filter', False):
        ema_slow_val = row.get('ema_slow_opt', 0)
        if row['close'] < ema_slow_val and score > 0:
            score = 0
        if row['close'] > ema_slow_val and score < 0:
            score = 0

    threshold = params.get('signal_threshold', 0.5)
    if score > threshold:
        return 1
    elif score < -threshold:
        return -1
    return 0


# ═══════════════════════════════════════════════════════════════
# BACKTEST ENGINE (with time-indexed equity)
# ═══════════════════════════════════════════════════════════════

def run_backtest(df, params):
    """
    Run a full backtest on a prepared DataFrame.

    Returns
    -------
    stats : dict
    equity_curve : list of dicts {step, time, equity}
    trade_log : list of dicts
    """
    import random

    initial_capital = 10000.0
    capital = initial_capital
    peak    = initial_capital
    max_dd  = 0.0

    position        = 0
    entry_price     = 0.0
    entry_spread    = 0.0
    entry_slippage  = 0.0
    shares          = 0.0

    wins   = 0
    losses = 0

    equity_curve = []
    trade_log    = []

    sl_mult = params.get('sl_atr', 1.5)
    tp_mult = params.get('tp_atr', 2.5)

    has_time = 'ts' in df.columns or 'time' in df.columns
    time_col = 'ts' if 'ts' in df.columns else 'time'

    symbol = params.get('symbol', '')

    for i in range(len(df) - 1):  # ensure i+1 is safe for next-open fills
        row      = df.iloc[i]
        next_row = df.iloc[i + 1]
        signal   = simulate_real_ensemble(row, params)
        atr      = row['atr'] if row['atr'] > 0 else 0.0001
        t_val    = str(row[time_col]) if has_time else i

        # --- Entry ---
        if position == 0:
            entry_price = next_row['open']

            is_crypto = any(token in symbol for token in ["BTC", "ETH"])
            if is_crypto:
                spread = entry_price * 0.0002
            elif "JPY" in symbol:
                spread = 0.01
            else:
                spread = 0.0001

            slippage = random.uniform(0, spread)

            if signal == 1:
                entry_price += spread / 2
                entry_price += slippage
                sl_level = entry_price - (sl_mult * atr)
                risk_per_share = abs(entry_price - sl_level)
                if risk_per_share <= 0:
                    risk_per_share = 0.0001
                shares = (capital * 0.0185) / risk_per_share
                position    = 1
                entry_spread = spread
                entry_slippage = slippage
                trade_log.append(dict(step=i, time=t_val, type='LONG_ENTRY',
                                      price=entry_price, pnl=0, equity=round(capital, 2)))
            elif signal == -1:
                entry_price -= spread / 2
                entry_price -= slippage
                sl_level = entry_price + (sl_mult * atr)
                risk_per_share = abs(entry_price - sl_level)
                if risk_per_share <= 0:
                    risk_per_share = 0.0001
                shares = (capital * 0.0185) / risk_per_share
                position    = -1
                entry_spread = spread
                entry_slippage = slippage
                trade_log.append(dict(step=i, time=t_val, type='SHORT_ENTRY',
                                      price=entry_price, pnl=0, equity=round(capital, 2)))

        elif position == 1:
            pnl = 0
            exit_flag = False
            reason = ''

            sl_level = entry_price - (sl_mult * atr)
            tp_level = entry_price + (tp_mult * atr)

            slippage = random.uniform(0, entry_spread if entry_spread else 0.00001)
            exit_price = row['close']

            if signal == -1:
                exit_price = next_row['open']
                pnl = (exit_price - entry_price) * shares
                exit_flag, reason = True, 'REVERSAL'
            elif row['low'] <= sl_level:
                exit_price = sl_level - slippage
                pnl = (exit_price - entry_price) * shares
                exit_flag, reason = True, 'SL'
            elif row['high'] >= tp_level:
                exit_price = tp_level - slippage
                pnl = (exit_price - entry_price) * shares
                exit_flag, reason = True, 'TP'

            if exit_flag:
                capital += pnl
                position = 0
                if pnl > 0:
                    wins += 1
                else:
                    losses += 1
                trade_log.append(dict(step=i, time=t_val,
                                      type=f'LONG_EXIT ({reason})',
                                      price=round(exit_price, 6),
                                      pnl=round(pnl, 2),
                                      equity=round(capital, 2)))

        elif position == -1:
            pnl = 0
            exit_flag = False
            reason = ''

            sl_level = entry_price + (sl_mult * atr)
            tp_level = entry_price - (tp_mult * atr)

            slippage = random.uniform(0, entry_spread if entry_spread else 0.00001)
            exit_price = row['close']

            if signal == 1:
                exit_price = next_row['open']
                pnl = (entry_price - exit_price) * shares
                exit_flag, reason = True, 'REVERSAL'
            elif row['high'] >= sl_level:
                exit_price = sl_level + slippage
                pnl = (entry_price - exit_price) * shares
                exit_flag, reason = True, 'SL'
            elif row['low'] <= tp_level:
                exit_price = tp_level + slippage
                pnl = (entry_price - exit_price) * shares
                exit_flag, reason = True, 'TP'

            if exit_flag:
                capital += pnl
                position = 0
                if pnl > 0:
                    wins += 1
                else:
                    losses += 1
                trade_log.append(dict(step=i, time=t_val,
                                      type=f'SHORT_EXIT ({reason})',
                                      price=round(exit_price, 6),
                                      pnl=round(pnl, 2),
                                      equity=round(capital, 2)))

        # Track equity + drawdown
        equity_curve.append(dict(step=i, time=t_val, equity=round(capital, 2)))
        if capital > peak:
            peak = capital
        dd = ((peak - capital) / peak) * 100 if peak > 0 else 0
        if dd > max_dd:
            max_dd = dd

    total_trades = wins + losses
    win_rate     = (wins / total_trades * 100) if total_trades > 0 else 0
    net_profit   = capital - initial_capital

    stats = dict(
        profit       = round(net_profit, 2),
        win_rate     = round(win_rate, 2),
        total_trades = total_trades,
        wins         = wins,
        losses       = losses,
        max_drawdown = round(max_dd, 2),
        final_equity = round(capital, 2),
    )

    return stats, equity_curve, trade_log


# ═══════════════════════════════════════════════════════════════
# OPTUNA OBJECTIVE (28+ parameters)
# ═══════════════════════════════════════════════════════════════

def _objective(trial, df_base):
    """Optuna objective: suggest params -> prepare df -> backtest -> score."""

    # 1. Trend (EMA)
    ema_fast = trial.suggest_int('ema_fast', 10, 100)
    ema_slow = trial.suggest_int('ema_slow', 80, 400)

    # 2. RSI
    rsi_period = trial.suggest_int('rsi_period', 5, 30)
    rsi_upper  = trial.suggest_int('rsi_upper', 60, 90)
    rsi_lower  = trial.suggest_int('rsi_lower', 10, 40)

    # 3. Stochastic
    stoch_lower = trial.suggest_int('stoch_lower', 10, 35)
    stoch_upper = trial.suggest_int('stoch_upper', 65, 90)

    # 4. MACD
    macd_fast = trial.suggest_int('macd_fast', 6, 18)
    macd_slow_p = trial.suggest_int('macd_slow', 18, 35)
    macd_sig  = trial.suggest_int('macd_sig', 5, 14)

    # 5. Bollinger Bands
    bb_period = trial.suggest_int('bb_period', 10, 30)
    bb_std    = trial.suggest_float('bb_std', 1.2, 3.0)

    # 6. ADX
    adx_threshold = trial.suggest_int('adx_threshold', 10, 45)

    # 7. Momentum
    momentum_period    = trial.suggest_int('momentum_period', 5, 20)
    momentum_threshold = trial.suggest_float('momentum_threshold', 0.0, 0.005)

    # 8. Volume
    volume_period    = trial.suggest_int('volume_period', 10, 30)
    volume_threshold = trial.suggest_float('volume_threshold', 1.0, 2.0)

    # 9. Signal Threshold
    signal_threshold = trial.suggest_float('signal_threshold', 0.3, 1.5)

    # 10. Weights (7 signals)
    w_trend = trial.suggest_float('w_trend', 0.0, 2.5)
    w_rsi   = trial.suggest_float('w_rsi', 0.0, 2.5)
    w_stoch = trial.suggest_float('w_stoch', 0.0, 2.5)
    w_macd  = trial.suggest_float('w_macd', 0.0, 2.5)
    w_bb    = trial.suggest_float('w_bb', 0.0, 2.5)
    w_mom   = trial.suggest_float('w_momentum', 0.0, 2.0)
    w_vol   = trial.suggest_float('w_volume', 0.0, 1.5)

    use_mtf = trial.suggest_categorical('use_multitf_filter', [True, False])

    # 11. Risk Management
    sl_atr = trial.suggest_float('sl_atr', 0.8, 5.0)
    tp_atr = trial.suggest_float('tp_atr', 1.0, 8.0)

    params = {
        'ema_fast': ema_fast, 'ema_slow': ema_slow,
        'rsi_period': rsi_period, 'rsi_upper': rsi_upper, 'rsi_lower': rsi_lower,
        'stoch_lower': stoch_lower, 'stoch_upper': stoch_upper,
        'macd_fast': macd_fast, 'macd_slow': macd_slow_p, 'macd_sig': macd_sig,
        'bb_period': bb_period, 'bb_std': bb_std,
        'adx_threshold': adx_threshold,
        'momentum_period': momentum_period, 'momentum_threshold': momentum_threshold,
        'volume_period': volume_period, 'volume_threshold': volume_threshold,
        'signal_threshold': signal_threshold,
        'w_trend': w_trend, 'w_rsi': w_rsi, 'w_stoch': w_stoch,
        'w_macd': w_macd, 'w_bb': w_bb, 'w_momentum': w_mom, 'w_volume': w_vol,
        'use_multitf_filter': use_mtf,
        'sl_atr': sl_atr, 'tp_atr': tp_atr,
    }

    if len(df_base) < 50:
        return -1000

    try:
        df_trial = prepare_backtest_df(df_base, params)
        stats, _, _ = run_backtest(df_trial, params)

        profit   = stats['profit']
        win_rate = stats['win_rate']
        trades   = stats['total_trades']
        max_dd   = stats['max_drawdown']

        trial.set_user_attr('profit', profit)
        trial.set_user_attr('win_rate', win_rate)
        trial.set_user_attr('trades', trades)
        trial.set_user_attr('max_drawdown', max_dd)

        if trades < 5:
            return -1000

        # Penalize high drawdown
        dd_penalty = max(0, (max_dd - 30)) * 10  # penalize > 30% DD
        score = profit * (win_rate / 100.0) - dd_penalty
        return score
    except Exception:
        return -1000


# ═══════════════════════════════════════════════════════════════
# SINGLE-SYMBOL OPTIMIZER
# ═══════════════════════════════════════════════════════════════

def run_optimization(df_base, n_trials=50, callback=None):
    """
    Run Optuna optimization on prepared market data.

    Returns
    -------
    best_params   : dict
    trial_history : list of dicts (one per trial)
    study         : the Optuna study object
    """
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    trial_history = []

    def _cb(study, trial):
        rec = {
            'trial':        trial.number,
            'score':        round(trial.value, 2) if trial.value is not None else -1000,
            'profit':       round(trial.user_attrs.get('profit', 0), 2),
            'win_rate':     round(trial.user_attrs.get('win_rate', 0), 1),
            'trades':       trial.user_attrs.get('trades', 0),
            'max_drawdown': round(trial.user_attrs.get('max_drawdown', 0), 1),
        }
        for k in ['ema_fast', 'ema_slow', 'w_trend', 'w_rsi', 'w_stoch',
                   'w_macd', 'w_bb', 'w_momentum', 'w_volume',
                   'sl_atr', 'tp_atr', 'adx_threshold',
                   'signal_threshold']:
            rec[k] = round(trial.params.get(k, 0), 3)
        trial_history.append(rec)

        if callback:
            callback(trial.number + 1, n_trials, study.best_value, study.best_params)

    study = optuna.create_study(direction='maximize')
    study.optimize(lambda t: _objective(t, df_base), n_trials=n_trials, callbacks=[_cb])

    best_params = dict(study.best_params)
    best_params.setdefault('use_multitf_filter', False)

    return best_params, trial_history, study


# ═══════════════════════════════════════════════════════════════
# MASTER OPTIMIZER (all symbols × timeframes)
# ═══════════════════════════════════════════════════════════════

def run_master_optimization(load_data_fn, add_indicators_fn,
                            symbols, timeframes,
                            n_trials=50, n_candles=5000,
                            progress_callback=None):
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
                    progress_callback('optimizing', symbol, tf,
                                      trial_num, total, best_val,
                                      combo_idx, total_combos)

            best_params, trial_history, study = run_optimization(
                df, n_trials=n_trials, callback=_inner_cb
            )

            # Run final backtest with best params
            df_final = prepare_backtest_df(df, best_params)
            stats, equity_curve, trade_log = run_backtest(df_final, best_params)

            if stats['profit'] > best_score_sym:
                best_score_sym = stats['profit']
                best_config_sym = {
                    'best_timeframe': tf,
                    'params':  best_params,
                    'stats':   stats,
                    'equity':  equity_curve,
                    'trades':  trade_log,
                    'trials':  trial_history,
                }

        if best_config_sym:
            master_results[symbol] = best_config_sym

    return master_results


# ═══════════════════════════════════════════════════════════════
# PORTFOLIO COMBINATION FINDER
# ═══════════════════════════════════════════════════════════════

def find_best_portfolio_combo(master_results):
    """
    Test all 2^N - 1 subsets of symbols and compute the combined profit
    for each subset. Returns a ranked list of portfolio combinations.

    Parameters
    ----------
    master_results : dict from run_master_optimization

    Returns
    -------
    ranked_combos : list of dicts sorted by combined_profit desc
        Each: {symbols, combined_profit, combined_win_rate,
               avg_drawdown, per_symbol_stats}
    """
    symbols = list(master_results.keys())
    n = len(symbols)
    ranked = []

    # Test all non-empty subsets
    for size in range(1, n + 1):
        for combo in combinations(symbols, size):
            combo_profit   = 0
            combo_trades   = 0
            combo_wins     = 0
            combo_dd_sum   = 0

            per_symbol = {}
            for sym in combo:
                s = master_results[sym]['stats']
                combo_profit += s['profit']
                combo_trades += s['total_trades']
                combo_wins   += s['wins']
                combo_dd_sum += s['max_drawdown']
                per_symbol[sym] = {
                    'timeframe': master_results[sym]['best_timeframe'],
                    'profit':    s['profit'],
                    'win_rate':  s['win_rate'],
                    'drawdown':  s['max_drawdown'],
                }

            combo_wr = (combo_wins / combo_trades * 100) if combo_trades > 0 else 0

            ranked.append({
                'symbols':           list(combo),
                'n_symbols':         len(combo),
                'combined_profit':   round(combo_profit, 2),
                'combined_win_rate': round(combo_wr, 1),
                'avg_drawdown':      round(combo_dd_sum / len(combo), 1),
                'total_trades':      combo_trades,
                'per_symbol':        per_symbol,
            })

    ranked.sort(key=lambda x: x['combined_profit'], reverse=True)
    return ranked
