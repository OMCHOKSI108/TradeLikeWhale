import math
import os
from datetime import datetime, timedelta

from core.risk.orders import validate_order
from integrations.mt5.gateway import journal
from integrations.mt5.gateway.session import MAGIC, lock, terminal


def _step_round(value, step, minimum, maximum):
    """Normalize broker volume to its min/max/step constraints."""
    step = float(step or 0.01)
    minimum = float(minimum or step)
    maximum = float(maximum or value)
    value = max(minimum, min(maximum, float(value)))
    normalized = math.floor((value - minimum) / step + 1e-9) * step + minimum
    return round(max(minimum, min(maximum, normalized)), 8)


def _filling_mode(mt5, info):
    """Select the first supported broker filling mode from the symbol bitmask."""
    mask = int(info.filling_mode or 0)
    # symbol_info().filling_mode is a bitmask: FOK=1, IOC=2.
    # The request enum values are FOK=0, IOC=1, RETURN=2, so do not
    # use the enum values as bit positions.
    if mask & 1:
        return mt5.ORDER_FILLING_FOK
    if mask & 2:
        return mt5.ORDER_FILLING_IOC
    return mt5.ORDER_FILLING_RETURN


def authorized():
    """Infra-gated mutation kill switch (kept for callers that require it)."""
    if os.getenv("ALLOW_LIVE_TRADING", "false").lower() != "true":
        raise PermissionError("Gateway order execution is disabled")
    from integrations.mt5.gateway.verification import verify_connection

    verify_connection()


def authorized_close():
    """Protective closing: allowed on a verified demo account, and on a real
    account only when the gateway's ``ALLOW_LIVE_TRADING`` switch is on.

    ``verify_connection`` already enforces that policy, so this is the single
    place the decision lives.
    """
    from integrations.mt5.gateway.verification import verify_connection

    return verify_connection()


def authorized_modify():
    """Moving a stop/target is a protective action, so it follows the same
    policy as closing rather than the stricter new-entry switch."""
    return authorized_close()


def submit(payload):
    from integrations.mt5.gateway.verification import verify_connection

    # verify_connection permits DEMO always and REAL only when the gateway
    # switch is on, so a disabled live account fails here before any MT5 call.
    verify_connection()
    with lock:
        mt5 = terminal()
        symbol = payload["symbol"]
        info = mt5.symbol_info(symbol)
        if info is None:
            raise ValueError("Missing broker symbol or quote")
        # order_check/order_send reject a symbol that isn't selected into
        # Market Watch with retcode=10013 "Invalid request", even when
        # symbol_info/symbol_info_tick already return data for it.
        mt5.symbol_select(symbol, True)
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise ValueError("Missing broker symbol or quote")
        side = payload["action"]
        digits = int(info.digits)
        market_price = round(float(tick.ask if side == "BUY" else tick.bid), digits)
        requested_price = float(payload.get("price", 0))
        pending = requested_price > 0
        price = round(requested_price, digits) if pending else market_price
        volume = _step_round(payload["volume"], info.volume_step, info.volume_min, info.volume_max)
        sl, tp = (float(payload[key]) for key in ["stop_loss", "take_profit"])
        point = float(info.point)
        minimum_distance = max(int(getattr(info, "trade_stops_level", 0) or 0), 0) * point
        requested_sl_distance = float(payload.get("stop_loss_points", 0)) * point
        requested_tp_distance = float(payload.get("take_profit_points", 0)) * point
        minimum_distance = max(minimum_distance, point)
        if float(payload.get("stop_loss_points", 0)) > 0:
            distance = max(requested_sl_distance, minimum_distance + point)
            sl = price - distance if side == "BUY" else price + distance
        if float(payload.get("take_profit_points", 0)) > 0:
            distance = max(requested_tp_distance, minimum_distance + point)
            tp = price + distance if side == "BUY" else price - distance
        sl = round(sl, digits) if sl > 0 else 0.0
        tp = round(tp, digits) if tp > 0 else 0.0
        validate_order(
            side, price, sl, tp, volume, info.volume_min, info.volume_max, info.volume_step
        )
        tag, previous = journal.reserve(payload)
        if previous:
            return previous
        filling = _filling_mode(mt5, info)
        if pending:
            if side == "BUY":
                order_type = mt5.ORDER_TYPE_BUY_LIMIT if price < market_price else mt5.ORDER_TYPE_BUY_STOP
            else:
                order_type = mt5.ORDER_TYPE_SELL_LIMIT if price > market_price else mt5.ORDER_TYPE_SELL_STOP
        else:
            order_type = mt5.ORDER_TYPE_BUY if side == "BUY" else mt5.ORDER_TYPE_SELL
        request = {
            "action": mt5.TRADE_ACTION_PENDING if pending else mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "magic": MAGIC,
            "comment": tag,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling,
        }
        if not pending:
            request["deviation"] = int(float(payload.get("deviation", 0)) or 20)
        check = mt5.order_check(request=request)
        if check is None or check.retcode != 0:
            return journal.finish(payload["request_id"], "rejected")
        result = mt5.order_send(request=request)
        if result is None:
            return journal.finish(payload["request_id"], "unknown")
        # Partial fills require reconciliation, never blind resubmission.
        # A pending order has no fill to be partial about until it later
        # triggers; it's "accepted" once placed. Some broker servers report
        # that with TRADE_RETCODE_DONE instead of the documented
        # TRADE_RETCODE_PLACED, so accept either for a pending order.
        done_codes = (
            {mt5.TRADE_RETCODE_DONE, mt5.TRADE_RETCODE_PLACED}
            if pending
            else {mt5.TRADE_RETCODE_DONE}
        )
        status = "accepted" if result.retcode in done_codes else "unknown"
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
    authorized_modify() if modify else authorized_close()
    with lock:
        mt5 = terminal()
        positions = mt5.positions_get(ticket=int(payload["ticket"]))
        if not positions:
            return {"status": "already_closed"}
        position = positions[0]
        info = mt5.symbol_info(position.symbol)
        mt5.symbol_select(position.symbol, True)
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
        result = mt5.order_send(request=request)
        if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
            raise RuntimeError(
                "Broker mutation failed or has uncertain outcome; reconcile before retry"
            )
        return {"status": "completed"}
