"""Initial schema bootstrap. Subsequent schema changes require a numbered revision."""

from sqlalchemy import Column, Integer, MetaData, Table, insert, inspect, select, text

from backend.shared.persistence import models  # noqa: F401
from backend.shared.persistence.database import Base, configure
from backend.shared.persistence.models import (
    AppConfig,
    runtime,  # noqa: F401
)

version_metadata = MetaData()
versions = Table("schema_versions", version_metadata, Column("version", Integer, primary_key=True))


def migrate(url=None):
    engine = configure(url)
    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(108006)"))
        version_metadata.create_all(connection)
        revision = connection.execute(select(versions.c.version)).scalar()
        if revision not in (None, 1):
            raise RuntimeError("Unsupported schema version; refusing automatic modification")
        Base.metadata.create_all(connection)
        columns = {column["name"] for column in inspect(connection).get_columns("config")}
        additions = {
            "trading_mode": "VARCHAR(16) NOT NULL DEFAULT 'live'",
            "trading_provider": "VARCHAR(16) NOT NULL DEFAULT 'mt5'",
            "trading_enabled": "BOOLEAN NOT NULL DEFAULT FALSE",
            "mt5_trading_enabled": "BOOLEAN NOT NULL DEFAULT TRUE",
            "delta_trading_enabled": "BOOLEAN NOT NULL DEFAULT FALSE",
            "allow_live_trading": "BOOLEAN NOT NULL DEFAULT FALSE",
            "risk_per_trade": "DOUBLE PRECISION NOT NULL DEFAULT 0.01",
            "max_positions": "INTEGER NOT NULL DEFAULT 5",
            "max_drawdown_percent": "DOUBLE PRECISION NOT NULL DEFAULT 10.0",
        }
        for name, definition in additions.items():
            if name not in columns:
                connection.execute(text(f"ALTER TABLE config ADD COLUMN {name} {definition}"))
        connection.execute(
            text("UPDATE config SET trading_mode = 'live' WHERE trading_mode = 'paper'")
        )
        existing = connection.execute(select(AppConfig.id).where(AppConfig.id == 1)).scalar()
        if existing is None:
            connection.execute(
                insert(AppConfig).values(
                    id=1,
                    is_running=False,
                    lot_size=0.01,
                    daily_loss_limit=50.0,
                )
            )
        if revision is None:
            connection.execute(versions.insert().values(version=1))


if __name__ == "__main__":
    migrate()
    from backend.api.bootstrap import bootstrap_from_env

    bootstrap_from_env()
