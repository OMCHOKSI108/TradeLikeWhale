import json
from uuid import uuid4

from sqlalchemy.exc import IntegrityError

from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.models.runtime import Command


def enqueue(kind, payload, email, request_id=None):
    identifier = request_id or str(uuid4())
    if len(identifier) > 64:
        raise ValueError("Idempotency key exceeds 64 characters")
    signature = json.dumps(payload, sort_keys=True)
    with SessionLocal.begin() as db:
        row = db.get(Command, identifier)
        if row is None:
            try:
                with db.begin_nested():
                    row = Command(
                        id=identifier,
                        kind=kind,
                        payload=payload,
                        user_email=email,
                        priority=100 if kind == "emergency-stop" else 0,
                    )
                    db.add(row)
                    db.flush()
            except IntegrityError:
                row = db.get(Command, identifier)
        if row is None:
            raise RuntimeError("Command insertion did not complete")
        if (
            row.kind != kind
            or row.user_email != email
            or json.dumps(row.payload, sort_keys=True) != signature
        ):
            raise ValueError("Idempotency key already belongs to a different command")
    from backend.shared.messaging import notify

    notify(kind, identifier)
    return {"status": "queued", "command_id": identifier}


def claim(kinds):
    with SessionLocal.begin() as db:
        row = (
            db.query(Command)
            .filter(Command.status == "pending", Command.kind.in_(kinds))
            .order_by(Command.priority.desc(), Command.created_at)
            .with_for_update(skip_locked=True)
            .first()
        )
        if row is None:
            return None
        row.status = "processing"
        return {"id": row.id, "kind": row.kind, "payload": row.payload}


def finish(identifier, result, status="completed"):
    with SessionLocal.begin() as db:
        row = db.get(Command, identifier)
        if row is None:
            raise ValueError("Unknown command identifier")
        row.status = status
        row.result = result


def get_for_user(identifier, email):
    """Return a command only when it belongs to the requesting user."""
    with SessionLocal() as db:
        return (
            db.query(Command).filter(Command.id == identifier, Command.user_email == email).first()
        )
