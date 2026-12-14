from dataclasses import asdict
from decimal import Decimal

from backend.brokers.base import OrderIntent
from backend.core.risk.orders import validate_order
from backend.shared.persistence.state import read_state, write_state


def execute(
    broker,
    gate,
    symbol,
    action,
    bar_time,
    parameters,
    config,
    quote,
    atr,
    metadata,
    sl_distance=None,
    tp_distance=None,
    volume=None,
):
    """Submit one closed-bar signal with its stop and target attached.

    ``sl_distance``/``tp_distance`` are absolute price distances. They default
    to the legacy ``atr * sl_atr``/``atr * tp_atr`` model so stored calls and
    tests keep working. ``volume`` defaults to the configured fixed lot and is
    only overridden by the strategy's risk-based sizing.
    """
    gate.require_active()
    identifier = f"{config.active_strategy_name}:{symbol}:{bar_time}"
    import hashlib

    identifier = hashlib.sha256(identifier.encode()).hexdigest()
    previous = read_state(f"execution:{identifier}")
    if previous:
        if previous["status"] == "unknown":
            result = broker.reconcile(identifier)
            write_state(f"execution:{identifier}", asdict(result))
            if result.status == "unknown":
                gate.stop()
        return
    current = [p for p in broker.positions() if p["symbol"] == symbol]
    if current and current[0]["type"] == action:
        return
    price = quote["ask"] if action == "BUY" else quote["bid"]
    direction = 1 if action == "BUY" else -1
    sl_distance = (
        float(sl_distance)
        if sl_distance is not None
        else atr * float(parameters.get("sl_atr", 1.5))
    )
    tp_distance = (
        float(tp_distance) if tp_distance is not None else atr * float(parameters.get("tp_atr", 2))
    )
    sl = price - direction * sl_distance
    tp = price + direction * tp_distance
    volume = float(config.lot_size if volume is None else volume)
    validate_order(
        action,
        price,
        sl,
        tp,
        volume,
        metadata["volume_min"],
        metadata["volume_max"],
        metadata["volume_step"],
    )
    intent = OrderIntent(
        identifier,
        config.active_strategy_name or "Technical_Ensemble",
        symbol,
        action,
        Decimal(str(volume)),
        Decimal(str(sl)),
        Decimal(str(tp)),
    )
    for position in current:
        broker.close(str(position["ticket"]))
    if any(p["symbol"] == symbol for p in broker.positions()):
        raise RuntimeError("Reversal close not confirmed")
    write_state(f"execution:{identifier}", {"request_id": identifier, "status": "unknown"})
    result = broker.submit(intent)
    # Save simulated fills before acknowledging a paper order as accepted.
    if hasattr(broker, "state"):
        write_state("paper", broker.state)
    write_state(f"execution:{identifier}", asdict(result))
    if result.status == "unknown":
        gate.stop()
        raise RuntimeError("Unknown order outcome; trading stopped pending reconciliation")
