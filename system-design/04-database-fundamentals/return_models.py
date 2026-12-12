"""Offline comparison of a relational transaction and a conditional item model.
The dictionary is a specification, not a distributed database emulator.
"""
import sqlite3
from threading import Lock


class Item:
    def __init__(self, purchased):
        self.remaining = purchased
        self.decisions = {}
        self.lock = Lock()

    def claim(self, key, qty):
        if type(qty) is not int or qty <= 0:
            raise ValueError("Positive integer quantity required")
        with self.lock:  # model one atomic read/modify/write on one order line
            if key in self.decisions:
                old, outcome = self.decisions[key]
                if old != qty:
                    raise ValueError("Changed intent")
                return outcome
            accepted = self.remaining >= qty
            if accepted:
                self.remaining -= qty
            self.decisions[key] = (qty, accepted)
            return accepted


def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS line(
            id INTEGER PRIMARY KEY, remaining INTEGER NOT NULL CHECK(remaining >= 0)
        );
        INSERT OR IGNORE INTO line VALUES(1, 3);
        CREATE TABLE IF NOT EXISTS decisions(
            token TEXT PRIMARY KEY, qty INTEGER NOT NULL CHECK(qty > 0),
            accepted INTEGER NOT NULL CHECK(accepted IN (0,1))
        );
    """)
    return db


def claim_sql(db, key, qty):
    if type(qty) is not int or qty <= 0:
        raise ValueError("Positive integer quantity required")
    db.execute("BEGIN IMMEDIATE")
    try:
        prior = db.execute("SELECT qty,accepted FROM decisions WHERE token=?", (key,)).fetchone()
        if prior:
            if prior[0] != qty:
                raise ValueError("Changed intent")
            accepted = bool(prior[1])
        else:
            changed = db.execute("""UPDATE line SET remaining=remaining-?
                WHERE id=1 AND remaining>=?""", (qty, qty))
            accepted = changed.rowcount == 1
            db.execute("INSERT INTO decisions VALUES(?,?,?)", (key, qty, accepted))
        db.commit()
        return accepted
    except Exception:
        db.rollback()
        raise


def project(events):
    """Events carry complete state. A later version supersedes earlier snapshots."""
    version, remaining = 0, 3
    for incoming, value in events:
        if incoming > version:
            version, remaining = incoming, value
        elif incoming == version and remaining != value:
            raise ValueError("Conflicting snapshot")
    return version, remaining


if __name__ == "__main__":
    db = connect(":memory:")
    item = Item(3)
    for key, qty in [("mobile", 2), ("agent", 2), ("mobile", 2), ("later", 1)]:
        outcome = claim_sql(db, key, qty)
        assert outcome == item.claim(key, qty)
        balance = db.execute("SELECT remaining FROM line").fetchone()[0]
        assert balance == item.remaining
        print(key, qty, "accepted", outcome, "remaining", balance)
    print("Projection after reorder and replay", project([(2, 0), (1, 1), (2, 0)]))
    db.close()
