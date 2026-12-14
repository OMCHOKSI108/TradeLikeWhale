"""Append and update backtest statistics inside a bundle's strategy.md."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

START_MARKER = "<!-- backtest-stats:start -->"
END_MARKER = "<!-- backtest-stats:end -->"
HEADER = (
    "| Mode | Symbol | TF | Broker | Period | Trades | Win % | PF | "
    "Net P&L | Return % | Max DD % | Costs | Run ID | Trades CSV |"
)
SEPARATOR = (
    "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |"
)


def _fmt_float(value: Any, digits: int = 2, prefix: str = "", suffix: str = "") -> str:
    if value is None:
        return "n/a"
    number = float(value)
    if number == 0:
        number = 0.0
    return f"{prefix}{number:,.{digits}f}{suffix}"


def _period(start: str, end: str) -> str:
    return f"{str(start)[:10]}..{str(end)[:10]}"


def _format_row(
    *,
    mode: str,
    symbol: str,
    timeframe: str,
    broker: str,
    period: str,
    metrics: dict[str, Any],
    run_id: str,
    trades_rel: str,
) -> str:
    net_key = "net_profit" if "net_profit" in metrics else "overall_profit_loss"
    ret_key = "total_return_pct" if "total_return_pct" in metrics else "monthly_return_on_reset_pct"
    dd_val = metrics.get("max_drawdown_pct")
    cells = [
        mode,
        symbol,
        timeframe,
        broker,
        period,
        str(metrics.get("total_trades", 0)),
        _fmt_float(metrics.get("win_rate_pct", 0.0), 1, suffix="%"),
        _fmt_float(metrics.get("profit_factor"), 2),
        _fmt_float(metrics.get(net_key, 0.0), 2, prefix="$"),
        _fmt_float(metrics.get(ret_key, 0.0), 2, suffix="%"),
        _fmt_float(dd_val, 2, suffix="%"),
        _fmt_float(metrics.get("total_costs", 0.0), 2, prefix="$"),
        f"`{run_id}`",
        f"`{trades_rel}`",
    ]
    return "| " + " | ".join(cells) + " |"


def _parse_existing_rows(block: str) -> dict[tuple[str, str, str, str], str]:
    rows: dict[tuple[str, str, str, str], str] = {}
    for line in block.splitlines():
        stripped = line.strip()
        if (
            not stripped.startswith("|")
            or stripped.startswith("| Mode |")
            or stripped.startswith("| ---")
        ):
            continue
        parts = [part.strip() for part in stripped.strip("|").split("|")]
        if len(parts) >= 4:
            rows[(parts[0], parts[1], parts[2], parts[3])] = stripped
    return rows


def record_strategy_stats(
    output_root: Path,
    *,
    strategy: str,
    mode: str,
    symbol: str,
    timeframe: str,
    series: Any,
    run_id: str,
    entries: list[dict[str, Any]],
) -> Path | None:
    """Append or update the ``## Backtest Stats`` section in ``strategy.md``."""
    md_path = output_root / strategy / "strategy.md"
    if not md_path.is_file():
        return None
    text = md_path.read_text()
    pattern = re.compile(
        rf"\n*{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}\s*",
        re.DOTALL,
    )
    existing_match = pattern.search(text)
    rows = _parse_existing_rows(existing_match.group(0)) if existing_match else {}
    body = pattern.sub("", text).rstrip()
    period = _period(series.start, series.end)
    for entry in entries:
        broker = str(entry["broker"])
        rel = str(entry["trades_rel"])
        rows[(mode, symbol, timeframe, broker)] = _format_row(
            mode=mode,
            symbol=symbol,
            timeframe=timeframe,
            broker=broker,
            period=period,
            metrics=entry["metrics"],
            run_id=run_id,
            trades_rel=rel,
        )
    section = "\n".join(
        [
            START_MARKER,
            "## Backtest Stats",
            "",
            HEADER,
            SEPARATOR,
            *rows.values(),
            END_MARKER,
        ]
    )
    md_path.write_text(f"{body}\n\n{section}\n")
    return md_path


__all__ = ["END_MARKER", "START_MARKER", "record_strategy_stats"]
