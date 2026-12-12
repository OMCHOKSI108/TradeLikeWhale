"""Build a minimal simple-backtester run tree for unit tests."""

from __future__ import annotations

import csv
import json
from pathlib import Path

STRATEGY = "MomentumBreakoutV1"
RUN_ID = "abc123def456"
TRADE_HEADER = [
    "trade_id",
    "strategy_id",
    "symbol",
    "timeframe",
    "regime",
    "side",
    "entry_time",
    "entry_price",
    "entry_fill_price",
    "exit_time",
    "exit_price",
    "exit_fill_price",
    "quantity",
    "gross_pnl",
    "spread_cost",
    "slippage_cost",
    "commission",
    "funding",
    "costs",
    "net_pnl",
    "exit_reason",
    "bars_held",
    "points",
]


def metrics(net: float) -> dict:
    return {
        "initial_balance": 10000.0,
        "final_equity": 10000.0 + net,
        "net_profit": net,
        "total_return_pct": net / 100.0,
        "gross_profit": 250.0,
        "gross_loss": -150.0,
        "total_commission": 10.0,
        "profit_factor": 1.5,
        "total_trades": 2,
        "winning_trades": 1,
        "losing_trades": 1,
        "win_rate_pct": 50.0,
        "expectancy": net / 2,
        "average_win": 250.0,
        "average_loss": -150.0,
        "best_trade": 250.0,
        "worst_trade": -150.0,
        "average_bars_held": 3.0,
        "max_drawdown_pct": -4.0,
        "sharpe": 1.0,
        "exposure_avg_pct": 12.0,
        "rejected_orders": 0,
        "exit_reasons": {"TARGET": 1, "STOP": 1},
        "long_trades": 1,
        "short_trades": 1,
    }


def _write_trades(path: Path, profile: str, commission: float, *, legacy: bool = False) -> None:
    header = TRADE_HEADER[:-1] if legacy else TRADE_HEADER
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)

        def emit(row: list[object]) -> None:
            writer.writerow(row[:-1] if legacy else row)

        emit(
            [
                "T000001",
                STRATEGY,
                "EURUSD",
                "15min",
                profile,
                "BUY",
                "2022-09-19T00:00:00+00:00",
                1.0,
                1.0002,
                "2022-09-19T01:00:00+00:00",
                1.02,
                1.0198,
                1.0,
                200.0,
                1.0,
                1.0,
                commission,
                0.0,
                7.0,
                193.0,
                "TARGET",
                4,
                200.0,
            ]
        )
        emit(
            [
                "T000002",
                STRATEGY,
                "EURUSD",
                "15min",
                profile,
                "SELL",
                "2022-09-20T00:00:00+00:00",
                1.02,
                1.0198,
                "2022-09-20T01:00:00+00:00",
                1.03,
                1.0302,
                1.0,
                -100.0,
                1.0,
                1.0,
                commission,
                0.0,
                7.0,
                -107.0,
                "STOP",
                4,
                -100.0,
            ]
        )


def write_run(tmp_path: Path, *, run_id: str = RUN_ID, legacy: bool = False) -> None:
    directory = tmp_path / "CSV_DEMO" / STRATEGY / f"EURUSD_15min_{run_id}"
    directory.mkdir(parents=True)
    record = {
        "engine": "simple-v1",
        "run_id": run_id,
        "strategy": STRATEGY,
        "symbol": "EURUSD",
        "timeframe": "15min",
        "data": {
            "start": "2022-09-19T00:00:00+00:00",
            "end": "2026-12-01T00:00:00+00:00",
            "path": "data/example.csv",
            "source": "csv",
            "sha256": "sha256:example",
            "rows": 99,
        },
        "rows_used": 99,
        "contract": {"point": 0.0001},
    }
    document = {
        "manifest": record,
        "regimes": {
            "mt5": {
                "key": "mt5",
                "label": "Trading fees (MT5/ECN profile)",
                "costs": {"spread_bps": 2.0},
                "metrics": metrics(100.0),
                "split": None,
                "signals": 2,
                "rejected_orders": 0,
            },
            "delta": {
                "key": "delta",
                "label": "Delta Exchange profile",
                "costs": {"spread_bps": 5.0},
                "metrics": metrics(80.0),
                "split": None,
                "signals": 2,
                "rejected_orders": 0,
            },
        },
    }
    (directory / "run_manifest.json").write_text(json.dumps(record))
    (directory / "metrics.json").write_text(json.dumps(document))
    (directory / "report.md").write_text("# report\n")
    (directory / "equity_curve_mt5.csv").write_text(
        "time,balance,equity,open_positions,exposure,margin_usage\n"
        "2022-09-19T00:00:00+00:00,10000,10000,0,0,0\n"
        "2022-09-20T00:00:00+00:00,10050,10050,1,10,0\n"
        "2022-09-21T00:00:00+00:00,10100,10100,0,0,0\n"
    )
    (directory / "equity_curve_delta.csv").write_text(
        "time,balance,equity,open_positions,exposure,margin_usage\n"
        "2022-09-19T00:00:00+00:00,10000,10000,0,0,0\n"
        "2022-09-21T00:00:00+00:00,10080,10080,0,0,0\n"
    )
    _write_trades(directory / "trades_EURUSD_15min_mt5.csv", "mt5", 5.0, legacy=legacy)
    _write_trades(directory / "trades_EURUSD_15min_delta.csv", "delta", 0.0, legacy=legacy)


def configure(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SIMPLE_BACKTEST_DIR", str(tmp_path))
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path / "reports"))
