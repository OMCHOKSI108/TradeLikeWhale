"""Write deterministic JSON/CSV artifacts for a trendline backtest."""

import json
from pathlib import Path

import pandas as pd

from strategies.TrendlineBreakTrendVol.python.models import BacktestResult
from strategies.TrendlineBreakTrendVol.python.stats import summarize


def _round(value):
    return round(float(value), 8) if isinstance(value, (int, float)) else value


def write_reports(result: BacktestResult, summary: dict, out_dir: str | Path) -> dict[str, Path]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    paths = {
        "summary": root / "summary.json",
        "monthly": root / "monthly.csv",
        "trades": root / "trades.csv",
        "equity": root / "equity.csv",
        "drawdown": root / "drawdown.csv",
    }
    paths["summary"].write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    pd.DataFrame(summary["monthly"]).to_csv(paths["monthly"], index=False)

    trades = [
        {
            "side": t.side,
            "entry_time": t.entry_time,
            "exit_time": t.exit_time,
            "entry_price": _round(t.entry_price),
            "exit_price": _round(t.exit_price),
            "volume": t.volume,
            "sl_initial": _round(t.sl_initial),
            "tp": _round(t.tp),
            "exit_reason": t.exit_reason,
            "bars_held": t.bars_held,
            "gross_pnl": _round(t.gross_pnl),
            "commission": _round(t.commission),
            "net_pnl": _round(t.net_pnl),
            "r_multiple": _round(t.r_multiple),
            "balance_after": _round(t.balance_after),
            "points": _round(t.points),
        }
        for t in result.trades
    ]
    pd.DataFrame(trades).to_csv(paths["trades"], index=False)

    equity = pd.DataFrame(result.equity_curve)
    equity.to_csv(paths["equity"], index=False)

    dd = []
    peak = -float("inf")
    for point in result.equity_curve:
        peak = max(peak, point["equity"])
        dd.append(
            {
                "time": point["time"],
                "equity": _round(point["equity"]),
                "drawdown": _round(point["equity"] - peak),
                "drawdown_pct": _round(100.0 * (point["equity"] - peak) / peak) if peak else 0.0,
            }
        )
    pd.DataFrame(dd).to_csv(paths["drawdown"], index=False)
    return paths


def build_and_write(result: BacktestResult, out_dir: str | Path) -> tuple[dict, dict[str, Path]]:
    summary = summarize(result)
    return summary, write_reports(result, summary, out_dir)
