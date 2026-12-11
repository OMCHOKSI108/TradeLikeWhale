from backtester.report import render_markdown


def test_render_markdown_is_deterministic_and_includes_run_identity() -> None:
    report = {
        "strategy": "EnsembleBestStrategy",
        "symbol": "BTCUSD",
        "timeframe": "1hr",
        "metrics": {"net_profit": 12.5, "total_trades": 3},
    }

    assert render_markdown(report) == (
        "# Backtest: EnsembleBestStrategy\n\n"
        "- Symbol: BTCUSD\n"
        "- Timeframe: 1hr\n\n"
        "## Metrics\n\n"
        "| Metric | Value |\n"
        "| --- | ---: |\n"
        "| net_profit | 12.5 |\n"
        "| total_trades | 3 |\n"
    )


def test_render_markdown_includes_holding_time_side_breakdown_and_extremes():
    output = render_markdown(
        {
            "strategy": "Demo",
            "symbol": "EURUSD",
            "timeframe": "1hr",
            "metrics": {},
            "trades": [
                {
                    "side": "BUY",
                    "pnl": 12.0,
                    "entry_time": "2025-01-01T00:00:00+00:00",
                    "exit_time": "2025-01-01T02:00:00+00:00",
                    "exit_reason": "TP",
                },
                {
                    "side": "SELL",
                    "pnl": -4.0,
                    "entry_time": "2025-01-02T00:00:00+00:00",
                    "exit_time": "2025-01-02T01:00:00+00:00",
                    "exit_reason": "SL",
                },
            ],
        }
    )
    assert "Average holding time: 1.5 hours" in output
    assert "## Long vs short" in output
    assert "| BUY | 1 | 12.0 |" in output
    assert "## Largest wins and losses" in output
    assert "| win | 12.0 | TP |" in output
    assert "| loss | -4.0 | SL |" in output


def test_render_markdown_includes_reproducible_run_header_fields():
    output = render_markdown(
        {
            "strategy": "Demo",
            "strategy_version": "1.2.0",
            "symbol": "XAUUSD",
            "timeframe": "15min",
            "cost_profile": "mt5",
            "data": {"start": "2025-01-01", "end": "2025-01-02", "rows": 96},
            "parameters": {"rr": 2.0},
            "metrics": {},
        }
    )
    assert "- Strategy version: 1.2.0" in output
    assert "- Data: 2025-01-01 -> 2025-01-02 (96 bars)" in output
    assert "- Cost profile: mt5" in output
    assert '- Parameters: {"rr": 2.0}' in output
