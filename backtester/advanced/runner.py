"""Centralized runner for strategy-agnostic monthly-reset Advanced backtests."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from backtester.advanced.context import (
    month_indices,
    resolve_decider,
    resolve_profile_inputs,
    run_profile,
)
from backtester.advanced.models import AdvancedConfig, LuxAlgoAdvancedConfig
from backtester.advanced.output import write_artifacts
from backtester.simple.manifest import code_hash, contract_payload, make_run_id, pine_source
from backtester.simple.output import canonical_trades_path
from backtester.simple.trades import write_trades

PINE_SOURCE = "strategies/Luxalgo/pinescript/luxalgo.pine"


def run_advanced(
    *,
    symbol: str,
    timeframe: str,
    config: AdvancedConfig | LuxAlgoAdvancedConfig | None = None,
    data_dir: str = "data",
    output: str = "strategies",
) -> tuple[Path, dict[str, Any]]:
    config = config or AdvancedConfig()
    profiles, contracts, series_by_profile = resolve_profile_inputs(
        symbol, timeframe, data_dir=data_dir, config=config
    )
    series = series_by_profile[profiles[0].profile]
    strategy, decider, parameters = resolve_decider(series.symbol, series.timeframe, config)

    prepared_cache: dict[str, Any] = {}
    groups_cache: dict[str, list[tuple[str, list[int]]]] = {}
    for profile_series in series_by_profile.values():
        if profile_series.path not in prepared_cache:
            prepared = decider.prepare(profile_series.frame)
            prepared_cache[profile_series.path] = prepared
            groups_cache[profile_series.path] = month_indices(prepared)

    source_pine = pine_source(strategy)
    config_payload = asdict(config)
    data_by_regime = {k: v.meta() for k, v in series_by_profile.items()}
    run_id = make_run_id(
        {
            "engine": "advanced-monthly-v2",
            "strategy": strategy,
            "symbol": series.symbol,
            "timeframe": series.timeframe,
            "data": series.meta(),
            "data_by_regime": data_by_regime,
            "config": config_payload,
            "parameters": parameters,
            "contracts": {k: contract_payload(v) for k, v in contracts.items()},
            "code_hash": code_hash(strategy=strategy),
            "pine_source": source_pine,
        }
    )

    blocks: list[dict[str, Any]] = []
    for profile in profiles:
        profile_series = series_by_profile[profile.profile]
        block = run_profile(
            prepared_cache[profile_series.path],
            groups_cache[profile_series.path],
            strategy=strategy,
            decider=decider,
            series=profile_series,
            profile=profile,
            contract=contracts[profile.profile],
            config=config,
        )
        canonical_path = canonical_trades_path(
            Path(output),
            strategy=strategy,
            symbol=profile_series.symbol,
            timeframe=profile_series.timeframe,
            profile=profile.profile,
            profile_count=len(profiles),
            mode="advanced",
        )
        canonical_path.parent.mkdir(parents=True, exist_ok=True)
        write_trades(block["trades"], canonical_path)
        block["canonical_trades_file"] = str(canonical_path)
        blocks.append(block)

    directory = Path(output) / strategy / "trades" / f"{series.symbol}_{series.timeframe}_{run_id}"
    manifest: dict[str, Any] = {
        "engine": "advanced-monthly-v2",
        "tag": "Advanced",
        "strategy": strategy,
        "broker": config.broker,
        "run_id": run_id,
        "symbol": series.symbol,
        "timeframe": series.timeframe,
        "data": series.meta(),
        "data_by_regime": data_by_regime,
        "parameters": parameters,
        "config": config_payload,
        "pine_source": source_pine,
        "code_hash": code_hash(strategy=strategy),
        "contracts": {k: contract_payload(v) for k, v in contracts.items()},
        "costs": {b["profile"]: b["costs"] for b in blocks},
        "monthly_policy": {
            "reset_balance": config.monthly_reset_balance,
            "surplus": "withdraw",
            "shortfall": "deposit",
        },
    }
    write_artifacts(
        directory,
        run_id=run_id,
        strategy=strategy,
        broker=config.broker,
        symbol=series.symbol,
        timeframe=series.timeframe,
        data=series.meta(),
        config=config_payload,
        blocks=blocks,
        manifest=manifest,
        series=series,
        output_root=Path(output),
    )
    if len(blocks) == 1:
        summary = dict(blocks[0]["summary"])
        summary["canonical_trades_file"] = blocks[0]["canonical_trades_file"]
        return directory, summary
    return directory, {
        "mode": "ADVANCED_MONTHLY_RESET",
        "strategy": strategy,
        "broker": config.broker,
        "initial_monthly_balance": config.monthly_reset_balance,
        "regimes": {
            b["profile"]: {
                **b["summary"],
                "canonical_trades_file": b["canonical_trades_file"],
            }
            for b in blocks
        },
    }


__all__ = ["PINE_SOURCE", "run_advanced"]
