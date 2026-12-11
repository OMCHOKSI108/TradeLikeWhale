"""Equity-curve drawdown and Sharpe helpers."""

import math
from collections import OrderedDict


def drawdown(curve):
    peak = -math.inf
    peak_time = None
    worst = 0.0
    worst_pct = 0.0
    worst_peak = None
    worst_trough = None
    series = []
    for point in curve:
        equity = point["equity"]
        if equity > peak:
            peak = equity
            peak_time = point["time"]
        dd = equity - peak
        dd_pct = 100.0 * dd / peak if peak > 0 else 0.0
        if dd < worst:
            worst, worst_pct = dd, dd_pct
            worst_peak, worst_trough = peak_time, point["time"]
        series.append(
            {"time": point["time"], "equity": equity, "drawdown": dd, "drawdown_pct": dd_pct}
        )
    return series, worst, worst_pct, worst_peak, worst_trough


def sharpe(curve, periods_per_year: float):
    daily = OrderedDict()
    for point in curve:
        daily[point["time"][:10]] = point["equity"]
    values = list(daily.values())
    if len(values) < 3:
        return 0.0
    returns = [values[i] / values[i - 1] - 1.0 for i in range(1, len(values)) if values[i - 1] > 0]
    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    var = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
    std = math.sqrt(var)
    if std == 0:
        return 0.0
    return mean / std * math.sqrt(periods_per_year)
