
import sys
import optuna
import pandas as pd
import numpy as np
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
from trading_bot.strategy import EnsembleStrategy

load_dotenv()
logger = setup_logging("optimizer")

def objective(trial, pair, timeframe, market_data):
    """
    Optuna objective function.
    Returns the metric to maximize (e.g., Total Return).
    """
    # 1. Suggest Parameters
    # RSI
    rsi_period = trial.suggest_int('rsi_period', 5, 25)
    rsi_upper = trial.suggest_int('rsi_upper', 65, 85)
    rsi_lower = trial.suggest_int('rsi_lower', 15, 35)
    
    # Stochastic
    stoch_lower = trial.suggest_int('stoch_lower', 10, 30)
    stoch_upper = trial.suggest_int('stoch_upper', 70, 90)

    # ADX
    adx_threshold = trial.suggest_int('adx_threshold', 15, 40)
    
    # Ensemble Weights
    w_trend = trial.suggest_float('w_trend', 0.0, 2.0)
    w_rsi = trial.suggest_float('w_rsi', 0.0, 2.0)
    w_stoch = trial.suggest_float('w_stoch', 0.0, 2.0)
    w_macd = trial.suggest_float('w_macd', 0.0, 2.0)
    w_bb = trial.suggest_float('w_bb', 0.0, 2.0)
    w_mom = trial.suggest_float('w_momentum', 0.0, 2.0)
    w_vol = trial.suggest_float('w_volume', 0.0, 2.0)
    
    # AI Weights (Mocked for now)
    w_ml = trial.suggest_float('w_lstm', 0.0, 1.0)
    w_rl = trial.suggest_float('w_rl', 0.0, 1.0)
    
    config = {
        'rsi_period': rsi_period,
        'rsi_upper': rsi_upper,
        'rsi_lower': rsi_lower,
        'stoch_lower': stoch_lower,
        'stoch_upper': stoch_upper,
        'adx_threshold': adx_threshold,
        'w_trend': w_trend,
        'w_rsi': w_rsi,
        'w_stoch': w_stoch,
        'w_macd': w_macd,
        'w_bb': w_bb,
        'w_momentum': w_mom,
        'w_volume': w_vol,
        'w_lstm': w_ml,
        'w_rl': w_rl,
        # Default fixed params for others if not optimized
        'ema_fast': 50, 'ema_slow': 200,
        'macd_fast': 12, 'macd_slow': 26, 'macd_sig': 9,
        'bb_period': 20, 'bb_std': 2.0
    }
    
    strategy = EnsembleStrategy(config=config)
    
    # Run Backtest
    # 1. Prepare Data
    df = strategy.prepare_data(market_data)
    
    initial_capital = 10000
    capital = initial_capital
    position = 0 # 0, 1, -1
    entry_price = 0
    
    limit = 2000
    start_idx = max(50, len(df) - limit)
    
    for i in range(start_idx, len(df)):
        row = df.iloc[i]
        
        # Generate Signal
        decision, score = strategy.generate_signal(row)
        
        # Simple Trade Logic
        price = row['close']
        atr = row.get('atr', price*0.001)
        if atr == 0: atr = price*0.001

        curr_signal = 1 if decision == "BUY" else (-1 if decision == "SELL" else 0)
        
        if position == 0:
            if curr_signal == 1:
                position = 1
                entry_price = price
            elif curr_signal == -1:
                position = -1
                entry_price = price
        elif position == 1:
            if curr_signal == -1: # Reverse
                pnl = price - entry_price
                capital += pnl * (capital * 0.01 / atr) # Mock sizing
                position = -1
                entry_price = price
            # Exit logic (SL/TP) could be added here
        elif position == -1:
            if curr_signal == 1:
                pnl = entry_price - price
                capital += pnl * (capital * 0.01 / atr)
                position = 1
                entry_price = price
                
    profit = capital - initial_capital
    return profit

def optimize(pair="EURUSD", timeframe="15min", trials=50):
    logger.info(f"Optimizing {pair} {timeframe} for {trials} trials...")
    
    # Load Data Once
    pair_data = load_pair_data(pair, logger)
    if timeframe not in pair_data:
        logger.error("No data")
        return
        
    df = pair_data[timeframe]
    df = add_all_indicators(df) # Pre-calc standard ones
    df = df.dropna().reset_index(drop=True)
    
    study = optuna.create_study(direction='maximize')
    study.optimize(lambda trial: objective(trial, pair, timeframe, df), n_trials=trials)
    
    logger.info("="*40)
    logger.info("BEST PARAMS FOUND:")
    logger.info(f"Value (Profit): ${study.best_value:.2f}")
    for k, v in study.best_params.items():
        logger.info(f"  {k}: {v}")
    logger.info("="*40)

if __name__ == "__main__":
    args = sys.argv[1:]
    pair = args[0] if len(args) > 0 else "EURUSD"
    optimize(pair)
