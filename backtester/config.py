"""Validated, explicit backtest configuration.

This module is the canonical configuration boundary for the v2 backtester.
It contains no live-trading switches.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from backend.core.strategies.parameters import TIMEFRAMES, validate_parameters
from backtester.costs import load_cost_profile
from backtester.specs import SymbolSpec, canonical_symbol, spec_for


@dataclass(frozen=True, slots=True)
class Sizing:
    mode: str = "fixed"
    lot: float = 0.01
    risk_percent: float = 1.0

    def __post_init__(self) -> None:
        if self.mode not in {"fixed", "risk_percent"}:
            raise ValueError("sizing.mode must be fixed or risk_percent")
        if not 0 < self.lot <= 100:
            raise ValueError("sizing.lot must be in (0, 100]")
        if not 0 < self.risk_percent <= 100:
            raise ValueError("sizing.risk_percent must be in (0, 100]")


@dataclass(frozen=True, slots=True)
class Costs:
    spread: float | None = None
    spread_bps: float | None = None
    slippage_bps: float = 1.0
    commission_per_lot: float | None = None
    funding_per_lot_per_day: float = 0.0
    maker_fee_rate: float = 0.0
    taker_fee_rate: float = 0.0
    gst_rate: float = 0.0
    delay_bars: int = 1

    def __post_init__(self) -> None:
        for name in (
            "spread",
            "spread_bps",
            "slippage_bps",
            "commission_per_lot",
            "maker_fee_rate",
            "taker_fee_rate",
            "gst_rate",
        ):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"costs.{name} cannot be negative")
        if self.delay_bars < 1:
            raise ValueError("costs.delay_bars must be >= 1 so signals use closed bars")


@dataclass(frozen=True, slots=True)
class Risk:
    sl_atr: float = 1.5
    tp_atr: float = 2.0

    def __post_init__(self) -> None:
        if self.sl_atr <= 0 or self.tp_atr <= 0:
            raise ValueError("risk multipliers must be positive")


@dataclass(frozen=True, slots=True)
class BacktestConfig:
    symbol: str
    timeframe: str
    start: str | None = None
    end: str | None = None
    initial_balance: float = 10000.0
    leverage: float | None = None
    strategy: str | None = "EnsembleBestStrategy"
    parameters: dict[str, Any] = field(default_factory=dict)
    sizing: Sizing = field(default_factory=Sizing)
    costs: Costs = field(default_factory=Costs)
    risk: Risk = field(default_factory=Risk)
    max_positions: int = 5
    max_positions_per_symbol: int = 1
    max_margin_usage: float = 1.0
    seed: int = 42
    output_dir: str = "reports"
    data_dir: str | None = None
    spec_overrides: dict[str, float] = field(default_factory=dict)
    cost_profile: str | None = None

    def __post_init__(self) -> None:
        canonical_symbol(self.symbol)
        if self.timeframe not in TIMEFRAMES:
            raise ValueError(f"Unsupported timeframe: {self.timeframe}")
        if not 0 < self.initial_balance <= 1_000_000_000:
            raise ValueError("initial_balance must be positive")
        if self.leverage is not None and self.leverage <= 0:
            raise ValueError("leverage must be positive")
        if not 1 <= self.max_positions <= 100:
            raise ValueError("max_positions must be between 1 and 100")
        if not 1 <= self.max_positions_per_symbol <= self.max_positions:
            raise ValueError("max_positions_per_symbol must be <= max_positions")
        if not 0 < self.max_margin_usage <= 1:
            raise ValueError("max_margin_usage must be in (0, 1]")
        if self.seed < 0:
            raise ValueError("seed cannot be negative")
        if self.cost_profile is not None:
            load_cost_profile(self.cost_profile)
        validate_parameters(self.parameters | {"timeframe": self.timeframe})

    @property
    def run_name(self) -> str:
        start = (self.start or "full").replace(":", "").replace("-", "")
        end = (self.end or "latest").replace(":", "").replace("-", "")
        return f"backtest_{canonical_symbol(self.symbol)}_{self.timeframe}_{start}_{end}"

    def spec(self) -> SymbolSpec:
        values = asdict(spec_for(self.symbol))
        for name, value in self.spec_overrides.items():
            if name not in values:
                raise ValueError(f"Unknown spec override: {name}")
            values[name] = value
        if self.leverage is not None:
            values["margin_rate"] = 1.0 / self.leverage
        spec = SymbolSpec(**values)
        if spec.contract_size <= 0 or spec.margin_rate <= 0:
            raise ValueError("contract_size and margin_rate must be positive")
        if not 0 < spec.lot_min <= spec.lot_max or spec.lot_step <= 0:
            raise ValueError("Invalid lot limits")
        return spec

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _section(data: dict[str, Any], key: str, allowed: set[str]) -> dict[str, Any]:
    value = data.get(key, {})
    if not isinstance(value, dict):
        raise ValueError(f"config.{key} must be an object")
    unknown = set(value) - allowed
    if unknown:
        raise ValueError(f"Unknown config.{key} fields: {sorted(unknown)}")
    return value


TOP_LEVEL = set(BacktestConfig.__dataclass_fields__)


def config_from_mapping(data: dict[str, Any]) -> BacktestConfig:
    unknown = set(data) - TOP_LEVEL
    if unknown:
        raise ValueError(f"Unknown config fields: {sorted(unknown)}")
    sizing = _section(data, "sizing", set(Sizing.__dataclass_fields__))
    costs = _section(data, "costs", set(Costs.__dataclass_fields__))
    risk = _section(data, "risk", set(Risk.__dataclass_fields__))
    values = {key: value for key, value in data.items() if key not in {"sizing", "costs", "risk"}}
    values["sizing"] = Sizing(**sizing)
    values["costs"] = Costs(**costs)
    values["risk"] = Risk(**risk)
    return BacktestConfig(**values)


def load_config(path: str | Path) -> BacktestConfig:
    return config_from_mapping(json.loads(Path(path).read_text()))


def resolve_parameters(config: BacktestConfig) -> dict[str, Any]:
    """Resolve symbol parameters without mutating a persisted preset."""
    from strategies.registry import load

    symbol = canonical_symbol(config.symbol)
    parameters: dict[str, Any] = {}
    if config.strategy:
        document = load(config.strategy)
        entry = document.get("symbols", {}).get(symbol) or document.get("symbols", {}).get(
            f"{symbol}#", {}
        )
        parameters.update(entry.get("hyperparameters", {}))
    parameters.update(config.parameters)
    parameters["timeframe"] = config.timeframe
    parameters["sl_atr"] = config.risk.sl_atr
    parameters["tp_atr"] = config.risk.tp_atr
    validate_parameters(parameters)
    return parameters
