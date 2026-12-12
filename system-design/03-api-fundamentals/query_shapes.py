"""Offline SQLite query plans for a delivery list. No web or GraphQL server."""
import sqlite3


def setup():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE depots (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE deliveries (
            id INTEGER PRIMARY KEY, tenant INTEGER NOT NULL,
            depot INTEGER NOT NULL, state TEXT NOT NULL
        );
        CREATE INDEX delivery_page ON deliveries(tenant, id);
    """)
    db.executemany("INSERT INTO depots VALUES (?,?)",
                   [(i, f"Depot {i}") for i in range(1, 5)])
    db.executemany("INSERT INTO deliveries VALUES (?,?,?,?)",
                   [(i, 1 if i <= 100 else 2, 1 + (i - 1) % 4, "confirmed")
                    for i in range(1, 121)])
    db.commit()
    return db


def page(db, plan, tenant=1, after=0, size=20):
    """Depots are shared reference data. Delivery ownership is tenant-scoped."""
    if not 1 <= size <= 100 or plan not in ("join", "naive", "memo", "batch"):
        raise ValueError("Unknown plan or page size outside 1..100")
    params = (tenant, after, size)
    if plan == "join":
        return db.execute("""SELECT d.id, d.state, p.name
            FROM deliveries d JOIN depots p ON p.id=d.depot
            WHERE d.tenant=? AND d.id>? ORDER BY d.id LIMIT ?""", params).fetchall()
    rows = db.execute("""SELECT id, state, depot FROM deliveries
        WHERE tenant=? AND id>? ORDER BY id LIMIT ?""", params).fetchall()
    names = {}
    if plan == "batch" and rows:
        ids = sorted({row[2] for row in rows})
        marks = ",".join("?" for _ in ids)
        names = dict(db.execute(f"SELECT id,name FROM depots WHERE id IN ({marks})", ids))
    result = []
    for ident, state, depot in rows:
        if plan == "naive" or depot not in names:
            names[depot] = db.execute("SELECT name FROM depots WHERE id=?",
                                      (depot,)).fetchone()[0]
        result.append((ident, state, names[depot]))
    return result


def measure(db, plan, **params):
    statements = []
    db.set_trace_callback(statements.append)
    try:
        result = page(db, plan, **params)
    finally:
        db.set_trace_callback(None)
    return result, len(statements)


if __name__ == "__main__":
    connection = setup()
    for n in (1, 20, 100):
        expected = page(connection, "join", size=n)
        for shape in ("join", "naive", "memo", "batch"):
            rows, count = measure(connection, shape, size=n)
            assert rows == expected
            print(n, shape, count, "SQL statements")
    connection.close()
