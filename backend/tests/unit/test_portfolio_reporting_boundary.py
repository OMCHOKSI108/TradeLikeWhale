from strategies.TrendlineBreakTrendVol.python import portfolio, portfolio_reporting


def test_portfolio_monthly_reporting_has_a_focused_owner() -> None:
    assert portfolio._monthly_rows is portfolio_reporting.monthly_rows
