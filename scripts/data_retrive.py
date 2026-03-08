
"""
MT5 Data Retrieval Script
Fetches historical data from MetaTrader 5 and saves to CSV files
Supports multiple symbols and timeframes
"""

import MetaTrader5 as mt5
import sys
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Import from package
from trading_bot.utils import setup_logging
from trading_bot.data import save_data, TIMEFRAMES

# Setup logging
logger = setup_logging("data_retrieve")

# Load environment variables
load_dotenv()

DEFAULT_SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]
DEFAULT_DAYS = 365  # Fetch 1 year of data by default
CHUNK_SIZE = 30  # Fetch in 30-day chunks to avoid API limits


def fetch_chunked(symbol, mt5_timeframe, timeframe_name, days, overwrite=False):
    """Fetch data in chunks to avoid MT5 API limits"""
    if not mt5.initialize():
        logger.error("Could not initialize MT5")
        return None
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    all_data = []
    current_date = start_date
    
    logger.info(f"Fetching {symbol} {timeframe_name} data from {start_date.date()} to {end_date.date()}...")
    
    while current_date < end_date:
        chunk_end = min(current_date + timedelta(days=CHUNK_SIZE), end_date)
        
        try:
            rates = mt5.copy_rates_range(
                symbol,
                mt5_timeframe, # Use the passed constant
                current_date,
                chunk_end
            )
            # RE-MAPPING locally since data.py shouldn't necessarily depend on MT5 if we want portability
            # Actually, the original code had:
            # TIMEFRAMES = { "1min": mt5.TIMEFRAME_M1, ... }
            # But I removed that definition. I should add it back or import it. 
            
            if rates is not None and len(rates) > 0:
                import pandas as pd
                df = pd.DataFrame(rates)
                df['time'] = pd.to_datetime(df['time'], unit='s')
                all_data.append(df)
                logger.info(f"  ✓ Fetched {len(rates)} candles for {current_date.date()}")
            else:
                logger.warning(f"  ⚠ No data for {current_date.date()}")
        
        except Exception as e:
            logger.error(f"  ✗ Error fetching {current_date.date()}: {str(e)}")
        
        current_date = chunk_end
    
    if all_data:
        import pandas as pd
        combined = pd.concat(all_data, ignore_index=True)
        combined = combined.drop_duplicates(subset=['time']).sort_values('time')
        return combined
    
    return None

# Local MT5 Mapping
MT5_TIMEFRAMES = {
    "1min": mt5.TIMEFRAME_M1,
    "5min": mt5.TIMEFRAME_M5,
    "15min": mt5.TIMEFRAME_M15,
    "30min": mt5.TIMEFRAME_M30,
    "1hr": mt5.TIMEFRAME_H1,
    "4hr": mt5.TIMEFRAME_H4,
    "1day": mt5.TIMEFRAME_D1,
}

def main():
    """Main execution"""
    logger.info("="*80)
    logger.info("MT5 DATA RETRIEVAL")
    logger.info("="*80)
    
    # Parse arguments
    symbols = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_SYMBOLS
    days = DEFAULT_DAYS
    
    logger.info(f"Symbols: {', '.join(symbols)}")
    logger.info(f"Timeframes: {', '.join(MT5_TIMEFRAMES.keys())}")
    logger.info(f"Days to fetch: {days}")
    
    for symbol in symbols:
        logger.info(f"FETCHING: {symbol}")
        
        for timeframe_name, mt5_eval in MT5_TIMEFRAMES.items():
            try:
                 df = fetch_chunked(symbol, mt5_eval, timeframe_name, days)
                 if df is not None:
                    save_data(symbol, timeframe_name, df, logger)
                 else:
                     logger.warning(f"  ⚠ No data retrieved for {symbol} {timeframe_name}")
            
            except Exception as e:
                logger.error(f"  ✗ Error processing {symbol} {timeframe_name}: {str(e)}")
    
    logger.info("DATA RETRIEVAL COMPLETE")
    
    if mt5.initialize():
        mt5.shutdown()

if __name__ == "__main__":
    main()
