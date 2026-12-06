from fastapi import APIRouter, Depends, Query

from apps.api.auth import verify_token
from shared.persistence.state import read_state

router = APIRouter()


@router.get("/symbols")
@router.get("/symbols/search")
def symbols(q: str = Query("", max_length=80), email=Depends(verify_token)):
    snapshot = read_state("worker", {})
    names = read_state("symbols", list(snapshot.get("symbol_metadata", {})))
    if not names:
        names = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]
    names = [name for name in names if q.upper() in name.upper()]
    return {"symbols": names, "count": len(names), "categories": {"Available": names}}
