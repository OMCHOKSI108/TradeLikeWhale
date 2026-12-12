from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "apps/frontend/src"


def test_strategy_cards_have_only_independent_live_controls():
    controls = (
        FRONTEND / "app/dashboard/strategies/_StrategiesPage/StrategyDeployControls.tsx"
    ).read_text()
    page = (
        FRONTEND / "app/dashboard/strategies/_StrategiesPage/StrategiesPageSection1.tsx"
    ).read_text()

    assert "Select Strategy" not in controls
    assert "onSelect" not in controls
    assert "<Switch" in controls
    assert "onToggleLive" in controls
    assert "handleToggleLive" in page


def test_strategies_page_does_not_render_expanded_details_panel():
    page = (FRONTEND / "app/dashboard/strategies/page.tsx").read_text()
    cards = (
        FRONTEND / "app/dashboard/strategies/_StrategiesPage/StrategiesPageSection1.tsx"
    ).read_text()

    assert "StrategyDetailsPanel" not in page
    assert "View full strategy, code & backtests" not in cards


def test_strategies_page_links_to_stored_backtests():
    page = (FRONTEND / "app/dashboard/strategies/page.tsx").read_text()

    assert 'href="/dashboard/backtests"' in page
    assert "Stored backtests" in page
