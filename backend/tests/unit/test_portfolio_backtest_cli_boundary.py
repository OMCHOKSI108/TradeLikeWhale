from strategies.TrendlineBreakTrendVol.python import portfolio_backtest, portfolio_backtest_cli


def test_portfolio_backtest_cli_has_one_owner() -> None:
    assert (
        portfolio_backtest.main.__module__
        == "strategies.TrendlineBreakTrendVol.python.portfolio_backtest"
    )
    assert (
        portfolio_backtest_cli.main.__module__
        == "strategies.TrendlineBreakTrendVol.python.portfolio_backtest_cli"
    )
