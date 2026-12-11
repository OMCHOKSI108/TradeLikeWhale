from strategies.TrendlineBreakTrendVol.python import (
    portfolio_backtest,
    portfolio_backtest_simulation,
)


def test_portfolio_backtest_simulation_has_one_owner() -> None:
    assert portfolio_backtest._simulate_all is portfolio_backtest_simulation.simulate_all
