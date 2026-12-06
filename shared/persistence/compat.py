"""Shared repository exports for preserved history and notification handlers."""

from shared.persistence.database import SessionLocal, get_db, init_db
from shared.persistence.models import (
    AppConfig,
    Notification,
    PerformanceMetric,
    Trade,
    TradeHistory,
    User,
)
from shared.persistence.repositories.config import UserConfig, load_config
from shared.persistence.repositories.recent import get_recent_trades_db
from shared.persistence.repositories.save_config import save_config
from shared.persistence.repositories.trades import sync_trade_db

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
