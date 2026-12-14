import logging
from datetime import datetime

from fastapi import APIRouter

from backend.services.trade_history_export_service import TradeHistoryExportService
from backend.services.trade_history_service import TradeHistoryService
from backend.shared.persistence.repositories.trade_history import TradeHistoryRepository

router = APIRouter()


def _parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


logger = logging.getLogger(__name__)
history_service = TradeHistoryService(
    find_trades=TradeHistoryRepository().find_trades,
    parse_date=_parse_date,
)
history_export_service = TradeHistoryExportService(
    find_trades=TradeHistoryRepository().find_trades,
    parse_date=_parse_date,
)
