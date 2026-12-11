from strategies.TrendlineBreakTrendVol.python import portfolio_stats, stats


def test_portfolio_summary_has_a_focused_owner() -> None:
    assert stats.summarize_portfolio is portfolio_stats.summarize_portfolio
