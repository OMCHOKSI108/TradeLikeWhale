
import sys
import os
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv

# Add src to python path for package imports
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from trading_bot.utils import setup_logging
from trading_bot.data import load_pair_data
from trading_bot.indicators import add_all_indicators
from trading_bot.rl.env import TradingEnv

load_dotenv()
logger = setup_logging("train_rl")

MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)

def train_rl_agent(pair="EURUSD", timeframe="15min", total_timesteps=10000):
    logger.info(f"Starting RL training for {pair} {timeframe}")
    
    # 1. Load Data
    pair_data = load_pair_data(pair, logger)
    if timeframe not in pair_data:
        logger.error(f"Timeframe {timeframe} not found for {pair}")
        return
    
    df = pair_data[timeframe]
    
    # 2. Add Indicators (RL needs rich state)
    df = add_all_indicators(df)
    df = df.dropna().reset_index(drop=True)
    
    # 3. Create Environment
    logger.info("Initializing Trading Environment...")
    env = TradingEnv(df)
    env = DummyVecEnv([lambda: env]) # Vectorized environment wrapper
    
    # 4. Initialize Agent (PPO)
    model = PPO("MlpPolicy", env, verbose=1)
    
    # 5. Train
    logger.info(f"Training Agent for {total_timesteps} steps...")
    model.learn(total_timesteps=total_timesteps)
    
    # 6. Save
    model_path = MODELS_DIR / f"{pair}_{timeframe}_ppo"
    model.save(model_path)
    logger.info(f"RL Agent saved to {model_path}")

if __name__ == "__main__":
    # Usage: python scripts/train_rl_agent.py EURUSD 15min
    args = sys.argv[1:]
    pair = args[0] if len(args) > 0 else "EURUSD"
    tf = args[1] if len(args) > 1 else "15min"
    
    train_rl_agent(pair, tf)
