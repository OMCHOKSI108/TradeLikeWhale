from pathlib import Path


def test_authoritative_docs_and_bundle_metadata_use_current_paths() -> None:
    paths = (
        Path("CLAUDE.md"),
        Path("strategies/README.md"),
        Path("strategies/TrendlineBreakTrendVol/default.json"),
        Path("docs/TRENDLINE_BACKTEST.md"),
    )
    text = "\n".join(path.read_text() for path in paths)
    assert "core/strategies/" not in text
    assert "research/backtesting" not in text
    assert "integrations/" not in text
