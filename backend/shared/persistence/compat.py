"""Shared repository exports for preserved history and notification handlers."""

from backend.shared.persistence.database import SessionLocal, get_db, init_db
from backend.shared.persistence.models import (
    AppConfig,
    Notification,
    PerformanceMetric,
    Trade,
    TradeHistory,
    User,
)
from backend.shared.persistence.repositories.config import UserConfig, load_config
from backend.shared.persistence.repositories.recent import get_recent_trades_db
from backend.shared.persistence.repositories.save_config import save_config
from backend.shared.persistence.repositories.trades import sync_trade_db

__all__ = [
    "SessionLocal",
    "get_db",
    "init_db",
    "UserConfig",
    "load_config",
    "save_config",
    "get_recent_trades_db",
    "sync_trade_db",
    "Trade",
    "TradeHistory",
    "User",
    "AppConfig",
    "Notification",
    "PerformanceMetric",
]
