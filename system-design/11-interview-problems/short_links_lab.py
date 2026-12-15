"""Local uniqueness and a simulated edge clock. Times are whole seconds."""
from dataclasses import dataclass
import sqlite3


def create(db, token, url, candidates):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT code,url FROM links WHERE token=?", (token,)).fetchone()
        if row:
            if row[1] != url:
                raise ValueError("conflicting retry")
            return row[0]
        for code in candidates:
            if db.execute("INSERT INTO links VALUES (?,?,?) ON CONFLICT(code) DO NOTHING",
                          (code, token, url)).rowcount:
                return code
    raise RuntimeError("candidate budget exhausted")


@dataclass(frozen=True)
class Mapping:
    revision: int
    url: str
    valid_until: int  # absolute deadline from the authoritative read


class Edge:
    def __init__(self):
        self.floor = 0
        self.entry = None

    def revoke(self, revision):
        self.floor = max(self.floor, revision)
        if self.entry and self.entry.revision < self.floor:
            self.entry = None

    def fill(self, row, now):
        if row.revision < self.floor or now >= row.valid_until:
            return False
        self.entry = row
        self.floor = row.revision
        return True

    def serve(self, now):
        if self.entry and now < self.entry.valid_until:
            return self.entry.url
        return None  # must revalidate or withhold the redirect


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE links(code TEXT PRIMARY KEY, token TEXT UNIQUE, url TEXT)")
    a, b = "https://shop.example/a", "https://shop.example/b"
    assert create(db, "one", a, ["X"]) == "X"
    assert create(db, "two", b, ["X", "Y"]) == "Y"
    assert create(db, "two", b, []) == "Y"
    try:
        create(db, "two", a, ["Z"])
    except ValueError:
        pass
    else:
        raise AssertionError("conflicting retry accepted")
    assert db.execute("SELECT count(*) FROM links").fetchone() == (2,)
    db.close()
    print("Forced collision resolved. Replay returned Y. Conflicting retry rejected.")

    # v1 read at zero, v2 revocation commits at second 1. Hard lifetime 5 s.
    row = Mapping(1, a, 5)
    informed, isolated = Edge(), Edge()
    for edge in (informed, isolated):
        assert edge.fill(row, 0)
    informed.revoke(2)
    assert not informed.fill(row, 4) and informed.serve(4) is None
    assert isolated.fill(row, 4) and isolated.serve(4) == a
    assert isolated.serve(5) is None and not isolated.fill(row, 5)
    unsafe = Edge()
    assert unsafe.fill(Mapping(1, a, 4 + 5), 4)
    assert unsafe.serve(7) == a
    print("At second 7, resetting TTL served a revoked URL. Preserving expiry blocked it.")


if __name__ == "__main__":
    main()
