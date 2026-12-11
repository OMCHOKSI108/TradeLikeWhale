from pathlib import Path


def test_market_data_implementations_have_backend_owners() -> None:
    from backend.core.indicators import add_all_indicators
    from backend.data_feeds.files import load_pair_data
    from backend.data_feeds.replay import ReplayFeed

    assert add_all_indicators.__module__ == "backend.core.indicators.all"
    assert load_pair_data.__module__ == "backend.data_feeds.files"
    assert ReplayFeed.__module__ == "backend.data_feeds.replay"
    assert not Path("core/market_data/files.py").exists()
    assert not Path("core/market_data/indicators.py").exists()
    assert not Path("core/market_data/replay.py").exists()
