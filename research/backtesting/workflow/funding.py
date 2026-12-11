"""Funding/swap accrual for simulated positions."""

from datetime import UTC, datetime

from backtester.models import Position


def accrue(position: Position, time: str, rate: float) -> float:
    """Charge completed UTC days since the last funding checkpoint."""
    if rate == 0.0 or not position.funding_last_time:
        position.funding_last_time = time
        return 0.0
    previous = datetime.fromisoformat(position.funding_last_time.replace("Z", "+00:00"))
    current = datetime.fromisoformat(time.replace("Z", "+00:00"))
    previous = previous.astimezone(UTC)
    current = current.astimezone(UTC)
    days = max(0, int((current - previous).total_seconds() // 86400))
    if days == 0:
        return 0.0
    cost = rate * position.volume * days
    position.funding_cost += cost
    position.funding_last_time = current.isoformat()
    return cost
