from research.backtesting.pdhl import simulate as pdhl_simulate
from research.backtesting.trendline import portfolio, portfolio_backtest, simulate
from research.backtesting.trendline.bar import Bar


def test_all_bid_ask_simulators_share_the_bar_projection() -> None:
    assert pdhl_simulate._Bar is Bar
    assert simulate._Bar is Bar
    assert portfolio._Bar is Bar
    assert portfolio_backtest._Bar is Bar
