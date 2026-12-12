from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "apps/frontend/src"


def test_notifications_and_global_broker_branding_use_shared_visual_conventions():
    notification_header = (
        FRONTEND / "app/dashboard/notifications/_NotificationsPage/NotificationsPageSection1.tsx"
    ).read_text()
    filters = (
        FRONTEND / "app/dashboard/notifications/_NotificationsPage/NotificationsPageSection3.tsx"
    ).read_text()
    layout = (FRONTEND / "components/layout/DashboardLayout.tsx").read_text()
    switcher = (FRONTEND / "components/BrokerSwitcher.tsx").read_text()

    assert "<Bell" in notification_header
    assert "text-[var(--terminal-gray-900)]" in filters
    assert "text-[var(--terminal-gray-700)]" in filters
    assert "terminal-brand-mark" in layout
    assert "DeltaExchangeMark" in switcher
    assert "Connected" in (FRONTEND / "components/ConnectionStatus.tsx").read_text()


def test_analytics_uses_direct_percentage_formatting_and_real_breakdowns():
    hook = (
        FRONTEND
        / "app/dashboard/analytics/_PerformanceAnalyticsPage/usePerformanceAnalyticsPageState.tsx"
    ).read_text()
    definitions = (
        FRONTEND / "app/dashboard/analytics/_PerformanceAnalyticsPage/definitions.tsx"
    ).read_text()
    sections = "\n".join(
        [
            (
                FRONTEND
                / "app/dashboard/analytics/_PerformanceAnalyticsPage/PerformanceAnalyticsPageSection3.tsx"
            ).read_text(),
            (
                FRONTEND
                / "app/dashboard/analytics/_PerformanceAnalyticsPage/PerformanceAnalyticsPageSection6.tsx"
            ).read_text(),
            (
                FRONTEND
                / "app/dashboard/analytics/_PerformanceAnalyticsPage/PerformanceAnalyticsPageSection7.tsx"
            ).read_text(),
            (
                FRONTEND
                / "app/dashboard/analytics/_PerformanceAnalyticsPage/PerformanceAnalyticsPageSection8.tsx"
            ).read_text(),
        ]
    )

    assert "value.toFixed(2)" in hook
    assert "daily_performance" in definitions
    assert "strategy_breakdown" in definitions
    assert "Daily P&amp;L" in sections
    assert "Performance by Strategy" in sections
