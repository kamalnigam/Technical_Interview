"""SQLite receipts with a simulated broker. Python standard library only."""
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory


def consume(db, subscriber, event, stop_before_commit=False):
    event_id, order_id, version, state = event
    with db:
        inserted = db.execute("INSERT OR IGNORE INTO inbox VALUES (?, ?)",
                              (subscriber, event_id)).rowcount
        if not inserted:
            return "duplicate"
        if subscriber == "dashboard":
            # Full snapshots. A later version subsumes an earlier snapshot.
            db.execute("""INSERT INTO summary VALUES (?, ?, ?)
                          ON CONFLICT(order_id) DO UPDATE SET
                          version=excluded.version, state=excluded.state
                          WHERE excluded.version > summary.version""",
                       (order_id, version, state))
        elif subscriber == "audit":
            db.execute("INSERT INTO audit VALUES (?, ?, ?, ?)", event)
        else:
            raise ValueError("unknown subscription")
        if stop_before_commit:
            raise RuntimeError("simulated crash before commit")
    return "committed"  # broker acknowledgment is a separate step


def run(path):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE inbox(subscriber TEXT, event_id TEXT,
                           PRIMARY KEY(subscriber, event_id));
        CREATE TABLE summary(order_id TEXT PRIMARY KEY, version INTEGER, state TEXT);
        CREATE TABLE audit(event_id TEXT PRIMARY KEY, order_id TEXT,
                           version INTEGER, state TEXT);
    """)
    approved = ("e42", "order-1", 42, "approved")
    draft = ("e41", "order-1", 41, "draft")
    try:
        consume(db, "dashboard", approved, stop_before_commit=True)
    except RuntimeError:
        pass
    assert db.execute("SELECT count(*) FROM inbox").fetchone() == (0,)
    assert db.execute("SELECT count(*) FROM summary").fetchone() == (0,)
    print("Before commit: receipt and change rolled back")

    assert consume(db, "dashboard", approved) == "committed"
    db.close()  # model loss of process after commit and before ACK
    db = sqlite3.connect(path)
    assert consume(db, "dashboard", approved) == "duplicate"
    assert consume(db, "audit", approved) == "committed"
    print("After reopen: dashboard duplicate, audit accepted the same event")
    for subscriber in ("dashboard", "audit"):
        assert consume(db, subscriber, draft) == "committed"
    assert consume(db, "audit", draft) == "duplicate"
    assert db.execute("SELECT version,state FROM summary").fetchall() == [(42, "approved")]
    assert db.execute("SELECT version FROM audit ORDER BY version").fetchall() == [(41,), (42,)]
    assert db.execute("SELECT count(*) FROM inbox").fetchone() == (4,)
    print("Late draft: dashboard still approved at 42, audit has both versions")
    db.close()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    with TemporaryDirectory() as directory:
        run(Path(directory) / "events.db")
