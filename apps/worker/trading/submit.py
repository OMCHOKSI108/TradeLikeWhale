from dataclasses import asdict
from decimal import Decimal

from core.contracts.trading import OrderIntent
from core.risk.orders import validate_order
from shared.persistence.state import read_state, write_state


def execute(broker, gate, symbol, action, bar_time, parameters, config, quote, atr, metadata):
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
    sl = price - direction * atr * parameters.get("sl_atr", 1.5)
    tp = price + direction * atr * parameters.get("tp_atr", 2)
    validate_order(
        action,
        price,
        sl,
        tp,
        config.lot_size,
        metadata["volume_min"],
        metadata["volume_max"],
        metadata["volume_step"],
    )
    intent = OrderIntent(
        identifier,
        config.active_strategy_name or "Technical_Ensemble",
        symbol,
        action,
        Decimal(str(config.lot_size)),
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
