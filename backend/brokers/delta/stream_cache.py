"""Delta public WebSocket message parsing and in-memory market-data cache."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from time import monotonic_ns
from typing import Any

PUBLIC_CHANNELS = ("ob_l1", "trades", "ticker")


@dataclass(slots=True)
class DeltaMarketData:
    symbol: str
    last_price: Decimal | None = None
    bid: Decimal | None = None
    ask: Decimal | None = None
    bid_size: Decimal | None = None
    ask_size: Decimal | None = None
    spread: Decimal | None = None
    day_change: Decimal | None = None
    day_change_percent: Decimal | None = None
    high_24h: Decimal | None = None
    low_24h: Decimal | None = None
    volume_24h: Decimal | None = None
    orderbook_timestamp: int | None = None
    trade_timestamp: int | None = None
    ticker_timestamp: int | None = None
    exchange_timestamp: int | None = None
    received_at_ns: int = 0
    status: str = "STALE"


class DeltaMarketDataCache:
    def __init__(self, *, stale_after_seconds: float = 15.0) -> None:
        if stale_after_seconds <= 0:
            raise ValueError("stale_after_seconds must be positive")
        self._stale_after_ns = int(stale_after_seconds * 1_000_000_000)
        self._records: dict[str, DeltaMarketData] = {}

    def apply(self, message: dict[str, Any], *, received_at_ns: int | None = None) -> bool:
        channel = message.get("type")
        symbol = message.get("sy")
        if not isinstance(channel, str) or not isinstance(symbol, str) or not symbol.strip():
            return False
        received = received_at_ns or monotonic_ns()
        record = self._records.setdefault(symbol, DeltaMarketData(symbol=symbol))
        try:
            if channel == "ob_l1":
                return self._apply_orderbook(record, message, received)
            if channel == "trades":
                return self._apply_trade(record, message, received)
            if channel == "ticker":
                return self._apply_ticker(record, message, received)
        except (InvalidOperation, TypeError, ValueError):
            return False
        return False

    def snapshot(self, symbols: set[str] | None = None) -> dict[str, DeltaMarketData]:
        selected = (
            self._records
            if symbols is None
            else {symbol: self._records[symbol] for symbol in symbols if symbol in self._records}
        )
        return {symbol: _copy_record(record) for symbol, record in selected.items()}

    def status(self, symbol: str, *, now_ns: int | None = None) -> str:
        record = self._records.get(symbol)
        if record is None or record.received_at_ns == 0:
            return "STALE"
        now = now_ns or monotonic_ns()
        return "LIVE" if now - record.received_at_ns <= self._stale_after_ns else "STALE"

    def _apply_orderbook(self, record, message, received_at_ns) -> bool:
        timestamp = _integer(message.get("lts", message.get("ts")))
        if timestamp is None or _is_old(timestamp, record.orderbook_timestamp):
            return False
        bid = _decimal(message.get("bp"))
        ask = _decimal(message.get("ap"))
        if bid is None or ask is None or bid <= 0 or ask < bid:
            return False
        record.bid, record.ask, record.spread = bid, ask, ask - bid
        record.bid_size = _decimal(message.get("bs"))
        record.ask_size = _decimal(message.get("as"))
        record.orderbook_timestamp = timestamp
        record.exchange_timestamp = _latest_timestamp(record.exchange_timestamp, message.get("ts"))
        _mark_live(record, received_at_ns)
        return True

    def _apply_trade(self, record, message, received_at_ns) -> bool:
        timestamp = _integer(message.get("t", message.get("ts")))
        price = _decimal(message.get("p"))
        if (
            timestamp is None
            or price is None
            or price <= 0
            or _is_old(timestamp, record.trade_timestamp)
        ):
            return False
        record.last_price, record.trade_timestamp = price, timestamp
        record.exchange_timestamp = _latest_timestamp(record.exchange_timestamp, message.get("ts"))
        _mark_live(record, received_at_ns)
        return True

    def _apply_ticker(self, record, message, received_at_ns) -> bool:
        timestamp = _integer(message.get("ts"))
        if timestamp is None or _is_old(timestamp, record.ticker_timestamp):
            return False
        nested = message.get("d")
        payload = (
            nested[0]
            if isinstance(nested, list) and nested and isinstance(nested[0], dict)
            else message
        )
        ohlc = payload.get("ohlc")
        opening, high, low, close = (
            _decimal(payload.get(key)) for key in ("open", "high", "low", "close")
        )
        if isinstance(ohlc, list) and len(ohlc) >= 4:
            opening, high, low, close = (
                opening or _decimal(ohlc[0]),
                high or _decimal(ohlc[1]),
                low or _decimal(ohlc[2]),
                close or _decimal(ohlc[3]),
            )
        record.day_change = _decimal(message.get("price_change_24h"))
        if record.day_change is None and close is not None and opening is not None:
            record.day_change = close - opening
        record.day_change_percent = _first_decimal(
            message.get("price_change_percent"),
            message.get("ltp_change_24h"),
            message.get("change_percent"),
            message.get("m24hc"),
            payload.get("price_change_percent"),
            payload.get("ltp_change_24h"),
            payload.get("change_percent"),
            payload.get("m24hc"),
        )
        record.high_24h = _first_decimal(high, message.get("high_24h"), payload.get("high_24h"))
        record.low_24h = _first_decimal(low, message.get("low_24h"), payload.get("low_24h"))
        record.volume_24h = _first_decimal(
            message.get("volume"),
            message.get("volume_24h"),
            payload.get("volume"),
            payload.get("volume_24h"),
        )
        record.ticker_timestamp = timestamp
        record.exchange_timestamp = _latest_timestamp(record.exchange_timestamp, timestamp)
        _mark_live(record, received_at_ns)
        return True


def _copy_record(record: DeltaMarketData) -> DeltaMarketData:
    return DeltaMarketData(
        **{field: getattr(record, field) for field in record.__dataclass_fields__}
    )


def _mark_live(record: DeltaMarketData, received_at_ns: int) -> None:
    record.received_at_ns, record.status = received_at_ns, "LIVE"


def _decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))


def _first_decimal(*values: Any) -> Decimal | None:
    for value in values:
        parsed = _decimal(value)
        if parsed is not None:
            return parsed
    return None


def _integer(value: Any) -> int | None:
    return None if value is None else int(value)


def _is_old(timestamp: int, previous: int | None) -> bool:
    return previous is not None and timestamp <= previous


def _latest_timestamp(previous: int | None, value: Any) -> int | None:
    current = _integer(value)
    return previous if current is None else max(previous or current, current)
