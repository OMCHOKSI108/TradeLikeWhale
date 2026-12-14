"""Runner for the isolated Advanced LuxAlgo Delta workflow."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

import pandas as pd

from backtester.advanced.engine import AdvancedMonth, simulate_month
from backtester.advanced.luxalgo_signals import prepare_luxalgo
from backtester.advanced.models import LuxAlgoAdvancedConfig
from backtester.advanced.report import metrics, write_artifacts
from backtester.delta_contracts import delta_contract_for
from backtester.simple.costs import regimes
from backtester.simple.data import Series, load_series
from backtester.simple.manifest import contract_payload
from backtester.simple.trades import SimpleTrade


def _sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _month_indices(frame: pd.DataFrame) -> list[tuple[str, list[int]]]:
    months = pd.to_datetime(frame["ts"], utc=True).dt.strftime("%Y-%m")
    groups: dict[str, list[int]] = {}
    for index, month in enumerate(months):
        groups.setdefault(str(month), []).append(index)
    return list(groups.items())


def _run_id(
    *,
    symbol: str,
    timeframe: str,
    series: Series,
    config: LuxAlgoAdvancedConfig,
    contract: object,
    pine_hash: str,
) -> str:
    payload = {
        "engine": "advanced-luxalgo-monthly-v1",
        "symbol": symbol,
        "timeframe": timeframe,
        "data": series.meta(),
        "config": asdict(config),
        "contract": contract_payload(contract),
        "pine_hash": pine_hash,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[
        :12
    ]


def run_advanced(
    *,
    symbol: str,
    timeframe: str,
    config: LuxAlgoAdvancedConfig | None = None,
    data_dir: str = "data",
    output: str = "advanced_backtests",
) -> tuple[Path, dict[str, object]]:
    config = config or LuxAlgoAdvancedConfig()
    if config.broker != "delta":
        raise ValueError("Advanced runner only supports Delta")
    series = load_series(symbol, timeframe, data_dir=data_dir, broker="delta")
    product = delta_contract_for(series.symbol)
    contract = product.as_contract()
    if config.leverage is not None:
        contract = replace(contract, leverage=config.leverage)
    delta_costs = next(profile for profile in regimes() if profile.profile == "delta").for_contract(
        contract
    )
    prepared = prepare_luxalgo(series.frame, config)
    prepared.attrs["symbol"] = series.symbol
    prepared.attrs["timeframe"] = series.timeframe
    pine_path = Path("research/catalog/LUXALGO.pine").resolve()
    pine_hash = _sha256(pine_path)
    run_id = _run_id(
        symbol=series.symbol,
        timeframe=series.timeframe,
        series=series,
        config=config,
        contract=contract,
        pine_hash=pine_hash,
    )
    months: list[AdvancedMonth] = []
    trades: list[SimpleTrade] = []
    trade_number = 1
    for month, indices in _month_indices(prepared):
        month_result, month_trades, trade_number = simulate_month(
            prepared,
            indices,
            month=month,
            config=config,
            contract=contract,
            costs=delta_costs,
            trade_number_start=trade_number,
        )
        months.append(month_result)
        trades.extend(month_trades)
    summary = metrics(months, trades, config.monthly_reset_balance)
    data = series.meta()
    config_payload = asdict(config)
    manifest = {
        "engine": "advanced-luxalgo-monthly-v1",
        "tag": "Advanced",
        "strategy": "LUXALGO",
        "broker": "delta",
        "run_id": run_id,
        "symbol": series.symbol,
        "timeframe": series.timeframe,
        "data": data,
        "pine_source": str(pine_path),
        "pine_sha256": pine_hash,
        "parameters": config_payload,
        "contract": contract_payload(contract),
        "costs": delta_costs.meta(),
        "monthly_policy": {
            "reset_balance": config.monthly_reset_balance,
            "surplus": "withdraw",
            "shortfall": "deposit",
        },
    }
    directory = (
        Path(output) / "Advanced" / "LUXALGO" / f"{series.symbol}_{series.timeframe}_{run_id}"
    )
    write_artifacts(
        directory,
        run_id=run_id,
        symbol=series.symbol,
        timeframe=series.timeframe,
        data=data,
        config=config_payload,
        summary=summary,
        months=months,
        trades=trades,
        manifest=manifest,
    )
    return directory, summary


__all__ = ["run_advanced"]
