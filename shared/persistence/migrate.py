"""Initial schema bootstrap. Subsequent schema changes require a numbered revision."""

from sqlalchemy import Column, Integer, MetaData, Table, insert, select, text

from shared.persistence import models  # noqa: F401
from shared.persistence.database import Base, configure
from shared.persistence.models import (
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
        existing = connection.execute(select(AppConfig.id).where(AppConfig.id == 1)).scalar()
        if existing is None:
            import os

            connection.execute(
                insert(AppConfig).values(
                    id=1,
                    is_running=False,
                    lot_size=float(os.getenv("DEFAULT_LOT_SIZE", "0.01")),
                    daily_loss_limit=float(os.getenv("DAILY_LOSS_LIMIT", "50")),
                )
            )
        if revision is None:
            connection.execute(versions.insert().values(version=1))


if __name__ == "__main__":
    migrate()
    from apps.api.bootstrap import bootstrap_from_env

    bootstrap_from_env()
