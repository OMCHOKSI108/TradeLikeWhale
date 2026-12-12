from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "apps/frontend/src"


def test_connection_status_defers_initial_effect_update():
    source = (FRONTEND / "components/ConnectionStatus.tsx").read_text()

    assert "window.setTimeout" in source
    assert "    checkConnection();" not in source


def test_strategy_details_memoizes_required_backtests():
    source = (
        FRONTEND / "app/dashboard/strategies/_StrategiesPage/StrategyDetailsPanel.tsx"
    ).read_text()

    assert "const required = useMemo(" in source


def test_watchlist_labels_follow_selected_data_source():
    table = (FRONTEND / "app/dashboard/watchlist/_WatchlistPage/WatchlistTable.tsx").read_text()
    summary = (FRONTEND / "app/dashboard/_DashboardPage/WatchlistSummaryCard.tsx").read_text()

    assert "data?.source" in table
    assert "data?.source" in summary
    assert "Live MT5 Watchlist" not in table
    assert "Live MT5 quotes" not in summary


def test_watchlist_renders_market_status_and_keeps_quotes_polling_in_background():
    hook = (FRONTEND / "hooks/useWatchlist.ts").read_text()
    table = (FRONTEND / "app/dashboard/watchlist/_WatchlistPage/WatchlistTable.tsx").read_text()
    connection = (FRONTEND / "components/ConnectionStatus.tsx").read_text()

    assert "refetchIntervalInBackground: true" in hook
    assert "market_open" in hook
    assert "Market closed" in table
    assert "bg-[var(--terminal-gray-100)]" in table
    assert "source" in connection
    assert "/api/watchlist" in connection


def test_config_exposes_independent_broker_toggles():
    section = (FRONTEND / "app/dashboard/config/_ConfigPage/ConfigPageSection1.tsx").read_text()
    state = (FRONTEND / "app/dashboard/config/_ConfigPage/useConfigPageState.tsx").read_text()

    assert "MT5 Trading" in section
    assert "Delta Trading" in section
    assert "mt5TradingEnabled" in state
    assert "deltaTradingEnabled" in state
    assert "tradingProvider" in state
    assert "Execution mode" in section
    assert "currentConfig.trading_mode" in state
