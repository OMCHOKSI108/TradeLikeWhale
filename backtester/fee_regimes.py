"""Fee regimes recorded side by side in every persisted backtest report.

Delta Exchange charges percentage maker/taker fees plus GST on those fees,
while the MT5/ECN profile charges a per-lot commission. A single simulation
cannot answer both questions, so each report stores one result block per
regime.

The regimes reuse the validated profiles in ``backtester/costs.yaml``. Delta's
spread/slippage assumptions remain separate from its percentage fee fields;
verified product metadata can override the maker/taker/GST rates for a symbol.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from backtester.config import BacktestConfig, Costs
from backtester.costs import load_cost_profile

__all__ = ["FEE_REGIMES", "FeeRegime", "config_for", "metrics_by_regime"]

RESULTS = Callable[[BacktestConfig, str], Any]


@dataclass(frozen=True, slots=True)
class FeeRegime:
    key: str
    label: str
    profile: str

    def costs(self) -> Costs:
        values = load_cost_profile(self.profile)
        return Costs(
            spread_bps=values["spread_bps"],
            slippage_bps=values["slippage_bps"],
            commission_per_lot=values["commission_per_lot"],
            funding_per_lot_per_day=values["funding_per_lot_per_day"],
            maker_fee_rate=values.get("maker_fee_rate", 0.0),
            taker_fee_rate=values.get("taker_fee_rate", 0.0),
            gst_rate=values.get("gst_rate", 0.0),
        )


FEE_REGIMES: tuple[FeeRegime, ...] = (
    FeeRegime("trading_fees", "Trading fees (MT5/ECN profile)", "mt5"),
    FeeRegime("delta_fees_taxes", "Delta Exchange fees & taxes (Delta profile)", "delta"),
)


def config_for(config: BacktestConfig, regime: FeeRegime) -> BacktestConfig:
    """Same strategy, data, sizing, and risk; only the cost regime changes."""
    costs = replace(regime.costs(), delay_bars=config.costs.delay_bars)
    return replace(config, costs=costs, cost_profile=regime.profile)


def metrics_by_regime(
    result: Any,
    calendar: str,
    runner: RESULTS,
) -> list[dict[str, Any]]:
    """Return one result block per regime, reusing the primary run if it matches."""
    blocks: list[dict[str, Any]] = []
    for regime in FEE_REGIMES:
        if result.config.cost_profile == regime.profile:
            metrics = result.metrics
        else:
            metrics = runner(config_for(result.config, regime), calendar).metrics
        blocks.append(
            {
                "key": regime.key,
                "label": regime.label,
                "cost_profile": regime.profile,
                "costs": load_cost_profile(regime.profile),
                "metrics": metrics,
            }
        )
    return blocks
