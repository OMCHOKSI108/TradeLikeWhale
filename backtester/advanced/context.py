"""Strategy/contract context resolution for centralized Advanced backtests."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, replace
from typing import Any

import pandas as pd

from backtester.advanced.engine import AdvancedMonth, simulate_month
from backtester.advanced.luxalgo_signals import LuxAlgoAdvancedDecider
from backtester.advanced.models import AdvancedConfig, LuxAlgoAdvancedConfig
from backtester.advanced.report import metrics
from backtester.simple.bundle import contract_for, load_parameters
from backtester.simple.costs import CostProfile, regimes
from backtester.simple.data import Series, load_series
from backtester.simple.decision import Decider
from backtester.simple.manifest import contract_payload
from backtester.simple.models import WEEKEND_WEEKDAYS, EngineSettings
from backtester.simple.strategies import build_decider
from backtester.simple.trades import SimpleTrade


def month_indices(frame: pd.DataFrame) -> list[tuple[str, list[int]]]:
    months = pd.to_datetime(frame["ts"], utc=True).dt.strftime("%Y-%m")
    groups: dict[str, list[int]] = {}
    for index, month in enumerate(months):
        groups.setdefault(str(month), []).append(index)
    return list(groups.items())


def resolve_decider(
    symbol: str, timeframe: str, config: AdvancedConfig | LuxAlgoAdvancedConfig
) -> tuple[str, Decider, dict[str, Any]]:
    if isinstance(config, LuxAlgoAdvancedConfig):
        return "Luxalgo", LuxAlgoAdvancedDecider(config), asdict(config)
    parameters = load_parameters(config.strategy, symbol, config.parameters, timeframe)
    return config.strategy, build_decider(config.strategy, parameters), parameters


def resolve_profile_inputs(
    symbol: str,
    timeframe: str,
    *,
    data_dir: str,
    config: AdvancedConfig | LuxAlgoAdvancedConfig,
) -> tuple[tuple[CostProfile, ...], dict[str, Any], dict[str, Series]]:
    raw_profiles = tuple(
        p for p in regimes() if config.broker == "both" or p.profile == config.broker
    )
    start = config.start if isinstance(config, AdvancedConfig) else None
    end = config.end if isinstance(config, AdvancedConfig) else None
    csv_path = config.csv if isinstance(config, AdvancedConfig) else None
    series_by_profile = {
        p.profile: load_series(
            symbol,
            timeframe,
            data_dir=data_dir,
            start=start,
            end=end,
            path=csv_path,
            broker=p.profile,
        )
        for p in raw_profiles
    }
    contracts = {
        p.profile: contract_for(
            series_by_profile[p.profile].data_symbol or series_by_profile[p.profile].symbol,
            broker=p.profile,
        )
        for p in raw_profiles
    }
    if config.leverage is not None:
        contracts = {k: replace(v, leverage=config.leverage) for k, v in contracts.items()}
    profiles = tuple(p.for_contract(contracts[p.profile]) for p in raw_profiles)
    return profiles, contracts, series_by_profile


def build_settings(
    *,
    strategy: str,
    symbol: str,
    timeframe: str,
    profile: str,
    contract: Any,
    config: AdvancedConfig | LuxAlgoAdvancedConfig,
) -> EngineSettings:
    sizing = config.sizing if isinstance(config, AdvancedConfig) else "risk_percent"
    lot = config.lot if isinstance(config, AdvancedConfig) else contract.lot_min
    mmr = (
        config.maintenance_margin_rate
        if isinstance(config, AdvancedConfig) and config.maintenance_margin_rate is not None
        else contract.maintenance_margin_rate
    )
    weekon = (
        bool(config.weekon or (config.parameters or {}).get("weekon", False))
        if isinstance(config, AdvancedConfig)
        else False
    )
    return EngineSettings(
        symbol=symbol,
        timeframe=timeframe,
        strategy_id=strategy,
        regime=profile,
        initial_balance=config.monthly_reset_balance,
        sizing_mode=sizing,
        lot=lot,
        risk_percent=config.risk_percent,
        max_loss_per_trade=config.max_loss_per_trade,
        contract=contract,
        min_history=0,
        maintenance_margin_rate=mmr,
        no_trade_weekdays=WEEKEND_WEEKDAYS if weekon else (),
    )


def run_profile(
    prepared: pd.DataFrame,
    groups: Sequence[tuple[str, list[int]]],
    *,
    strategy: str,
    decider: Decider,
    series: Series,
    profile: CostProfile,
    contract: Any,
    config: AdvancedConfig | LuxAlgoAdvancedConfig,
) -> dict[str, Any]:
    settings = build_settings(
        strategy=strategy,
        symbol=series.symbol,
        timeframe=series.timeframe,
        profile=profile.profile,
        contract=contract,
        config=config,
    )
    months: list[AdvancedMonth] = []
    trades: list[SimpleTrade] = []
    trade_number = 1
    for month, indices in groups:
        month_result, month_trades, trade_number = simulate_month(
            prepared,
            indices,
            decider=decider,
            month=month,
            settings=settings,
            costs=profile,
            trade_number_start=trade_number,
        )
        months.append(month_result)
        trades.extend(month_trades)
    summary = metrics(months, trades, config.monthly_reset_balance)
    summary["strategy"] = strategy
    summary["broker"] = profile.profile
    return {
        "profile": profile.profile,
        "data": series.meta(),
        "costs": profile.meta(),
        "contract": contract_payload(contract),
        "months": months,
        "trades": trades,
        "summary": summary,
    }


__all__ = [
    "build_settings",
    "month_indices",
    "resolve_decider",
    "resolve_profile_inputs",
    "run_profile",
]
