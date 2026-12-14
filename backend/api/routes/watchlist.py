from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator

from backend.api.auth import verify_token
from backend.services.market_data_bus import MarketDataBus
from backend.services.watchlist_service import MAX_WATCHLIST, WatchlistService

router = APIRouter()

market_data_bus = MarketDataBus()
service = WatchlistService(live_snapshot=market_data_bus.snapshot)


class WatchlistUpdate(BaseModel):
    symbols: list[str] = Field(min_length=1, max_length=MAX_WATCHLIST)

    @field_validator("symbols")
    @classmethod
    def check_symbols(cls, values: list[str]) -> list[str]:
        return service.normalize_symbols(values)


class WatchlistSymbol(BaseModel):
    symbol: str = Field(min_length=1, max_length=64)

    @field_validator("symbol")
    @classmethod
    def check_symbol(cls, value: str) -> str:
        return service.validate_symbol(value)


def _build_response(response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return service.response()


@router.get("/watchlist")
def get_watchlist(
    response: Response, source: str | None = Query(None), email=Depends(verify_token)
):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    try:
        return service.response(source)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.put("/watchlist")
def replace_watchlist(
    body: WatchlistUpdate,
    response: Response,
    source: str | None = Query(None),
    email=Depends(verify_token),
):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    try:
        service.replace(body.symbols, source)
        return service.response(source)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.post("/watchlist/symbols")
def add_watchlist_symbol(
    body: WatchlistSymbol,
    response: Response,
    source: str | None = Query(None),
    email=Depends(verify_token),
):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    try:
        service.add(body.symbol, source)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return service.response(source)


@router.delete("/watchlist/symbols")
def remove_watchlist_symbol(
    response: Response,
    symbol: str = Query(..., min_length=1, max_length=64),
    source: str | None = Query(None),
    email=Depends(verify_token),
):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    try:
        service.remove(symbol, source)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return service.response(source)
