from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "apps/frontend/src/app/dashboard/backtests/page.tsx"
HOOK = ROOT / ("apps/frontend/src/app/dashboard/backtests/_BacktestsPage/useBacktestsPageState.tsx")
SUMMARY = ROOT / "apps/frontend/src/app/dashboard/backtests/_BacktestsPage/BacktestsSummary.tsx"


def test_backtests_page_browses_stored_runs_instead_of_redirecting():
    page = PAGE.read_text()
    hook = HOOK.read_text()
    summary = SUMMARY.read_text()

    assert "redirect('/dashboard/strategies')" not in page
    assert "/api/research/backtests" in hook
    assert "/api/research/backtests/" in hook
    assert "Markdown report" in summary


def test_backtest_browser_keeps_report_file_access_read_only():
    hook = HOOK.read_text()

    assert "api.get" in hook
    assert "api.post" not in hook
    assert "api.delete" not in hook


def test_backtest_browser_can_show_the_full_trades_csv():
    hook = HOOK.read_text()
    toggle = (
        ROOT / "apps/frontend/src/app/dashboard/backtests/_BacktestsPage/BacktestsViewToggle.tsx"
    ).read_text()

    assert "files/trades.csv" in hook
    assert "Full CSV" in toggle


def test_backtests_page_breaks_results_down_by_month_year_and_weekday():
    page = PAGE.read_text()
    cards = (
        ROOT
        / "apps/frontend/src/app/dashboard/backtests/_BacktestsPage/BacktestsBreakdownCards.tsx"
    ).read_text()
    analytics = (
        ROOT / "apps/frontend/src/app/dashboard/backtests/_BacktestsPage/analytics.ts"
    ).read_text()
    definitions = (ROOT / "apps/frontend/src/app/dashboard/backtests/definitions.ts").read_text()

    assert "BacktestsBreakdownCards" in page
    assert "byMonth" in cards and "byYear" in cards and "byWeekday" in cards
    assert "MONTH_LABELS" in analytics and "WEEKDAY_LABELS" in analytics
    assert "capturedPoints" in analytics
    assert "points?" in definitions


def test_negative_points_are_shown_not_clamped_to_zero():
    summary = SUMMARY.read_text()
    table = (
        ROOT / "apps/frontend/src/app/dashboard/backtests/_BacktestsPage/BacktestsTradesTable.tsx"
    ).read_text()
    heatmap = (
        ROOT
        / "apps/frontend/src/app/dashboard/backtests/_BacktestsPage/BacktestsMonthlyHeatmap.tsx"
    ).read_text()

    assert "Points captured" in summary
    assert "Average points" in summary or "Avg points" in summary
    assert "{ label: 'Points', numeric: true }" in table
    assert "negativePeak" in heatmap
    assert "Math.max(0" not in heatmap
