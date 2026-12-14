from sqlalchemy import (
    Boolean,
    Float,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.shared.persistence.database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AppConfig(Base):
    __tablename__ = "config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    is_running: Mapped[bool] = mapped_column(Boolean, default=False)
    daily_loss_limit: Mapped[float] = mapped_column(Float, default=50.0)
    daily_sl_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    lot_size: Mapped[float] = mapped_column(Float, default=0.01)
    active_strategy_name: Mapped[str | None] = mapped_column(String, default="Technical_Ensemble")
    symbols_enabled_str: Mapped[str] = mapped_column(
        String, default="EURUSD,GBPUSD,USDJPY,BTCUSD#,ETHUSD#"
    )
    strategy_params_str: Mapped[str] = mapped_column(String, default="{}")
    trading_mode: Mapped[str] = mapped_column(String, default="live")
    trading_provider: Mapped[str] = mapped_column(String, default="mt5")
    trading_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mt5_trading_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    delta_trading_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_live_trading: Mapped[bool] = mapped_column(Boolean, default=False)
    risk_per_trade: Mapped[float] = mapped_column(Float, default=0.01)
    max_positions: Mapped[int] = mapped_column(Integer, default=5)
    max_drawdown_percent: Mapped[float] = mapped_column(Float, default=10.0)
