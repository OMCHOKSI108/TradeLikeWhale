from collections.abc import Sequence
from typing import Any

from sqlalchemy import and_
from sqlalchemy.sql.elements import ColumnElement

from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.models.trades import TradeHistory


class TradeHistoryRepository:
    def __init__(self, session_factory: Any = SessionLocal) -> None:
        self._session_factory = session_factory

    def find_trades(
        self,
        *,
        symbol: str | None = None,
        trade_type: str | None = None,
        start_date: Any = None,
        end_date: Any = None,
        min_profit: float | None = None,
        max_profit: float | None = None,
        page: int = 1,
        per_page: int | None = 50,
    ) -> tuple[int, Sequence[TradeHistory]]:
        with self._session_factory() as db:
            query = db.query(TradeHistory)
            filters: list[ColumnElement[bool]] = []
            if symbol:
                filters.append(TradeHistory.symbol.ilike(f"%{symbol}%"))
            if trade_type:
                filters.append(TradeHistory.type.ilike(f"%{trade_type}%"))
            if start_date:
                filters.append(TradeHistory.open_time >= start_date)
            if end_date:
                filters.append(TradeHistory.close_time <= end_date)
            if min_profit is not None:
                filters.append(TradeHistory.profit >= min_profit)
            if max_profit is not None:
                filters.append(TradeHistory.profit <= max_profit)
            if filters:
                query = query.filter(and_(*filters))
            total = query.count()
            query = query.order_by(TradeHistory.close_time.desc()).offset(
                (page - 1) * per_page if per_page is not None else 0
            )
            if per_page is not None:
                query = query.limit(per_page)
            trades = query.all()
            return total, trades

    def find_performance_trades(
        self,
        *,
        start_date: Any,
        end_date: Any,
        symbol: str | None = None,
    ) -> Sequence[TradeHistory]:
        with self._session_factory() as db:
            query = db.query(TradeHistory).filter(
                TradeHistory.close_time >= start_date,
                TradeHistory.close_time <= end_date,
            )
            if symbol:
                query = query.filter(TradeHistory.symbol == symbol)
            return query.order_by(TradeHistory.close_time.asc()).all()
