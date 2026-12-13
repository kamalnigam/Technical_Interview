"""Two SQLite sessions, one guarded record, scripted authority time in seconds."""
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory


def change(db, sql, params):
    with db:
        return db.execute(sql, params).rowcount == 1


def claim(db, owner, now):
    return change(db, """UPDATE job SET owner=?, epoch=epoch+1, expires=?
                         WHERE id=1 AND (owner IS NULL OR expires<=?)""",
                  (owner, now + 10, now))


def publish(db, owner, epoch, expected, state, now):
    return change(db, """UPDATE job SET state=?, revision=revision+1
                         WHERE id=1 AND owner=? AND epoch=? AND revision=?
                         AND expires>?""", (state, owner, epoch, expected, now))


def release(db, owner, epoch):
    return change(db, "UPDATE job SET owner=NULL WHERE id=1 AND owner=? AND epoch=?",
                  (owner, epoch))


def exercise(path):
    a, b = sqlite3.connect(path), sqlite3.connect(path)
    a.executescript("""
        CREATE TABLE job(id INTEGER PRIMARY KEY, owner TEXT, epoch INTEGER,
                         expires INTEGER, revision INTEGER, state TEXT);
        INSERT INTO job VALUES (1,NULL,0,0,0,'pending');
    """)
    assert claim(a, "A", 0)
    assert not claim(b, "B", 9)
    assert not publish(a, "A", 1, 0, "retry", 10)
    assert claim(b, "B", 10)
    assert not release(a, "A", 1)
    assert not publish(a, "A", 1, 0, "retry", 11)
    print("At takeover: expired write, old release and stale write rejected")
    assert publish(b, "B", 2, 0, "settled", 12)
    assert not publish(b, "B", 2, 0, "retry", 13)
    assert not publish(a, "A", 1, 1, "retry", 14)
    assert release(b, "B", 2)
    assert claim(a, "A", 15)
    assert not release(a, "A", 1)  # same worker name, different grant
    row = a.execute("SELECT owner,epoch,revision,state FROM job").fetchone()
    assert row == ("A", 3, 1, "settled")
    print("After reacquisition:", row)
    # Unsafe comparison in a transaction rolled back after observation.
    a.execute("UPDATE job SET state='retry' WHERE id=1")
    assert a.execute("SELECT state FROM job").fetchone() == ("retry",)
    a.rollback()
    assert b.execute("SELECT state FROM job").fetchone() == ("settled",)
    print("Unguarded write overwrote settled, then rolled back for the lab")
    a.close()
    b.close()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    with TemporaryDirectory() as root:
        exercise(Path(root) / "jobs.db")
