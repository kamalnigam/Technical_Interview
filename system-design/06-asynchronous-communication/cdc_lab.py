"""SQLite projection with a simulated ordered change feed. Standard library only."""
import sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path


class MissingHistory(Exception):
    pass


def apply(db, position, changes, interrupt=False):
    # The fixture numbers complete transactions consecutively on one stream.
    # Real PostgreSQL WAL positions are not consecutive integers.
    with db:
        db.execute("BEGIN IMMEDIATE")
        current = db.execute("SELECT position FROM checkpoint").fetchone()[0]
        if position <= current:
            return "replay"
        if position != current + 1:
            raise MissingHistory((current, position))
        for key, state in changes:
            if state is None:
                db.execute("DELETE FROM summary WHERE id=?", (key,))
            else:
                db.execute("INSERT OR REPLACE INTO summary VALUES (?,?)", (key, state))
            if interrupt:
                raise InterruptedError("stop before transaction boundary")
        db.execute("UPDATE checkpoint SET position=?", (position,))
    return "committed"


def snapshot(db):
    return (db.execute("SELECT position FROM checkpoint").fetchone()[0],
            dict(db.execute("SELECT id,state FROM summary")))


def run(path):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE summary(id TEXT PRIMARY KEY, state TEXT NOT NULL);
        CREATE TABLE checkpoint(position INTEGER NOT NULL);
        BEGIN;
        INSERT INTO summary VALUES ('A','draft'), ('B','draft');
        INSERT INTO checkpoint VALUES (100);
        COMMIT;
    """)
    initial = snapshot(db)
    tx = [("A", "approved"), ("C", "pending")]
    try:
        apply(db, 101, tx, interrupt=True)
    except InterruptedError:
        pass
    assert snapshot(db) == initial
    print("Interrupted after first row, recovered", initial)
    assert apply(db, 101, tx) == "committed"
    db.close()  # durable sink commit, simulated upstream acknowledgment lost
    db = sqlite3.connect(path)
    assert apply(db, 101, tx) == "replay"
    assert snapshot(db) == (101, {"A": "approved", "B": "draft", "C": "pending"})
    print("Replay skipped after reopen", snapshot(db))
    try:
        apply(db, 103, [("C", "settled")])
    except MissingHistory:
        print("Stopped before 103 because 102 is missing")
    else:
        raise AssertionError("gap should block progress")
    assert snapshot(db)[0] == 101
    apply(db, 102, [("B", None)])
    apply(db, 103, [("C", "settled")])
    assert apply(db, 101, tx) == "replay"
    assert snapshot(db) == (103, {"A": "approved", "C": "settled"})
    print("After delete, catch-up and late replay", snapshot(db))
    db.close()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    with TemporaryDirectory() as root:
        run(Path(root) / "projection.db")
