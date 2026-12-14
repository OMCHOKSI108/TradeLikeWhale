"""Delta Exchange product contracts used by reproducible backtests.

Delta product metadata is broker-specific and must not be inferred from the
MT5 contract registry.  Live callers can build a spec from the product API;
the small snapshot below is intentionally limited to products verified in the
repository's current India API audit so offline runs remain reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from backtester.simple.models import Contract

DELTA_PRODUCTS_URL = "https://api.india.delta.exchange/v2/products/{symbol}"
DELTA_GST_RATE = 0.18


def _number(product: dict[str, Any], field: str) -> float:
    value = product.get(field)
    if value is None:
        raise ValueError(f"Delta product requires numeric {field}")
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Delta product requires numeric {field}") from error
    if number <= 0:
        raise ValueError(f"Delta product requires positive {field}")
    return number


def _percent_rate(product: dict[str, Any], field: str) -> float:
    return _number(product, field) / 100.0


@dataclass(frozen=True, slots=True)
class DeltaContractSpec:
    """Normalized Delta product metadata.

    ``initial_margin`` and ``maintenance_margin`` are returned by Delta as
    percentages (for example ``0.5`` means 0.5%).  This model stores rates as
    fractions so they can be used directly by the accounting engine.
    """

    symbol: str
    contract_size: float
    tick_size: float
    max_size: int
    leverage: float
    maintenance_margin_rate: float
    maker_fee_rate: float
    taker_fee_rate: float
    gst_rate: float = DELTA_GST_RATE

    def as_contract(self) -> Contract:
        from backtester.simple.models import Contract

        return Contract(
            size=self.contract_size,
            point=self.tick_size,
            lot_min=1.0,
            lot_step=1.0,
            lot_max=float(self.max_size),
            leverage=self.leverage,
            maintenance_margin_rate=self.maintenance_margin_rate,
            maker_fee_rate=self.maker_fee_rate,
            taker_fee_rate=self.taker_fee_rate,
            gst_rate=self.gst_rate,
        )


def delta_spec_from_product(product: dict[str, Any]) -> DeltaContractSpec:
    """Normalize one response from ``GET /v2/products/{symbol}``."""
    symbol = str(product.get("symbol") or "").strip().upper()
    if not symbol:
        raise ValueError("Delta product requires symbol")
    contract_size = _number(product, "contract_value")
    tick_size = _number(product, "tick_size")
    initial_margin_percent = _number(product, "initial_margin")
    max_size = int(product.get("position_size_limit") or 1_000_000)
    if max_size <= 0:
        raise ValueError("Delta product requires positive position_size_limit")
    return DeltaContractSpec(
        symbol=symbol,
        contract_size=contract_size,
        tick_size=tick_size,
        max_size=max_size,
        leverage=100.0 / initial_margin_percent,
        maintenance_margin_rate=_percent_rate(product, "maintenance_margin"),
        maker_fee_rate=_number(product, "maker_commission_rate")
        if product.get("maker_commission_rate") is not None
        else 0.0,
        taker_fee_rate=_number(product, "taker_commission_rate")
        if product.get("taker_commission_rate") is not None
        else 0.0,
    )


# Verified against the public India product API during the v2 audit.  This is
# an offline reproducibility snapshot, not a substitute for refreshing live
# product metadata before a new production run.
_DELTA_PRODUCT_SNAPSHOT: tuple[dict[str, Any], ...] = (
    {
        "symbol": "BTCUSD",
        "contract_value": "0.001",
        "tick_size": "0.5",
        "initial_margin": "0.5",
        "maintenance_margin": "0.25",
        "position_size_limit": 125000,
        "maker_commission_rate": "0.0002",
        "taker_commission_rate": "0.0005",
    },
    {
        "symbol": "ETHUSD",
        "contract_value": "0.01",
        "tick_size": "0.05",
        "initial_margin": "0.5",
        "maintenance_margin": "0.25",
        "position_size_limit": 162683,
        "maker_commission_rate": "0.0002",
        "taker_commission_rate": "0.0005",
    },
    {
        "symbol": "PAXGUSD",
        "contract_value": "0.001",
        "tick_size": "0.01",
        "initial_margin": "1",
        "maintenance_margin": "0.5",
        "position_size_limit": 200000,
        "maker_commission_rate": "0.0001",
        "taker_commission_rate": "0.0001",
    },
    {
        "symbol": "XAUTUSD",
        "contract_value": "0.001",
        "tick_size": "0.01",
        "initial_margin": "1",
        "maintenance_margin": "0.5",
        "position_size_limit": 52000,
        "maker_commission_rate": "0.0001",
        "taker_commission_rate": "0.0001",
    },
)
DELTA_PRODUCT_SPECS = {
    product["symbol"]: delta_spec_from_product(product) for product in _DELTA_PRODUCT_SNAPSHOT
}


def delta_contract_for(symbol: str) -> DeltaContractSpec:
    """Return a verified offline Delta spec; never fall back to MT5 values."""
    key = symbol.strip().upper().rstrip("#")
    try:
        return DELTA_PRODUCT_SPECS[key]
    except KeyError:
        raise ValueError(f"{symbol} has no verified Delta product spec") from None


__all__ = [
    "DELTA_GST_RATE",
    "DELTA_PRODUCTS_URL",
    "DELTA_PRODUCT_SPECS",
    "DeltaContractSpec",
    "delta_contract_for",
    "delta_spec_from_product",
]
