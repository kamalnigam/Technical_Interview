"""Restore an old SQLite backup and reconcile against independent fixtures."""
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

# Assume these complete authorization receipts survived outside the lost region.
RECEIPTS = {"R1": 1200, "R2": 2500, "R3": 700, "R4": 900}
# The provider can confirm R1/R2, prove R3 was never submitted, and cannot
# resolve R4. Absence from an ordinary search would not be proof of nonpayment.
EVIDENCE = {"R1": (1200, "P1"), "R2": (2500, "P2"),
            "R3": "never_submitted", "R4": "unknown"}


def reconcile(db, evidence):
    with db:
        for key, amount in RECEIPTS.items():
            row = db.execute("SELECT cents,ref FROM jobs WHERE id=?", (key,)).fetchone()
            if row and row[0] != amount:
                raise ValueError("authorization mismatch")
            proof = evidence.get(key, "unknown")
            if isinstance(proof, tuple):
                paid, ref = proof
                if paid != amount or (row and row[1] and row[1] != ref):
                    raise ValueError("provider mismatch")
                state = "settled"
            elif row and row[1]:
                raise ValueError("settlement requires reconciliation")
            else:
                state = "ready" if proof == "never_submitted" else "review"
                ref = None
            db.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?,?)",
                       (key, amount, state, ref))


def rows(db):
    return db.execute("SELECT * FROM jobs ORDER BY id").fetchall()


def run(root):
    source = sqlite3.connect(root / "primary.db")
    source.executescript("""
        CREATE TABLE jobs(id TEXT PRIMARY KEY, cents INTEGER, state TEXT, ref TEXT);
        INSERT INTO jobs VALUES ('R1',1200,'settled','P1'), ('R2',2500,'pending',NULL);
    """)
    backup = sqlite3.connect(root / "backup.db")
    source.backup(backup)
    with source:
        source.execute("UPDATE jobs SET state='settled', ref='P2' WHERE id='R2'")
        source.executemany("INSERT INTO jobs VALUES (?,?,'pending',NULL)",
                           [("R3",700), ("R4",900)])
    source.close()  # recovering site has no access to this connection
    dest = sqlite3.connect(root / "recovered.db")
    backup.backup(dest)
    backup.close()
    before = rows(dest)
    assert len(before) == 2 and before[1][2] == "pending"
    print("Restored:", before)
    try:
        reconcile(dest, dict(EVIDENCE, R3=(999, "P3")))
    except ValueError:
        assert rows(dest) == before
    else:
        raise AssertionError("amount mismatch was accepted")
    reconcile(dest, EVIDENCE)
    result = rows(dest)
    assert result == [("R1",1200,"settled","P1"), ("R2",2500,"settled","P2"),
                      ("R3",700,"ready",None), ("R4",900,"review",None)]
    reconcile(dest, EVIDENCE)
    assert rows(dest) == result
    print("Reconciled twice:", result)
    dest.close()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    with TemporaryDirectory() as directory:
        run(Path(directory))
