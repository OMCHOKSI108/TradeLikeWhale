from decimal import Decimal

from backend.core.contracts.trading import OrderIntent
from backend.shared.persistence.commands import finish
from backend.shared.persistence.repositories.config import load_config
from backend.shared.persistence.repositories.save_config import save_config

KINDS = ["start", "stop", "close", "close-all", "modify", "emergency-stop", "manual-submit"]


def dispatch(command, broker, gate):
    kind, payload = command["kind"], command["payload"]
    try:
        if kind == "start":
            gate.activate(
                account_id=broker.account_id(),
                broker_name=getattr(broker, "name", None),
            )
        elif kind == "manual-submit":
            gate.require_active()
            result = broker.submit(
                OrderIntent(
                    request_id=payload["request_id"],
                    strategy_id="frontend-manual",
                    symbol=payload["symbol"],
                    action=payload["action"],
                    volume=Decimal(str(payload["volume"])),
                    stop_loss=Decimal(str(payload["stop_loss"])),
                    take_profit=Decimal(str(payload["take_profit"])),
                    stop_loss_points=Decimal(str(payload.get("stop_loss_points", 0))),
                    take_profit_points=Decimal(str(payload.get("take_profit_points", 0))),
                    price=Decimal(str(payload.get("price", 0))),
                )
            )
            if result.status not in {"accepted", "rejected"}:
                raise RuntimeError(f"Order result requires reconciliation: {result.status}")
        elif kind in {"stop", "emergency-stop"}:
            gate.stop()
        if kind in {"close-all", "emergency-stop"}:
            # Persist stopped state before any emergency close attempt.
            if kind == "emergency-stop":
                config = load_config()
                config.is_running = False
                save_config(config)
            for position in broker.positions():
                broker.close(str(position["ticket"]))
        elif kind == "close":
            tickets = {str(p["ticket"]) for p in broker.positions()}
            if str(payload["ticket"]) in tickets:
                broker.close(str(payload["ticket"]))
        elif kind == "modify":
            broker.modify(str(payload["ticket"]), payload.get("sl"), payload.get("tp"))
        config = load_config()
        config.is_running = gate.active
        save_config(config)
        finish(command["id"], {"status": "success", "running": gate.active})
    except Exception as error:
        # A failed manual mutation may have reached the broker; never retry it blindly.
        gate.stop()
        config = load_config()
        config.is_running = False
        save_config(config)
        finish(command["id"], {"error": str(error)}, "failed")
