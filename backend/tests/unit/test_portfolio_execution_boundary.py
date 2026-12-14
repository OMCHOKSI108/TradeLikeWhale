from strategies.TrendlineBreakTrendVol.python import portfolio, portfolio_execution


def test_portfolio_group_execution_has_a_focused_owner() -> None:
    assert portfolio._process_group is portfolio_execution.process_group
