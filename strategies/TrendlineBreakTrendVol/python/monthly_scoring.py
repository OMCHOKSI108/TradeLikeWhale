"""Scoring and row formatting for monthly walk-forward studies."""

TARGETS = {"positive_months_pct": 75.0, "worst_month_pct": -8.0, "profit_factor": 1.35}


def gates(metrics: dict) -> dict:
    return {
        "positive_months": metrics["positive_months_pct"] >= TARGETS["positive_months_pct"],
        "worst_month": metrics["worst_month_pct"] >= TARGETS["worst_month_pct"],
        "profit_factor": metrics["profit_factor"] >= TARGETS["profit_factor"],
    }


def score(metrics: dict) -> tuple:
    checks = gates(metrics)
    return (
        round(metrics["positive_months_pct"], 2),
        sum(checks.values()),
        round(metrics["worst_month_pct"], 2),
        round(metrics["profit_factor"], 3),
        round(metrics["max_drawdown_pct"], 2),
        round(metrics["calmar_monthly"], 3),
    )


def row(tf, rr, mgmt, htf, confirm, metrics) -> dict:
    return {
        "timeframe": tf, "rr": rr, "management": mgmt, "htf_minutes": htf, "confirm": confirm,
        "positive_months_pct": metrics["positive_months_pct"],
        "worst_month_pct": metrics["worst_month_pct"], "profit_factor": metrics["profit_factor"],
        "max_drawdown_pct": metrics["max_drawdown_pct"], "total_return_pct": metrics["total_return_pct"],
        "win_rate": metrics["win_rate"], "total_trades": metrics["total_trades"],
        "skipped": metrics["skipped"], "calmar_monthly": metrics["calmar_monthly"],
        "sortino": metrics["sortino"], "gates": gates(metrics), "score": score(metrics),
        "monthly": metrics["monthly"],
    }
