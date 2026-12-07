import re
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator

from apps.api.auth import verify_token
from shared.persistence.state import read_state, write_state

router = APIRouter()

DEFAULT_WATCHLIST = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#", "GOLD.i#"]
SYMBOL_RE = re.compile(r"^[A-Za-z0-9#._+\-\s]{1,64}$")
MAX_WATCHLIST = 30


def _validate_symbol(value: str) -> str:
    cleaned = value.strip()
    if not cleaned or ".." in cleaned or not SYMBOL_RE.match(cleaned):
        raise ValueError("Invalid symbol name")
    return cleaned


class WatchlistUpdate(BaseModel):
    symbols: list[str] = Field(min_length=1, max_length=MAX_WATCHLIST)

    @field_validator("symbols")
    @classmethod
    def check_symbols(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(_validate_symbol(item) for item in values))


class WatchlistSymbol(BaseModel):
    symbol: str = Field(min_length=1, max_length=64)

    @field_validator("symbol")
    @classmethod
    def check_symbol(cls, value: str) -> str:
        return _validate_symbol(value)


def _pinned_symbols() -> list[str]:
    state = read_state("watchlist", {})
    if "symbols" in state and isinstance(state["symbols"], list):
        return [s for s in state["symbols"] if isinstance(s, str) and s.strip()]
    return list(DEFAULT_WATCHLIST)


def _build_response(response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    symbols = _pinned_symbols()
    quotes = read_state("watchlist_quotes", {})
    stamp = quotes.get("updated_at")
    stale = not stamp or (datetime.now(UTC) - datetime.fromisoformat(stamp)).total_seconds() > 15
    by_symbol = {
        item["symbol"]: item
        for item in quotes.get("items", [])
        if isinstance(item, dict) and "symbol" in item
    }
    items = [by_symbol.get(sym, {"symbol": sym, "available": False}) for sym in symbols]
    return {
        "symbols": symbols,
        "items": items,
        "stale": stale,
        "updated_at": stamp,
        "mode": quotes.get("mode"),
        "error": quotes.get("error"),
    }


@router.get("/watchlist")
def get_watchlist(response: Response, email=Depends(verify_token)):
    return _build_response(response)


@router.put("/watchlist")
def replace_watchlist(body: WatchlistUpdate, response: Response, email=Depends(verify_token)):
    write_state("watchlist", {"symbols": body.symbols})
    return _build_response(response)


@router.post("/watchlist/symbols")
def add_watchlist_symbol(body: WatchlistSymbol, response: Response, email=Depends(verify_token)):
    symbols = _pinned_symbols()
    if body.symbol not in symbols:
        if len(symbols) >= MAX_WATCHLIST:
            raise HTTPException(422, f"Watchlist supports at most {MAX_WATCHLIST} symbols")
        symbols.append(body.symbol)
        write_state("watchlist", {"symbols": symbols})
    return _build_response(response)


@router.delete("/watchlist/symbols")
def remove_watchlist_symbol(
    response: Response,
    symbol: str = Query(..., min_length=1, max_length=64),
    email=Depends(verify_token),
):
    target = _validate_symbol(symbol)
    symbols = [s for s in _pinned_symbols() if s != target]
    write_state("watchlist", {"symbols": symbols})
    return _build_response(response)
