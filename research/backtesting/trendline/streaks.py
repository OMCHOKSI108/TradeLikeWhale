"""Consecutive winning/losing trade streak helpers."""


def _is_hit(trade, losing: bool) -> bool:
    return trade.net_pnl < 0 if losing else trade.net_pnl > 0


def longest(trades, losing: bool):
    best: list = []
    current: list = []
    for trade in trades:
        if _is_hit(trade, losing):
            current.append(trade)
        else:
            if len(current) > len(best):
                best = current
            current = []
    if len(current) > len(best):
        best = current
    return best


def top(trades, losing: bool, limit: int = 5):
    streaks, current = [], []
    for trade in trades:
        if _is_hit(trade, losing):
            current.append(trade)
        else:
            if current:
                streaks.append(current)
            current = []
    if current:
        streaks.append(current)
    streaks.sort(key=len, reverse=True)
    return [
        {
            "trades": len(streak),
            "start": streak[0].exit_time,
            "end": streak[-1].exit_time,
            "net_pnl": round(sum(t.net_pnl for t in streak), 6),
        }
        for streak in streaks[:limit]
    ]
