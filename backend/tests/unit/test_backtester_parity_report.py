"""Parity section rendering for canonical Markdown reports."""

from backtester.report import render_markdown


def test_markdown_includes_parity_when_a_comparison_was_run():
    output = render_markdown(
        {
            "strategy": "TrendlineBreakTrendVol",
            "symbol": "XAUUSD",
            "timeframe": "15min",
            "metrics": {},
            "parity": {"verdict": "WARN", "matched_trades": 10, "unmatched_python": 1},
        }
    )
    assert "## Parity" in output
    assert "| verdict | WARN |" in output
    assert "| matched_trades | 10 |" in output
