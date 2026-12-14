"""Markdown, JSON, and trade-artifact writers for Advanced backtests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backtester.advanced.engine import AdvancedMonth
from backtester.advanced.report import (
    fee_summary_lines,
    month_rows,
    write_monthly_csv,
    write_monthly_equity_csv,
)
from backtester.simple.strategy_stats import record_strategy_stats
from backtester.simple.trades import write_trades


def _render_profile(block: dict[str, Any]) -> list[str]:
    label = str(block["profile"])
    summary = block["summary"]
    months: list[AdvancedMonth] = block["months"]
    data_meta = block.get("data") or {}
    lines = [
        f"## Summary ({label.upper()})",
        "",
        *([f"- Data: `{data_meta['path']}` (source `{data_meta['source']}`)"] if data_meta else []),
        f"- Overall profit/loss: `${summary['overall_profit_loss']:.2f}`",
        f"- Withdrawals: `${summary['total_withdrawals']:.2f}`",
        f"- Deposits: `${summary['total_deposits']:.2f}`",
        f"- Trades: `{summary['total_trades']}` "
        f"(win rate `{summary['win_rate_pct']:.2f}%`, PF `{summary['profit_factor']}`)",
        *fee_summary_lines(summary, block["costs"], block["contract"]),
        "",
        "| Month | Ending | P&L | Withdraw | Deposit | Trades | Wins | Losses | Costs | Points |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    lines.extend(
        f"| {m.month} | ${m.ending_balance:.2f} | ${m.profit_loss:.2f} | ${m.withdrawal:.2f} | "
        f"${m.deposit:.2f} | {m.trades} | {m.winning_trades} | {m.losing_trades} | "
        f"${m.costs:.2f} | {m.points:.2f} |"
        for m in months
    )
    lines.append("")
    return lines


def render_report(
    *,
    run_id: str,
    strategy: str,
    broker: str,
    symbol: str,
    timeframe: str,
    data: dict[str, Any],
    config: dict[str, Any],
    blocks: list[dict[str, Any]],
) -> str:
    reset = float(config["monthly_reset_balance"])
    max_loss = float(config["max_loss_per_trade"])
    lines = [
        f"# Advanced {strategy} backtest — {symbol} {timeframe}",
        "",
        f"- Run ID: `{run_id}`",
        f"- Strategy: `{strategy}`",
        f"- Broker: `{broker.upper()}`",
        f"- Data: `{data['path']}` ({data['start']} → {data['end']})",
        f"- Data SHA-256: `{data['sha256']}`",
        f"- Monthly reset balance: `${reset:.2f}`",
        f"- Maximum modeled loss per trade: `${max_loss:.2f}`",
        *(
            ["- Weekend filter (`--weekon`): no new entries Saturday 00:00 UTC until Monday 00:00 UTC"]
            if config.get("weekon")
            else []
        ),
        "",
        "## Monthly reset policy",
        "",
        f"Each calendar month starts with ${reset:.2f}. Surplus is withdrawn at month end; "
        f"a shortfall is deposited so the next month starts at ${reset:.2f}.",
        "",
    ]
    for block in blocks:
        lines.extend(_render_profile(block))
    lines += [
        "## Method",
        "",
        "- Signals use the strategy bundle's closed-candle decision logic.",
        "- Entries fill at the next candle open with explicit broker spread, slippage, and fees.",
        "- Historical results are not a profitability guarantee.",
        "",
    ]
    return "\n".join(lines)


def write_artifacts(
    directory: Path,
    *,
    run_id: str,
    strategy: str,
    broker: str,
    symbol: str,
    timeframe: str,
    data: dict[str, Any],
    config: dict[str, Any],
    blocks: list[dict[str, Any]],
    manifest: dict[str, Any],
    series: Any = None,
    output_root: Path | None = None,
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    multi = len(blocks) > 1
    for block in blocks:
        profile = block["profile"]
        suffix = f"_{profile}" if multi else ""
        write_trades(
            block["trades"], directory / f"trades_{symbol}_{timeframe}_{profile}_advanced.csv"
        )
        write_monthly_csv(block["months"], directory / f"monthly_performance{suffix}.csv")
        write_monthly_equity_csv(block["months"], directory / f"monthly_equity{suffix}.csv")
    metrics_payload: dict[str, Any] = (
        {"summary": blocks[0]["summary"], "months": month_rows(blocks[0]["months"])}
        if not multi
        else {
            "regimes": {
                b["profile"]: {"summary": b["summary"], "months": month_rows(b["months"])}
                for b in blocks
            }
        }
    )
    (directory / "metrics.json").write_text(
        json.dumps(metrics_payload, indent=2, sort_keys=True) + "\n"
    )
    (directory / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    (directory / "report.md").write_text(
        render_report(
            run_id=run_id,
            strategy=strategy,
            broker=broker,
            symbol=symbol,
            timeframe=timeframe,
            data=data,
            config=config,
            blocks=blocks,
        )
    )
    if output_root is not None and series is not None:
        root = output_root / strategy
        entries = [
            {
                "broker": b["profile"],
                "metrics": b["summary"],
                "trades_rel": Path(b["canonical_trades_file"]).relative_to(root).as_posix(),
            }
            for b in blocks
        ]
        record_strategy_stats(
            output_root,
            strategy=strategy,
            mode="advanced",
            symbol=symbol,
            timeframe=timeframe,
            series=series,
            run_id=run_id,
            entries=entries,
        )


__all__ = ["render_report", "write_artifacts"]
