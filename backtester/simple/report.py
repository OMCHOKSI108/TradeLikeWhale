"""Deterministic Markdown/JSON/CSV artefacts for a simple backtest run.

Nothing here reads the clock.  Two runs over the same data and code produce
byte-identical files, which is what makes a report safe to diff.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

EQUITY_COLUMNS = ("time", "balance", "equity", "open_positions", "exposure", "margin_usage")


def _number(value: Any, digits: int = 2, suffix: str = "") -> str:
    if value is None:
        return "n/a"
    number = float(value)
    if number == 0:
        number = 0.0  # drop the signed zero the calculator can produce
    return f"{number:,.{digits}f}{suffix}"


def _table(rows: list[tuple[str, str]]) -> list[str]:
    return [
        "| Metric | Value |",
        "| --- | --- |",
        *(f"| {name} | {value} |" for name, value in rows),
    ]


def write_equity(snapshots: list[dict[str, Any]], path: Path) -> None:
    frame = pd.DataFrame(snapshots, columns=list(EQUITY_COLUMNS))
    temporary = path.with_suffix(path.suffix + ".tmp")
    frame.to_csv(temporary, index=False, float_format="%.10f", lineterminator="\n")
    temporary.replace(path)


def write_metrics(payload: dict[str, Any], path: Path) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _result_rows(metrics: dict[str, Any]) -> list[tuple[str, str]]:
    return [
        ("Account status", str(metrics.get("account_status", "COMPLETED"))),
        ("Initial balance", _number(metrics["initial_balance"])),
        ("Final equity", _number(metrics["final_equity"])),
        ("Net profit", _number(metrics["net_profit"])),
        ("Total return", _number(metrics["total_return_pct"], 2, "%")),
        ("Max drawdown", _number(metrics["max_drawdown_pct"], 2, "%")),
        ("Profit factor", _number(metrics["profit_factor"], 4)),
        ("Win rate", _number(metrics["win_rate_pct"], 2, "%")),
        (
            "Trades",
            f"{metrics['total_trades']} (long {metrics['long_trades']} / short {metrics['short_trades']})",
        ),
        ("Expectancy per trade", _number(metrics["expectancy"])),
        (
            "Average win / loss",
            f"{_number(metrics['average_win'])} / {_number(metrics['average_loss'])}",
        ),
        ("Sharpe (annualised)", _number(metrics["sharpe"], 4)),
        (
            "Exposure avg / max",
            f"{_number(metrics['exposure_avg_pct'], 2, '%')} / {_number(metrics['exposure_max_pct'], 2, '%')}",
        ),
        ("Time in market", _number(metrics["time_in_market_pct"], 2, "%")),
        ("Average bars held", _number(metrics["average_bars_held"], 1)),
        ("Rejected orders", str(metrics["rejected_orders"])),
        ("Max modeled stop-loss risk", _number(metrics.get("max_loss_per_trade", 0.0))),
    ]


def _cost_rows(metrics: dict[str, Any], costs: dict[str, Any]) -> list[tuple[str, str]]:
    taker = float(costs.get("taker_fee_rate") or 0.0)
    gst = float(costs.get("gst_rate") or 0.0)
    rows: list[tuple[str, str]] = [
        (
            "Profile rates",
            f"spread {_number(costs['spread_bps'], 2, ' bps')}, "
            f"slippage {_number(costs['slippage_bps'], 2, ' bps')}, "
            f"commission {_number(costs['commission_per_lot'], 2)}/lot",
        ),
    ]
    if taker > 0:
        round_trip_pct = 2.0 * taker * (1.0 + gst) * 100.0
        rows.append(
            (
                "Exchange fee formula",
                f"taker {taker * 100:.4f}%/side + {gst * 100:.1f}% GST "
                f"(round trip {round_trip_pct:.4f}% of notional)",
            )
        )
    rows.extend(
        [
            ("Spread paid", _number(metrics["total_spread_cost"])),
            ("Slippage paid", _number(metrics["total_slippage_cost"])),
            ("Commission paid", _number(metrics["total_commission"])),
            ("GST paid", _number(metrics.get("total_gst", 0.0))),
            ("Funding paid", _number(metrics["total_funding_cost"])),
            ("Total costs", _number(metrics["total_costs"])),
        ]
    )
    return rows


def _split_block(title: str, segment: dict[str, Any] | None) -> list[str]:
    lines = [f"### {title}", ""]
    if not segment:
        return lines + ["No bars or trades fall in this segment.", ""]
    metrics = segment
    rows = [
        ("Net profit", _number(metrics["net_profit"])),
        ("Return", _number(metrics["total_return_pct"], 2, "%")),
        ("Profit factor", _number(metrics["profit_factor"], 4)),
        ("Trades", str(metrics["total_trades"])),
        ("Max drawdown", _number(metrics["max_drawdown_pct"], 2, "%")),
    ]
    lines += _table(rows)
    if not metrics["total_trades"]:
        lines += [
            "",
            "No trades in this segment: no signal fired, or risk sizing fell below the "
            "lot minimum.",
        ]
    return lines + [""]


def render_report(
    *,
    run_id: str,
    request: Any,
    series: Any,
    parameters: dict[str, Any],
    blocks: list[dict[str, Any]],
) -> str:
    data = series.meta()
    lines = [
        f"# Simple backtest — {request.strategy} / {series.symbol} {series.timeframe}",
        "",
        f"- Run ID: `{run_id}`",
        f"- Data: `{data['path']}` (source `{data['source']}`)",
        (f"- Bars: {data['rows']:,} ({data['start']} → {data['end']}), SHA-256 `{data['sha256']}`"),
        (
            f"- Sizing: {request.sizing}"
            + (
                f" at {parameters.get('risk_percent')}% risk"
                if request.sizing == "risk_percent"
                else f", {request.lot} lots"
            )
            + f", start balance {_number(request.initial_balance)}"
        ),
        f"- Maximum modeled stop-loss risk: {_number(request.max_loss_per_trade)} per trade",
        f"- Split: {request.split or 'none (single full-sample block)'}",
        "",
        "## Method",
        "",
        "- Signals come from the strategy's own `decide_prepared` on a closed bar; the live",
        "  `decide` call is checked against it by the parity test.",
        "- An entry is filled at the **next bar's open**, never at the signal bar's close.",
        "- Stops and targets are checked on every subsequent bar; if one bar touches both,",
        "  the stop is assumed to fill first.",
        "- Every entry and exit pays spread, slippage, commission and funding from the",
        "  selected profile; costs are reported separately from the price move.",
        "- The maximum-loss setting is a position-sizing ceiling. If the strategy's",
        "  stop risks less, the smaller risk is preserved; a gap can still exceed the",
        "  modeled stop risk because the engine fills a gapped stop at the bar open.",
        "- Breakeven/trailing stops mirror `backend/worker/trading/manage.py` and only move in",
        "  the favourable direction. No parameters are fitted anywhere in this module.",
        "",
    ]
    for block in blocks:
        metrics = block["metrics"]
        lines += [f"## Results — {block['label']}", ""]
        if block.get("data"):
            data_meta = block["data"]
            lines += [f"Data: `{data_meta['path']}` (source `{data_meta['source']}`)", ""]
        lines += _table(_result_rows(metrics))
        lines += ["", f"Trades CSV: `{block['trades_file']}`", ""]
        lines += ["### Costs", ""]
        lines += _table(_cost_rows(metrics, block["costs"]))
        reasons = metrics.get("exit_reasons") or {}
        lines += ["", "### Exits", ""]
        if reasons:
            lines += _table([(reason, str(count)) for reason, count in reasons.items()])
        else:
            lines += ["No completed trades."]
        lines += [""]
        if block["split"]:
            lines += ["### Train / test", ""]
            lines += _split_block("Train (before split)", block["split"]["train"])
            lines += _split_block("Test (split onwards)", block["split"]["test"])
    lines += [
        "## Assumptions and limits",
        "",
        "- One position at a time, no partial closes and no multi-symbol portfolio. A",
        "  configured maintenance-margin or zero-equity circuit breaker stops the run.",
        "  An entry order is only queued while flat, matching the",
        "  bundle's own simulator, so an opposite signal does not reverse an open trade.",
        "  (The live worker's `execute()` closes and reverses; that divergence is an",
        "  existing finding and is not modelled here.)",
        "- Stop and target distances are the strategy's ATR distances; other `sl_mode`",
        "  variants are not modelled by this engine.",
        "- Funding uses the profile's per-lot daily rate and complete 24h periods held.",
        "- Both regimes use the same data, parameters and sizing rule. Because sizing",
        "  compounds on realised balance, the two equity paths can diverge after costs.",
        "- Delta's percentage taker fee is carried in the validated `delta` profile; no",
        "  separate tax rate is invented.",
        "- The `mt5` profile's per-lot commission is calibrated on FX/metals lots. On",
        "  contract-size-1 crypto (BTCUSD) it is a large fraction of a 1% risk unit, so",
        "  read that block as a stress case rather than a broker quote.",
        "- Past performance on one broker feed is not a profitability claim.",
        "",
    ]
    return "\n".join(lines)


__all__ = ["EQUITY_COLUMNS", "render_report", "write_equity", "write_metrics"]
