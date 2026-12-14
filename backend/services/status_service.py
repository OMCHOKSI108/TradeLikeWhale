"""Read-only worker status, risk, and position-sizing application logic."""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from backend.shared.persistence.repositories.config import UserConfig


class StatusService:
    def __init__(
        self,
        *,
        read_state: Callable[[str, dict[str, Any]], dict[str, Any]],
        recent_trades: Callable[[int], list[dict[str, Any]]],
        load_config: Callable[[], UserConfig],
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._read_state = read_state
        self._recent_trades = recent_trades
        self._load_config = load_config
        self._now = now

    def stats(self) -> dict[str, Any]:
        snapshot = self._read_state("worker", {})
        stamp = snapshot.get("updated_at")
        stale = self._is_stale(stamp)
        return {
            "balance": 0,
            "equity": 0,
            "daily_pnl": 0,
            "active_trades": 0,
            "open_positions": [],
            "last_error": None,
            **snapshot,
            "running": bool(snapshot.get("running")) and not stale,
            "stale": stale,
            "history": self._recent_trades(50),
        }

    def connection(self, source: str) -> dict[str, Any]:
        snapshot = self._read_state("worker", {})
        stamp = snapshot.get("updated_at")
        stale = self._is_stale(stamp)
        connected = (
            not stale
            and snapshot.get("provider") == source
            and snapshot.get("broker_connected") is True
        )
        return {
            "source": source,
            "status": "connected" if connected else "disconnected",
            "error": None if connected else "Worker snapshot is stale or belongs to another broker",
            "updated_at": stamp,
        }

    def risk(self) -> dict[str, Any]:
        snapshot = self.stats()
        config = self._load_config()
        loss = abs(min(0, snapshot["daily_pnl"]))
        return {
            "daily_loss_limit": config.daily_loss_limit,
            "current_pnl": snapshot["daily_pnl"],
            "daily_loss": loss,
            "balance": snapshot["balance"],
            "equity": snapshot["equity"],
            "margin_level": snapshot.get("margin_level", 0),
            "risk_status": "limit_exceeded"
            if config.daily_sl_enabled and loss >= config.daily_loss_limit
            else "normal",
            "stale": snapshot["stale"],
            "max_drawdown": snapshot.get("drawdown", 0) * 100,
            "dashboard": {
                "daily_loss": loss,
                "daily_loss_limit": config.daily_loss_limit,
                "total_open_positions": snapshot["active_trades"],
                "total_margin_used": snapshot.get("margin", 0),
                "account_balance": snapshot["balance"],
                "account_equity": snapshot["equity"],
                "risk_level": "critical" if loss >= config.daily_loss_limit else "low",
            },
        }

    def position_size(self, symbol: str, risk_percent: float, sl_distance: float) -> dict[str, Any]:
        snapshot = self.stats()
        metadata = snapshot.get("symbol_metadata", {}).get(symbol)
        if not metadata or snapshot["stale"]:
            raise ValueError("Fresh broker symbol metadata is required")
        risk_amount = snapshot["equity"] * risk_percent / 100
        per_lot = sl_distance / metadata["tick_size"] * metadata["tick_value"]
        step = metadata["volume_step"]
        volume = min(metadata["volume_max"], int(risk_amount / per_lot / step) * step)
        return {
            "lot_size": volume if volume >= metadata["volume_min"] else 0,
            "risk_amount": risk_amount,
            "risk_percent": risk_percent,
        }

    def _is_stale(self, stamp: Any) -> bool:
        if not stamp:
            return True
        return (self._now() - datetime.fromisoformat(stamp)).total_seconds() > 15
