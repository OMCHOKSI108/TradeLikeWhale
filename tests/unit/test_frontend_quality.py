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
    provider = (FRONTEND / "components/providers.tsx").read_text()
    table = (FRONTEND / "app/dashboard/watchlist/_WatchlistPage/WatchlistTable.tsx").read_text()
    connection = (FRONTEND / "components/ConnectionStatus.tsx").read_text()

    assert "refetchIntervalInBackground: true" in hook
    assert "source === 'delta' ? false : 1000" in hook
    assert "MarketDataStreamProvider" in provider
    assert "market_open" in hook
    assert "Market closed" in table
    assert "bg-[var(--terminal-gray-100)]" in table
    assert "source" in connection
    assert "/api/connection" in connection


def test_market_stream_normalizes_backend_delta_record_fields():
    provider = (FRONTEND / "components/MarketDataStreamProvider.tsx").read_text()

    assert "item.last_price" in provider
    assert "item.day_change" in provider
    assert "item.status" in provider


def test_watchlist_summary_neutralizes_closed_market_change_colors():
    summary = (FRONTEND / "app/dashboard/_DashboardPage/WatchlistSummaryCard.tsx").read_text()

    assert "const marketOpen = item.available && item.market_open !== false;" in summary
    assert "const tone = marketOpen ? changeToneClass(item.change)" in summary
    assert "const positive = marketOpen &&" in summary
    assert "const negative = marketOpen &&" in summary
    assert "Market closed" in summary


def test_dashboard_daily_loss_shows_signed_amount_and_equity_percentage():
    section = (FRONTEND / "app/dashboard/_DashboardPage/DashboardPageSection2.tsx").read_text()

    assert "const dailyLoss = (riskStatus.daily_loss || 0) * -1;" in section
    assert "riskStatus.account_equity" in section
    assert "dailyLossPercent" in section
    assert "Math.abs(dailyLoss).toFixed(2)" in section
    assert "dailyLossPercent.toFixed(2)" in section


def test_overview_removes_strategy_overview_quick_actions_and_engine_labels():
    section1 = (FRONTEND / "app/dashboard/_DashboardPage/DashboardPageSection1.tsx").read_text()
    overview = (FRONTEND / "app/dashboard/_DashboardPage/DashboardPageSection4.tsx").read_text()
    layout = (FRONTEND / "components/layout/DashboardLayout.tsx").read_text()

    assert "Engine Status" not in section1
    assert "DashboardPageSection2" not in overview
    assert "DashboardPageSection3" not in overview
    assert "Engine active" not in layout
    assert "Engine stopped" not in layout


def test_dashboard_hides_research_and_configuration_navigation_entries():
    layout = (FRONTEND / "components/layout/DashboardLayout.tsx").read_text()

    assert "{ name: 'Research'" not in layout
    assert "{ name: 'Configuration'" not in layout


def test_full_page_loader_is_a_centered_traditional_circle():
    loader = (FRONTEND / "components/CenteredLoader.tsx").read_text()

    assert "LoaderCircle" in loader
    assert "animate-spin" in loader
    assert "items-center" in loader
    assert "justify-center" in loader
    assert 'role="status"' in loader


def test_backtests_exposes_symbol_filter_and_passes_it_to_the_query():
    page = (FRONTEND / "app/dashboard/backtests/page.tsx").read_text()
    filters = (FRONTEND / "app/dashboard/backtests/_BacktestsPage/BacktestsFilters.tsx").read_text()
    state = (
        FRONTEND / "app/dashboard/backtests/_BacktestsPage/useBacktestsPageState.tsx"
    ).read_text()

    assert "<BacktestsFilters" in page
    assert "onChange={value => onChange('symbol', value)}" in filters
    assert "symbol: ''" in state
    assert "Object.entries(filters)" in state


def test_month_detail_renders_day_wise_heatmap_instead_of_trade_history_table():
    detail = (
        FRONTEND / "app/dashboard/backtests/_BacktestsPage/BacktestsMonthDetail.tsx"
    ).read_text()
    analytics = (FRONTEND / "app/dashboard/backtests/_BacktestsPage/analytics.ts").read_text()

    assert "Day-wise performance" in detail
    assert "byDay" in analytics
    assert "<table" not in detail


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


def test_overview_broker_switch_controls_shared_market_source():
    switcher = (FRONTEND / "components/BrokerSwitcher.tsx").read_text()
    hook = (FRONTEND / "hooks/useWatchlist.ts").read_text()
    watchlist = (FRONTEND / "app/dashboard/watchlist/page.tsx").read_text()

    assert "trading_provider" in switcher
    assert "MT5" in switcher and "Delta" in switcher
    assert "useConfig" in hook
    assert "config?.trading_provider" in hook
    assert "Data source" not in watchlist
    assert "Watchlist data source" not in watchlist


def test_broker_switcher_is_global_in_dashboard_header():
    layout = (FRONTEND / "components/layout/DashboardLayout.tsx").read_text()
    overview = (FRONTEND / "app/dashboard/_DashboardPage/DashboardPageSection4.tsx").read_text()

    assert "BrokerSwitcher" in layout
    assert "<BrokerSwitcher />" in layout
    assert "<BrokerSwitcher />" not in overview


def test_broker_switcher_uses_supplied_broker_logos():
    switcher = (FRONTEND / "components/BrokerSwitcher.tsx").read_text()

    assert "MetaTrader_5_Clear_240px.png" in switcher
    assert "e090433b68c9cdc697399924d0261ab7b633ee44.png" in switcher
    assert 'alt="MetaTrader 5"' in switcher
    assert 'alt="Delta Exchange"' in switcher


def test_overview_connection_status_uses_selected_broker_source():
    overview = (FRONTEND / "app/dashboard/_DashboardPage/DashboardPageSection4.tsx").read_text()

    assert "configData" in overview
    assert "<ConnectionStatus source={brokerSource} />" in overview


def test_trade_history_uses_execution_source_and_explicit_unavailable_values():
    definitions = (
        FRONTEND / "app/dashboard/trades/history/_TradeHistoryPage/definitions.tsx"
    ).read_text()
    table = (
        FRONTEND / "app/dashboard/trades/history/_TradeHistoryPage/TradeHistoryPageSection2.tsx"
    ).read_text()
    details = (
        FRONTEND / "app/dashboard/trades/history/_TradeHistoryPage/TradeHistoryPageSection4.tsx"
    ).read_text()

    assert "execution_source: string" in definitions
    assert ">Source</th>" in table
    assert ">Strategy</th>" not in table
    assert "trade.execution_source" in table
    assert "N/A" in table
    assert "Execution source" in details
    assert "selectedTrade.execution_source" in details
    assert "<Label" in details


def test_trade_actions_use_dashboard_confirmation_instead_of_browser_prompts():
    state = (FRONTEND / "app/dashboard/trades/_TradesPage/useTradesPageState.tsx").read_text()
    section = (FRONTEND / "app/dashboard/trades/_TradesPage/TradesPageSection1.tsx").read_text()

    assert "window.confirm" not in state
    assert 'role="dialog"' in section
    assert "confirmation" in section
