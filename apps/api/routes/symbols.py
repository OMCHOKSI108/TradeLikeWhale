from fastapi import APIRouter, Depends, Query

from apps.api.auth import verify_token
from shared.persistence.state import read_state

router = APIRouter()


@router.get("/symbols")
@router.get("/symbols/search")
def symbols(
    q: str = Query("", max_length=80),
    limit: int = Query(50, ge=1, le=200),
    email=Depends(verify_token),
):
    snapshot = read_state("worker", {})
    names = read_state("symbols", list(snapshot.get("symbol_metadata", {})))
    if not names:
        names = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]
    needle = q.strip().upper()
    if needle:
        matched = [name for name in names if needle in name.upper()]
        matched.sort(key=lambda name: (name.upper() != needle, not name.upper().startswith(needle), name.upper()))
    else:
        matched = list(names)
    limited = matched[:limit]
    return {
        "symbols": limited,
        "count": len(limited),
        "total_available": len(matched),
        "categories": {"Available": limited},
    }
