"""Python 3.9+. SQLite revision store and a retained client journal."""
import sqlite3
from itertools import product


def setup():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE versions(rev INTEGER PRIMARY KEY, body TEXT);
        INSERT INTO versions VALUES (40, 'base');
        CREATE TABLE receipts(id TEXT PRIMARY KEY, base INT, patch TEXT, rev INT);
        CREATE TABLE head(rev INT, epoch INT);
        INSERT INTO head VALUES (40, 1);
    """)
    return db


def save(db, batch, base, patch, cut, epoch=1):
    with db:
        receipt = db.execute("SELECT base, patch, rev FROM receipts WHERE id=?", (batch,)).fetchone()
        if receipt:
            if receipt[:2] != (base, patch):
                raise ValueError("Conflicting replay")
            return receipt[2]
        if db.execute("SELECT rev, epoch FROM head").fetchone() != (base, epoch):
            raise ValueError("Stale writer or base")
        db.execute("INSERT INTO versions SELECT ?, body || ? FROM versions WHERE rev=?",
                   (base + 1, patch, base))
        db.execute("UPDATE head SET rev=?", (base + 1,))
        db.execute("INSERT INTO receipts VALUES (?, ?, ?, ?)", (batch, base, patch, base + 1))
        if cut == "before":
            raise InterruptedError("transaction rolled back")
    if cut == "lost":
        raise InterruptedError("reply lost")
    return base + 1


def read(db, revision):
    return db.execute("SELECT body FROM versions WHERE rev=?", (revision,)).fetchone()[0]


if __name__ == "__main__":
    cases = 0
    for cuts in product(("before", "lost", "ack"), repeat=2):
        db = setup()
        pending = [("a", 40, "A"), ("b", 41, "B")]
        for cut in cuts:
            batch = pending[0]
            try:
                rev = save(db, *batch, cut)
            except InterruptedError:
                assert read(db, batch[1] + (cut == "lost")) == (
                    "base" + "AB"[:batch[1] - 40 + (cut == "lost")])
                rev = save(db, *batch, "ack")
            assert rev == batch[1] + 1
            pending.pop(0)
        pinned = rev
        runner = {"source": read(db, pinned)}
        runner.clear()  # Execution environment lost.
        assert save(db, "c", 42, "C", "ack") == 43
        runner["source"] = read(db, pinned)
        assert runner["source"] == "baseAB" and read(db, 43) == "baseABC"
        assert save(db, "a", 40, "A", "ack") == 41
        with db:
            db.execute("UPDATE head SET epoch=2")
        for args in [("a", 40, "changed"), ("d", 43, "D")]:
            try:
                save(db, *args, "ack")
            except ValueError:
                continue
            raise AssertionError("Invalid write accepted")
        db.close()
        cases += 1
    print(cases, "save schedules passed. Pinned input, replay and writer checks passed.")
