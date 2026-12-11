"""Report writing for the legacy multi-symbol portfolio run."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from strategies.TrendlineBreakTrendVol.python.models import BacktestResult
from strategies.TrendlineBreakTrendVol.python.report import write_reports
from strategies.TrendlineBreakTrendVol.python.stats import summarize


def write_portfolio_reports(summary: dict, per_results: dict[str, BacktestResult], combined_curve: list[dict], out_dir: str | Path) -> dict[str, Path]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    path = root / "portfolio_summary.json"
    path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    paths["portfolio_summary"] = path
    path = root / "portfolio_equity.csv"
    pd.DataFrame(combined_curve).to_csv(path, index=False)
    paths["portfolio_equity"] = path
    peak = -float("inf")
    drawdown = []
    for point in combined_curve:
        peak = max(peak, point["equity"])
        drawdown.append(
            {
                "time": point["time"], "equity": round(point["equity"], 4),
                "drawdown": round(point["equity"] - peak, 4),
                "drawdown_pct": round(100.0 * (point["equity"] - peak) / peak, 4) if peak else 0.0,
            }
        )
    path = root / "portfolio_drawdown.csv"
    pd.DataFrame(drawdown).to_csv(path, index=False)
    paths["portfolio_drawdown"] = path
    path = root / "portfolio_monthly.csv"
    pd.DataFrame(summary["monthly"]).to_csv(path, index=False)
    paths["portfolio_monthly"] = path
    for symbol, result in per_results.items():
        symbol_dir = root / symbol.lower()
        symbol_summary = summarize(result)
        symbol_summary.update({"symbol": symbol, "preset": "trend_vol"})
        with_curve = BacktestResult(
            params=result.params, trades=result.trades, equity_curve=combined_curve,
            skipped=result.skipped, signals=result.signals, data_start=result.data_start,
            data_end=result.data_end, rows=result.rows,
        )
        symbol_paths = write_reports(with_curve, symbol_summary, symbol_dir)
        paths[f"{symbol}_summary"] = symbol_paths["summary"]
        paths[f"{symbol}_trades"] = symbol_paths["trades"]
    return paths
