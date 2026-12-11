from strategies.TrendlineBreakTrendVol.python import portfolio, portfolio_state


def test_portfolio_state_has_one_owner() -> None:
    assert portfolio._State is portfolio_state.PortfolioState
