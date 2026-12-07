import math
import os
from datetime import datetime, timedelta

from core.risk.orders import validate_order
from integrations.mt5.gateway import journal
from integrations.mt5.gateway.session import MAGIC, lock, terminal


def authorized():
    if os.getenv("ALLOW_LIVE_TRADING", "false").lower() != "true":
        raise PermissionError("Gateway order execution is disabled")
    from integrations.mt5.gateway.verification import verify_connection

    verify_connection()


def submit(payload):
    authorized()
    with lock:
        mt5 = terminal()
        symbol = payload["symbol"]
        info = mt5.symbol_info(symbol)
        tick = mt5.symbol_info_tick(symbol)
        if info is None or tick is None:
            raise ValueError("Missing broker symbol or quote")
        side = payload["action"]
        price = tick.ask if side == "BUY" else tick.bid
        volume, sl, tp = (float(payload[key]) for key in ["volume", "stop_loss", "take_profit"])
        validate_order(
            side, price, sl, tp, volume, info.volume_min, info.volume_max, info.volume_step
        )
        tag, previous = journal.reserve(payload)
        if previous:
            return previous
        filling = mt5.ORDER_FILLING_IOC if info.filling_mode & 2 else mt5.ORDER_FILLING_FOK
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": mt5.ORDER_TYPE_BUY if side == "BUY" else mt5.ORDER_TYPE_SELL,
            "price": price,
            "sl": round(sl, info.digits),
            "tp": round(tp, info.digits),
            "deviation": 20,
            "magic": MAGIC,
            "comment": tag,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling,
        }
        check = mt5.order_check(request)
        if check is None or check.retcode != 0:
            return journal.finish(payload["request_id"], "rejected")
        result = mt5.order_send(request)
        if result is None:
            return journal.finish(payload["request_id"], "unknown")
        # Partial fills require reconciliation, never blind resubmission.
        status = "accepted" if result.retcode == mt5.TRADE_RETCODE_DONE else "unknown"
        return journal.finish(
            payload["request_id"], status, str(result.order) if result.order else None
        )


def reconcile(request_id):
    with lock, journal.database() as db:
        row = db.execute(
            "SELECT tag,status,ticket FROM requests WHERE id=?", (request_id,)
        ).fetchone()
        if row is None:
            return {"request_id": request_id, "status": "unknown", "broker_order_id": None}
        if row[1] != "unknown":
            return {"request_id": request_id, "status": row[1], "broker_order_id": row[2]}
        mt5 = terminal()
        orders = mt5.history_orders_get(datetime.now() - timedelta(days=90), datetime.now()) or []
        for order in orders:
            if order.comment == row[0] and order.magic == MAGIC:
                if order.state in [mt5.ORDER_STATE_FILLED, mt5.ORDER_STATE_PARTIAL]:
                    return journal.finish(request_id, "accepted", str(order.ticket))
        return {"request_id": request_id, "status": "unknown", "broker_order_id": row[2]}


def position_action(payload, modify=False):
    authorized()
    with lock:
        mt5 = terminal()
        positions = mt5.positions_get(ticket=int(payload["ticket"]))
        if not positions:
            return {"status": "already_closed"}
        position = positions[0]
        info = mt5.symbol_info(position.symbol)
        tick = mt5.symbol_info_tick(position.symbol)
        if info is None or tick is None:
            raise ValueError("Quote unavailable")
        if modify:
            sl = position.sl if payload.get("sl") is None else float(payload["sl"])
            tp = position.tp if payload.get("tp") is None else float(payload["tp"])
            if not all(math.isfinite(x) and x > 0 for x in [sl, tp]):
                raise ValueError("Invalid stops")
            request = {
                "action": mt5.TRADE_ACTION_SLTP,
                "position": position.ticket,
                "symbol": position.symbol,
                "sl": sl,
                "tp": tp,
            }
        else:
            buy = position.type == mt5.ORDER_TYPE_BUY
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "position": position.ticket,
                "symbol": position.symbol,
                "volume": position.volume,
                "type": mt5.ORDER_TYPE_SELL if buy else mt5.ORDER_TYPE_BUY,
                "price": tick.bid if buy else tick.ask,
                "deviation": 20,
                "magic": MAGIC,
                "type_filling": mt5.ORDER_FILLING_IOC
                if info.filling_mode & 2
                else mt5.ORDER_FILLING_FOK,
            }
        result = mt5.order_send(request)
        if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
            raise RuntimeError(
                "Broker mutation failed or has uncertain outcome; reconcile before retry"
            )
        return {"status": "completed"}
