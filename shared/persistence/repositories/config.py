import json
import os
from typing import Any

from pydantic import BaseModel

from shared.persistence.database import SessionLocal, init_db
from shared.persistence.models import AppConfig


class UserConfig(BaseModel):
    daily_loss_limit: float
    symbols_enabled: list[str]
    strategy_params: dict[str, Any]
    is_running: bool
    daily_sl_enabled: bool = True
    lot_size: float = 0.01
    active_strategy_name: str | None = None


def load_config() -> UserConfig:
    init_db()
    db = SessionLocal()
    try:
        config = db.query(AppConfig).filter(AppConfig.id == 1).first()
        if not config:
            config = AppConfig(
                id=1,
                lot_size=float(os.getenv("DEFAULT_LOT_SIZE", "0.01")),
                daily_loss_limit=float(os.getenv("DAILY_LOSS_LIMIT", "50")),
            )
            db.add(config)
            db.commit()
            db.refresh(config)
        try:
            strat_params = json.loads(config.strategy_params_str)
        except (ValueError, TypeError):
            strat_params = {}
        return UserConfig(
            daily_loss_limit=config.daily_loss_limit,
            symbols_enabled=config.symbols_enabled_str.split(",")
            if config.symbols_enabled_str
            else [],
            strategy_params=strat_params,
            is_running=config.is_running,
            daily_sl_enabled=config.daily_sl_enabled,
            lot_size=config.lot_size,
            active_strategy_name=config.active_strategy_name,
        )
    finally:
        db.close()
