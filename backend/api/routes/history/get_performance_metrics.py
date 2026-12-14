from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.auth import verify_token
from backend.api.routes.history.common import logger
from backend.services.performance_metrics_service import PerformanceMetricsService
from backend.shared.clock import utcnow
from backend.shared.persistence.repositories.trade_history import TradeHistoryRepository

router = APIRouter()
performance_metrics_service = PerformanceMetricsService(
    find_trades=TradeHistoryRepository().find_performance_trades,
)


@router.get("/history/performance")
def get_performance_metrics(
    email: str = Depends(verify_token),
    period: str = Query("30d"),
    symbol: str | None = Query(None),
):
    del email
    try:
        return performance_metrics_service.get_metrics(
            period=period,
            symbol=symbol,
            now=utcnow(),
        )
    except Exception as error:
        logger.error("Error getting performance metrics: %s", error)
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving performance metrics: {error}",
        ) from error
