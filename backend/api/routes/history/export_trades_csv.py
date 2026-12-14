from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.api.auth import verify_token
from backend.api.routes.history.common import history_export_service, logger

router = APIRouter()


@router.get("/history/export")
@router.get("/history/export/csv")
def export_trades_csv(
    email: str = Depends(verify_token),
    symbol: str | None = Query(None),
    trade_type: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    min_profit: float | None = Query(None),
    max_profit: float | None = Query(None),
):
    try:
        content = history_export_service.export_csv(
            symbol=symbol,
            trade_type=trade_type,
            start_date=start_date,
            end_date=end_date,
            min_profit=min_profit,
            max_profit=max_profit,
        )
        filename = f"trade_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        logger.error(f"Error exporting trades: {e}")
        raise HTTPException(status_code=500, detail=f"Error exporting trades: {e}") from e
