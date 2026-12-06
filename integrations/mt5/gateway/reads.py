from datetime import datetime, timedelta

from integrations.mt5.gateway.session import lock, terminal

TIMEFRAMES = {
    "1min": "TIMEFRAME_M1",
    "5min": "TIMEFRAME_M5",
    "15min": "TIMEFRAME_M15",
    "30min": "TIMEFRAME_M30",
    "1hr": "TIMEFRAME_H1",
    "4hr": "TIMEFRAME_H4",
    "1day": "TIMEFRAME_D1",
}


def account():
    return terminal().account_info()._asdict()


def metadata(symbol):
    mt5 = terminal()
    candidates = [symbol] + [symbol + suffix for suffix in ["#", "m", "+", ".pro", "_i", "c"]]
    for candidate in candidates:
        info = mt5.symbol_info(candidate)
        if info and info.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL:
            mt5.symbol_select(candidate, True)
            return {
                "symbol": candidate,
                "tick_size": info.trade_tick_size,
                "tick_value": info.trade_tick_value,
                "volume_min": info.volume_min,
                "volume_max": info.volume_max,
                "volume_step": info.volume_step,
            }
    raise ValueError("No tradable symbol match")


def candles(symbol, timeframe):
    with lock:
        mt5 = terminal()
        rates = mt5.copy_rates_from_pos(symbol, getattr(mt5, TIMEFRAMES[timeframe]), 0, 1000)
        tick = mt5.symbol_info_tick(symbol)
        if rates is None or tick is None:
            raise ValueError("Market data unavailable")
        return {
            "bars": [
                {key: value.item() for key, value in zip(rates.dtype.names, row, strict=True)}
                for row in rates
            ],
            "bid": tick.bid,
            "ask": tick.ask,
            "server_time": tick.time,
        }


def positions():
    return [
        {
            "ticket": p.ticket,
            "symbol": p.symbol,
            "type": "BUY" if p.type == 0 else "SELL",
            "volume": p.volume,
            "price": p.price_open,
            "open_price": p.price_open,
            "sl": p.sl,
            "tp": p.tp,
            "profit": p.profit,
            "comment": p.comment,
            "time": datetime.fromtimestamp(p.time).isoformat(),
            "magic": p.magic,
        }
        for p in (terminal().positions_get() or [])
    ]


def history():
    mt5 = terminal()
    deals = mt5.history_deals_get(datetime.now() - timedelta(days=90), datetime.now()) or []
    return [
        {
            "ticket": d.ticket,
            "symbol": d.symbol,
            "type": "BUY" if d.type == 1 else "SELL",
            "volume": d.volume,
            "price": d.price,
            "profit": d.profit,
            "commission": d.commission,
            "swap": d.swap,
            "strategy": d.comment,
            "time": datetime.fromtimestamp(d.time).isoformat(),
        }
        for d in deals
        if d.entry in [mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_OUT_BY]
    ]


def symbols():
    mt5 = terminal()
    return [
        symbol.name
        for symbol in (mt5.symbols_get() or [])
        if symbol.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL
    ]
