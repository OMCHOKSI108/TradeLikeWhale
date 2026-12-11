"""Human-readable assumptions recorded with reproducible backtest reports."""

from typing import Any

from backtester.config import BacktestConfig


def build(config: BacktestConfig, calendar: str) -> dict[str, Any]:
    costs = config.costs
    return {
        "signal_timing": "indicators and signal use the closed bar only",
        "fill_model": f"market fill at next bar open after {costs.delay_bars} bar delay",
        "spread": (
            f"{costs.spread} absolute"
            if costs.spread is not None
            else f"{costs.spread_bps if costs.spread_bps is not None else 'symbol default'} bps"
        ),
        "slippage_bps": costs.slippage_bps,
        "commission_per_lot": (
            costs.commission_per_lot
            if costs.commission_per_lot is not None
            else "symbol default"
        ),
        "funding_per_lot_per_day": costs.funding_per_lot_per_day,
        "stop_rule": "if stop and target are both touched in one bar, stop is assumed first",
        "gaps": "gapped stops fill at the bar open, never at a better price",
        "sizing": config.sizing.mode,
        "risk_percent_of_balance": config.sizing.risk_percent,
        "fixed_lot": config.sizing.lot,
        "max_positions": config.max_positions,
        "max_positions_per_symbol": config.max_positions_per_symbol,
        "annualization_calendar": calendar,
        "sharpe_window": "all simulated bar returns, including the indicator warmup",
        "data_source": "local historical CSV or Parquet; sorted, deduplicated, UTC",
        "safety": "no broker connection, no live orders, ALLOW_LIVE_TRADING untouched",
    }
