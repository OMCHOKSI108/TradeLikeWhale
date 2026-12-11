import json
import os
from pathlib import Path

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from jsonschema import ValidationError

from apps.api.auth import verify_token
from core.strategies.parameters import validate_parameters
from core.strategies.registry import ROOT, load, names
from shared.persistence.repositories.config import load_config
from shared.persistence.repositories.save_config import save_config
from shared.persistence.state import read_state, write_state

router = APIRouter()


def _source_files(name: str) -> list[dict[str, str]]:
    """Return only source files explicitly associated with a registered strategy."""
    directory = ROOT / name
    files: list[dict[str, str]] = []

    def add(kind: str, path: Path) -> None:
        if path.is_file():
            files.append({"kind": kind, "path": path.relative_to(ROOT.parent).as_posix()})

    add("python", directory / "implementation.py")
    add("documentation", directory / "strategy.md")
    add("configuration", directory / "default.json")
    add("schema", directory / "schema.json")
    for path in sorted(directory.glob("*.mq5")):
        add("mql5", path)

    # The LuxAlgo strategy has two authoritative Pine sources and the EA port.
    if name == "TrendlineBreakTrendVol":
        project_root = ROOT.parent
        for kind, relative in (
            ("pine", "pinescripts/luxalgo.pine"),
            ("pine", "pinescripts/trendline_break_trend_vol.pine"),
            ("mql5", "mql5_scripts/LuxAlgo_TrendlineBreakout_EA.mq5"),
        ):
            add_path = project_root / relative
            if add_path.is_file():
                files.append({"kind": kind, "path": relative})
    return files


def _backtest_runs(name: str) -> list[dict]:
    """Read actual stored simulation artefacts; never synthesize metrics."""
    reports = Path(os.getenv("REPORTS_DIR", "reports"))
    roots = [
        Path(os.getenv("BACKTEST_DIR", reports / "trendline")),
        Path(os.getenv("PDHL_BACKTEST_DIR", reports / "pdhl")),
    ]
    runs: list[dict] = []
    for root in roots:
        for manifest_path in root.glob("*/manifest.json"):
            try:
                manifest = json.loads(manifest_path.read_text())
            except (OSError, ValueError):
                continue
            matches = (
                name == "TrendlineBreakTrendVol" and manifest.get("engine") == "trendline"
            ) or manifest.get("strategy") == name
            if matches:
                runs.append(manifest)

    # Generic workflow reports are single JSON files under REPORTS_DIR.
    for report_path in reports.glob("*.json"):
        try:
            report = json.loads(report_path.read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(report, dict):
            continue
        if (
            report.get("engine") != "research.backtesting.workflow"
            or report.get("strategy") != name
        ):
            continue
        data = report.get("data", {})
        runs.append(
            {
                "id": report_path.stem,
                "engine": "workflow",
                "strategy": name,
                "preset": name,
                "symbol": report.get("symbol"),
                "timeframe": report.get("timeframe"),
                "start": data.get("start"),
                "end": data.get("end"),
                "created_at": report_path.stat().st_mtime,
                "window": {
                    "start": data.get("start"),
                    "end": data.get("end"),
                    "rows": data.get("rows"),
                },
                "metrics": report.get("metrics", {}),
                "costs": report.get("assumptions", {}),
                "files": {},
            }
        )
    return sorted(runs, key=lambda item: str(item.get("created_at") or ""), reverse=True)


def _enriched(name: str) -> dict:
    document = strategy(name)
    runs = _backtest_runs(name)
    symbols = document.get("symbols", {})
    covered = {(run.get("symbol", "").rstrip("#"), run.get("timeframe")) for run in runs}
    required = {
        (symbol.rstrip("#"), entry.get("timeframe", "15min"))
        for symbol, entry in symbols.items()
        if entry.get("enabled", True)
    }
    return {
        **document,
        "source_files": _source_files(name),
        "backtests": {
            "status": "verified" if required and required.issubset(covered) else "needs_run",
            "required": [
                {"symbol": symbol, "timeframe": timeframe} for symbol, timeframe in sorted(required)
            ],
            "runs": runs,
        },
    }


def strategy(name):
    try:
        original = load(name)
        return read_state(f"strategy:{name}", original)
    except (ValueError, ValidationError) as error:
        raise HTTPException(404, str(error)) from error


@router.get("/strategies")
def list_strategies(email=Depends(verify_token)):
    active = load_config().active_strategy_name
    result = []
    for name in names():
        document = _enriched(name)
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
    return _enriched(name)


@router.get("/strategies/{name}/source")
def strategy_source(
    name: str,
    file: str = Query(..., min_length=1, max_length=240),
    email=Depends(verify_token),
):
    """Serve a linked strategy source file after checking it is in its manifest."""
    allowed = {item["path"] for item in _source_files(name)}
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

    from core.strategies.registry import ROOT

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
