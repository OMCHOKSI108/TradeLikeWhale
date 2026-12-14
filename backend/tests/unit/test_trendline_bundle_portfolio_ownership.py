"""The Trendline portfolio engine belongs to the strategy bundle."""


def test_trendline_portfolio_engine_is_owned_by_strategy_bundle() -> None:
    from strategies.TrendlineBreakTrendVol.python.portfolio import run_portfolio

    assert run_portfolio.__module__ == ("strategies.TrendlineBreakTrendVol.python.portfolio")
