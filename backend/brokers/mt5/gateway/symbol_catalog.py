def symbols():
    from backend.brokers.mt5.gateway.session import terminal

    mt5 = terminal()
    return [
        symbol.name
        for symbol in (mt5.symbols_get() or [])
        if symbol.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL
    ]
