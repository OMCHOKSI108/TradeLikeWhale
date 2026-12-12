from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "apps/frontend/src"


def test_dashboard_sidebar_has_desktop_and_mobile_toggle_controls():
    layout = (FRONTEND / "components/layout/DashboardLayout.tsx").read_text()
    styles = (FRONTEND / "app/globals.css").read_text()

    assert "PanelLeftClose" in layout
    assert "PanelLeftOpen" in layout
    assert "is-collapsed" in layout
    assert "terminal-sidebar.is-collapsed" in styles


def test_backtests_uses_freed_width_and_scrollable_data_regions():
    page = (FRONTEND / "app/dashboard/backtests/page.tsx").read_text()
    runs = (FRONTEND / "app/dashboard/backtests/_BacktestsPage/BacktestsRunsList.tsx").read_text()
    trades = (
        FRONTEND / "app/dashboard/backtests/_BacktestsPage/BacktestsTradesTable.tsx"
    ).read_text()
    csv = (FRONTEND / "app/dashboard/backtests/_BacktestsPage/BacktestsTradesCsv.tsx").read_text()

    assert "max-w-none" in page
    assert "overflow-x-auto" in page
    assert "xl:grid-cols-1" in page
    assert "overflow-y-auto" in runs
    assert "overflow-auto" in trades
    assert "min-w-[1800px]" in trades
    assert "overflow-auto" in csv
