"""One store. SQLite models local durable transitions, not global cutover."""
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

# Times in seconds relative to noon. Each miniature list has two item prices.
PRICES = {"A": (1000, 500), "B": (800, 400)}


def activate(db, generation, content):
    if content not in PRICES:
        raise ValueError("unstaged content")
    with db:
        db.execute("BEGIN IMMEDIATE")
        current = db.execute("SELECT generation,content FROM active").fetchone()
        if generation == current[0]:
            if content != current[1]:
                raise ValueError("conflicting instruction")
            return "duplicate"
        if generation < current[0]:
            return "obsolete"
        db.execute("UPDATE active SET generation=?,content=?", (generation, content))
        return "applied"


def basket(db, key, now, can_open):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT generation,content,expires FROM baskets WHERE id=?",
                         (key,)).fetchone()
        if not row:
            if not can_open:
                return "paused"
            db.execute("INSERT INTO baskets SELECT ?,generation,content,? FROM active",
                       (key, now + 900))
            row = db.execute("SELECT generation,content,expires FROM baskets WHERE id=?",
                             (key,)).fetchone()
        generation, content, expires = row
        if now >= expires:
            return "requote"
        return generation, content, sum(PRICES[content])


def run(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE active(generation INTEGER,content TEXT);
            INSERT INTO active VALUES(7,'A');
            CREATE TABLE baskets(id TEXT PRIMARY KEY,generation INTEGER,content TEXT,expires INTEGER);
        """)
        assert basket(db, "early", -2, True) == (7, "A", 1500)
        assert activate(db, 8, "B") == "applied"
    # The acknowledgment was lost. Reopen the database before retrying.
    with closing(sqlite3.connect(path)) as db:
        assert activate(db, 8, "B") == "duplicate"
        assert basket(db, "early", 60, False) == (7, "A", 1500)
        assert basket(db, "sale", 65, True) == (8, "B", 1200)
        assert activate(db, 9, "A") == "applied"
        assert activate(db, 8, "B") == "obsolete"
        assert basket(db, "sale", 180, True) == (8, "B", 1200)
        assert basket(db, "later", 180, True) == (9, "A", 1500)
        assert basket(db, "offline", 181, False) == "paused"
        assert basket(db, "early", 898, True) == "requote"
        print("Original basket survived restart. Generations 7/A, 8/B and 9/A stayed distinct.")
        print("Duplicate and obsolete activations handled. New offline basket paused. Expiry enforced.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    with TemporaryDirectory() as directory:
        run(Path(directory) / "store.db")
