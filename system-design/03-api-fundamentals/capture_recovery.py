"""Offline exercise with independent merchant and simulated provider SQLite files."""
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from uuid import uuid4


def open_ledgers(folder):
    shop = sqlite3.connect(folder / "shop.db", isolation_level=None)
    provider = sqlite3.connect(folder / "provider.db", isolation_level=None)
    shop.executescript("""
        CREATE TABLE IF NOT EXISTS intents (
            tenant TEXT, token TEXT, order_id TEXT, cents INTEGER, ref TEXT UNIQUE,
            state TEXT DEFAULT 'pending', receipt TEXT,
            PRIMARY KEY (tenant, token), UNIQUE (tenant, order_id)
        );
        CREATE TABLE IF NOT EXISTS outbox (ref TEXT PRIMARY KEY, receipt TEXT);
    """)
    provider.execute("""CREATE TABLE IF NOT EXISTS captures
        (ref TEXT PRIMARY KEY, cents INTEGER, receipt TEXT UNIQUE)""")
    return shop, provider


def submit(shop, tenant, token, order_id, cents):
    """Fixed currency, authenticated tenant, one full capture per order."""
    if type(cents) is not int or cents <= 0:
        raise ValueError("Expected positive integer cents")
    shop.execute("BEGIN IMMEDIATE")
    try:
        prior = shop.execute("""SELECT order_id,cents,ref FROM intents
            WHERE tenant=? AND token=?""", (tenant, token)).fetchone()
        if prior:
            if prior[:2] != (order_id, cents):
                raise ValueError("Key reused with different input")
            ref = prior[2]
        else:
            ref = uuid4().hex
            shop.execute("""INSERT INTO intents(tenant,token,order_id,cents,ref)
                VALUES(?,?,?,?,?)""", (tenant, token, order_id, cents, ref))
        shop.commit()
        return ref
    except Exception:
        shop.rollback()
        raise


def dispatch(shop, provider, ref, stop=None):
    row = shop.execute("SELECT cents,state,receipt FROM intents WHERE ref=?", (ref,)).fetchone()
    if row is None:
        raise LookupError(ref)
    cents, state, receipt = row
    if state == "captured":
        return receipt
    # The mock provider commits independently and remembers references indefinitely.
    provider.execute("""INSERT INTO captures VALUES(?,?,?)
        ON CONFLICT(ref) DO NOTHING""", (ref, cents, uuid4().hex))
    if stop == "lost_reply":
        raise TimeoutError("Provider committed, reply lost")
    amount, receipt = provider.execute(
        "SELECT cents,receipt FROM captures WHERE ref=?", (ref,)).fetchone()
    if amount != cents:
        raise ValueError("Provider reference conflict")
    shop.execute("BEGIN IMMEDIATE")
    try:
        changed = shop.execute("""UPDATE intents SET state='captured',receipt=?
            WHERE ref=? AND state='pending'""", (receipt, ref))
        if changed.rowcount:
            shop.execute("INSERT INTO outbox VALUES(?,?)", (ref, receipt))
        if stop == "before_commit":
            raise RuntimeError("Interrupted local transaction")
        shop.commit()
        return receipt
    except Exception:
        shop.rollback()
        raise


def counts(shop, provider):
    return (provider.execute("SELECT count(*) FROM captures").fetchone()[0],
            shop.execute("SELECT count(*) FROM intents WHERE state='captured'").fetchone()[0],
            shop.execute("SELECT count(*) FROM outbox").fetchone()[0])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        a, b = open_ledgers(folder)
        args = ("store", "k7", "order-42", 2500)
        ref = submit(a, *args)
        for fault, error in [("lost_reply", TimeoutError), ("before_commit", RuntimeError)]:
            try:
                dispatch(a, b, ref, fault)
            except error:
                print(fault, counts(a, b))
            a.close()
            b.close()
            a, b = open_ledgers(folder)
            assert submit(a, *args) == ref
            assert counts(a, b) == (1, 0, 0)
        receipt = dispatch(a, b, ref)
        assert dispatch(a, b, ref) == receipt
        assert counts(a, b) == (1, 1, 1)
        print("recovered and replayed", counts(a, b))
        a.close()
        b.close()
