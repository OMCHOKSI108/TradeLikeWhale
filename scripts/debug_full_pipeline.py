
import sys
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from trading_bot.utils import setup_logging
from trading_bot.data import load_pair_data
from trading_bot.indicators import add_all_indicators, calculate_rsi

logger = setup_logging("debug_pipeline")

def test():
    print("Testing Full Pipeline...", flush=True)
    pair = "EURUSD"
    
    try:
        print("Loading data...", flush=True)
        pair_data = load_pair_data(pair, logger)
        df = pair_data['15min']
        print(f"Data loaded: {len(df)}", flush=True)
        
        print("Adding all indicators...", flush=True)
        df = add_all_indicators(df)
        print("Indicators added.", flush=True)
        
        print("Calculating trial indicators...", flush=True)
        df['rsi_opt'] = calculate_rsi(df, 16)
        print("Trial indicators calc success.", flush=True)
        
    except Exception as e:
        print(f"Pipeline Failed: {e}", flush=True)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test()
