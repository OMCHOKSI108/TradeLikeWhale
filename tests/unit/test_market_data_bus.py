from decimal import Decimal

from backend.brokers.delta.streaming import DeltaMarketData
from backend.services.market_data_bus import serialize_record


def test_market_data_bus_serializes_decimal_fields_without_float_conversion():
    record = DeltaMarketData(
        symbol="BTCUSD",
        last_price=Decimal("100.1250"),
        bid=Decimal("100.0000"),
        ask=Decimal("100.2500"),
    )

    payload = serialize_record(record)

    assert payload["broker"] == "delta"
    assert payload["last_price"] == "100.1250"
    assert payload["bid"] == "100.0000"
