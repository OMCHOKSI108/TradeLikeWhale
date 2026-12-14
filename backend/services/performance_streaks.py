"""Chronological trade and calendar-month streak calculations."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any


def run_lengths(values: Sequence[float], positive: bool) -> list[int]:
    lengths: list[int] = []
    current = 0
    for value in values:
        if (value > 0) is positive:
            current += 1
        elif current:
            lengths.append(current)
            current = 0
    if current:
        lengths.append(current)
    return lengths


def streak_stats(values: Sequence[float]) -> dict[str, float | int]:
    wins = run_lengths(values, True)
    losses = run_lengths(values, False)
    return {
        "max_wins": max(wins, default=0),
        "max_losses": max(losses, default=0),
        "current_wins": wins[-1] if values and values[-1] > 0 else 0,
        "current_losses": losses[-1] if values and values[-1] < 0 else 0,
        "average_wins": sum(wins) / len(wins) if wins else 0.0,
        "average_losses": sum(losses) / len(losses) if losses else 0.0,
    }


def monthly_values(
    trades: Sequence[Any], profit: Callable[[Any], float]
) -> list[tuple[str, list[float]]]:
    grouped: dict[int, list[float]] = {}
    for trade in trades:
        when = getattr(trade, "close_time", None) or getattr(trade, "open_time", None)
        if when is None:
            continue
        index = when.year * 12 + when.month - 1
        grouped.setdefault(index, []).append(profit(trade))
    if not grouped:
        return []
    return [
        (
            f"{index // 12:04d}-{index % 12 + 1:02d}",
            grouped.get(index, []),
        )
        for index in range(min(grouped), max(grouped) + 1)
    ]


def monthly_streak_stats(months: Sequence[tuple[str, Sequence[float]]]) -> dict[str, float | int]:
    totals = [sum(values) for _, values in months]
    return streak_stats(totals)


__all__ = ["monthly_streak_stats", "monthly_values", "run_lengths", "streak_stats"]
