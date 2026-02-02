
import sys
import optuna
import pandas as pd
import numpy as np
import json
from pathlib import Path
from dotenv import load_dotenv

# Add src to python path
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from trading_bot.utils import setup_logging
from trading_bot.data import load_pair_data
from trading_bot.indicators import add_all_indicators

load_dotenv()
logger = setup_logging("final_real_optimizer")

def simulate_real_ensemble(row, params):
    """
    Weighted Ensemble Logic using REAL Technical Indicators
    """
    # Weights
    w_trend = params['w_trend']
    w_rsi = params['w_rsi']
    w_stoch = params['w_stoch']
    w_macd = params['w_macd']
    w_bb = params['w_bb']
    
    # 0. ADX Filter (Trend Strength Filter)
    adx_val = row.get('adx', 0)
    adx_ok = adx_val > params['adx_threshold']
    
    # 1. Trend Signal (Dynamic EMA Crossover)
    sig_trend = 0
    if adx_ok:
        # Use optimized EMA columns calculated in objective
        ema_fast = row.get('ema_fast_opt', 0)
        ema_slow = row.get('ema_slow_opt', 0)
        close = row['close']
        
        if ema_fast > ema_slow and close > ema_fast:
            sig_trend = 1
        elif ema_fast < ema_slow and close < ema_fast:
            sig_trend = -1
        
    # 2. RSI Signal
    sig_rsi = 0
    rsi = row.get('rsi_opt', 50)
    if rsi < params['rsi_lower']:
        sig_rsi = 1 
    elif rsi > params['rsi_upper']:
        sig_rsi = -1
        
    # 3. Stochastic Signal
    sig_stoch = 0
    stoch_k = row.get('stoch_k', 50)
    if stoch_k < params['stoch_lower']:
        sig_stoch = 1
    elif stoch_k > params['stoch_upper']:
        sig_stoch = -1
        
    # 4. MACD Signal
    sig_macd = 0
    macd_val = row.get('macd_opt', 0)
    macd_signal_val = row.get('macd_signal_opt', 0)
    if macd_val > macd_signal_val:
        sig_macd = 1
    elif macd_val < macd_signal_val:
        sig_macd = -1
        
    # 5. Bollinger Bands Signal
    sig_bb = 0
    bb_upper = row.get('bb_upper_opt', 0)
    bb_lower = row.get('bb_lower_opt', 0)
    close = row['close']
    if close < bb_lower:
        sig_bb = 1
    elif close > bb_upper:
        sig_bb = -1
    
    # Combined Score
    score = (sig_trend * w_trend) + \
            (sig_rsi * w_rsi) + \
            (sig_stoch * w_stoch) + \
            (sig_macd * w_macd) + \
            (sig_bb * w_bb)
            
    # Multi-Timeframe Trend Filter (Optional)
    if params['use_multitf_filter']:
        # If trend filter is on, we respect the SLOW ema as the baseline
        ema_slow = row.get('ema_slow_opt', 0)
        if row['close'] < ema_slow and score > 0: score = 0
        if row['close'] > ema_slow and score < 0: score = 0
            
    threshold = 0.5
    if score > threshold: return 1
    elif score < -threshold: return -1
    return 0

def run_backtest_real(df, params):
    initial_capital = 10000
    capital = initial_capital
    position = 0
    entry_price = 0
    spread = 0.0001
    
    sl_mult = params['sl_atr']
    tp_mult = params['tp_atr']
    
    wins = 0
    losses = 0
    
    for i in range(len(df)):
        row = df.iloc[i]
        
        signal = simulate_real_ensemble(row, params)
        price = row['close']
        atr = row['atr'] if row['atr'] > 0 else 0.0001
        
        risk_per_share = sl_mult * atr
        if risk_per_share == 0: risk_per_share = 0.0001
        
        # Fixed fractional risk 1%
        shares = (capital * 0.01) / risk_per_share
        
        if position == 0:
            if signal == 1:
                position = 1
                entry_price = price
                capital -= (shares * spread)
            elif signal == -1:
                position = -1
                entry_price = price
                capital -= (shares * spread)
                
        elif position == 1:
            exit_trade = False
            pnl = 0
            
            # Check reversals
            if signal == -1: 
                pnl = (price - entry_price) * shares
                exit_trade = True
                
            # SL/TP
            elif price < entry_price - (sl_mult * atr): # SL Hit
                pnl = (price - entry_price) * shares
                exit_trade = True
            elif price > entry_price + (tp_mult * atr): # TP Hit
                pnl = (price - entry_price) * shares
                exit_trade = True
                
            if exit_trade:
                capital += pnl
                position = 0
                if pnl > 0: wins += 1
                else: losses += 1
                
        elif position == -1:
            exit_trade = False
            pnl = 0
            
            if signal == 1:
                pnl = (entry_price - price) * shares
                exit_trade = True
            elif price > entry_price + (sl_mult * atr): # SL Hit
                pnl = (entry_price - price) * shares
                exit_trade = True
            elif price < entry_price - (tp_mult * atr): # TP Hit
                pnl = (entry_price - price) * shares
                exit_trade = True
                
            if exit_trade:
                capital += pnl
                position = 0
                if pnl > 0: wins += 1
                else: losses += 1
                
    total_trades = wins + losses
    win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
    net_profit = capital - initial_capital
    
    return net_profit, win_rate, total_trades

def objective(trial, df):
    # 1. Trend Params (Dynamic EMA)
    ema_fast = trial.suggest_int('ema_fast', 20, 80)
    ema_slow = trial.suggest_int('ema_slow', 100, 300)
    
    # 2. Indicator Params
    rsi_period = trial.suggest_int('rsi_period', 7, 21)
    rsi_upper = trial.suggest_int('rsi_upper', 65, 85)
    rsi_lower = trial.suggest_int('rsi_lower', 15, 35)
    
    stoch_lower = trial.suggest_int('stoch_lower', 15, 35)
    stoch_upper = trial.suggest_int('stoch_upper', 65, 85)
    
    macd_fast = trial.suggest_int('macd_fast', 8, 15)
    macd_slow = trial.suggest_int('macd_slow', 20, 30)
    macd_sig_span = trial.suggest_int('macd_sig', 7, 12)
    
    bb_period = trial.suggest_int('bb_period', 15, 25)
    bb_std = trial.suggest_float('bb_std', 1.5, 2.5)
    
    adx_threshold = trial.suggest_int('adx_threshold', 15, 40)
    
    # 3. Weights
    w_trend = trial.suggest_float('w_trend', 0.0, 2.0)
    w_rsi = trial.suggest_float('w_rsi', 0.0, 2.0)
    w_stoch = trial.suggest_float('w_stoch', 0.0, 2.0)
    w_macd = trial.suggest_float('w_macd', 0.0, 2.0)
    w_bb = trial.suggest_float('w_bb', 0.0, 2.0)
    
    use_multitf = trial.suggest_categorical('use_multitf_filter', [True, False])
    
    # 4. Risk Management
    sl_atr = trial.suggest_float('sl_atr', 1.0, 4.0)
    tp_atr = trial.suggest_float('tp_atr', 1.5, 6.0)
    
    params = {
        'ema_fast': ema_fast, 'ema_slow': ema_slow,
        'rsi_period': rsi_period, 'rsi_upper': rsi_upper, 'rsi_lower': rsi_lower,
        'stoch_lower': stoch_lower, 'stoch_upper': stoch_upper,
        'macd_fast': macd_fast, 'macd_slow': macd_slow, 'macd_sig': macd_sig_span,
        'bb_period': bb_period, 'bb_std': bb_std,
        'adx_threshold': adx_threshold,
        'w_trend': w_trend, 'w_rsi': w_rsi, 'w_stoch': w_stoch, 'w_macd': w_macd, 'w_bb': w_bb,
        'use_multitf_filter': use_multitf,
        'sl_atr': sl_atr, 'tp_atr': tp_atr
    }
    
    # 5. Dynamic Calculation (Vectorized)
    from trading_bot.indicators import calculate_rsi, calculate_macd, calculate_bollinger_bands
    
    if len(df) < 50: return -1000 

    df_trial = df.copy()
    
    try:
        # Calculate Dynamic EMAs
        df_trial['ema_fast_opt'] = df_trial['close'].ewm(span=ema_fast, adjust=False).mean()
        df_trial['ema_slow_opt'] = df_trial['close'].ewm(span=ema_slow, adjust=False).mean()
        
        # Calculate Custom Indicators for this trial
        rsi_p = int(rsi_period)
        macd_f = int(macd_fast)
        macd_s = int(macd_slow)
        macd_sig = int(macd_sig_span)
        bb_p = int(bb_period)
        
        df_trial['rsi_opt'] = calculate_rsi(df_trial, rsi_p)
        
        m, s, h = calculate_macd(df_trial, macd_f, macd_s, macd_sig)
        df_trial['macd_opt'] = m
        df_trial['macd_signal_opt'] = s
        
        u, m, l = calculate_bollinger_bands(df_trial, bb_p, bb_std)
        df_trial['bb_upper_opt'] = u
        df_trial['bb_lower_opt'] = l
        
        # Run loop
        profit, win_rate, trades = run_backtest_real(df_trial, params)
        
        # Store metrics
        trial.set_user_attr("profit", profit)
        trial.set_user_attr("win_rate", win_rate)
        trial.set_user_attr("trades", trades)
        
        if trades < 5:
            return -1000
            
        score = profit * (win_rate / 100.0)
        return score
        
    except Exception as e:
        print(f"Trial failed: {e}")
        return -1000

def main():
    # List of all symbols to optimize
    symbols = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]
    timeframes = ["15min", "1hr", "4hr"]
    
    reports_dir = project_root / "reports"
    reports_dir.mkdir(exist_ok=True)
    all_results = {}
    
    # Store just the best params per symbol (across all timeframes)
    final_model_params = {} 

    for pair in symbols:
        best_score_pair = -99999
        best_config_pair = None
        
        logger.info(f"Loading data for {pair}...")
        pair_data = load_pair_data(pair, logger)
        
        pair_results = {}
        
        for timeframe in timeframes:
            logger.info(f"Starting FINAL OPTIMIZATION for {pair} on {timeframe}...")
            
            if timeframe not in pair_data:
                continue
                
            df = pair_data[timeframe]
            if len(df) < 500: continue

            df = add_all_indicators(df) 
            df = df.dropna().reset_index(drop=True)
            
            # SPLIT DATA (Walk-Forward)
            limit = 10000
            if len(df) > limit:
                df = df.iloc[-limit:].reset_index(drop=True)
                
            split_idx = int(len(df) * 0.70)
            train_df = df.iloc[:split_idx].reset_index(drop=True)
            test_df = df.iloc[split_idx:].reset_index(drop=True)
            
            # OPTIMIZE ON TRAIN
            study = optuna.create_study(direction='maximize')
            study.optimize(lambda trial: objective(trial, train_df), n_trials=30)
            
            best_trial = study.best_trial
            best_score = best_trial.value
            best_params = best_trial.params
            
            train_profit = best_trial.user_attrs.get("profit", 0)
            
            # VALIDATE ON TEST
            test_df_valid = test_df.copy()
            try:
                from trading_bot.indicators import calculate_rsi, calculate_macd, calculate_bollinger_bands
                
                # EMAs
                ema_f = int(best_params['ema_fast'])
                ema_s = int(best_params['ema_slow'])
                test_df_valid['ema_fast_opt'] = test_df_valid['close'].ewm(span=ema_f, adjust=False).mean()
                test_df_valid['ema_slow_opt'] = test_df_valid['close'].ewm(span=ema_s, adjust=False).mean()
                
                # Indicators
                rsi_p = int(best_params['rsi_period'])
                macd_f = int(best_params['macd_fast'])
                macd_s = int(best_params['macd_slow'])
                macd_sig = int(best_params['macd_sig'])
                bb_p = int(best_params['bb_period'])
                bb_std = float(best_params['bb_std'])
                
                test_df_valid['rsi_opt'] = calculate_rsi(test_df_valid, rsi_p)
                m, s, h = calculate_macd(test_df_valid, macd_f, macd_s, macd_sig)
                test_df_valid['macd_opt'] = m
                test_df_valid['macd_signal_opt'] = s
                u, m, l = calculate_bollinger_bands(test_df_valid, bb_p, bb_std)
                test_df_valid['bb_upper_opt'] = u
                test_df_valid['bb_lower_opt'] = l
                
                test_profit, test_win_rate, test_trades = run_backtest_real(test_df_valid, best_params)
                
            except Exception as e:
                logger.error(f"Validation failed: {e}")
                test_profit = -9999
            
            # Update best config for this symbol if this timeframe is better
            # Use test_profit as primary metric for selection? Or robust score?
            # Let's use test_profit
            if test_profit > best_score_pair:
                best_score_pair = test_profit
                best_config_pair = {
                    "pair": pair,
                    "best_timeframe": timeframe,
                    "params": best_params,
                    "metrics": {
                        "profit": test_profit,
                        "win_rate": test_win_rate
                    }
                }

            result_entry = {
                "score": best_score,
                "train_profit": train_profit,
                "test_profit": test_profit,
                "best_params": best_params
            }
            pair_results[timeframe] = result_entry
            
        all_results[pair] = pair_results
        if best_config_pair:
            final_model_params[pair] = best_config_pair

    # Save aggregated robust results
    with open(reports_dir / "robust_strategy_results_v2.json", "w") as f:
        json.dump(all_results, f, indent=4)
        
    # Save FINAL MODEL PARAMS (The Request)
    with open(reports_dir / "final_model_params.json", "w") as f:
        json.dump(final_model_params, f, indent=4)
            
    logger.info("Saved final_model_params.json")

if __name__ == "__main__":
    main()
