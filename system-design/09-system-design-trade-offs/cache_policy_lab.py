"""Database-first writes with a volatile cache and durable repair record."""
import sqlite3
from contextlib import closing


class Summary:
    def __init__(self, db):
        self.db = db
        self.cached = 41
        self.db.executescript("""
            CREATE TABLE orders(version INTEGER);
            INSERT INTO orders VALUES(41);
            CREATE TABLE receipts(token TEXT PRIMARY KEY, version INTEGER);
            CREATE TABLE repairs(version INTEGER PRIMARY KEY);
        """)

    def load(self):
        return self.db.execute("SELECT version FROM orders").fetchone()[0]

    def get(self, minimum=0):
        if self.cached is None or self.cached < minimum:
            version = self.load()
            if version < minimum:
                raise ValueError("minimum version unavailable")
            self.cached = version
        return self.cached

    def write(self, token, eager, outage=None):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            prior = self.db.execute("SELECT version FROM receipts WHERE token=?",
                                    (token,)).fetchone()
            if prior:
                return prior[0]
            self.db.execute("UPDATE orders SET version=version+1")
            version = self.load()
            self.db.execute("INSERT INTO receipts VALUES (?,?)", (token, version))
            self.db.execute("INSERT INTO repairs VALUES (?)", (version,))
        if outage == "before":
            raise TimeoutError("cache update failed after database commit")
        self.cached = version if eager else None
        if outage == "after":
            raise TimeoutError("cache applied change but acknowledgment lost")
        with self.db:
            self.db.execute("DELETE FROM repairs WHERE version=?", (version,))
        return version

    def repair(self):
        with self.db:
            for (version,) in self.db.execute("SELECT version FROM repairs").fetchall():
                # In production compare and invalidate atomically at the cache.
                if self.cached is not None and self.cached < version:
                    self.cached = None
                self.db.execute("DELETE FROM repairs WHERE version=?", (version,))


def exercise(eager):
    with closing(sqlite3.connect(":memory:")) as db:
        api = Summary(db)
        try:
            api.write("R1", eager, outage="before")
        except TimeoutError:
            pass
        assert api.load() == 42 and api.get() == 41
        assert api.write("R1", eager) == 42 and api.load() == 42
        assert api.get(minimum=42) == 42
        assert api.write("R2", eager) == 43
        assert api.cached == (43 if eager else None)
        api.repair()  # old repair for 42 must not evict a newer entry
        assert api.cached == (43 if eager else None)
        assert api.get() == 43 and db.execute("SELECT count(*) FROM repairs").fetchone() == (0,)
        try:
            api.write("R3", eager, outage="after")
        except TimeoutError:
            pass
        assert db.execute("SELECT version FROM repairs").fetchall() == [(44,)]
        assert api.write("R3", eager) == 44 and api.load() == 44
        api.repair()
        assert api.cached == (44 if eager else None)
        assert api.get() == 44
        print("eager" if eager else "invalidate", "both timeout cases passed, final version 44")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    for policy in (False, True):
        exercise(policy)
    for reused in (200, 2000, 8000):
        lazy = 10000 * 0.1 + reused * 2.5
        eager = 10000 * 0.6
        print(reused, "versions read: lazy vs eager cost units", lazy, eager)
        assert (lazy < eager) == (reused < 2000)
        assert (lazy == eager) == (reused == 2000)
