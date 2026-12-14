from backend.shared.clock import utcnow
from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.models.runtime import RuntimeState


def read_state(key, default=None):
    with SessionLocal() as db:
        row = db.get(RuntimeState, key)
        return row.payload if row else default


def write_state(key, payload):
    with SessionLocal.begin() as db:
        row = db.get(RuntimeState, key)
        if row is None:
            row = RuntimeState(id=key)
            db.add(row)
        row.payload = payload
        row.updated_at = utcnow()
