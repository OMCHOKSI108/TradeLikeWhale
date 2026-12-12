from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import Any


def execution_source(strategy: str | None) -> str:
    """Return the operator-facing provenance label for a completed trade."""
    if strategy == "frontend-manual":
        return "Manual"
    if strategy and not strategy.startswith(("whale:", "[")):
        return f"Bot ({strategy})"
    return "Bot"


class TradeHistoryService:
    def __init__(
        self,
        *,
        find_trades: Callable[..., tuple[int, Sequence[Any]]],
        parse_date: Callable[[str | None], Any] = lambda value: value,
    ) -> None:
        self._find_trades = find_trades
        self._parse_date = parse_date

    def list(
        self,
        *,
        page: int,
        per_page: int,
        symbol: str | None = None,
        trade_type: str | None = None,
        status: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        min_profit: float | None = None,
        max_profit: float | None = None,
    ) -> dict[str, Any]:
        filters = {
            "symbol": symbol,
            "trade_type": trade_type,
            "start_date": self._parse_date(start_date),
            "end_date": self._parse_date(end_date),
            "min_profit": min_profit,
            "max_profit": max_profit,
            "page": page,
            "per_page": per_page,
        }
        trades: Sequence[Any]
        if status and status.lower() not in {"all", "closed"}:
            total, trades = 0, []
        else:
            total, trades = self._find_trades(**filters)
        trades_data = []
        for trade in trades:
            duration_minutes = None
            if trade.open_time and trade.close_time:
                duration_minutes = max(
                    0, int((trade.close_time - trade.open_time).total_seconds() // 60)
                )
            trades_data.append(
                {
                    "id": trade.id,
                    "ticket": trade.ticket,
                    "symbol": trade.symbol,
                    "trade_type": (trade.type or "unknown").lower(),
                    "volume": trade.volume,
                    "open_price": trade.open_price,
                    "close_price": trade.close_price,
                    "sl": trade.sl,
                    "tp": trade.tp,
                    "profit": trade.profit,
                    "commission": trade.commission,
                    "swap": trade.swap,
                    "comment": trade.comment,
                    "strategy": trade.strategy,
                    "execution_source": execution_source(trade.strategy),
                    "open_time": trade.open_time.isoformat() if trade.open_time else None,
                    "close_time": trade.close_time.isoformat() if trade.close_time else None,
                    "duration": duration_minutes,
                    "status": "closed",
                }
            )
        return {
            "trades": trades_data,
            "pagination": {
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": math.ceil(total / per_page) if total else 0,
            },
            "filters": {
                "symbol": symbol,
                "trade_type": trade_type,
                "status": status,
                "start_date": start_date,
                "end_date": end_date,
                "min_profit": min_profit,
                "max_profit": max_profit,
            },
        }
