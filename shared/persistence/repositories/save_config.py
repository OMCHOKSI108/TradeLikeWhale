import json

from shared.persistence.database import SessionLocal, init_db
from shared.persistence.models import AppConfig
from shared.persistence.repositories.config import UserConfig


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
        db.commit()
    finally:
        db.close()
