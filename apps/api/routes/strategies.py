from fastapi import APIRouter, Body, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from jsonschema import ValidationError

from apps.api.auth import verify_token
from backend.services.strategy_service import enriched, load_strategy, source_files
from core.strategies.parameters import validate_parameters
from shared.persistence.repositories.config import load_config
from shared.persistence.repositories.save_config import save_config
from shared.persistence.state import write_state
from strategies.registry import ROOT, names

router = APIRouter()


def strategy(name):
    try:
        return load_strategy(name)
    except (ValueError, ValidationError) as error:
        raise HTTPException(404, str(error)) from error


@router.get("/strategies")
def list_strategies(email=Depends(verify_token)):
    active = load_config().active_strategy_name
    result = []
    for name in names():
        document = enriched(name)
        result.append(
            {
                "name": name,
                "description": document.get("description", ""),
                "symbols_count": len(document["symbols"]),
                "enabled_symbols": sum(
                    bool(s.get("enabled")) for s in document["symbols"].values()
                ),
                "symbols": list(document["symbols"]),
                "enabled_symbol_names": [
                    symbol for symbol, entry in document["symbols"].items() if entry.get("enabled")
                ],
                "performance": document.get("performance_metrics", {}),
                "real_performance": {},
                "is_active": active == name,
            }
        )
    return {"strategies": result}


@router.get("/strategies/best")
def best(email=Depends(verify_token)):
    return {
        "status": "historical_only",
        "best_strategy": None,
        "recommendation": "Compare dated backtests in Research; no guaranteed future profit.",
    }


@router.get("/strategies/{name}")
def get_strategy(name: str, email=Depends(verify_token)):
    return enriched(name)


@router.get("/strategies/{name}/source")
def strategy_source(
    name: str,
    file: str = Query(..., min_length=1, max_length=240),
    email=Depends(verify_token),
):
    """Serve a linked strategy source file after checking it is in its manifest."""
    allowed = {item["path"] for item in source_files(name)}
    if file not in allowed:
        raise HTTPException(404, "Source file is not linked to this strategy")
    path = ROOT.parent / file
    if not path.is_file():
        raise HTTPException(404, "Source file not found")
    return PlainTextResponse(path.read_text())


@router.post("/strategies/{name}")
def update_strategy(name: str, document: dict = Body(), email=Depends(verify_token)):
    import json

    from jsonschema import validate

    from strategies.registry import ROOT

    strategy(name)
    try:
        validate(document, json.loads((ROOT / name / "schema.json").read_text()))
        for config in document["symbols"].values():
            validate_parameters(config.get("hyperparameters", {}))
    except (ValidationError, ValueError) as error:
        raise HTTPException(422, str(error)) from error
    write_state(f"strategy:{name}", document)
    return {"status": "updated", "strategy": name}


@router.post("/strategies/{name}/activate")
def select_strategy(name: str, email=Depends(verify_token)):
    document = strategy(name)
    config = load_config()
    if config.is_running:
        raise HTTPException(409, "Stop the worker before changing the active strategy")
    config.active_strategy_name = name
    config.symbols_enabled = [
        symbol for symbol, entry in document["symbols"].items() if entry.get("enabled")
    ]
    config.strategy_params = {}
    # Selection is never deployment: keep the worker disarmed until the
    # operator explicitly switches the strategy on.
    config.trading_enabled = False
    save_config(config)
    return {
        "status": "selected",
        "strategy": name,
        "symbols_enabled": config.symbols_enabled,
        "symbols_count": len(config.symbols_enabled),
        "is_running": False,
    }


@router.post("/strategies/{name}/symbol/{symbol}/toggle")
def toggle(name: str, symbol: str, enabled: bool, email=Depends(verify_token)):
    document = strategy(name)
    if symbol not in document["symbols"]:
        raise HTTPException(404, "Unknown symbol")
    document["symbols"][symbol]["enabled"] = enabled
    return update_strategy(name, document, email)


@router.post("/strategies/{name}/symbol/{symbol}/params")
def parameters(name: str, symbol: str, params: dict = Body(), email=Depends(verify_token)):
    document = strategy(name)
    if symbol not in document["symbols"]:
        raise HTTPException(404, "Unknown symbol")
    document["symbols"][symbol]["hyperparameters"] = params
    return update_strategy(name, document, email)
