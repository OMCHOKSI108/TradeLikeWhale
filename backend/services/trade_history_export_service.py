from __future__ import annotations

import csv
import io
from collections.abc import Callable, Sequence
from typing import Any


class TradeHistoryExportService:
    def __init__(
        self,
        *,
        find_trades: Callable[..., tuple[int, Sequence[Any]]],
        parse_date: Callable[[str | None], Any] = lambda value: value,
    ) -> None:
        self._find_trades = find_trades
        self._parse_date = parse_date

    def export_csv(
        self,
        *,
        symbol: str | None = None,
        trade_type: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        min_profit: float | None = None,
        max_profit: float | None = None,
    ) -> str:
        _, trades = self._find_trades(
            symbol=symbol,
            trade_type=trade_type,
            start_date=self._parse_date(start_date),
            end_date=self._parse_date(end_date),
            min_profit=min_profit,
            max_profit=max_profit,
            page=1,
            per_page=None,
        )
        output = io.StringIO()
        fields = [
            "ticket",
            "symbol",
            "type",
            "volume",
            "open_price",
            "close_price",
            "sl",
            "tp",
            "open_time",
            "close_time",
            "profit",
            "commission",
            "swap",
            "strategy",
            "comment",
        ]
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for trade in trades:
            writer.writerow(
                {
                    "ticket": trade.ticket,
                    "symbol": trade.symbol,
                    "type": trade.type,
                    "volume": trade.volume,
                    "open_price": trade.open_price,
                    "close_price": trade.close_price,
                    "sl": trade.sl,
                    "tp": trade.tp,
                    "open_time": trade.open_time.isoformat() if trade.open_time else "",
                    "close_time": trade.close_time.isoformat() if trade.close_time else "",
                    "profit": trade.profit,
                    "commission": trade.commission,
                    "swap": trade.swap,
                    "strategy": trade.strategy,
                    "comment": trade.comment,
                }
            )
        return output.getvalue()
