"""MA/ATR remains available as an archived research-only engine."""


def test_ma_atr_engine_is_owned_by_research_archive() -> None:
    from research.archive.ma_atr.backtester.engine import run_backtest

    assert run_backtest.__module__ == "research.archive.ma_atr.backtester.engine"
