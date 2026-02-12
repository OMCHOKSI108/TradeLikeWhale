import sys
import time
import json
import threading
import pandas as pd
import MetaTrader5 as mt5
from pathlib import Path
from datetime import datetime, timedelta
import os
import logging
from dotenv import load_dotenv

# Path Hack to include src
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
sys.path.insert(0, str(project_root / "src"))

from trading_bot.indicators import add_all_indicators, calculate_rsi, calculate_macd, calculate_bollinger_bands
from server.db_models import load_config, save_config

PARAMS_FILE = project_root / "reports" / "final_model_params.json"
MAGIC = 999888
DEVIATION = 20
VOLUME = 0.01

TF_MAP = {
    "1min": mt5.TIMEFRAME_M1, "5min": mt5.TIMEFRAME_M5, "15min": mt5.TIMEFRAME_M15,
    "30min": mt5.TIMEFRAME_M30, "1hr": mt5.TIMEFRAME_H1, "4hr": mt5.TIMEFRAME_H4, "1day": mt5.TIMEFRAME_D1
}

class MT5Trader:
    def __init__(self):
        self._stop_event = threading.Event()
        self._thread = None
        self.last_error = None
        self.active_trades = []
        self.daily_pnl = 0.0
        self.start_balance = 0.0
        self._symbol_cache = {}
        self._last_trade_time = {}  # Tracks last candle time we traded on per symbol

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        
        load_dotenv()
        
        login = os.getenv("MT5_LOGIN")
        password = os.getenv("MT5_PASSWORD")
        server = os.getenv("MT5_SERVER")
        path = os.getenv("MT5_PATH") # Optional path to terminal.exe

        init_args = {}
        if path: init_args["path"] = path
        if login and password and server:
            init_args["login"] = int(login)
            init_args["password"] = password
            init_args["server"] = server
            
        if not mt5.initialize(**init_args):
            self.last_error = f"MT5 Init Failed: {mt5.last_error()}"
            return

        self._stop_event.clear()
        self.start_balance = mt5.account_info().balance
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        
    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        mt5.shutdown()

    def get_status(self):
        return {
            "running": self._thread.is_alive() if self._thread else False,
            "daily_pnl": self.daily_pnl,
            "active_trades": len(self.active_trades),
            "last_error": self.last_error
        }
        
    def _run_loop(self):
        logging.info("Bot Loop Started")
        
        # Initialize last_trade_time from MT5 History (Restart Persistence)
        if mt5.terminal_info():
            try:
                from_date = datetime.now() - timedelta(hours=24)
                deals = mt5.history_deals_get(from_date, datetime.now())
                if deals:
                    for d in deals:
                        if d.symbol not in self._last_trade_time:
                            self._last_trade_time[d.symbol] = d.time
                        else:
                            # Update if newer
                            if d.time > self._last_trade_time[d.symbol]:
                                self._last_trade_time[d.symbol] = d.time
                    logging.info(f"Loaded history for {len(self._last_trade_time)} symbols to prevent re-entry.")
            except Exception as e:
                logging.error(f"Failed to load history: {e}")
                
        while not self._stop_event.is_set():
            try:
                config = load_config()
                
                # Auto-reconnect if MT5 session lost?
                if not mt5.terminal_info():
                    logging.warning("MT5 terminal info not available. Attempting reconnect...")
                    self.start() # Re-init
                    time.sleep(5)
                    continue

                # Check Daily Loss Limit
                account = mt5.account_info()
                if not account:
                    logging.error("Failed to get account info")
                    time.sleep(5)
                    continue

                current_balance = account.balance
                pnl = current_balance - self.start_balance
                self.daily_pnl = pnl
                
                # Update active strategy name
                self.active_strategy_name = config.active_strategy_name
                
                if pnl < -config.daily_loss_limit:
                    msg = f"Daily Loss Limit Hit: {pnl:.2f} < -{config.daily_loss_limit}"
                    logging.error(msg)
                    self.last_error = msg
                    self._stop_event.set()
                    break

                if not PARAMS_FILE.exists():
                    # Non-fatal, just warn once
                    if not getattr(self, '_params_warned', False):
                        logging.warning("Params file not found, using defaults")
                        self._params_warned = True
                    all_params = {}
                else:
                    with open(PARAMS_FILE) as f:
                        all_params = json.load(f)

                # Active Strategy Dump
                active_strategy_dump = {}

                trades_this_loop = []
                
                # Default Params if not in file
                DEFAULT_PARAMS = {
                    'ema_fast': 50, 'ema_slow': 200, 'rsi_period': 14, 
                    'bb_period': 20, 'bb_std': 2.0, 'rsi_lower': 30, 'rsi_upper': 70,
                    'sl_atr': 1.5, 'tp_atr': 2.0
                }

                for symbol in config.symbols_enabled:
                    # 1. Base Params (Optimized or Default)
                    if symbol in all_params:
                         p = all_params[symbol].get('params', DEFAULT_PARAMS).copy()
                         tf_str = all_params[symbol].get('best_timeframe', '1hr')
                    else:
                         p = DEFAULT_PARAMS.copy()
                         tf_str = '1hr'

                    # Auto-correct Symbol Suffix
                    final_symbol = symbol
                    if symbol in self._symbol_cache:
                        final_symbol = self._symbol_cache[symbol]
                    else:
                        # Try exact match first
                        info = mt5.symbol_info(symbol)
                        
                        if not info or info.trade_mode == mt5.SYMBOL_TRADE_MODE_DISABLED:
                            # Try to find a matching tradable symbol
                            common_suffixes = ["#", "m", "+", ".pro", "_i", "c"]
                            found_alt = False
                            for suffix in common_suffixes:
                                alt = f"{symbol}{suffix}"
                                alt_info = mt5.symbol_info(alt)
                                if alt_info and alt_info.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL:
                                    logging.info(f"Auto-corrected symbol {symbol} -> {alt}")
                                    final_symbol = alt
                                    found_alt = True
                                    break
                            
                            if not found_alt and (not info or info.trade_mode == mt5.SYMBOL_TRADE_MODE_DISABLED):
                                 logging.warning(f"Symbol {symbol} is not tradable and no alternative found.")
                                 continue
                        
                        self._symbol_cache[symbol] = final_symbol
                    
                    # Use the corrected symbol from here on
                    symbol = final_symbol

                    # 2. Override with Frontend Config
                    if config.strategy_params:
                        # Convert float-like strings if needed, though Pydantic handles types mostly
                        p.update(config.strategy_params)
                        
                        # Override Timeframe if set
                        if 'timeframe' in config.strategy_params:
                            tf_str = config.strategy_params['timeframe']
                    
                    # Log effective params for this symbol
                    active_strategy_dump[symbol] = p

                    try:
                        mt5_tf = TF_MAP.get(tf_str, mt5.TIMEFRAME_H1)
                        
                        if not mt5.symbol_select(symbol, True):
                            logging.warning(f"Failed to select symbol {symbol}")
                            continue

                        rates = mt5.copy_rates_from_pos(symbol, mt5_tf, 0, 1000)
                        if rates is None or len(rates) == 0: 
                            continue
                        
                        df = pd.DataFrame(rates)
                        df['time'] = pd.to_datetime(df['time'], unit='s')
                        df.rename(columns={'tick_volume': 'volume'}, inplace=True)
                        
                        # Logic reuse
                        df = self._prepare_data(df, p)
                        # Ensure we have data
                        if len(df) < 2: continue
                        
                        # Get analyze bar (closed bar)
                        row = df.iloc[-2]
                        current_bar_time = row['time']
                        
                        # CHECK: Have we already traded on this bar?
                        last_t = self._last_trade_time.get(symbol)
                        if last_t == current_bar_time:
                            # Skip signal check if we already handled this bar
                            pass
                        else:
                             signal = self._check_signal(row, p)
                             
                             # Positions logic moved inside to optimize api calls
                             # Positions
                             positions = mt5.positions_get(symbol=symbol)
                             pos_type = 0
                             if positions:
                                 pos_type = 1 if positions[0].type == mt5.ORDER_TYPE_BUY else -1
                                 trades_this_loop.append({
                                     "symbol": symbol, "type": "BUY" if pos_type==1 else "SELL", 
                                     "profit": positions[0].profit
                                 })
                             
                             # Execute
                             atr = row.get('atr', 0.001)
                             tick = mt5.symbol_info_tick(symbol)
                             if tick:
                                 price = tick.ask
                                 sl_dist = atr * p.get('sl_atr', 1.5)
                                 tp_dist = atr * p.get('tp_atr', 2.0)
                                 
                                 executed = False
                                 if pos_type == 0 and signal != 0:
                                     type_t = mt5.ORDER_TYPE_BUY if signal == 1 else mt5.ORDER_TYPE_SELL
                                     sl = price - sl_dist if signal == 1 else price + sl_dist
                                     tp = price + tp_dist if signal == 1 else price - tp_dist
                                     if self._send_order(symbol, type_t, sl, tp, self.active_strategy_name):
                                         executed = True
                                         
                                 elif pos_type == 1 and signal == -1:
                                     self._close_pos(symbol, positions[0])
                                     self._send_order(symbol, mt5.ORDER_TYPE_SELL, price+sl_dist, price-tp_dist, self.active_strategy_name)
                                     executed = True
                                     
                                 elif pos_type == -1 and signal == 1:
                                     self._close_pos(symbol, positions[0])
                                     self._send_order(symbol, mt5.ORDER_TYPE_BUY, price-sl_dist, price+tp_dist, self.active_strategy_name)
                                     executed = True
                                 
                                 if executed:
                                     self._last_trade_time[symbol] = current_bar_time
                            
                    except Exception as e:
                        logging.error(f"Error processing {symbol}: {e}")
                        
                self.active_trades = trades_this_loop
                
                # Save Active Params for User Inspection
                try:
                    with open("active_strategy.json", "w") as f:
                        json.dump(active_strategy_dump, f, indent=4)
                except: pass

                # Check for stop signal more frequently
                if self._stop_event.is_set(): break
                
                time.sleep(1) # 1s loop for fast reaction

            except Exception as e:
                self.last_error = str(e)
                logging.error(f"Loop Crash: {e}")
                time.sleep(5)

    def _prepare_data(self, df, params):
        df = df.copy()
        
        # 1. EMAs
        ema_f = int(params.get('ema_fast', 50))
        ema_s = int(params.get('ema_slow', 200))
        df['ema_fast_opt'] = df['close'].ewm(span=ema_f, adjust=False).mean()
        df['ema_slow_opt'] = df['close'].ewm(span=ema_s, adjust=False).mean()
        
        # 2. RSI
        rsi_p = int(params.get('rsi_period', 14))
        df['rsi_opt'] = calculate_rsi(df, rsi_p)
        
        # 3. MACD
        m_f = int(params.get('macd_fast', 12))
        m_s = int(params.get('macd_slow', 26))
        m_sign = int(params.get('macd_sig', 9))
        df['macd_opt'], df['macd_signal_opt'], _ = calculate_macd(df, m_f, m_s, m_sign)
        
        # 4. Bollinger Bands
        bb_p = int(params.get('bb_period', 20))
        bb_std = float(params.get('bb_std', 2.0))
        df['bb_upper_opt'], _, df['bb_lower_opt'] = calculate_bollinger_bands(df, bb_p, bb_std)
        
        # 5. Full Indicators (ADX, Stoch, Momentum, Volume)
        df = add_all_indicators(df)
        
        return df

    def _check_signal(self, row, params):
        # Full Ensemble Logic
        w_trend = params.get('w_trend', 1.0)
        w_rsi   = params.get('w_rsi', 1.0)
        w_stoch = params.get('w_stoch', 1.0)
        w_macd  = params.get('w_macd', 1.0)
        w_bb    = params.get('w_bb', 1.0)
        w_mom   = params.get('w_momentum', 0.0)
        w_vol   = params.get('w_volume', 0.0)

        # ADX Filter
        adx_val = row.get('adx', 0)
        if adx_val < params.get('adx_threshold', 25):
            return 0 # Weak trend, no trade

        # 1. Trend
        sig_trend = 0
        if row['ema_fast_opt'] > row['ema_slow_opt'] and row['close'] > row['ema_fast_opt']: sig_trend = 1
        elif row['ema_fast_opt'] < row['ema_slow_opt'] and row['close'] < row['ema_fast_opt']: sig_trend = -1

        # 2. RSI
        sig_rsi = 0
        if row['rsi_opt'] < params.get('rsi_lower', 30): sig_rsi = 1
        elif row['rsi_opt'] > params.get('rsi_upper', 70): sig_rsi = -1

        # 3. Stoch
        sig_stoch = 0
        stoch_k = row.get('stoch_k', 50)
        if stoch_k < params.get('stoch_lower', 20): sig_stoch = 1
        elif stoch_k > params.get('stoch_upper', 80): sig_stoch = -1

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
        mom = row.get('momentum', 0)
        if mom > params.get('momentum_threshold', 0): sig_mom = 1
        elif mom < -params.get('momentum_threshold', 0): sig_mom = -1
        
        # 7. Volume
        sig_vol = 0
        if row.get('volume_ratio', 1.0) > params.get('volume_threshold', 1.2):
            sig_vol = 1

        score = (sig_trend * w_trend) + (sig_rsi * w_rsi) + (sig_stoch * w_stoch) + \
                (sig_macd * w_macd) + (sig_bb * w_bb) + (sig_mom * w_mom) + (sig_vol * w_vol)

        thresh = params.get('signal_threshold', 0.5)
        if score > thresh: return 1
        if score < -thresh: return -1
        return 0

    def _normalize_price(self, symbol, price):
        """Round price to symbol's tick size/digits"""
        if not price: return 0.0
        symbol_info = mt5.symbol_info(symbol)
        if not symbol_info: return price
        return round(price, symbol_info.digits)

    def _normalize_volume(self, symbol, vol):
        """Normalize volume to symbol's limits"""
        info = mt5.symbol_info(symbol)
        if not info: return vol
        
        # 1. Clamp to Min/Max
        vol = max(vol, info.volume_min)
        vol = min(vol, info.volume_max)
        
        # 2. Round to Step
        if info.volume_step > 0:
            vol = round(vol / info.volume_step) * info.volume_step
            
        # 3. Floating point fix
        vol = float(f"{vol:.{info.digits}f}") # Usually volume decimals is less than price digits, but safe enough
        # Actually volume precision is usually 2 or 8, let's use a safe generic round
        vol = round(vol, 2)
        
        return vol

    def _send_order(self, symbol, type_t, sl, tp, strategy_name=None):
        # 0. Check Algo Trading Enabled
        terminal = mt5.terminal_info()
        if not terminal.trade_allowed:
            logging.error(f"❌ Algo Trading is DISABLED in MT5 Terminal! Please enable 'Algo Trading' button.")
            return None

        # 1. Check Symbol Properties
        info = mt5.symbol_info(symbol)
        if not info:
            logging.error(f"Symbol {symbol} not found")
            return None
            
        if info.trade_mode == mt5.SYMBOL_TRADE_MODE_DISABLED:
            logging.error(f"❌ Trading is disabled for {symbol} (Trade Mode: DISABLED)")
            return None
            
        tick = mt5.symbol_info_tick(symbol)
        if not tick: return None
        
        price = tick.ask if type_t == mt5.ORDER_TYPE_BUY else tick.bid
        
        # --- CRITICAL SAFETY CHECK: Mandatory SL/TP ---
        if not sl or not tp or sl <= 0 or tp <= 0:
            logging.error(f"❌ SAFETY VIOLATION: Order REJECTED for {symbol}. Missing SL or TP! SL: {sl}, TP: {tp}")
            return None

        # Verify SL/TP Direction
        if type_t == mt5.ORDER_TYPE_BUY:
            if sl >= price:
                logging.error(f"❌ SAFETY VIOLATION: Buy Order REJECTED. SL ({sl}) must be below Price ({price})")
                return None
            if tp <= price:
                logging.error(f"❌ SAFETY VIOLATION: Buy Order REJECTED. TP ({tp}) must be above Price ({price})")
                return None
        elif type_t == mt5.ORDER_TYPE_SELL:
            if sl <= price:
                logging.error(f"❌ SAFETY VIOLATION: Sell Order REJECTED. SL ({sl}) must be above Price ({price})")
                return None
            if tp >= price:
                logging.error(f"❌ SAFETY VIOLATION: Sell Order REJECTED. TP ({tp}) must be below Price ({price})")
                return None
        # --- End Safety Check ---
        
        # 2. Validate/Adjust Stops (Fix 10016)
        # Minimum distance in points
        min_dist_points = info.trade_stops_level
        point_value = info.point
        min_dist_price = min_dist_points * point_value
        
        # Current distance
        sl_dist = abs(price - sl)
        tp_dist = abs(price - tp)
        
        # Adjust if too close
        if sl_dist < min_dist_price:
            new_sl_dist = min_dist_price + (2 * point_value) # Add buffer
            if type_t == mt5.ORDER_TYPE_BUY:
                sl = price - new_sl_dist
            else:
                sl = price + new_sl_dist
                
        if tp_dist < min_dist_price:
            new_tp_dist = min_dist_price + (2 * point_value) # Add buffer
            if type_t == mt5.ORDER_TYPE_BUY:
                tp = price + new_tp_dist
            else:
                tp = price - new_tp_dist

        # Normalize
        price = self._normalize_price(symbol, price)
        sl = self._normalize_price(symbol, sl)
        tp = self._normalize_price(symbol, tp)
        volume = self._normalize_volume(symbol, VOLUME)
        
        comment = "FastAPI Bot"
        if strategy_name:
            comment = f"{strategy_name}"
        
        req = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": type_t,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": DEVIATION,
            "magic": MAGIC,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        res = mt5.order_send(req)
        if res.retcode != mt5.TRADE_RETCODE_DONE:
            logging.error(f"Order ERROR {symbol}: {res.comment} ({res.retcode}) Vol:{volume} SL:{sl} TP:{tp}")
        else:
            logging.info(f"Order SUCCESS {symbol}: {res.order} Price:{res.price}")
        return res

    def get_all_symbols(self):
        """Fetch all tradable symbols from MT5."""
        if not mt5.terminal_info():
            return []
        
        symbols = mt5.symbols_get()
        if not symbols: return []
        
        tradable = []
        for s in symbols:
            # Check basic requirements (Must be fully tradable)
            if s.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL:
                tradable.append(s.name)
        return sorted(tradable)

    def _close_pos(self, symbol, position):
        type_t = mt5.ORDER_TYPE_SELL if position.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
        # Ensure we get a valid tick
        tick = mt5.symbol_info_tick(symbol)
        if not tick:
            logging.error(f"Close Failed {symbol}: No Tick Data")
            return None

        price = tick.bid if type_t == mt5.ORDER_TYPE_SELL else tick.ask
        price = self._normalize_price(symbol, price)
        
        req = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": position.volume,
            "type": type_t,
            "position": position.ticket,
            "price": price,
            "magic": MAGIC,
            "type_filling": mt5.ORDER_FILLING_IOC, 
        }
        res = mt5.order_send(req)
        if res.retcode != mt5.TRADE_RETCODE_DONE:
            logging.error(f"Close ERROR {symbol}: {res.comment} ({res.retcode})")
        else:
            logging.info(f"Close SUCCESS {symbol}: {res.order} Price:{res.price}")
        return res

    def close_trade_by_ticket(self, ticket: int):
        # 1. Get position
        positions = mt5.positions_get(ticket=ticket)
        if not positions:
            return False, "Position not found"
        
        pos = positions[0]
        # 2. Close it
        res = self._close_pos(pos.symbol, pos)
        if res.retcode == mt5.TRADE_RETCODE_DONE:
            return True, "Closed"
        else:
            return False, f"Error: {res.comment}"

trader = MT5Trader()
