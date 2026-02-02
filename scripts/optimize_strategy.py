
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
    
    # Ensemble Weights (must sum to roughly 1 for sanity, but not strictly required for logic)
    # We allow them to float 0.0-1.0
    w_trend = trial.suggest_float('w_trend', 0.0, 1.0)
    w_mean_rev = trial.suggest_float('w_mean_rev', 0.0, 1.0)
    w_ml = trial.suggest_float('w_ml', 0.0, 1.0) # LSTM
    w_rl = trial.suggest_float('w_rl', 0.0, 1.0) # RL
    
    # Strategy Init (We need to modify the Strategy class to accept these overrides or subclass it)
    # Ideally Strategy should respect config passed in init.
    # For this script we will use a "ConfigurableStrategy" subclass or mock it if existing class is rigid.
    # Existing EnsembleStrategy has hardcoded weights in __init__.
    # Hack: Modify the instance directly
    
    strategy = EnsembleStrategy()
    strategy.weights = {
        'trend': w_trend,
        'mean_reversion': w_mean_rev,
        'lstm_prediction': w_ml,
        'rl_agent': w_rl
    }
    
    # Run Backtest (Simplified loop for speed)
    df = market_data
    
    # We need to re-calculate indicators if parameters like RSI period change!
    # This is expensive inside the loop.
    # Optimization: Pre-calculate commonly used ones? Or just accept the cost.
    # Optuna is smart, but calculating RSI 100 times is slow.
    # Let's calculate the SPECIFIC indicators for this trial on the fly
    
    # Override indicator logic? 'add_all_indicators' is fixed.
    # We will manually calculate specific RSI for this trial in a temp column
    from trading_bot.indicators import calculate_rsi
    df_trial = df.copy()
    df_trial[f'rsi_opt'] = calculate_rsi(df_trial, rsi_period)
    
    initial_capital = 10000
    capital = initial_capital
    position = 0 # 0, 1, -1
    entry_price = 0
    
    # Vectorized backtest is harder with complex logic. Iterative for now.
    # Limit to last 2000 candles for speed
    limit = 2000
    start_idx = max(50, len(df_trial) - limit)
    
    for i in range(start_idx, len(df_trial)):
        row = df_trial.iloc[i]
        
        # Manually reconstruct signal logic using trial params
        score = 0
        
        # Trend (Fixed logic for now)
        if row['ema50'] > row['ema200'] and row['close'] > row['ema50']:
            score += 1 * w_trend
        elif row['ema50'] < row['ema200'] and row['close'] < row['ema50']:
            score += -1 * w_trend
            
        # Mean Reversion (Using optimized RSI)
        curr_rsi = row[f'rsi_opt']
        if curr_rsi < rsi_lower:
            score += 1 * w_mean_rev
        elif curr_rsi > rsi_upper:
            score += -1 * w_mean_rev
            
        # ML/RL (Mocked or Pre-calc)
        # Assuming we don't re-run ML inference here, just use static weights on placeholders if they existed
        # For this optimization, let's focus on the weights.
        # But we need the ML signals in the dataframe?
        # If not present, these weights do nothing, which is fine, Optuna will learn they are useless.
        
        # Decision
        threshold = 0.5
        decision = 0
        if score > threshold: decision = 1
        elif score < -threshold: decision = -1
        
        # Simple Trade Logic
        price = row['close']
        if position == 0:
            if decision == 1:
                position = 1
                entry_price = price
            elif decision == -1:
                position = -1
                entry_price = price
        elif position == 1:
            if decision == -1: # Reverse
                pnl = price - entry_price
                capital += pnl * (capital * 0.01 / row['atr']) # Mock sizing
                position = -1
                entry_price = price
            # Exit logic (SL/TP) could be added here
        elif position == -1:
            if decision == 1:
                pnl = entry_price - price
                capital += pnl * (capital * 0.01 / row['atr'])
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
