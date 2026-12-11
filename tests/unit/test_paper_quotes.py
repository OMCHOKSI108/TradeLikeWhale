from backend.brokers.paper.broker import PaperBroker


def test_paper_broker_quotes_returns_prices_and_daily_change():
    broker = PaperBroker()
    broker.state["day_references"] = {"EURUSD": 1.1000}
    broker.quote("EURUSD", bid=1.1055, ask=1.1057)

    result = broker.quotes(["EURUSD", "UNKNOWN"])
    assert len(result) == 2

    eur, missing = result
    assert eur["symbol"] == "EURUSD"
    assert eur["broker_symbol"] == "EURUSD"
    assert eur["available"] is True
    assert eur["bid"] == 1.1055
    assert eur["ask"] == 1.1057
    assert eur["price"] == 1.1055
    assert round(eur["change"], 5) == 0.0055
    assert round(eur["change_percent"], 2) == 0.50

    assert missing == {"symbol": "UNKNOWN", "available": False}
