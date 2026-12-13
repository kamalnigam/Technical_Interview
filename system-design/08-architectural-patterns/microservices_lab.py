"""Two independent SQLite databases. Delivery and provider outcomes are scripted."""
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def reserve(db, key, amount, fail=False):
    if amount <= 0:
        raise ValueError("positive amount required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute("SELECT cents,state FROM refunds WHERE id=?", (key,)).fetchone()
        if prior:
            if prior[0] != amount:
                raise ValueError("conflicting retry")
            return prior[1]
        if not db.execute("UPDATE wallet SET available=available-? WHERE available>=?",
                          (amount, amount)).rowcount:
            return "insufficient"
        if fail:
            raise InterruptedError("between debit and outbox")
        db.execute("INSERT INTO refunds VALUES (?,?,'reserved')", (key, amount))
        db.execute("INSERT INTO outbox VALUES (?,?)", (key, amount))
    return "reserved"


def deliver(source, target, key, lose_ack=False):
    msg = source.execute("SELECT id,cents FROM outbox WHERE id=?", (key,)).fetchone()
    with target:
        target.execute("INSERT INTO jobs VALUES (?,?) ON CONFLICT(id) DO NOTHING", msg)
        if target.execute("SELECT cents FROM jobs WHERE id=?", (key,)).fetchone()[0] != msg[1]:
            raise ValueError("conflicting delivery")
    if not lose_ack:
        with source:
            source.execute("DELETE FROM outbox WHERE id=?", (key,))


def decide(db, key, outcome):
    if outcome not in ("settled", "declined", "unknown"):
        raise ValueError(outcome)
    if outcome == "unknown":
        return False
    with db:
        changed = db.execute("UPDATE refunds SET state=? WHERE id=? AND state='reserved'",
                             (outcome, key)).rowcount
        if changed and outcome == "declined":
            db.execute("UPDATE wallet SET available=available+"
                       "(SELECT cents FROM refunds WHERE id=?)", (key,))
    return bool(changed)


def run(orders, dispatch):
    orders.executescript("""
        CREATE TABLE wallet(available INTEGER);
        INSERT INTO wallet VALUES (3000);
        CREATE TABLE refunds(id TEXT PRIMARY KEY, cents INTEGER, state TEXT);
        CREATE TABLE outbox(id TEXT PRIMARY KEY, cents INTEGER);
    """)
    dispatch.execute("CREATE TABLE jobs(id TEXT PRIMARY KEY, cents INTEGER)")
    try:
        reserve(orders, "R1", 2000, fail=True)
    except InterruptedError:
        pass
    assert orders.execute("SELECT available FROM wallet").fetchone() == (3000,)
    assert orders.execute("SELECT count(*) FROM outbox").fetchone() == (0,)
    assert reserve(orders, "R1", 2000) == "reserved"
    assert reserve(orders, "R1", 2000) == "reserved"
    assert reserve(orders, "R2", 2000) == "insufficient"
    deliver(orders, dispatch, "R1", lose_ack=True)
    deliver(orders, dispatch, "R1")
    assert dispatch.execute("SELECT * FROM jobs").fetchall() == [("R1", 2000)]
    assert not decide(orders, "R1", "unknown")
    assert orders.execute("SELECT available FROM wallet").fetchone() == (1000,)
    print("Lost acknowledgment: one dispatch job, unresolved R1 still reserves 2000")
    assert decide(orders, "R1", "declined")
    assert not decide(orders, "R1", "declined")
    assert orders.execute("SELECT available FROM wallet").fetchone() == (3000,)
    assert reserve(orders, "R3", 2000) == "reserved"
    deliver(orders, dispatch, "R3")
    assert decide(orders, "R3", "settled")
    assert not decide(orders, "R3", "declined")
    assert orders.execute("SELECT available FROM wallet").fetchone() == (1000,)
    print("One compensation, R3 settled, late decline blocked, 1000 available")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    with TemporaryDirectory() as root:
        with closing(sqlite3.connect(Path(root) / "orders.db")) as orders, \
             closing(sqlite3.connect(Path(root) / "dispatch.db")) as dispatch:
            run(orders, dispatch)
