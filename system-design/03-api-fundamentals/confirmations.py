"""Offline API state model, not an HTTP server. Uses a disposable SQLite database."""
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory


def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS operations (
            id INTEGER PRIMARY KEY,
            tenant TEXT NOT NULL, token TEXT NOT NULL,
            delivery TEXT NOT NULL, proof_version TEXT NOT NULL,
            state TEXT NOT NULL CHECK (state IN ('pending','confirmed','rejected')),
            UNIQUE (tenant, token)
        );
        CREATE TABLE IF NOT EXISTS confirmations (
            tenant TEXT NOT NULL, delivery TEXT NOT NULL, operation INTEGER UNIQUE,
            PRIMARY KEY (tenant, delivery)
        );
    """)
    return db


def submit(db, tenant, token, delivery, proof_version):
    """Assume an authenticated tenant and authorized, validated identifiers."""
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("""SELECT id,delivery,proof_version,state FROM operations
                            WHERE tenant=? AND token=?""", (tenant, token)).fetchone()
        if row:
            ident, old_delivery, old_version, state = row
            if (delivery, proof_version) != (old_delivery, old_version):
                response = (409, None, "key_conflict")
            else:
                response = (202 if state == "pending" else 200, ident, state)
        else:
            cursor = db.execute("""INSERT INTO operations
                (tenant,token,delivery,proof_version,state) VALUES (?,?,?,?,'pending')""",
                (tenant, token, delivery, proof_version))
            response = (202, cursor.lastrowid, "pending")
        db.commit()
        return response
    except Exception:
        db.rollback()
        raise


def complete(db, ident, proof_valid):
    """Internal worker. proof_valid is the final result for the bound immutable version."""
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("SELECT tenant, delivery, state FROM operations WHERE id=?",
                         (ident,)).fetchone()
        if row is None:
            raise LookupError(ident)
        tenant, delivery, state = row
        if state == "pending":
            state = "rejected"
            if proof_valid:
                inserted = db.execute("""INSERT INTO confirmations VALUES (?,?,?)
                    ON CONFLICT(tenant,delivery) DO NOTHING""", (tenant, delivery, ident))
                if inserted.rowcount == 1:
                    state = "confirmed"
            db.execute("UPDATE operations SET state=? WHERE id=?", (state, ident))
        db.commit()
        return state
    except Exception:
        db.rollback()
        raise


def status(db, tenant, ident):
    row = db.execute("SELECT state FROM operations WHERE tenant=? AND id=?",
                     (tenant, ident)).fetchone()
    return (200, row[0]) if row else (404, None)


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        path = Path(directory) / "example.db"
        db = connect(path)
        args = ("retailer", "k7", "d42", "photo-v3")
        first = submit(db, *args)
        print("Response lost after commit", first)
        db.close()
        db = connect(path)
        print("Replay after reopen", submit(db, *args))
        print("Changed input", submit(db, "retailer", "k7", "d42", "photo-v4"))
        print("Worker", complete(db, first[1], True))
        print("Worker replay", complete(db, first[1], True))
        print("Terminal replay", submit(db, *args))
        second = submit(db, "retailer", "k8", "d42", "photo-v3")
        print("Different key, same delivery", complete(db, second[1], True))
        print("Other tenant reads operation", status(db, "other", first[1]))
        print("Confirmations", db.execute("SELECT count(*) FROM confirmations").fetchone()[0])
        db.close()
