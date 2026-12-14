from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.auth import verify_token
from backend.api.routes.history.common import history_service, logger

router = APIRouter()


@router.get("/history/trades")
def get_trade_history(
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
        return history_service.list(
            page=page,
            per_page=per_page,
            symbol=symbol,
            trade_type=trade_type,
            status=status,
            start_date=start_date,
            end_date=end_date,
            min_profit=min_profit,
            max_profit=max_profit,
        )
    except Exception as e:
        logger.error(f"Error getting trade history: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving trade history: {e}") from e
