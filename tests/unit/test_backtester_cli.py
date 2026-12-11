import backtester.cli as cli
from backtester.cli import parser


def test_backtester_cli_exposes_simulation_only_parser() -> None:
    help_text = parser().format_help()

    assert "Deterministic historical backtest" in help_text
    assert "--no-write" in help_text
    assert "--cost-profile" in help_text
    assert "--tf" in help_text
    assert cli.main.__module__ == "backtester.cli"


def test_documented_positional_strategy_and_timeframe_aliases_are_supported():
    args = parser().parse_args([
        "TrendlineBreakTrendVol", "--symbol", "XAUUSD", "--tf", "1hr",
        "--from", "2025-01-01", "--to", "2025-02-01",
    ])

    assert args.strategy_id == "TrendlineBreakTrendVol"
    assert args.timeframe == "1hr"
    assert args.start == "2025-01-01"
    assert args.end == "2025-02-01"
