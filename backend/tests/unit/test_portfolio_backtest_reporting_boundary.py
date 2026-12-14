from strategies.TrendlineBreakTrendVol.python import (
    portfolio_backtest,
    portfolio_backtest_reporting,
)


def test_portfolio_backtest_reporting_has_one_owner() -> None:
    assert (
        portfolio_backtest._write_portfolio_reports
        is portfolio_backtest_reporting.write_portfolio_reports
    )
