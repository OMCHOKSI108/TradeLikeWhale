"""Bundle parameter and broker-contract lookup for a simple run.

Both lookups are explicit: hyperparameters come from the bundle's own
``default.json`` and contract metadata comes from the verified spec table.
Nothing is inferred from the symbol name.
"""

from __future__ import annotations

import json
from typing import Any

from backtester.contract_specs import SYMBOL_SPECS
from backtester.simple.manifest import repo_root
from backtester.simple.models import Contract


def load_parameters(
    strategy: str, symbol: str, overrides: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Read the bundle's per-symbol hyperparameters; overrides stay explicit."""
    path = repo_root() / "strategies" / strategy / "default.json"
    document = json.loads(path.read_text())
    block = (document.get("symbols") or {}).get(symbol.upper()) or {}
    parameters = dict(block.get("hyperparameters") or {})
    if not parameters:
        raise ValueError(f"{strategy} has no hyperparameters for {symbol} in {path}")
    parameters.update(overrides or {})
    parameters.setdefault("risk_percent", 1.0)
    return parameters


def contract_for(symbol: str) -> Contract:
    """Verified contract metadata only; never guess a point size."""
    try:
        spec = SYMBOL_SPECS[symbol.rstrip("#")]
    except KeyError:
        raise ValueError(
            f"{symbol} has no verified contract spec; add it to backtester/contract_specs.py"
        ) from None
    return Contract(
        size=float(spec["contract_size"]),
        point=float(spec["point"]),
        lot_min=float(spec["lot_min"]),
        lot_step=float(spec["lot_step"]),
        lot_max=float(spec["lot_max"]),
        leverage=float(spec["leverage"]),
    )


__all__ = ["contract_for", "load_parameters"]
