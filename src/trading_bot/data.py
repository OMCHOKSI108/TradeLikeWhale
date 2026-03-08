import os
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

# Load env variables globally for the module
load_dotenv()
DATA_DIR = Path(os.getenv("DATA_DIR", "data")).resolve()

TIMEFRAMES = ["1min_time", "5min_time", "15min_time", "30min_time", "1hr_time", "4hr_time", "1day_time"]

def load_pair_data(pair, logger=None):
    """
    Load all timeframe data for a specific pair.
    Returns a dictionary of dataframes keyed by timeframe name (e.g., '1min').
    """
    data = {}
    for tf_folder in TIMEFRAMES:
        try:
            tf_path = DATA_DIR / tf_folder
            csv_files = list(tf_path.glob(f"{pair}_*.csv"))
            if not csv_files:
                continue
            
            # Read CSV
            df = pd.read_csv(csv_files[0], header=None, names=['ts', 'open', 'high', 'low', 'close', 'volume'])
            
            # Clean data
            # Clean data
            # Explicitly cast to string and extract digits
            ts_str = df['ts'].astype(str)
            extracted = ts_str.str.extract(r'^(\d+)')[0]
            
            # Create mask for valid rows
            mask = pd.to_numeric(extracted, errors='coerce').notna()
            df = df[mask].copy()
            
            # Convert timestamp
            df['ts'] = pd.to_datetime(df['ts'], errors='coerce')
            df = df.dropna(subset=['ts'])
            
            # Convert numeric columns
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            df = df.dropna()
            df = df.sort_values('ts').reset_index(drop=True)
            
            if len(df) > 0:
                tf_key = tf_folder.replace('_time', '')
                data[tf_key] = df
                if logger:
                    logger.info(f"Loaded {pair} {tf_key}: {len(df)} candles")
                    
        except Exception as e:
            if logger:
                logger.error(f"Error loading {pair} {tf_folder}: {str(e)}")
    
    return data

def save_data(symbol, timeframe, df, logger=None):
    """
    Save dataframe to CSV.
    """
    folder = DATA_DIR / f"{timeframe}_time"
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / f"{symbol}_{timeframe}.csv"
    
    # Format data for export
    df_export = df[['time', 'open', 'high', 'low', 'close', 'volume']].copy()
    # Assuming 'time' column exists and is datetime
    if 'time' in df_export.columns:
         df_export['time'] = df_export['time'].dt.strftime('%Y-%m-%d %H:%M')
    
    df_export.to_csv(file_path, index=False, header=False)
    if logger:
        logger.info(f"Saved {len(df_export)} candles to {file_path.name}")
