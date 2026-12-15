"""Python 3.9+. Logical store seconds and serialized SQLite transactions."""
import sqlite3


def setup():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE runs(slot TEXT PRIMARY KEY, state TEXT, gen INT,
                          expiry INT, artifact TEXT);
        CREATE TABLE outbox(slot TEXT PRIMARY KEY, artifact TEXT);
    """)
    with db:
        for _ in range(2):
            db.execute("INSERT OR IGNORE INTO runs VALUES ('midnight','ready',6,0,NULL)")
    assert db.execute("SELECT count(*) FROM runs").fetchone() == (1,)
    return db


def claim(db, now):
    with db:
        changed = db.execute("""UPDATE runs SET state='running', gen=gen+1, expiry=?
            WHERE state='ready' OR (state='running' AND expiry<=?)""", (now+60, now))
        if changed.rowcount:
            return db.execute("SELECT gen FROM runs").fetchone()[0]


def finish(db, gen, now, crash=False):
    with db:
        changed = db.execute("""UPDATE runs SET state='published', artifact=?
            WHERE gen=? AND state='running' AND expiry>?""", (f"file-{gen}", gen, now))
        if not changed.rowcount:
            return False
        if crash:
            raise RuntimeError("before outbox")
        db.execute("INSERT INTO outbox SELECT slot, artifact FROM runs")
        return True


def cancel(db):
    with db:
        return db.execute("""UPDATE runs SET state='cancelled', gen=gen+1
            WHERE state IN ('running','ready')""").rowcount


if __name__ == "__main__":
    db = setup()
    a = claim(db, 0)
    assert a == 7 and claim(db, 59) is None and not finish(db, a, 60)
    b = claim(db, 61)
    assert b == 8 and not finish(db, a, 64)
    try:
        finish(db, b, 70, crash=True)
    except RuntimeError:
        pass
    assert db.execute("SELECT state FROM runs").fetchone() == ("running",)
    assert finish(db, b, 72)
    assert not finish(db, b, 73) and not cancel(db)
    assert db.execute("SELECT * FROM outbox").fetchall() == [("midnight", "file-8")]
    print("Duplicate planning, expiry, takeover, rollback and lost reply passed")
    db = setup()
    a = claim(db, 0)
    b = claim(db, 61)
    assert cancel(db) and not finish(db, a, 64) and not finish(db, b, 72)
    assert db.execute("SELECT * FROM outbox").fetchall() == []
    print("Cancellation before publication left no visible report")
