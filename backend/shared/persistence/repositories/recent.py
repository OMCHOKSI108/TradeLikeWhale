from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.models import Trade


def get_recent_trades_db(limit=50):
    db = SessionLocal()
    try:
        trades = db.query(Trade).order_by(Trade.time.desc()).limit(limit).all()
        return [
            {
                "time": t.time.strftime("%Y-%m-%d %H:%M:%S"),
                "symbol": t.symbol,
                "type": t.type,
                "profit": t.profit,
                "price": t.price,
            }
            for t in trades
        ]
    finally:
        db.close()
