import math
import time
from datetime import UTC, datetime, timedelta

from backend.brokers.mt5.gateway.session import lock, terminal
from backend.brokers.mt5.gateway.symbol_catalog import symbols as _catalog_symbols

TIMEFRAMES = {
    "1min": "TIMEFRAME_M1",
    "5min": "TIMEFRAME_M5",
    "15min": "TIMEFRAME_M15",
    "30min": "TIMEFRAME_M30",
    "1hr": "TIMEFRAME_H1",
    "4hr": "TIMEFRAME_H4",
    "1day": "TIMEFRAME_D1",
}

_ALIASES = {
    "GOLD": ["GOLD", "GOLD.i#", "XAUUSD", "XAUUSD#", "XAUUSDm"],
    "GOLD.I#": ["GOLD.i#", "GOLD.i", "GOLD", "XAUUSD", "XAUUSDm"],
    "XAUUSD": ["XAUUSD", "XAUUSD#", "XAUUSDm", "GOLD.i#", "GOLD"],
    "SILVER": ["SILVER", "SILVER.i#", "XAGUSD", "XAGUSD#"],
    "XAGUSD": ["XAGUSD", "XAGUSD#", "SILVER.i#", "SILVER"],
    "BTCUSD#": ["BTCUSD#", "BTCUSD", "BTCUSDm"],
    "ETHUSD#": ["ETHUSD#", "ETHUSD", "ETHUSDm"],
}


def account():
    return terminal().account_info()._asdict()


def _resolve_symbol(mt5, symbol):
    base = symbol.strip()
    suffixes = ["#", "m", "+", ".pro", "_i", "c", ".i#"]
    candidates = [base] + _ALIASES.get(base.upper(), []) + [base + s for s in suffixes]
    for candidate in dict.fromkeys(candidates):
        info = mt5.symbol_info(candidate)
        if info and info.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL:
            mt5.symbol_select(candidate, True)
            return candidate, info
    return None, None


def metadata(symbol):
    candidate, info = _resolve_symbol(terminal(), symbol)
    if info is None:
        raise ValueError("No tradable symbol match")
    return {
        "symbol": candidate,
        "tick_size": info.trade_tick_size,
        "tick_value": info.trade_tick_value,
        "contract_size": info.trade_contract_size,
        "point": info.point,
        "digits": int(info.digits),
        "volume_min": info.volume_min,
        "volume_max": info.volume_max,
        "volume_step": info.volume_step,
        "stops_level_points": int(getattr(info, "trade_stops_level", 0) or 0),
    }


def _quote_item(mt5, requested):
    resolved, info = _resolve_symbol(mt5, requested)
    if info is None:
        return {"symbol": requested, "available": False}
    tick = mt5.symbol_info_tick(resolved)
    if tick is None:
        return {"symbol": requested, "broker_symbol": resolved, "available": False}
    digits = int(getattr(info, "digits", 5) or 5)
    bid, ask = float(tick.bid or 0.0), float(tick.ask or 0.0)
    price = bid if bid > 0 else float(getattr(tick, "last", 0.0) or ask)
    rates = mt5.copy_rates_from_pos(resolved, mt5.TIMEFRAME_D1, 0, 2)
    if rates is not None:
        from rpyc.utils.classic import obtain

        rates = obtain(rates)
    rows = list(rates) if rates is not None else []
    prev_close = float(rows[-2]["close"]) if len(rows) >= 2 else None
    day_open = float(rows[-1]["open"]) if rows else None
    ref = prev_close if prev_close and prev_close > 0 else day_open
    change = round(price - ref, digits) if ref else None
    change_pct = round((change / ref) * 100, 4) if change is not None and ref else None
    if change_pct is not None and not math.isfinite(change_pct):
        change, change_pct = None, None
    return {
        "symbol": requested,
        "broker_symbol": resolved,
        "available": True,
        "bid": bid,
        "ask": ask,
        "price": price,
        "digits": digits,
        "spread": round(max(0.0, ask - bid), digits),
        "description": str(getattr(info, "description", "") or ""),
        "day_open": day_open,
        "prev_close": prev_close,
        "change": change,
        "change_percent": change_pct,
        "server_time": int(getattr(tick, "time", 0) or 0),
        "market_open": bool(
            bid > 0 and ask > 0 and time.time() - int(getattr(tick, "time", 0) or 0) <= 300
        ),
    }


def quotes(symbols):
    mt5 = terminal()
    return [_quote_item(mt5, s.strip()) for s in symbols if s and s.strip()][:50]


def candles(symbol, timeframe, *, start: datetime | None = None, end: datetime | None = None):
    with lock:
        mt5 = terminal()
        resolved, info = _resolve_symbol(mt5, symbol)
        if info is None or resolved is None:
            raise ValueError("Market data unavailable")
        mt5_timeframe = getattr(mt5, TIMEFRAMES[timeframe])
        if start is not None or end is not None:
            if start is None or end is None:
                raise ValueError("MT5 candle range requires both start and end")
            if start.tzinfo is None or end.tzinfo is None:
                raise ValueError("MT5 candle range must be timezone-aware")
            if start >= end:
                raise ValueError("MT5 candle start must be before end")
            rates = mt5.copy_rates_range(
                resolved,
                mt5_timeframe,
                start.astimezone(UTC),
                end.astimezone(UTC),
            )
        else:
            rates = mt5.copy_rates_from_pos(resolved, mt5_timeframe, 0, 1000)
        tick = mt5.symbol_info_tick(resolved)
        if rates is None or tick is None:
            raise ValueError("Market data unavailable")
        # Over the RPyC bridge rates is a remote-proxied numpy array; iterating
        # it row by row would cost one network round trip per element (minutes
        # for 1000 rows on a real remote link). obtain() pulls it over once.
        from rpyc.utils.classic import obtain

        rates = obtain(rates)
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
    end = datetime.now()
    start = end - timedelta(days=90)
    # The mt5linux bridge rejects datetime objects for history queries but accepts
    # Unix timestamps, while the native package accepts both forms.
    deals = mt5.history_deals_get(start.timestamp(), end.timestamp()) or []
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
    return _catalog_symbols()
