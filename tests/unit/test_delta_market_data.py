from backend.brokers.delta.market_data import DeltaMarketData


def test_delta_quotes_expose_recent_market_status_and_normalize_millisecond_time(monkeypatch):
    class Feed(DeltaMarketData):
        def __init__(self):
            self._products = {}

        def _request(self, method, path, *, params=None, payload=None, auth=False):
            if path == "/v2/tickers/BTCUSD":
                return {
                    "quotes": {"best_bid": "100", "best_ask": "101"},
                    "close": "100",
                    "open": "99",
                    "ltp_change_24h": "1",
                    "timestamp": 1700000001000,
                }
            if path == "/v2/products/BTCUSD":
                return {
                    "symbol": "BTCUSD",
                    "state": "live",
                    "trading_status": "operational",
                    "tick_size": "0.5",
                    "contract_value": "1",
                }
            raise AssertionError(path)

    monkeypatch.setattr("backend.brokers.delta.market_data.time.time", lambda: 1700000002)

    item = Feed().quotes(["BTCUSD"])[0]

    assert item["server_time"] == 1700000001
    assert item["market_open"] is True
