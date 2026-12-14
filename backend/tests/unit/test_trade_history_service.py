from datetime import UTC, datetime
from types import SimpleNamespace

from backend.services.trade_history_export_service import TradeHistoryExportService
from backend.services.trade_history_service import TradeHistoryService


def test_trade_history_service_maps_records_and_pagination():
    trade = SimpleNamespace(
        id=4,
        ticket=99,
        symbol="EURUSD",
        type="BUY",
        volume=0.1,
        open_price=1.1,
        close_price=1.2,
        sl=1.0,
        tp=1.3,
        profit=10.0,
        commission=0.2,
        swap=-0.1,
        comment="test",
        strategy="Trendline",
        open_time=datetime(2026, 1, 1, tzinfo=UTC),
        close_time=datetime(2026, 1, 1, 0, 30, tzinfo=UTC),
    )
    calls = []
    service = TradeHistoryService(
        find_trades=lambda **filters: calls.append(filters) or (1, [trade])
    )

    result = service.list(page=2, per_page=1, symbol="EUR")

    assert result["trades"][0]["trade_type"] == "buy"
    assert result["trades"][0]["duration"] == 30
    assert result["pagination"] == {"total": 1, "page": 2, "per_page": 1, "total_pages": 1}
    assert calls[0]["symbol"] == "EUR"


def test_trade_history_service_exposes_non_null_execution_source():
    def trade(strategy):
        return SimpleNamespace(
            id=4,
            ticket=99,
            symbol="BTCUSD",
            type="SELL",
            volume=1.0,
            open_price=100.0,
            close_price=99.0,
            sl=None,
            tp=None,
            profit=1.0,
            commission=0.0,
            swap=0.0,
            comment=None,
            strategy=strategy,
            open_time=datetime(2026, 1, 1, tzinfo=UTC),
            close_time=datetime(2026, 1, 1, tzinfo=UTC),
        )

    for strategy, expected in (
        ("frontend-manual", "Manual"),
        ("TrendlineBreakTrendVol", "Bot (TrendlineBreakTrendVol)"),
        ("[sl 100.00]", "Bot"),
        (None, "Bot"),
    ):
        service = TradeHistoryService(
            find_trades=lambda strategy=strategy, **_filters: (1, [trade(strategy)])
        )
        result = service.list(page=1, per_page=1)

        assert result["trades"][0]["execution_source"] == expected
        assert result["trades"][0]["execution_source"] is not None


def test_trade_history_service_rejects_non_closed_status_without_querying():
    calls = []
    service = TradeHistoryService(find_trades=lambda **_filters: calls.append(True))

    result = service.list(page=1, per_page=50, status="open")

    assert result["trades"] == []
    assert result["pagination"]["total"] == 0
    assert calls == []


def test_trade_history_service_exports_the_legacy_csv_columns():
    trade = SimpleNamespace(
        ticket=99,
        symbol="EURUSD",
        type="BUY",
        volume=0.1,
        open_price=1.1,
        close_price=1.2,
        sl=1.0,
        tp=1.3,
        open_time=datetime(2026, 1, 1, tzinfo=UTC),
        close_time=datetime(2026, 1, 1, 0, 30, tzinfo=UTC),
        profit=10.0,
        commission=0.2,
        swap=-0.1,
        strategy="Trendline",
        comment="test",
    )
    calls = []
    service = TradeHistoryExportService(
        find_trades=lambda **filters: calls.append(filters) or (1, [trade])
    )

    content = service.export_csv(symbol="EUR")

    assert content.splitlines()[0] == (
        "ticket,symbol,type,volume,open_price,close_price,sl,tp,open_time,"
        "close_time,profit,commission,swap,strategy,comment"
    )
    assert "99,EURUSD,BUY,0.1,1.1,1.2,1.0,1.3" in content
    assert calls[0]["symbol"] == "EUR"
