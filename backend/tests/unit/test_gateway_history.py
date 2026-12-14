from types import SimpleNamespace

from backend.brokers.mt5.gateway import reads


def test_history_uses_unix_timestamps_for_rpyc_bridge(monkeypatch):
    captured = {}
    fake = SimpleNamespace(
        DEAL_ENTRY_OUT=1,
        DEAL_ENTRY_OUT_BY=3,
        DEAL_TYPE_BUY=0,
        history_deals_get=lambda start, end: (
            captured.update(start=start, end=end)
            or [
                SimpleNamespace(
                    ticket=10,
                    symbol="BTCUSD",
                    type=0,
                    volume=0.01,
                    price=47500.0,
                    profit=-0.10,
                    commission=0.0,
                    swap=0.0,
                    comment="manual-demo",
                    time=1_797_000_000,
                    entry=1,
                )
            ]
        ),
    )
    monkeypatch.setattr(reads, "terminal", lambda: fake)

    result = reads.history()

    assert isinstance(captured["start"], float)
    assert isinstance(captured["end"], float)
    assert result[0]["ticket"] == 10
    assert result[0]["symbol"] == "BTCUSD"
