import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager


@contextmanager
def database():
    with sqlite3.connect(os.getenv("MT5_JOURNAL", "mt5-gateway.sqlite3")) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute(
            "CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, signature TEXT NOT NULL, "
            "tag TEXT NOT NULL UNIQUE, status TEXT NOT NULL, ticket TEXT)"
        )
        yield db


def reserve(payload):
    identifier = payload["request_id"]
    signature = json.dumps(payload, sort_keys=True)
    tag = "whale:" + hashlib.sha256(identifier.encode()).hexdigest()[:20]
    with database() as db:
        row = db.execute(
            "SELECT signature,status,ticket FROM requests WHERE id=?", (identifier,)
        ).fetchone()
        if row:
            if row[0] != signature:
                raise ValueError("Request ID describes another order")
            return tag, {"request_id": identifier, "status": row[1], "broker_order_id": row[2]}
        db.execute(
            "INSERT INTO requests VALUES (?,?,?,?,?)", (identifier, signature, tag, "unknown", None)
        )
    return tag, None


def finish(identifier, status, ticket=None):
    with database() as db:
        db.execute("UPDATE requests SET status=?,ticket=? WHERE id=?", (status, ticket, identifier))
    return {"request_id": identifier, "status": status, "broker_order_id": ticket}
