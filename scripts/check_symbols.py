
import MetaTrader5 as mt5
import os
from dotenv import load_dotenv
import pandas as pd

def main():
    # Load environment variables
    load_dotenv()
    
    # Initialize MT5
    login = os.getenv("MT5_LOGIN")
    password = os.getenv("MT5_PASSWORD")
    server = os.getenv("MT5_SERVER")
    path = os.getenv("MT5_PATH")

    init_args = {}
    if path: init_args["path"] = path
    if login and password and server:
        init_args["login"] = int(login)
        init_args["password"] = password
        init_args["server"] = server
    
    if not mt5.initialize(**init_args):
        print(f"MT5 Init Failed: {mt5.last_error()}")
        return

    print(f"Connected to {mt5.terminal_info().name}")
    print(f"Algo Trading Allowed: {mt5.terminal_info().trade_allowed}")

    # Get all symbols
    symbols = mt5.symbols_get()
    print(f"Total Symbols: {len(symbols)}")

    # Filter for tradable
    tradable = [s for s in symbols if s.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL]
    print(f"Tradable Symbols: {len(tradable)}")

    print("\n--- Sample Tradable Symbols ---")
    for s in tradable[:20]:
        print(f"{s.name} (Path: {s.path})")

    # Check specific problematic symbols
    check_list = ["EURUSD", "EURUSD#", "USDJPY", "USDJPY#", "ETHUSD", "ETHUSD#"]
    print("\n--- Check Specific Symbols ---")
    for name in check_list:
        info = mt5.symbol_info(name)
        if info:
            mode_str = "FULL" if info.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL else \
                       "LONGONLY" if info.trade_mode == mt5.SYMBOL_TRADE_MODE_LONGONLY else \
                       "SHORTONLY" if info.trade_mode == mt5.SYMBOL_TRADE_MODE_SHORTONLY else \
                       "CLOSEONLY" if info.trade_mode == mt5.SYMBOL_TRADE_MODE_CLOSEONLY else \
                       "DISABLED"
            print(f"{name}: Exists, Trade Mode: {mode_str}, Visible: {info.visible}")
        else:
            print(f"{name}: NOT FOUND")

    mt5.shutdown()

if __name__ == "__main__":
    main()
