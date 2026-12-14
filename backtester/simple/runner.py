"""Orchestrate one simple backtest: load, decide, simulate, write.

The runner owns the two fee regimes.  The strategy, data slice and sizing are
identical between them, so the difference in the report is purely the cost
profile.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from backtester.simple.bundle import contract_for, load_parameters
from backtester.simple.costs import CostProfile, regimes
from backtester.simple.data import Series, load_series
from backtester.simple.engine import run_simple as run_engine
from backtester.simple.manifest import code_hash, contract_payload, make_run_id, manifest
from backtester.simple.metrics import split_summary, summarize
from backtester.simple.models import Contract, EngineSettings
from backtester.simple.output import write_run_artifacts
from backtester.simple.report import write_equity
from backtester.simple.strategies import build_decider
from backtester.simple.trades import write_trades


@dataclass(frozen=True, slots=True)
class RunRequest:
    strategy: str = "TrendlineBreakTrendVol"
    symbol: str = "XAUUSD"
    timeframe: str = "15min"
    start: str | None = None
    end: str | None = None
    split: str | None = None
    initial_balance: float = 10_000.0
    leverage: float | None = None
    maintenance_margin_rate: float | None = None
    sizing: str = "risk_percent"
    lot: float = 0.01
    risk_percent: float | None = None
    max_loss_per_trade: float = 0.0
    broker: str = "both"
    data_dir: str = "data"
    output: str = "strategies"
    parameters: dict[str, Any] | None = None
    csv: str | None = None

    def __post_init__(self) -> None:
        if self.initial_balance <= 0:
            raise ValueError("initial_balance must be positive")
        if self.leverage is not None and self.leverage <= 0:
            raise ValueError("leverage must be positive")
        if self.maintenance_margin_rate is not None and self.maintenance_margin_rate < 0:
            raise ValueError("maintenance_margin_rate must not be negative")
        if self.max_loss_per_trade < 0:
            raise ValueError("max_loss_per_trade must not be negative")
        if self.broker not in {"mt5", "delta", "both"}:
            raise ValueError("broker must be mt5, delta, or both")


@dataclass(slots=True)
class RunOutcome:
    run_id: str
    directory: Path
    series: Series
    blocks: list[dict[str, Any]] = field(default_factory=list)


def _settings(
    request: RunRequest,
    series: Series,
    contract: Contract,
    regime: CostProfile,
    risk_percent: float,
    min_history: int,
) -> EngineSettings:
    return EngineSettings(
        symbol=series.symbol,
        timeframe=series.timeframe,
        strategy_id=request.strategy,
        regime=regime.profile,
        initial_balance=request.initial_balance,
        sizing_mode=request.sizing,
        lot=request.lot,
        risk_percent=risk_percent,
        max_loss_per_trade=request.max_loss_per_trade,
        contract=contract,
        min_history=min_history,
        maintenance_margin_rate=(
            request.maintenance_margin_rate
            if request.maintenance_margin_rate is not None
            else contract.maintenance_margin_rate
        ),
    )


def run_simple(request: RunRequest) -> RunOutcome:
    """Run both fee regimes over one series and write the run directory."""
    parameters = load_parameters(request.strategy, request.symbol, request.parameters)
    series = load_series(
        request.symbol,
        request.timeframe,
        data_dir=request.data_dir,
        start=request.start,
        end=request.end,
        path=request.csv,
        broker=request.broker,
    )
    decider = build_decider(request.strategy, parameters)
    prepared = decider.prepare(series.frame)
    base_contract = contract_for(
        series.symbol, broker="delta" if request.broker == "delta" else None
    )
    risk_percent = float(
        request.risk_percent
        if request.risk_percent is not None
        else parameters.get("risk_percent", 1.0)
    )
    all_profiles = regimes()
    profiles = tuple(
        profile
        for profile in all_profiles
        if request.broker == "both" or profile.profile == request.broker
    )
    contracts = {
        profile.profile: contract_for(series.symbol, broker=profile.profile) for profile in profiles
    }
    if request.leverage is not None:
        contracts = {
            name: replace(contract, leverage=request.leverage)
            for name, contract in contracts.items()
        }
    profiles = tuple(profile.for_contract(contracts[profile.profile]) for profile in profiles)
    fingerprint = {
        "engine": "simple-v1",
        "strategy": request.strategy,
        "symbol": series.symbol,
        "timeframe": series.timeframe,
        "data_source": series.source,
        "data_path": series.path,
        "data_sha256": series.sha256,
        "rows": series.rows,
        "start": series.start,
        "end": series.end,
        "parameters": parameters,
        "sizing": [
            request.sizing,
            request.lot,
            risk_percent,
            request.max_loss_per_trade,
            request.initial_balance,
        ],
        "broker": request.broker,
        "leverage": request.leverage,
        "maintenance_margin_rate": request.maintenance_margin_rate,
        "contracts": {name: contract_payload(contract) for name, contract in contracts.items()},
        "code_hash": code_hash(strategy=request.strategy),
    }
    run_id = make_run_id(fingerprint)
    directory = (
        Path(request.output)
        / request.strategy
        / "trades"
        / f"{series.symbol}_{series.timeframe}_{run_id}"
    )
    directory.mkdir(parents=True, exist_ok=True)
    outcome = RunOutcome(run_id=run_id, directory=directory, series=series)
    stem = f"{series.symbol}_{series.timeframe}"

    for profile in profiles:
        contract = contracts[profile.profile]
        settings = _settings(
            request,
            series,
            contract,
            profile,
            risk_percent,
            getattr(decider, "min_history", 200),
        )
        result = run_engine(prepared, decider, settings, profile)
        trades_file = f"trades_{stem}_{profile.profile}.csv"
        write_trades(result.trades, directory / trades_file)
        write_equity(result.snapshots, directory / f"equity_curve_{profile.profile}.csv")
        outcome.blocks.append(
            {
                "key": profile.key,
                "label": profile.label,
                "profile": profile.profile,
                "costs": profile.meta(),
                "contract": contract_payload(contract),
                "metrics": summarize(result, settings),
                "split": split_summary(result, settings, request.split),
                "trades_file": trades_file,
                "equity_file": f"equity_curve_{profile.profile}.csv",
                "signals": result.signals,
                "rejections": result.rejections,
                "trades": result.trades,
                "snapshots": result.snapshots,
            }
        )

    record = manifest(
        request=request,
        series=series,
        parameters=parameters,
        contract=contracts.get("mt5", base_contract),
        contracts=contracts,
        regimes=profiles,
        split=request.split,
        run_id=run_id,
    )
    write_run_artifacts(
        directory,
        record=record,
        run_id=run_id,
        request=request,
        series=series,
        parameters=parameters,
        blocks=outcome.blocks,
    )
    return outcome


__all__ = ["RunOutcome", "RunRequest", "run_simple"]
