import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from apps.api.auth import verify_token
from apps.api.routes.history.common import _parse_date, logger
from shared.persistence.compat import TradeHistory, get_db

router = APIRouter()


@router.get("/history/trades")
def get_trade_history(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500),
    symbol: str | None = Query(None),
    trade_type: str | None = Query(None),
    status: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    min_profit: float | None = Query(None),
    max_profit: float | None = Query(None),
):
    """Paginated trade history with frontend-compatible response shape."""
    try:
        query = db.query(TradeHistory)
        filters: list[ColumnElement[bool]] = []
        if symbol:
            filters.append(TradeHistory.symbol.ilike(f"%{symbol}%"))
        if trade_type:
            filters.append(TradeHistory.type.ilike(f"%{trade_type}%"))
        start_dt = _parse_date(start_date)
        if start_dt:
            filters.append(TradeHistory.open_time >= start_dt)
        end_dt = _parse_date(end_date)
        if end_dt:
            filters.append(TradeHistory.close_time <= end_dt)
        if min_profit is not None:
            filters.append(TradeHistory.profit >= min_profit)
        if max_profit is not None:
            filters.append(TradeHistory.profit <= max_profit)
        if status and status.lower() not in {"all", "closed"}:
            return {
                "trades": [],
                "pagination": {"total": 0, "page": page, "per_page": per_page, "total_pages": 0},
                "filters": {
                    "symbol": symbol,
                    "trade_type": trade_type,
                    "status": status,
                    "start_date": start_date,
                    "end_date": end_date,
                    "min_profit": min_profit,
                    "max_profit": max_profit,
                },
            }
        if filters:
            query = query.filter(and_(*filters))
        total = query.count()
        offset = (page - 1) * per_page
        total_pages = math.ceil(total / per_page) if total else 0
        trades = query.order_by(TradeHistory.close_time.desc()).offset(offset).limit(per_page).all()
        trades_data = []
        for t in trades:
            duration_minutes = None
            if t.open_time and t.close_time:
                duration_minutes = max(0, int((t.close_time - t.open_time).total_seconds() // 60))
            trades_data.append(
                {
                    "id": t.id,
                    "ticket": t.ticket,
                    "symbol": t.symbol,
                    "trade_type": (t.type or "unknown").lower(),
                    "volume": t.volume,
                    "open_price": t.open_price,
                    "close_price": t.close_price,
                    "sl": t.sl,
                    "tp": t.tp,
                    "profit": t.profit,
                    "commission": t.commission,
                    "swap": t.swap,
                    "comment": t.comment,
                    "strategy": t.strategy,
                    "open_time": t.open_time.isoformat() if t.open_time else None,
                    "close_time": t.close_time.isoformat() if t.close_time else None,
                    "duration": duration_minutes,
                    "status": "closed",
                }
            )
        return {
            "trades": trades_data,
            "pagination": {
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": total_pages,
            },
            "filters": {
                "symbol": symbol,
                "trade_type": trade_type,
                "status": status,
                "start_date": start_date,
                "end_date": end_date,
                "min_profit": min_profit,
                "max_profit": max_profit,
            },
        }
    except Exception as e:
        logger.error(f"Error getting trade history: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving trade history: {e}") from e
