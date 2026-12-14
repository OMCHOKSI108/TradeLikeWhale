"""Validated process configuration; importing this module performs no I/O."""

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal, cast


def boolean(env: Mapping[str, str], key: str, default: bool = False) -> bool:
    value = env.get(key, str(default)).lower()
    if value not in {"true", "false", "1", "0", "yes", "no"}:
        raise ValueError(f"{key} must be a boolean")
    return value in {"true", "1", "yes"}


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str = "development"
    trading_mode: Literal["paper", "live"] = "paper"
    trading_enabled: bool = False
    mt5_trading_enabled: bool = True
    delta_trading_enabled: bool = False
    allow_live_trading: bool = False
    risk_per_trade: float = 0.01
    max_positions: int = 5
    max_drawdown: float = 0.10
    mt5_account_id: str = ""
    jwt_secret: str = field(default="", repr=False)
    database_url: str = field(default="", repr=False)
    redis_url: str = field(default="redis://localhost:6379/0", repr=False)
    mt5_gateway_url: str = ""
    mt5_gateway_token: str = field(default="", repr=False)
    trading_provider: Literal["mt5", "delta"] = "mt5"
    delta_api_url: str = "https://api.india.delta.exchange"
    delta_api_key: str = field(default="", repr=False)
    delta_api_secret: str = field(default="", repr=False)
    delta_account_id: str = ""

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        values = os.environ if env is None else env
        mode = values.get("TRADING_MODE", "paper")
        if mode not in {"paper", "live"}:
            raise ValueError("TRADING_MODE must be paper or live")
        provider = values.get("TRADING_PROVIDER", "mt5").lower()
        if provider not in {"mt5", "delta"}:
            raise ValueError("TRADING_PROVIDER must be mt5 or delta")
        risk = float(values.get("RISK_PER_TRADE", "0.01"))
        if not math.isfinite(risk) or not 0 < risk <= 1:
            raise ValueError("RISK_PER_TRADE must be finite and in (0, 1]")
        positions = int(values.get("MAX_POSITIONS", "5"))
        drawdown = float(values.get("MAX_DRAWDOWN_PERCENT", "10")) / 100
        if not 1 <= positions <= 100:
            raise ValueError("MAX_POSITIONS must be between 1 and 100")
        if not math.isfinite(drawdown) or not 0 < drawdown <= 1:
            raise ValueError("MAX_DRAWDOWN_PERCENT must be finite and in (0, 100]")
        environment = values.get("ENVIRONMENT", "development").lower()
        secret = values.get("JWT_SECRET", "")
        if environment in {"production", "prod"} and len(secret) < 32:
            raise ValueError("JWT_SECRET must contain at least 32 characters in production")
        return cls(
            environment=environment,
            trading_mode=cast(Literal["paper", "live"], mode),
            trading_enabled=boolean(values, "TRADING_ENABLED"),
            mt5_trading_enabled=boolean(values, "MT5_TRADING_ENABLED", True),
            delta_trading_enabled=boolean(values, "DELTA_TRADING_ENABLED", False),
            allow_live_trading=boolean(values, "ALLOW_LIVE_TRADING"),
            risk_per_trade=risk,
            max_positions=positions,
            max_drawdown=drawdown,
            mt5_account_id=values.get("MT5_ACCOUNT_ID", ""),
            jwt_secret=secret,
            database_url=values.get("DATABASE_URL", ""),
            redis_url=values.get("REDIS_URL", "redis://localhost:6379/0"),
            mt5_gateway_url=values.get("MT5_GATEWAY_URL", ""),
            mt5_gateway_token=values.get("MT5_GATEWAY_TOKEN", ""),
            trading_provider=cast(Literal["mt5", "delta"], provider),
            delta_api_url=values.get("DELTA_API_URL", "https://api.india.delta.exchange"),
            delta_api_key=values.get("DELTA_API_KEY", ""),
            delta_api_secret=values.get("DELTA_API_SECRET", ""),
            delta_account_id=values.get("DELTA_ACCOUNT_ID", ""),
        )
