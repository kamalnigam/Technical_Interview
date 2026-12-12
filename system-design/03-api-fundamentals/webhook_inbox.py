"""Local webhook contract exercise. Illustrative format, no network calls."""
import hashlib
import hmac
import json
import secrets
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory


def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS inbox(
            source TEXT, event TEXT, body BLOB NOT NULL, done INTEGER DEFAULT 0,
            PRIMARY KEY(source,event));
        CREATE TABLE IF NOT EXISTS receipts(
            source TEXT, delivery TEXT, PRIMARY KEY(source,delivery));
    """)
    return db


def sign(key, timestamp, body):
    message = str(timestamp).encode("ascii") + b"." + body
    return hmac.new(key, message, hashlib.sha256).digest()


def receive(db, source, key, timestamp, body, signature, now):
    """source and key come from trusted endpoint configuration.
    The adapter has parsed timestamp (integer seconds) and signature (bytes).
    Retries must reuse the exact body, with a freshly signed timestamp.
    """
    if len(body) > 65536:
        return 413
    if abs(now - timestamp) > 300 or not hmac.compare_digest(
            sign(key, timestamp, body), signature):
        return 401
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, RecursionError):
        return 400
    if (not isinstance(data, dict) or data.get("type") != "delivery.confirmed"
            or not all(isinstance(data.get(k), str) and 0 < len(data[k]) <= 100
                       for k in ("id", "delivery"))):
        return 400
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("""INSERT INTO inbox(source,event,body) VALUES (?,?,?)
                      ON CONFLICT(source,event) DO NOTHING""", (source, data["id"], body))
        saved = db.execute("SELECT body FROM inbox WHERE source=? AND event=?",
                           (source, data["id"])).fetchone()[0]
        db.commit()
        return 204 if saved == body else 409
    except Exception:
        db.rollback()
        raise


def process(db, source, event, interrupt=False):
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("SELECT body,done FROM inbox WHERE source=? AND event=?",
                         (source, event)).fetchone()
        if row is None:
            raise LookupError(event)
        if not row[1]:
            delivery = json.loads(row[0])["delivery"]
            db.execute("""INSERT INTO receipts VALUES (?,?)
                          ON CONFLICT(source,delivery) DO NOTHING""", (source, delivery))
            if interrupt:
                raise RuntimeError("Simulated interruption before commit")
            db.execute("UPDATE inbox SET done=1 WHERE source=? AND event=?", (source, event))
        db.commit()
    except Exception:
        db.rollback()
        raise


if __name__ == "__main__":
    key = secrets.token_bytes(32)
    body = b'{"id":"e7","type":"delivery.confirmed","delivery":"d42"}'
    with TemporaryDirectory() as folder:
        path = Path(folder) / "example.db"
        db = connect(path)
        print("Lost reply", receive(db, "shop", key, 100, body, sign(key, 100, body), 100))
        db.close()
        db = connect(path)
        print("Retry", receive(db, "shop", key, 500, body, sign(key, 500, body), 500))
        try:
            process(db, "shop", "e7", interrupt=True)
        except RuntimeError as exc:
            print(exc)
        print("Receipts after rollback", db.execute("SELECT count(*) FROM receipts").fetchone()[0])
        process(db, "shop", "e7")
        process(db, "shop", "e7")
        print("Inbox and receipts", db.execute(
            "SELECT (SELECT count(*) FROM inbox), (SELECT count(*) FROM receipts)").fetchone())
        db.close()
