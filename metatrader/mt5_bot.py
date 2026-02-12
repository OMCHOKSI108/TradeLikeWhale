"""
Minimal MT5 Bot - Optimized Strategy
====================================
Runs the Best Strategy from `final_model_params.json` on MetaTrader 5.
"""

import sys
import time
import json
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import MetaTrader5 as mt5

# --- Path Setup ---
# Add project root to path to import 'src'
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
sys.path.insert(0, str(project_root / "src"))

from trading_bot.indicators import add_all_indicators, calculate_rsi, calculate_macd, calculate_bollinger_bands

# --- Configuration ---
PARAMS_FILE = project_root / "reports" / "final_model_params.json"
MAGIC_NUMBER = 123456
DEVIATION = 20
VOLUME = 0.01  # Default lot size (adjust as needed)

# Timeframe Map
TF_MAP = {
    "1min": mt5.TIMEFRAME_M1,
    "5min": mt5.TIMEFRAME_M5,
    "15min": mt5.TIMEFRAME_M15,
    "30min": mt5.TIMEFRAME_M30,
    "1hr": mt5.TIMEFRAME_H1,
    "4hr": mt5.TIMEFRAME_H4,
    "1day": mt5.TIMEFRAME_D1,
}

def load_params():
    if not PARAMS_FILE.exists():
        print(f"ERROR: {PARAMS_FILE} not found. Run optimization first.")
        sys.exit(1)
    with open(PARAMS_FILE) as f:
        return json.load(f)

def get_symbol_params(symbol, all_params):
    # Handle potentially different symbol names (e.g. "EURUSD" vs "EURUSD.m")
    # For now, exact match
    return all_params.get(symbol, {}).get('params')

def get_mt5_timeframe(tf_str):
    return TF_MAP.get(tf_str, mt5.TIMEFRAME_H1)

def prepare_data(df, params):
    """
    Calculate dynamic indicators matching backtest.py logic.
    """
    df = df.copy()
    
    # 1. EMAs
    ema_fast = int(params.get('ema_fast', 50))
    ema_slow = int(params.get('ema_slow', 200))
    df['ema_fast_opt'] = df['close'].ewm(span=ema_fast, adjust=False).mean()
    df['ema_slow_opt'] = df['close'].ewm(span=ema_slow, adjust=False).mean()
    
    # 2. RSI
    rsi_period = int(params.get('rsi_period', 14))
    df['rsi_opt'] = calculate_rsi(df, rsi_period)
    
    # 3. MACD
    macd_fast = int(params.get('macd_fast', 12))
    macd_slow = int(params.get('macd_slow', 26))
    macd_sig  = int(params.get('macd_sig', 9))
    df['macd_opt'], df['macd_signal_opt'], _ = calculate_macd(df, macd_fast, macd_slow, macd_sig)
    
    # 4. Bollinger Bands
    bb_period = int(params.get('bb_period', 20))
    bb_std    = float(params.get('bb_std', 2.0))
    df['bb_upper_opt'], _, df['bb_lower_opt'] = calculate_bollinger_bands(df, bb_period, bb_std)
    
    # 5. ADX / Stoch (using standard indicators.py functions)
    # Note: add_all_indicators adds 'adx', 'stoch_k' with default params. 
    # If optimization has custom ADX/Stoch periods, we should use them.
    # For now, sticking to defaults for base indicators, but logic uses them.
    df = add_all_indicators(df) 
    
    return df

def check_signal(row, params):
    """
    Signal Logic from backtest.py -> simulate_real_ensemble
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

    # 1. Trend
    sig_trend = 0
    if adx_ok:
        if row['ema_fast_opt'] > row['ema_slow_opt'] and row['close'] > row['ema_fast_opt']:
            sig_trend = 1
        elif row['ema_fast_opt'] < row['ema_slow_opt'] and row['close'] < row['ema_fast_opt']:
            sig_trend = -1

    # 2. RSI
    sig_rsi = 0
    if row['rsi_opt'] < params.get('rsi_lower', 30): sig_rsi = 1
    elif row['rsi_opt'] > params.get('rsi_upper', 70): sig_rsi = -1

    # 3. Stoch
    sig_stoch = 0
    if row['stoch_k'] < params.get('stoch_lower', 20): sig_stoch = 1
    elif row['stoch_k'] > params.get('stoch_upper', 80): sig_stoch = -1

    # 4. MACD
    sig_macd = 0
    if row['macd_opt'] > row['macd_signal_opt']: sig_macd = 1
    elif row['macd_opt'] < row['macd_signal_opt']: sig_macd = -1

    # 5. BB
    sig_bb = 0
    if row['close'] < row['bb_lower_opt']: sig_bb = 1
    elif row['close'] > row['bb_upper_opt']: sig_bb = -1
    
    # 6. Momentum
    sig_mom = 0
    mom = row.get('momentum', 0) # Calculated in add_all_indicators
    if mom > params.get('momentum_threshold', 0): sig_mom = 1
    elif mom < -params.get('momentum_threshold', 0): sig_mom = -1
    
    # 7. Volume
    sig_vol = 0
    if row.get('volume_ratio', 1.0) > params.get('volume_threshold', 1.2):
        sig_vol = 1

    score = (sig_trend * w_trend) + (sig_rsi * w_rsi) + (sig_stoch * w_stoch) + \
            (sig_macd * w_macd) + (sig_bb * w_bb) + (sig_mom * w_mom) + (sig_vol * w_vol)

    if params.get('use_multitf_filter', False):
         if row['close'] < row['ema_slow_opt'] and score > 0: score = 0
         if row['close'] > row['ema_slow_opt'] and score < 0: score = 0

    threshold = params.get('signal_threshold', 0.5)
    
    if score > threshold: return 1
    elif score < -threshold: return -1
    return 0

def execute_trade(symbol, signal, params, sl_price=0, tp_price=0):
    """
    Execute trade on MT5
    """
    action = mt5.TRADE_ACTION_DEAL
    type_trade = mt5.ORDER_TYPE_BUY if signal == 1 else mt5.ORDER_TYPE_SELL
    price = mt5.symbol_info_tick(symbol).ask if signal == 1 else mt5.symbol_info_tick(symbol).bid
    
    request = {
        "action": action,
        "symbol": symbol,
        "volume": VOLUME,
        "type": type_trade,
        "price": price,
        "sl": sl_price,
        "tp": tp_price,
        "deviation": DEVIATION,
        "magic": MAGIC_NUMBER,
        "comment": "AutoBot",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    
    result = mt5.order_send(request)
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"Failed to send order {symbol}: {result.comment}")
    else:
        print(f"Order executed {symbol}: {result.order}")

def close_positions(symbol):
    positions = mt5.positions_get(symbol=symbol)
    if positions:
        for pos in positions:
            type_trade = mt5.ORDER_TYPE_SELL if pos.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
            price = mt5.symbol_info_tick(symbol).bid if type_trade == mt5.ORDER_TYPE_SELL else mt5.symbol_info_tick(symbol).ask
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": pos.volume,
                "type": type_trade,
                "position": pos.ticket,
                "price": price,
                "deviation": DEVIATION,
                "magic": MAGIC_NUMBER,
                "comment": "Close AutoBot",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            mt5.order_send(request)

def run_bot():
    print("--- Starting MT5 Bot ---")
    
    if not mt5.initialize():
        print("initialize() failed, error code =", mt5.last_error())
        sys.exit()

    all_params = load_params()
    print(f"Loaded params for {len(all_params)} symbols.")

    while True:
        try:
            for symbol, config in all_params.items():
                # 1. Setup
                params = config['params']
                print(params.get('best_timeframe'))
                
                tf_str = config.get('best_timeframe', '1hr')
                mt5_tf = get_mt5_timeframe(tf_str)
                
                # Check mapping
                # MT5 symbols might differ from "EURUSD" -> "EURUSD.m"
                # We assume user symbol matches MT5 symbol for now
                if not mt5.symbol_select(symbol, True):
                    print(f"Symbol {symbol} not found in MT5")
                    continue

                # 2. Fetch Data (1000 candles)
                rates = mt5.copy_rates_from_pos(symbol, mt5_tf, 0, 1000)
                if rates is None or len(rates) == 0:
                    print(f"No data for {symbol}")
                    continue
                
                df = pd.DataFrame(rates)
                df['time'] = pd.to_datetime(df['time'], unit='s')
                df.rename(columns={'tick_volume': 'volume'}, inplace=True)
                
                # 3. Calculate Indicators
                df = prepare_data(df, params)
                
                # 4. Check Signal (Last closed candle [-2] or current [-1]?)
                # Backtest uses closed candles. Let's use [-2] (last COMPLETED candle)
                # But typically 'close' in backtest is the close of the candle at timestamp t.
                # In live, we want to trade as soon as candle closes.
                # Let's check the last completed row.
                row = df.iloc[-2]  
                
                # Current Tick for Risk Calc
                tick = mt5.symbol_info_tick(symbol)
                if not tick: continue
                current_price = tick.ask 
                
                signal = check_signal(row, params)
                
                # 5. Manage Positions
                positions = mt5.positions_get(symbol=symbol)
                current_pos = 0 # 0=None, 1=Buy, -1=Sell
                if positions:
                    if positions[0].type == mt5.ORDER_TYPE_BUY: current_pos = 1
                    elif positions[0].type == mt5.ORDER_TYPE_SELL: current_pos = -1
                
                atr = row.get('atr', 0.001)
                sl_dist = atr * params.get('sl_atr', 1.5)
                tp_dist = atr * params.get('tp_atr', 2.5)

                if current_pos == 0:
                    if signal == 1:
                        sl = current_price - sl_dist
                        tp = current_price + tp_dist
                        print(f"{symbol}: BUY Signal! SL={sl:.5f}, TP={tp:.5f}")
                        execute_trade(symbol, 1, params, sl, tp)
                    elif signal == -1:
                        sl = current_price + sl_dist
                        tp = current_price - tp_dist
                        print(f"{symbol}: SELL Signal! SL={sl:.5f}, TP={tp:.5f}")
                        execute_trade(symbol, -1, params, sl, tp)
                
                elif current_pos == 1 and signal == -1:
                     print(f"{symbol}: FLIP to SELL")
                     close_positions(symbol)
                     execute_trade(symbol, -1, params) # Re-enter short immediately?
                     
                elif current_pos == -1 and signal == 1:
                     print(f"{symbol}: FLIP to BUY")
                     close_positions(symbol)
                     execute_trade(symbol, 1, params)

            print("Sleeping 60s...")
            time.sleep(60)

        except KeyboardInterrupt:
            print("Stopping...")
            mt5.shutdown()
            break
        except Exception as e:
            print(f"Error loop: {e}")
            time.sleep(10)

if __name__ == "__main__":
    run_bot()
