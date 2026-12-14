import json

from backend.shared.persistence.database import SessionLocal, init_db
from backend.shared.persistence.models import AppConfig
from backend.shared.persistence.repositories.config import UserConfig


def save_config(new_conf: UserConfig):
    init_db()
    db = SessionLocal()
    try:
        config = db.query(AppConfig).filter(AppConfig.id == 1).first()
        if not config:
            config = AppConfig(id=1)
            db.add(config)
        config.daily_loss_limit = new_conf.daily_loss_limit
        config.symbols_enabled_str = ",".join(new_conf.symbols_enabled)
        config.strategy_params_str = json.dumps(new_conf.strategy_params)
        config.is_running = new_conf.is_running
        config.daily_sl_enabled = new_conf.daily_sl_enabled
        config.lot_size = new_conf.lot_size
        config.active_strategy_name = new_conf.active_strategy_name
        config.trading_mode = new_conf.trading_mode
        config.trading_provider = new_conf.trading_provider
        config.trading_enabled = new_conf.trading_enabled
        config.mt5_trading_enabled = new_conf.mt5_trading_enabled
        config.delta_trading_enabled = new_conf.delta_trading_enabled
        config.allow_live_trading = new_conf.allow_live_trading
        config.risk_per_trade = new_conf.risk_per_trade
        config.max_positions = new_conf.max_positions
        config.max_drawdown_percent = new_conf.max_drawdown_percent
        db.commit()
    finally:
        db.close()
