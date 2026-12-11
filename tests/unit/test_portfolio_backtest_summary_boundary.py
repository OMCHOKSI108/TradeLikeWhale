from strategies.TrendlineBreakTrendVol.python import portfolio_backtest, portfolio_backtest_summary


def test_portfolio_backtest_summary_has_one_owner() -> None:
    assert portfolio_backtest._portfolio_summary is portfolio_backtest_summary.portfolio_summary
