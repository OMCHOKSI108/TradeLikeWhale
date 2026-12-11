from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "apps/frontend/src/app/dashboard/backtests/page.tsx"


def test_backtests_page_browses_stored_runs_instead_of_redirecting():
    source = PAGE.read_text()

    assert "redirect('/dashboard/strategies')" not in source
    assert "/api/research/backtests" in source
    assert "/api/research/backtests/" in source
    assert "Markdown report" in source


def test_backtest_browser_keeps_report_file_access_read_only():
    source = PAGE.read_text()

    assert "api.get" in source
    assert "api.post" not in source
    assert "api.delete" not in source
