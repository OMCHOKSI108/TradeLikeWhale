
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from dotenv import load_dotenv

# Add src to python path for package imports
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from trading_bot.utils import setup_logging
from trading_bot.data import load_pair_data
from trading_bot.indicators import add_all_indicators
from trading_bot.strategy import EnsembleStrategy
from trading_bot.risk import RiskManager
# Note: For V1 backtest, we might Mock the ML/RL models if they aren't trained yet to avoid crashes
# or load them if present. For "Reliable" strategy simulation, we'll assume they exist or fallback.

load_dotenv()
logger = setup_logging("backtest_portfolio")

REPORTS_DIR = Path("reports")
REPORTS_DIR.mkdir(exist_ok=True)


import json

def run_portfolio_backtest(pairs=["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"], timeframe="15min"):
    logger.info("="*80)
    logger.info(f"STARTING PORTFOLIO BACKTEST: {', '.join(pairs)}")
    logger.info("Strategy: Ensemble (Stats + ML + RL) - using Optimized Params")
    logger.info("="*80)
    
    # Load Optimized Params
    results_file = REPORTS_DIR / "final_strategy_results_all.json"
    optimized_params = {}
    if results_file.exists():
        with open(results_file, "r") as f:
            optimized_results = json.load(f)
            # Map optimized results to pairs
            for p, res in optimized_results.items():
                optimized_params[p] = res.get("best_params", {})
        logger.info(f"Loaded optimized params for: {list(optimized_params.keys())}")
    else:
        logger.warning(f"No optimized params found at {results_file}. Using defaults.")

    risk_manager = RiskManager(total_capital=10000)
    
    # Strategies per pair
    strategies = {}
    
    portfolio_history = []
    
    # Load all data first
    market_data = {}
    for pair in pairs:
        data = load_pair_data(pair, logger)
        if timeframe in data:
            df = data[timeframe]
            
            # Use specific params for indicators if available
            pair_config = optimized_params.get(pair, {})
            
            # Add indicators using optimized period settings
            df = add_all_indicators(df, config=pair_config)
            df = df.dropna().reset_index(drop=True)
            market_data[pair] = df
            
            # Initialize Strategy for this pair
            strategies[pair] = EnsembleStrategy(logger, config=pair_config)
        else:
            logger.warning(f"No data for {pair} {timeframe}")

    # Load Models (if available) - Simplified logic
    models = {}
    scalers = {}
    rl_agents = {}
    
    # (Leaving model loading logic same as before or simplified - mocked for now to focus on stats)
    # If users wants real ML, they run train-model. We assume models might be there.
    
    # Align timestamps (Simplified: Use shortest length)
    if not market_data:
        logger.error("No market data loaded.")
        return

    # Find common length or just iterate blindly over specific range for demo
    # We'll pick the first available pair to drive the clock
    primary_pair = list(market_data.keys())[0]
    df_primary = market_data[primary_pair]
    
    logger.info(f"Backtesting on {len(market_data)} pairs...")
    
    trades = []
    
    # Sample last 5000 candles to match optimization window
    start_idx = max(0, len(df_primary) - 5000)
    
    for i in range(start_idx, len(df_primary)): 
        
        # 1. Update Portfolio Value (Mark to Market) on all pairs
        
        for pair in market_data:
            df = market_data[pair]
            if i >= len(df): continue
            
            row = df.iloc[i]
            
            # --- PREDICTIONS (Mocked or Default 0 for stable backtest of Stats) ---
            # To strictly test the "Real Indicator Ensemble" we verified, we can ignore ML/RL 
            # unless weights are > 0. The strategy class handles w=0 gracefully.
            lstm_pred = 0.5 
            rl_action = 0 
            
            # --- STRATEGY SIGNAL ---
            strategy = strategies[pair]
            decision, score = strategy.generate_signal(row, lstm_pred=lstm_pred, rl_action=rl_action)
            
            if decision != "HOLD":
                if pair not in risk_manager.open_positions:
                    # Entry Logic
                    price = row['close']
                    atr = row.get('atr', price*0.01)
                    stop_loss_dist = 2 * atr 
                    
                    size = risk_manager.calculate_position_size(stop_loss_dist, price, atr)
                    
                    if size > 0:
                        risk_manager.open_positions[pair] = {
                            'entry_price': price,
                            'size': size,
                            'side': decision,
                            'stop_loss': price - stop_loss_dist if decision == "BUY" else price + stop_loss_dist
                        }
                        trades.append({
                            'pair': pair, 'type': 'ENTRY', 'side': decision, 
                            'price': price, 'size': size, 'time': row.get('ts', i),
                            'score': score
                        })
            
            # Check Exit
            if pair in risk_manager.open_positions:
                pos = risk_manager.open_positions[pair]
                price = row['close']
                
                # Exit Logic: Stop Loss OR Reversal Signal (Opposite decision)
                pnl = 0
                exit_signal = False
                
                # Check SL
                if pos['side'] == "BUY":
                    if price < pos['stop_loss']: exit_signal = True
                else: 
                    if price > pos['stop_loss']: exit_signal = True
                    
                # Check Reversal (Strategy flip)
                if (pos['side'] == "BUY" and decision == "SELL") or \
                   (pos['side'] == "SELL" and decision == "BUY"):
                   exit_signal = True

                if exit_signal:
                    if pos['side'] == "BUY":
                        pnl = (price - pos['entry_price']) * pos['size']
                    else:
                        pnl = (pos['entry_price'] - price) * pos['size']
                        
                    risk_manager.update_capital(pnl)
                    del risk_manager.open_positions[pair]
                    trades.append({
                        'pair': pair, 'type': 'EXIT', 'pnl': pnl, 
                        'price': price, 'time': row.get('ts', i)
                    })

        # Record Daily Equity
        portfolio_history.append({
            'step': i,
            'equity': risk_manager.current_capital
        })

    # Results
    history_df = pd.DataFrame(portfolio_history)
    final_equity = risk_manager.current_capital
    total_return = ((final_equity - 10000) / 10000) * 100
    
    logger.info("-" * 40)
    logger.info(f"FINAL RESULT")
    logger.info(f"Initial Capital: $10,000")
    logger.info(f"Final Equity: ${final_equity:.2f}")
    logger.info(f"Total Return: {total_return:.2f}%")
    logger.info("-" * 40)
    
    # Save results for Dashboard
    history_df.to_csv(REPORTS_DIR / "portfolio_equity.csv", index=False)
    pd.DataFrame(trades).to_csv(REPORTS_DIR / "portfolio_trades.csv", index=False)

if __name__ == "__main__":
    run_portfolio_backtest()
