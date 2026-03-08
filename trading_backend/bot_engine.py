import math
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

current_file = Path(__file__).resolve()
project_root = current_file.parents[1]

from trading_backend.core.indicators import add_all_indicators, calculate_rsi, calculate_macd, calculate_bollinger_bands
from trading_backend.core.strategy import EnsembleStrategy
from trading_backend.db_models import load_config, save_config, sync_trade_db

PARAMS_FILE = project_root / "reports" / "startegy.json"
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
        self._last_trade_time = {}  # Tracks last candle epoch seconds we traded on per symbol
        self._startup_skip_bar = {}  # Tracks first seen closed bar per symbol after start; prevents instant entries
        self._last_decision_log_bar = {}  # Tracks last closed bar epoch we logged per symbol (diagnostics)
        self._last_processed_bar = {}  # Tracks last fully processed closed bar per symbol

    def start(self):
        if self._thread and self._thread.is_alive():
            return

        if mt5 is None:
            self.last_error = "MetaTrader5 package is not available in this environment"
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
        if mt5 is not None:
            mt5.shutdown()

    def get_status(self):
        return {
            "running": self._thread.is_alive() if self._thread else False,
            "daily_pnl": self.daily_pnl,
            "active_trades": len(self.active_trades),
            "last_error": self.last_error
        }
        
    def _reconnect_mt5(self):
        logging.warning("🔄 Attempting MT5 Reconnect...")
        try:
            mt5.shutdown()
            time.sleep(1)
            if not get_mt5_connection():
                logging.error("❌ Reconnect Failed.")
                return False
            logging.info("✅ MT5 Reconnected Successfully.")
            return True
        except Exception as e:
            logging.error(f"Reconnect Error: {e}")
            return False

    @staticmethod
    def _lookup_open_deal(close_deal):
        """Look up the opening deal for a closing deal using position_id.
        Returns dict with open_price, open_time, sl, tp, commission, swap or empty dict."""
        try:
            pos_id = close_deal.position_id
            if not pos_id:
                return {}
            # Search a wide window to find the opening deal
            from_date = datetime.now() - timedelta(days=90)
            all_deals = mt5.history_deals_get(from_date, datetime.now() + timedelta(seconds=30))
            if not all_deals:
                return {}

            open_info = {}
            total_commission = 0.0
            total_swap = 0.0

            for deal in all_deals:
                if deal.position_id == pos_id:
                    total_commission += deal.commission or 0.0
                    total_swap += deal.swap or 0.0
                    if deal.entry == mt5.DEAL_ENTRY_IN:
                        open_info["open_price"] = deal.price
                        open_info["open_time"] = datetime.fromtimestamp(deal.time)

            # Also try to get SL/TP from the position's associated order
            orders = mt5.history_orders_get(from_date, datetime.now() + timedelta(seconds=30))
            if orders:
                for o in orders:
                    if o.position_id == pos_id:
                        if o.sl and o.sl > 0:
                            open_info["sl"] = o.sl
                        if o.tp and o.tp > 0:
                            open_info["tp"] = o.tp

            open_info["commission"] = total_commission
            open_info["swap"] = total_swap
            return open_info
        except Exception as e:
            logging.debug(f"_lookup_open_deal error: {e}")
            return {}

    def _run_loop(self):
        logging.info("Bot Loop Started")

        if mt5 is None:
            self.last_error = "MetaTrader5 package is not available in this environment"
            logging.error(self.last_error)
            return
        
        # Initialize last_trade_time from MT5 History (Restart Persistence)
        if mt5.terminal_info():
            try:
                from_date = datetime.now() - timedelta(hours=24)
                deals = mt5.history_deals_get(from_date, datetime.now())
                if deals:
                    for d in deals:
                        if d.symbol not in self._last_trade_time:
                            self._last_trade_time[d.symbol] = int(d.time)
                        else:
                            # Update if newer
                            if int(d.time) > int(self._last_trade_time[d.symbol]):
                                self._last_trade_time[d.symbol] = int(d.time)

                        # --- STARTUP SYNC (Backfill missed trades) ---
                        # Only sync trades placed by OUR bot (magic == MAGIC)
                        if d.entry in [mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_OUT_BY] and d.magic == MAGIC:
                            type_str = "BUY" if d.type == mt5.ORDER_TYPE_SELL else "SELL" # Original Direction
                            # Look up the opening deal for full trade details
                            open_info = self._lookup_open_deal(d)
                            sync_trade_db(
                                ticket=d.ticket, 
                                symbol=d.symbol, 
                                type_t=type_str, 
                                price=d.price, 
                                profit=d.profit, 
                                time_t=datetime.fromtimestamp(d.time), 
                                strategy="StartupSync",
                                volume=d.volume,
                                comment=d.comment,
                                open_price=open_info.get("open_price"),
                                open_time=open_info.get("open_time"),
                                sl=open_info.get("sl"),
                                tp=open_info.get("tp"),
                                commission=open_info.get("commission", 0.0),
                                swap=open_info.get("swap", 0.0)
                            )
                        # ---------------------------------------------

                    logging.info(f"Loaded history for {len(self._last_trade_time)} symbols to prevent re-entry.")
            except Exception as e:
                logging.error(f"Failed to load history: {e}")
                
        while not self._stop_event.is_set():
            try:
                config = load_config()

                # If user stopped bot from dashboard, don't evaluate signals / place orders.
                if not getattr(config, "is_running", False):
                    logging.warning("Bot is stopped via dashboard (is_running=False). Skipping signal evaluation.")
                    time.sleep(1)
                    continue
                
                # Auto-reconnect if MT5 session lost
                if not mt5.terminal_info():
                    logging.warning("MT5 terminal info lost. Reconnecting...")
                    self._reconnect_mt5()
                    time.sleep(5)
                    continue
                
                # --- TIME FILTER (Rollover Protection) ---
                # Avoid trading during high-spread hours (typically 23:00 - 00:00 Server Time)
                # Configurable via environment variables
                disable_rollover = os.getenv("DISABLE_ROLLOVER", "false").lower() in {"1", "true", "yes"}
                
                if not disable_rollover:
                    rollover_start_hour = int(os.getenv("ROLLOVER_START_HOUR", "23"))
                    rollover_start_min = int(os.getenv("ROLLOVER_START_MIN", "55"))
                    rollover_end_hour = int(os.getenv("ROLLOVER_END_HOUR", "0"))
                    rollover_end_min = int(os.getenv("ROLLOVER_END_MIN", "5"))
                    
                    srv_time = mt5.symbol_info_tick("EURUSD").time if mt5.symbol_info_tick("EURUSD") else time.time()
                    srv_dt = datetime.fromtimestamp(srv_time)
                    
                    # Check if in rollover window
                    in_rollover = False
                    if srv_dt.hour == rollover_start_hour and srv_dt.minute >= rollover_start_min:
                        in_rollover = True
                    elif srv_dt.hour == rollover_end_hour and srv_dt.minute <= rollover_end_min:
                        in_rollover = True
                    elif rollover_start_hour > rollover_end_hour:  # Cross-midnight case
                        if srv_dt.hour > rollover_start_hour or srv_dt.hour < rollover_end_hour:
                            in_rollover = True
                        elif srv_dt.hour == rollover_start_hour and srv_dt.minute >= rollover_start_min:
                            in_rollover = True
                        elif srv_dt.hour == rollover_end_hour and srv_dt.minute <= rollover_end_min:
                            in_rollover = True
                    
                    if in_rollover:
                         logging.debug(f"Skipping Rollover Window ({rollover_start_hour:02d}:{rollover_start_min:02d}-{rollover_end_hour:02d}:{rollover_end_min:02d})")
                         time.sleep(60)
                         continue
                else:
                    logging.debug("Rollover protection disabled via DISABLE_ROLLOVER=true")
                # -----------------------------------------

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
                
                if config.daily_sl_enabled and pnl < -config.daily_loss_limit:
                    msg = f"Daily Loss Limit Hit: {pnl:.2f} < -{config.daily_loss_limit}"
                    logging.error(msg)
                    self.last_error = msg
                    self._stop_event.set()
                    break

                # Strategy File Selection
                # Use 'startegy.json' (multi-symbol) if available, else fallback
                MULTI_STRAT_FILE = project_root / "reports" / "startegy.json"
                
                if not MULTI_STRAT_FILE.exists() and not PARAMS_FILE.exists():
                    # Non-fatal, just warn once
                    if not getattr(self, '_params_warned', False):
                        logging.warning("No strategy params found (startegy.json/final_model_params.json), using defaults")
                        self._params_warned = True
                    all_params = {}
                else:
                    # Prefer multi-symbol file
                    target_file = MULTI_STRAT_FILE if MULTI_STRAT_FILE.exists() else PARAMS_FILE
                    try:
                        with open(target_file) as f:
                            all_params = json.load(f)
                    except Exception as e:
                        logging.error(f"Failed to load params {target_file}: {e}")
                        all_params = {}

                # Active Strategy Dump
                active_strategy_dump = {}

                trades_this_loop = []
                
                # Default Params
                DEFAULT_PARAMS = {
                    'ema_fast': 50, 'ema_slow': 200, 'rsi_period': 14, 
                    'bb_period': 20, 'bb_std': 2.0, 'rsi_lower': 30, 'rsi_upper': 70,
                    'sl_atr': 1.5, 'tp_atr': 2.0
                }

                for symbol in config.symbols_enabled:
                    original_symbol = symbol
                    # 1. Base Params (Default)
                    p = DEFAULT_PARAMS.copy()
                    tf_str = '1hr'

                    # 2. Optimized Params (Per Symbol from JSON)
                    # Logic: Check exact match -> Check suffix match
                    params_key = None
                    
                    # Direct match
                    if symbol in all_params:
                        params_key = symbol
                    # Check if JSON has base symbol (EURUSD) matching current (EURUSD#)
                    elif not params_key:
                        # Strip suffix from current symbol
                        base_sym = symbol.replace('#', '').replace('.m', '').replace('c', '') 
                        if base_sym in all_params:
                             params_key = base_sym
                    
                    if params_key:
                        entry = all_params[params_key]
                        # Handle both file formats:
                        # A) Multi-symbol: {"EURUSD": {"params": {...}, "best_timeframe": "..."}}
                        # B) Single flat: {"ema_fast": 10, ...} (Old format)
                        
                        if "params" in entry:
                             p.update(entry["params"])
                             tf_str = entry.get("best_timeframe", "1hr")
                        else:
                             # Backward compat for single-symbol file being used generally
                             p.update(entry)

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

                    # 3. Global/Symbol Overrides from Dashboard (DB)
                    if config.strategy_params:
                        # A. Apply Global Overrides (keys that are not symbols and values that are not dicts)
                        for k, v in config.strategy_params.items():
                            if k not in config.symbols_enabled and not isinstance(v, dict):
                                p[k] = v
                        
                        # B. Apply Symbol-Specific Overrides (if key matches symbol)
                        # Check original symbol or corrected symbol? Check both.
                        if symbol in config.strategy_params and isinstance(config.strategy_params[symbol], dict):
                            p.update(config.strategy_params[symbol])
                        
                        # Override Timeframe if set globally
                        if 'timeframe' in config.strategy_params and not isinstance(config.strategy_params['timeframe'], dict):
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
                        strategy_instance = EnsembleStrategy(config=p)
                        df = strategy_instance.prepare_data(df)
                        # Ensure we have data
                        # Need at least 2 bars to get a fully closed bar
                        if len(df) < 3: continue

                        # Use the last fully closed bar, never the forming one
                        closed_bar = df.iloc[-2]
                        current_bar_time = closed_bar['time']
                        bar_epoch = int(pd.Timestamp(current_bar_time).timestamp())

                        # Stale candle guard
                        tick = mt5.symbol_info_tick(symbol)
                        if not tick:
                            continue
                        timeframe_seconds = {
                            "1min": 60,
                            "5min": 300,
                            "15min": 900,
                            "30min": 1800,
                            "1hr": 3600,
                            "4hr": 14400,
                            "1day": 86400,
                        }.get(tf_str, 3600)
                        current_server_time = tick.time
                        if abs(current_server_time - bar_epoch) > timeframe_seconds * 2:
                            logging.warning(
                                f"STALE_BAR_SKIP symbol={symbol} tf={tf_str} bar_epoch={bar_epoch} server_time={current_server_time}"
                            )
                            continue

                        # New bar gating: skip if already processed
                        if bar_epoch <= self._last_processed_bar.get(symbol, 0):
                            continue

                        # Live signal detection: Only trade on NEW bars after startup
                        if symbol not in self._startup_skip_bar:
                            self._startup_skip_bar[symbol] = bar_epoch
                            logging.info(f"LIVE_MODE symbol={symbol} tf={tf_str} bar={current_bar_time} - Starting live monitoring")
                            continue

                        # Only process if we have a NEW bar (different from startup bar)
                        if self._startup_skip_bar.get(symbol) == bar_epoch:
                            continue

                        # Have we already traded on this bar?
                        last_t = self._last_trade_time.get(symbol)
                        if last_t == bar_epoch:
                            if self._last_decision_log_bar.get(symbol) != bar_epoch:
                                self._last_decision_log_bar[symbol] = bar_epoch
                                logging.info(
                                    f"DIAG symbol={symbol} tf={tf_str} bar={current_bar_time} "
                                    f"skip=already_traded_on_bar last_trade_bar={last_t} lot={getattr(config, 'lot_size', None)}"
                                )
                            continue

                        # Positions
                        positions = mt5.positions_get(symbol=symbol)
                        pos_type = 0
                        if positions:
                            pos_type = 1 if positions[0].type == mt5.ORDER_TYPE_BUY else -1
                            trades_this_loop.append({
                                "symbol": symbol,
                                "type": "BUY" if pos_type == 1 else "SELL",
                                "profit": positions[0].profit
                            })

                        # Strategy decision for this closed candle
                        decision, score = strategy_instance.generate_signal(closed_bar)
                        signal = 1 if decision == "BUY" else (-1 if decision == "SELL" else 0)

                        # Debug: Log signal generation
                        logging.info(f"SIGNAL_GENERATED symbol={symbol} tf={tf_str} bar={current_bar_time} decision={decision} score={score} signal={signal}")

                        # Diagnostics: once per closed bar per symbol
                        if self._last_decision_log_bar.get(symbol) != bar_epoch:
                            self._last_decision_log_bar[symbol] = bar_epoch
                            sig_thr = p.get('signal_threshold', None)
                            adx_thr = p.get('adx_threshold', None)
                            adx_val = row.get('adx', None)
                            atr_val = row.get('atr', None)
                            try:
                                score_s = f"{float(score):.4f}" if score is not None else "None"
                            except Exception:
                                score_s = str(score)
                            logging.info(
                                f"DIAG symbol={symbol} tf={tf_str} bar={current_bar_time} "
                                f"decision={decision} score={score_s} thr={sig_thr} "
                                f"adx={adx_val} adx_thr={adx_thr} pos_type={pos_type} "
                                f"atr={atr_val} sl_atr={p.get('sl_atr', None)} tp_atr={p.get('tp_atr', None)} "
                                f"lot={getattr(config, 'lot_size', None)}"
                            )

                        atr = closed_bar.get('atr', 0.001)
                        if tick:
                            price = tick.ask if signal == 1 else tick.bid
                            sl_dist = atr * p.get('sl_atr', 1.5)
                            tp_dist = atr * p.get('tp_atr', 2.0)

                            executed = False
                            if pos_type == 0 and signal != 0:
                                logging.info(f"TRADE_ATTEMPT symbol={symbol} signal={signal} pos_type={pos_type} - No position, opening new trade")
                                type_t = mt5.ORDER_TYPE_BUY if signal == 1 else mt5.ORDER_TYPE_SELL
                                sl = price - sl_dist if signal == 1 else price + sl_dist
                                tp = price + tp_dist if signal == 1 else price - tp_dist
                                success = self._send_order(symbol, type_t, sl, tp, self.active_strategy_name, volume=config.lot_size)
                                if success:
                                    executed = True
                                    logging.info(f"TRADE_EXECUTED symbol={symbol} type={type_t} sl={sl} tp={tp} volume={config.lot_size}")

                            elif pos_type == 1 and signal == -1:
                                logging.info(f"TRADE_ATTEMPT symbol={symbol} signal={signal} pos_type={pos_type} - Reversing LONG to SHORT")
                                self._close_pos(symbol, positions[0])
                                success = self._send_order(
                                    symbol,
                                    mt5.ORDER_TYPE_SELL,
                                    price + sl_dist,
                                    price - tp_dist,
                                    self.active_strategy_name,
                                    volume=config.lot_size
                                )
                                if success:
                                    executed = True

                            elif pos_type == -1 and signal == 1:
                                logging.info(f"TRADE_ATTEMPT symbol={symbol} signal={signal} pos_type={pos_type} - Reversing SHORT to LONG")
                                self._close_pos(symbol, positions[0])
                                success = self._send_order(
                                    symbol,
                                    mt5.ORDER_TYPE_BUY,
                                    price - sl_dist,
                                    price + tp_dist,
                                    self.active_strategy_name,
                                    volume=config.lot_size
                                )
                                if success:
                                    executed = True
                            else:
                                logging.info(f"NO_TRADE symbol={symbol} signal={signal} pos_type={pos_type} - No action needed")

                            if executed:
                                self._last_trade_time[symbol] = bar_epoch
                                self._last_processed_bar[symbol] = bar_epoch
                            
                    except Exception as e:
                        logging.error(f"Error processing {symbol}: {e}")
                        
                self.active_trades = trades_this_loop
                
                # Save Active Params for User Inspection
                try:
                    with open("active_strategy.json", "w") as f:
                        json.dump(active_strategy_dump, f, indent=4)
                except: pass

                # --- SYNC TRADE HISTORY (Robust Catch-All) ---
                # Check for closed deals (SL/TP/Manual/Bot)
                try:
                    # Sync window: last 10 mins (overlaps are handled by DB unique constraint)
                    from_time = datetime.now() - timedelta(minutes=10)
                    to_time = datetime.now() + timedelta(seconds=10) # Future buffer
                    
                    deals = mt5.history_deals_get(from_time, to_time)
                    if deals:
                        for d in deals:
                            # We want closing deals placed by OUR bot only (magic == MAGIC)
                            if d.entry in [mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_OUT_BY] and d.magic == MAGIC:
                                # Get active strategy logic is harder here since deal is historic.
                                # But we can check if we have a strategy mapped to this symbol in cache or config.
                                # Or just use 'active_strategy_name' current value as best guess, 
                                # OR finding the opening deal... too complex for now.
                                # Fallback: Use current active strategy or "Manual/SL"
                                
                                # Import 'sync_trade_db' is already at top
                                
                                # Map Deal Type to Direction
                                # Exit deal type: 
                                # If Deal Type is BUY (0), it closed a SELL.
                                # If Deal Type is SELL (1), it closed a BUY.
                                type_str = "BUY" if d.type == mt5.ORDER_TYPE_BUY else "SELL"
                                # Note: This is the direction of the CLOSING deal.
                                
                                # For the User UI, we usually show the ORIGINAL direction.
                                # Closing a BUY position requires a SELL deal.
                                # So if d.type == SELL, the trade was a BUY.
                                trade_type = "BUY" if d.type == mt5.ORDER_TYPE_SELL else "SELL"

                                # Look up the opening deal for full trade details
                                open_info = self._lookup_open_deal(d)
                                sync_trade_db(
                                    ticket=d.ticket, 
                                    symbol=d.symbol, 
                                    type_t=trade_type, 
                                    price=d.price, 
                                    profit=d.profit, 
                                    time_t=datetime.fromtimestamp(d.time), 
                                    strategy=self.active_strategy_name or "Unknown",
                                    volume=d.volume,
                                    comment=d.comment,
                                    open_price=open_info.get("open_price"),
                                    open_time=open_info.get("open_time"),
                                    sl=open_info.get("sl"),
                                    tp=open_info.get("tp"),
                                    commission=open_info.get("commission", 0.0),
                                    swap=open_info.get("swap", 0.0)
                                )
                except Exception as e:
                    logging.error(f"History Sync Error: {e}")
                # ---------------------------------------------

                # Check for stop signal more frequently
                if self._stop_event.is_set(): break
                
                time.sleep(1) # 1s loop for fast reaction

            except Exception as e:
                self.last_error = str(e)
                logging.error(f"Loop Crash: {e}")
                time.sleep(5)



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

    def _calculate_position_size(self, symbol, order_type, entry_price, sl_price, risk_percent):

        CAPS = {
            "BTCUSD": 0.01,
            "EURUSD": 0.01,
            "GBPUSD": 0.01,
            "AUDUSD": 0.01,
            "USDJPY": 0.03,
            "ETHUSD": 0.03,
        }

        account = mt5.account_info()
        if not account:
            logging.error("Failed to fetch account info for sizing")
            return None
        equity = account.equity

        risk_amount = equity * (risk_percent / 100)

        calc = mt5.order_calc_profit(
            order_type,
            symbol,
            1.0,
            entry_price,
            sl_price
        )
        if calc is None:
            return None
        loss_per_lot = abs(calc)

        if loss_per_lot <= 0:
            return None

        raw_lot = risk_amount / loss_per_lot

        info = mt5.symbol_info(symbol)
        if not info:
            return None
        step = info.volume_step
        min_lot = info.volume_min
        max_lot = info.volume_max

        lot = math.floor(raw_lot / step) * step
        cap = CAPS.get(symbol, max_lot)
        lot = min(lot, cap)
        lot = min(lot, max_lot)

        if lot < min_lot:
            return None

        lot = round(lot, 8)

        logging.info(
            f"SIZE_CALC symbol={symbol} equity={equity} "
            f"risk_amt={risk_amount} loss_per_lot={loss_per_lot} lot={lot}"
        )

        return lot

    def _send_order(self, symbol, type_t, sl, tp, strategy_name=None, volume=0.01):
        terminal = mt5.terminal_info()
        if not terminal.trade_allowed:
            logging.error("❌ Algo Trading is DISABLED in MT5 Terminal! Please enable 'Algo Trading' button.")
            return False

        info = mt5.symbol_info(symbol)
        if not info:
            logging.error(f"Symbol {symbol} not found")
            return False
        if info.trade_mode == mt5.SYMBOL_TRADE_MODE_DISABLED:
            logging.error(f"❌ Trading is disabled for {symbol} (Trade Mode: DISABLED)")
            return False

        tick = mt5.symbol_info_tick(symbol)
        if not tick:
            return False

        price = tick.ask if type_t == mt5.ORDER_TYPE_BUY else tick.bid

        if not sl or not tp or sl <= 0 or tp <= 0:
            logging.error(f"❌ SAFETY VIOLATION: Order REJECTED for {symbol}. Missing SL or TP! SL: {sl}, TP: {tp}")
            return False

        if type_t == mt5.ORDER_TYPE_BUY:
            if sl >= price:
                logging.error(f"❌ SAFETY VIOLATION: Buy Order REJECTED. SL ({sl}) must be below Price ({price})")
                return False
            if tp <= price:
                logging.error(f"❌ SAFETY VIOLATION: Buy Order REJECTED. TP ({tp}) must be above Price ({price})")
                return False
        elif type_t == mt5.ORDER_TYPE_SELL:
            if sl <= price:
                logging.error(f"❌ SAFETY VIOLATION: Sell Order REJECTED. SL ({sl}) must be above Price ({price})")
                return False
            if tp >= price:
                logging.error(f"❌ SAFETY VIOLATION: Sell Order REJECTED. TP ({tp}) must be below Price ({price})")
                return False

        min_dist_points = info.trade_stops_level
        point_value = info.point
        min_dist_price = min_dist_points * point_value

        sl_dist = abs(price - sl)
        tp_dist = abs(price - tp)
        rr = (tp_dist / sl_dist) if sl_dist not in (0, None) else None

        adjusted_sl = False
        if sl_dist < min_dist_price:
            new_sl_dist = min_dist_price + (2 * point_value)
            sl = price - new_sl_dist if type_t == mt5.ORDER_TYPE_BUY else price + new_sl_dist
            adjusted_sl = True

        adjusted_tp = False
        if tp_dist < min_dist_price:
            new_tp_dist = min_dist_price + (2 * point_value)
            tp = price + new_tp_dist if type_t == mt5.ORDER_TYPE_BUY else price - new_tp_dist
            adjusted_tp = True

        if rr and rr > 0:
            sl_dist2 = abs(price - sl)
            tp_dist2 = abs(price - tp)

            if adjusted_sl and not adjusted_tp:
                target_tp_dist = max(min_dist_price + (2 * point_value), sl_dist2 * rr)
                tp = price + target_tp_dist if type_t == mt5.ORDER_TYPE_BUY else price - target_tp_dist

            if adjusted_tp and not adjusted_sl:
                target_sl_dist = max(min_dist_price + (2 * point_value), tp_dist2 / rr)
                sl = price - target_sl_dist if type_t == mt5.ORDER_TYPE_BUY else price + target_sl_dist

        price = self._normalize_price(symbol, price)
        sl = self._normalize_price(symbol, sl)
        tp = self._normalize_price(symbol, tp)
        norm_volume = self._normalize_volume(symbol, volume)

        comment = "FastAPI Bot" if not strategy_name else f"{strategy_name}"

        req = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": norm_volume,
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
            logging.error(f"Order ERROR {symbol}: {res.comment} ({res.retcode}) Vol:{norm_volume} SL:{sl} TP:{tp}")
            return False

        logging.info(f"Order SUCCESS {symbol}: {res.order} Price:{res.price}")
        return True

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
