import MetaTrader5 as mt5
import time
import os
from dotenv import load_dotenv


TARGET_PAIRS = [
    "EURUSD",
    "GBPUSD",
    "USDJPY",
    "AUDUSD",
    "USDCAD",
    "BTCUSD",
    "XAUUSD"
]


def find_symbol(base_name):
    symbols = mt5.symbols_get()
    for s in symbols:
        if base_name in s.name:
            info = mt5.symbol_info(s.name)
            if info and info.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL:
                if not info.visible:
                    mt5.symbol_select(s.name, True)
                return s.name
    return None


def open_and_close(symbol):
    print(f"\n🔹 Attempting trade on {symbol}")

    tick = mt5.symbol_info_tick(symbol)
    if not tick:
        print("❌ No tick data")
        return

    info = mt5.symbol_info(symbol)
    volume = info.volume_min

    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": volume,
        "type": mt5.ORDER_TYPE_BUY,
        "price": tick.ask,
        "deviation": 20,
        "magic": 123456,
        "comment": "MultiPair Test",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }

    result = mt5.order_send(request)

    if result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"❌ Order Failed: {result.comment}")
        return

    print(f"✅ Opened {symbol} | Ticket: {result.order}")

    time.sleep(3)

    pos = mt5.positions_get(ticket=result.order)
    if not pos:
        print("❌ Position not found")
        return

    close_request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": pos[0].volume,
        "type": mt5.ORDER_TYPE_SELL,
        "position": pos[0].ticket,
        "price": mt5.symbol_info_tick(symbol).bid,
        "deviation": 20,
        "magic": 123456,
    }

    close_result = mt5.order_send(close_request)

    if close_result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"❌ Close Failed: {close_result.comment}")
    else:
        print(f"✅ Closed {symbol} | Profit: {close_result.profit}")


def main():
    print("🚀 Starting Multi-Pair Test")

    load_dotenv()

    login = int(os.getenv("MT5_LOGIN"))
    password = os.getenv("MT5_PASSWORD")
    server = os.getenv("MT5_SERVER")
    path = os.getenv("MT5_PATH")

    if not mt5.initialize(path=path, login=login, password=password, server=server):
        print("❌ MT5 Init Failed:", mt5.last_error())
        return

    account = mt5.account_info()
    print(f"✅ Connected | Account: {account.login}")
    print("Trade Allowed:", account.trade_allowed)

    if not account.trade_allowed:
        print("❌ Trading not allowed")
        mt5.shutdown()
        return

    for pair in TARGET_PAIRS:
        symbol = find_symbol(pair)
        if symbol:
            open_and_close(symbol)
        else:
            print(f"⚠ {pair} not found or not tradable")

    mt5.shutdown()
    print("\n🏁 Multi-Pair Test Complete")


if __name__ == "__main__":
    main()
