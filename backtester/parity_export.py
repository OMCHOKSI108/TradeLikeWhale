"""Local MT5 export format adapters."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def load_html_trade_export(source: Path) -> list[dict[str, Any]]:
    tables = pd.read_html(source)
    for table in tables:
        columns = {
            str(column).strip().lower().replace("&", "and"): column for column in table.columns
        }

        def pick(*names: str, _columns=columns):
            for name in names:
                if name in _columns:
                    return _columns[name]
            return None

        side = pick("side", "type", "direction")
        entry_time = pick("entry time", "open time", "open")
        entry_price = pick("entry price", "open price", "price")
        exit_time = pick("exit time", "close time", "close")
        exit_price = pick("exit price", "close price", "price.1")
        net_pnl = pick("net pnl", "net pandl", "net profit", "profit", "pnl", "profit and loss")
        if not all((side, entry_time, entry_price)):
            continue
        trades = []
        for _, row in table.iterrows():
            direction = str(row[side]).strip().upper()
            if direction not in {"BUY", "SELL"}:
                continue
            trade = {
                "side": direction,
                "entry_time": row[entry_time],
                "entry_price": row[entry_price],
            }
            if exit_time is not None:
                trade["exit_time"] = row[exit_time]
            if exit_price is not None:
                trade["exit_price"] = row[exit_price]
            if net_pnl is not None:
                trade["net_pnl"] = row[net_pnl]
            trades.append(
                {
                    key: value.item() if hasattr(value, "item") else value
                    for key, value in trade.items()
                }
            )
        if trades:
            return trades
    raise ValueError("MT5 HTML report has no recognizable trade table")
