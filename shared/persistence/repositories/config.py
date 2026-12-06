import json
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
    trading_mode: str = "live"
    trading_enabled: bool = False
    allow_live_trading: bool = False
    risk_per_trade: float = 0.01
    max_positions: int = 5
    max_drawdown_percent: float = 10.0


def load_config() -> UserConfig:
    init_db()
    db = SessionLocal()
    try:
        config = db.query(AppConfig).filter(AppConfig.id == 1).first()
        if not config:
            config = AppConfig(
                id=1,
                lot_size=0.01,
                daily_loss_limit=50.0,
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
            trading_mode=config.trading_mode,
            trading_enabled=config.trading_enabled,
            allow_live_trading=config.allow_live_trading,
            risk_per_trade=config.risk_per_trade,
            max_positions=config.max_positions,
            max_drawdown_percent=config.max_drawdown_percent,
        )
    finally:
        db.close()
