"""Reusable deterministic visual sections for simple backtest PDFs."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from reportlab.graphics.shapes import Drawing, Line, String
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import Table, TableStyle

from backtester.simple.pdf_charts import monthly_heatmap, monthly_pnl_chart


def _money(value: float) -> str:
    return f"${value:,.2f}"


def _trade_value(trade: Any, field: str) -> float:
    return float(getattr(trade, field, 0.0) or 0.0)


def monthly_rows(trades: list[Any]) -> list[list[str]]:
    grouped: dict[str, list[Any]] = defaultdict(list)
    for trade in trades:
        month = str(getattr(trade, "exit_time", "") or "")[:7]
        if month:
            grouped[month].append(trade)
    rows = [["Month", "Net P&L", "Trades", "Wins", "Losses", "Win rate"]]
    for month in sorted(grouped):
        values = [_trade_value(trade, "net_pnl") for trade in grouped[month]]
        wins = sum(value > 0 for value in values)
        losses = sum(value < 0 for value in values)
        rows.append(
            [
                month,
                _money(sum(values)),
                str(len(values)),
                str(wins),
                str(losses),
                f"{wins / len(values) * 100:.2f}%" if values else "0.00%",
            ]
        )
    return rows


def monthly_table(trades: list[Any]) -> Table:
    table = Table(monthly_rows(trades), repeatRows=1, colWidths=[0.75 * inch] + [0.85 * inch] * 5)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def trade_table(trades: list[Any]) -> Table:
    rows = [
        [
            "#",
            "Side",
            "Entry",
            "Exit",
            "Qty",
            "Entry px",
            "Exit px",
            "Gross",
            "Costs",
            "Net",
            "Reason",
        ]
    ]
    for index, trade in enumerate(trades, start=1):
        rows.append(
            [
                str(index),
                str(getattr(trade, "side", "")),
                str(getattr(trade, "entry_time", ""))[:16],
                str(getattr(trade, "exit_time", ""))[:16],
                f"{_trade_value(trade, 'quantity'):.4f}",
                f"{_trade_value(trade, 'entry_fill_price'):.5f}",
                f"{_trade_value(trade, 'exit_fill_price'):.5f}",
                _money(_trade_value(trade, "gross_pnl")),
                _money(_trade_value(trade, "costs")),
                _money(_trade_value(trade, "net_pnl")),
                str(getattr(trade, "exit_reason", "")),
            ]
        )
    table = Table(
        rows,
        repeatRows=1,
        colWidths=[
            0.25 * inch,
            0.38 * inch,
            0.78 * inch,
            0.78 * inch,
            0.42 * inch,
            0.58 * inch,
            0.58 * inch,
            0.62 * inch,
            0.62 * inch,
            0.62 * inch,
            0.55 * inch,
        ],
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.2, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 5.5),
                ("ALIGN", (4, 1), (-2, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def equity_curve(snapshots: list[dict[str, Any]]) -> Drawing:
    width, height = 500, 150
    drawing = Drawing(width, height)
    values = [float(snapshot.get("equity", 0.0)) for snapshot in snapshots]
    if len(values) < 2:
        drawing.add(String(8, 70, "Insufficient equity observations", fontSize=8))
        return drawing
    stride = max(1, len(values) // 120)
    values = values[::stride]
    low, high = min(values), max(values)
    span = high - low or 1.0
    points = [
        (8 + index * (width - 16) / max(1, len(values) - 1), 20 + (value - low) / span * 105)
        for index, value in enumerate(values)
    ]
    drawing.add(Line(8, 20, width - 8, 20, strokeColor=colors.HexColor("#CBD5E1")))
    drawing.add(Line(8, 20, 8, 125, strokeColor=colors.HexColor("#CBD5E1")))
    for left, right in zip(points, points[1:], strict=False):
        drawing.add(Line(*left, *right, strokeColor=colors.HexColor("#0F766E"), strokeWidth=1.2))
    drawing.add(String(8, 132, f"Equity {_money(low)} – {_money(high)}", fontSize=7))
    return drawing


def streak_rows(trades: list[Any]) -> list[tuple[str, str]]:
    lengths: list[int] = []
    current = 0
    sign = 0
    for trade in trades:
        value = _trade_value(trade, "net_pnl")
        next_sign = 1 if value > 0 else -1 if value < 0 else 0
        if next_sign == sign:
            current += 1
        else:
            if current:
                lengths.append(sign * current)
            sign, current = next_sign, 1 if next_sign else 0
    if current:
        lengths.append(sign * current)
    wins = [value for value in lengths if value > 0]
    losses = [abs(value) for value in lengths if value < 0]
    return [
        ("Maximum winning streak", str(max(wins, default=0))),
        ("Maximum losing streak", str(max(losses, default=0))),
        ("Average winning streak", f"{sum(wins) / len(wins):.2f}" if wins else "0.00"),
        ("Average losing streak", f"{sum(losses) / len(losses):.2f}" if losses else "0.00"),
    ]


__all__ = [
    "equity_curve",
    "monthly_heatmap",
    "monthly_pnl_chart",
    "monthly_table",
    "streak_rows",
    "trade_table",
]
