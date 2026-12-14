from strategies.TrendlineBreakTrendVol.python import portfolio_backtest, portfolio_backtest_data


def test_portfolio_backtest_data_has_one_owner() -> None:
    assert portfolio_backtest.load_symbol is portfolio_backtest_data.load_symbol
    assert portfolio_backtest._add_synthetic_ask is portfolio_backtest_data.add_synthetic_ask
