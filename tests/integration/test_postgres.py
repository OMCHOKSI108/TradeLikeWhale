import os

import pytest

from shared.persistence.commands import claim, enqueue
from shared.persistence.database import SessionLocal
from shared.persistence.migrate import migrate
from shared.persistence.models.runtime import Command


@pytest.mark.skipif(
    not os.getenv("TEST_POSTGRES_URL"), reason="Dedicated PostgreSQL CI service required"
)
def test_postgres_queue_skips_locked_rows_and_prioritizes_emergency_commands():
    migrate(os.environ["TEST_POSTGRES_URL"])
    enqueue("start", {}, "ci", "pg-start")
    enqueue("stop", {}, "ci", "pg-stop")
    with SessionLocal.begin() as locked:
        locked.query(Command).filter(Command.id == "pg-start").with_for_update().one()
        assert claim(["start", "stop"])["id"] == "pg-stop"
    enqueue("emergency-stop", {}, "ci", "pg-emergency")
    assert claim(["start", "emergency-stop"])["id"] == "pg-emergency"
