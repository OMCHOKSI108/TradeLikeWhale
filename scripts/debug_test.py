
import sys
import pandas as pd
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
from trading_bot.indicators import calculate_rsi, calculate_macd, calculate_bollinger_bands

logger = setup_logging("debug")


def test():
    print("Starting debug test...", flush=True)
    
    # 1. Dummy Test
    try:
        dummy_df = pd.DataFrame({'close': [1.0, 2.0, 3.0, 4.0, 5.0]*10})
        print(f"Testing RSI on dummy data (len={len(dummy_df)})...", flush=True)
        rsi = calculate_rsi(dummy_df, 14)
        print("RSI dummy success", flush=True)
    except Exception as e:
        print(f"RSI dummy failed: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return


    pair = "EURUSD"
    print(f"Manual loading test for {pair}...", flush=True)
    
    import os
    DATA_DIR = Path("data").resolve()
    tf_folder = "15min_time"
    tf_path = DATA_DIR / tf_folder
    csv_files = list(tf_path.glob(f"{pair}_*.csv"))
    
    if not csv_files:
        print("No CSV found!", flush=True)
        return
        
    print(f"Found CSV: {csv_files[0]}", flush=True)
    
    try:
        print("Reading CSV...", flush=True)
        df = pd.read_csv(csv_files[0], header=None, names=['ts', 'open', 'high', 'low', 'close', 'volume'])
        print(f"Read {len(df)} rows. Head:\n{df.head()}", flush=True)
        
        print("Cleaning TS...", flush=True)
        # This is the complex line in load_pair_data:
        # df = df[pd.to_numeric(df['ts'].astype(str).str.extract(r'^(\d+)')[0], errors='coerce').notna()]
        
        # Breakdown
        s = df['ts'].astype(str)
        print("Converted to str", flush=True)
        
        extracted = s.str.extract(r'^(\d+)')[0]
        print(f"Extracted shape: {extracted.shape}", flush=True)
        
        numer = pd.to_numeric(extracted, errors='coerce')
        print("Converted to numeric", flush=True)
        
        mask = numer.notna()
        print(f"Mask sum: {mask.sum()}", flush=True)
        
        df = df[mask]
        print(f"Filtered len: {len(df)}", flush=True)
        
        df['ts'] = pd.to_datetime(df['ts'], errors='coerce')
        print("Converted to datetime", flush=True)
        
        df = df.dropna(subset=['ts'])
        print("Dropped NaT", flush=True)
        
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        print("Converted columns", flush=True)
        
        df = df.dropna()
        print(f"Final len: {len(df)}", flush=True)
        
        print("Manual load success!", flush=True)
        
        # Now try indicators on this DF
        print("Testing RSI on manually loaded df...", flush=True)
        rsi = calculate_rsi(df, 14)
        print(f"RSI Success. Shape: {rsi.shape}", flush=True)
        
    except Exception as e:
        print(f"Manual load failed: {e}", flush=True)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test()
