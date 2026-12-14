"""Bundle parameter and broker-contract lookup for a simple run.

Hyperparameters are merged in the same order the worker uses:

1. ``strategy.yaml`` per-symbol overrides (hand-tuned metadata),
2. the bundle's ``default.json`` per-symbol block (the recorded contract),
3. explicit ``--parameters`` overrides from the caller.

Nothing is inferred from the symbol name.  Contract metadata comes from the
verified registry, or from the repository's own simulation conventions for FX.
"""

from __future__ import annotations

import json
from typing import Any

import yaml

from backend.brokers.paper.market_data import digits_for
from backtester.contract_specs import SYMBOL_SPECS
from backtester.delta_contracts import delta_contract_for
from backtester.simple.manifest import repo_root
from backtester.simple.models import Contract
from backtester.specs import SPECS as SIMULATION_SPECS


def _symbol_variants(symbol: str) -> list[str]:
    """Match ``BTCUSD``, ``BTCUSD#`` and the stored alias without guessing."""
    value = symbol.strip().upper()
    base = value.rstrip("#")
    return list(dict.fromkeys([value, base, f"{base}#"]))


def _yaml_parameters(path: Any, symbol: str) -> dict[str, Any]:
    if not path.is_file():
        return {}
    document = yaml.safe_load(path.read_text()) or {}
    overrides = document.get("overrides") or {}
    if not isinstance(overrides, dict):
        return {}
    for key in _symbol_variants(symbol):
        entry = overrides.get(key)
        if not isinstance(entry, dict):
            continue
        params = entry.get("params")
        if not isinstance(params, dict):
            params = {name: value for name, value in entry.items() if name != "timeframe"}
        return dict(params)
    return {}


def _json_parameters(path: Any, symbol: str) -> dict[str, Any]:
    if not path.is_file():
        return {}
    document = json.loads(path.read_text())
    symbols = document.get("symbols") or {}
    if not isinstance(symbols, dict):
        return {}
    for key in _symbol_variants(symbol):
        block = symbols.get(key)
        if isinstance(block, dict):
            return dict(block.get("hyperparameters") or {})
    return {}


def load_parameters(
    strategy: str,
    symbol: str,
    overrides: dict[str, Any] | None = None,
    timeframe: str | None = None,
) -> dict[str, Any]:
    """Resolve one symbol's hyperparameters and record its requested timeframe."""
    root = repo_root() / "strategies" / strategy
    parameters: dict[str, Any] = {}
    parameters.update(_yaml_parameters(root / "strategy.yaml", symbol))
    parameters.update(_json_parameters(root / "default.json", symbol))
    if not parameters and not overrides:
        raise ValueError(
            f"{strategy} has no hyperparameters for {symbol} in {root}. "
            "Pass --parameters to supply them explicitly."
        )
    parameters.update(overrides or {})
    if timeframe is not None:
        parameters["timeframe"] = timeframe
    parameters.setdefault("risk_percent", 1.0)
    return parameters


def contract_for(symbol: str, *, broker: str | None = None) -> Contract:
    """Verified metadata first, then the repository's simulation conventions.

    ``contract_specs.SYMBOL_SPECS`` intentionally lists only the instruments
    whose research jobs are contract-verified (XAUUSD and the crypto pairs).
    Adding FX there would silently widen those jobs, so the FX pairs use the
    existing ``backtester.specs`` conventions and the paper broker's digits.
    """
    key = symbol.rstrip("#").upper()
    if broker == "delta":
        try:
            return delta_contract_for(key).as_contract()
        except ValueError:
            # Existing XAUUSD/FX research runs predate a verified Delta product
            # contract. Preserve those artifacts until an exchange spec exists.
            pass
    elif broker not in {None, "mt5"}:
        raise ValueError(f"Unsupported backtest broker: {broker}")
    verified = SYMBOL_SPECS.get(key)
    if verified is not None:
        return Contract(
            size=float(verified["contract_size"]),
            point=float(verified["point"]),
            lot_min=float(verified["lot_min"]),
            lot_step=float(verified["lot_step"]),
            lot_max=float(verified["lot_max"]),
            leverage=float(verified["leverage"]),
            quote_is_jpy="JPY" in key,
        )
    simulated = SIMULATION_SPECS.get(key)
    if simulated is None:
        raise ValueError(
            f"{symbol} has no verified contract spec; add it to backtester/contract_specs.py"
        )
    return Contract(
        size=float(simulated.contract_size),
        point=10 ** -digits_for(key),
        lot_min=float(simulated.lot_min),
        lot_step=float(simulated.lot_step),
        lot_max=float(simulated.lot_max),
        leverage=1.0 / float(simulated.margin_rate),
        quote_is_jpy="JPY" in key,
    )


__all__ = ["contract_for", "load_parameters"]
