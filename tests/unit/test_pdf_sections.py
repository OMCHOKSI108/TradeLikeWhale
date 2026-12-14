from types import SimpleNamespace

from backtester.simple.pdf_sections import monthly_heatmap, monthly_pnl_chart


def test_monthly_visuals_render_positive_and_negative_months():
    trades = [
        SimpleNamespace(exit_time="2025-01-10T00:00:00+00:00", net_pnl=100.0),
        SimpleNamespace(exit_time="2025-02-10T00:00:00+00:00", net_pnl=-50.0),
    ]

    heatmap = monthly_heatmap(trades)
    chart = monthly_pnl_chart(trades)

    assert heatmap.width > 0
    assert chart.height > 0
    assert len(heatmap.contents) >= 4
    assert len(chart.contents) >= 4
