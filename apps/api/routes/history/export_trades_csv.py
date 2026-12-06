import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import and_
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from apps.api.auth import verify_token
from apps.api.routes.history.common import _parse_date, logger
from shared.persistence.compat import TradeHistory, get_db

router = APIRouter()


@router.get("/history/export")
@router.get("/history/export/csv")
def export_trades_csv(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
    symbol: str | None = Query(None),
    trade_type: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    min_profit: float | None = Query(None),
    max_profit: float | None = Query(None),
):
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
        if filters:
            query = query.filter(and_(*filters))
        trades = query.order_by(TradeHistory.close_time.desc()).all()
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "ticket",
                "symbol",
                "type",
                "volume",
                "open_price",
                "close_price",
                "sl",
                "tp",
                "open_time",
                "close_time",
                "profit",
                "commission",
                "swap",
                "strategy",
                "comment",
            ],
        )
        writer.writeheader()
        for t in trades:
            writer.writerow(
                {
                    "ticket": t.ticket,
                    "symbol": t.symbol,
                    "type": t.type,
                    "volume": t.volume,
                    "open_price": t.open_price,
                    "close_price": t.close_price,
                    "sl": t.sl,
                    "tp": t.tp,
                    "open_time": t.open_time.isoformat() if t.open_time else "",
                    "close_time": t.close_time.isoformat() if t.close_time else "",
                    "profit": t.profit,
                    "commission": t.commission,
                    "swap": t.swap,
                    "strategy": t.strategy,
                    "comment": t.comment,
                }
            )
        content = output.getvalue()
        output.close()
        filename = f"trade_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        logger.error(f"Error exporting trades: {e}")
        raise HTTPException(status_code=500, detail=f"Error exporting trades: {e}") from e
