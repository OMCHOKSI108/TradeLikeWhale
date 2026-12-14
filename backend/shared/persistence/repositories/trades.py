from datetime import datetime

from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.models import Trade, TradeHistory


def sync_trade_db(
    ticket: int,
    symbol: str,
    type_t: str,
    price: float,
    profit: float,
    time_t: datetime,
    strategy: str | None = None,
    volume: float = 0.01,
    comment: str | None = None,
    open_price: float | None = None,
    open_time: datetime | None = None,
    sl: float | None = None,
    tp: float | None = None,
    commission: float = 0.0,
    swap: float = 0.0,
):
    db = SessionLocal()
    try:
        exists = db.query(Trade).filter(Trade.ticket == ticket).first()
        if not exists:
            t = Trade(
                ticket=ticket,
                symbol=symbol,
                type=type_t,
                price=price,
                profit=profit,
                time=time_t,
                strategy=strategy,
                volume=volume,
                comment=comment,
                status="closed",
                open_price=open_price or 0.0,
                close_price=price,
                open_time=open_time or time_t,
                close_time=time_t,
                sl=sl or 0.0,
                tp=tp or 0.0,
                commission=commission,
                swap=swap,
            )
            db.add(t)
        else:
            exists.profit = profit
            exists.status = "closed"
            exists.close_time = time_t
            exists.close_price = price
            if open_price and exists.open_price in (None, 0.0):
                exists.open_price = open_price
            if open_time and exists.open_time == exists.close_time:
                exists.open_time = open_time
            if sl:
                exists.sl = sl
            if tp:
                exists.tp = tp
            exists.commission = commission
            exists.swap = swap
        h_exists = db.query(TradeHistory).filter(TradeHistory.ticket == ticket).first()
        if not h_exists:
            h = TradeHistory(
                ticket=ticket,
                symbol=symbol,
                type=type_t,
                volume=volume,
                open_price=open_price or 0.0,
                close_price=price,
                sl=sl or 0.0,
                tp=tp or 0.0,
                profit=profit,
                commission=commission,
                swap=swap,
                open_time=open_time or time_t,
                close_time=time_t,
                strategy=strategy,
                comment=comment,
            )
            db.add(h)
        else:
            if open_price and h_exists.open_price in (None, 0.0):
                h_exists.open_price = open_price
            if open_time and h_exists.open_time == h_exists.close_time:
                h_exists.open_time = open_time
            if sl:
                h_exists.sl = sl
            if tp:
                h_exists.tp = tp
            h_exists.commission = commission
            h_exists.swap = swap
            h_exists.profit = profit
        db.commit()
    except Exception as e:
        print(f"DB Sync Error: {e}")
    finally:
        db.close()
