"""Deterministic monthly chart primitives for simple backtest PDFs."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors


def _money(value: float) -> str:
    return f"${value:,.2f}"


def _monthly_values(trades: list[Any]) -> dict[str, float]:
    grouped: dict[str, float] = defaultdict(float)
    for trade in trades:
        month = str(getattr(trade, "exit_time", "") or "")[:7]
        if month:
            grouped[month] += float(getattr(trade, "net_pnl", 0.0) or 0.0)
    return dict(sorted(grouped.items()))


def _heat_color(value: float, scale: float) -> colors.Color:
    intensity = min(abs(value) / scale, 1.0) if scale else 0.0
    if value >= 0:
        return colors.Color(0.84 - 0.28 * intensity, 0.95 - 0.08 * intensity, 0.88)
    return colors.Color(0.98, 0.88 - 0.28 * intensity, 0.88 - 0.18 * intensity)


def monthly_heatmap(trades: list[Any]) -> Drawing:
    """Render one labelled cell per closed-trade month."""
    values = _monthly_values(trades)
    width, cell_width, cell_height, columns = 500, 80, 35, 6
    rows = max(1, (len(values) + columns - 1) // columns)
    drawing = Drawing(width, rows * cell_height + 8)
    if not values:
        drawing.add(String(8, 20, "No monthly observations", fontSize=8))
        return drawing
    scale = max(abs(value) for value in values.values())
    for index, (month, value) in enumerate(values.items()):
        column, row = index % columns, index // columns
        x = 8 + column * cell_width
        y = drawing.height - (row + 1) * cell_height
        drawing.add(
            Rect(
                x,
                y,
                cell_width - 4,
                cell_height - 4,
                fillColor=_heat_color(value, scale),
                strokeColor=colors.HexColor("#CBD5E1"),
            )
        )
        drawing.add(String(x + 5, y + 20, month, fontSize=7))
        drawing.add(String(x + 5, y + 8, _money(value), fontSize=7))
    return drawing


def monthly_pnl_chart(trades: list[Any]) -> Drawing:
    """Render a zero-baseline bar chart for monthly realized net P&L."""
    values = _monthly_values(trades)
    width, height, baseline = 500, 155, 72
    drawing = Drawing(width, height)
    drawing.add(Line(8, baseline, width - 8, baseline, strokeColor=colors.HexColor("#64748B")))
    if not values:
        drawing.add(String(8, baseline + 8, "No monthly observations", fontSize=8))
        return drawing
    scale = max(abs(value) for value in values.values()) or 1.0
    bar_width = min(42.0, (width - 24) / len(values) - 4)
    gap = (width - 16) / len(values)
    for index, (month, value) in enumerate(values.items()):
        x = 10 + index * gap + (gap - bar_width) / 2
        bar_height = abs(value) / scale * 55
        y = baseline if value >= 0 else baseline - bar_height
        drawing.add(
            Rect(
                x,
                y,
                bar_width,
                max(1.0, bar_height),
                fillColor=colors.HexColor("#0F766E" if value >= 0 else "#E11D48"),
                strokeColor=None,
            )
        )
        drawing.add(String(x, 8, month, fontSize=6))
        drawing.add(String(x, 136 if value >= 0 else 12, _money(value), fontSize=6))
    return drawing


__all__ = ["monthly_heatmap", "monthly_pnl_chart"]
