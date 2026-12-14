from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.auth import verify_token
from backend.services.market_data_service import MarketDataService

router = APIRouter()
service = MarketDataService()


@router.get("/symbols")
@router.get("/symbols/search")
def symbols(
    q: str = Query("", max_length=80),
    limit: int = Query(50, ge=1, le=200),
    source: str | None = Query(None),
    email=Depends(verify_token),
):
    try:
        return service.search(q, limit, source)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
