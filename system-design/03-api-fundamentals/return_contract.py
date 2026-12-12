"""Offline return API model. No HTTP server. Python 3.9+ standard library."""
from secrets import token_urlsafe


class Returns:
    def __init__(self):
        self.rows = {}
        self.cursors = {}

    def seed(self, tenant, ident, created):
        if (tenant, ident) in self.rows:
            raise ValueError("Duplicate return")
        self.rows[tenant, ident] = dict(id=ident, created=created, method="pickup",
                                        state="draft", version=1)

    def read(self, tenant, ident):
        row = self.rows.get((tenant, ident))
        if row is None:
            return 404, None, None
        return 200, dict(row), f'"v{row["version"]}"'

    def patch(self, tenant, ident, etag, method):
        status, row, current = self.read(tenant, ident)
        if status != 200:
            return status
        if etag is None:
            return 428
        if current != etag:
            return 412
        if row["state"] != "draft":
            return 409
        if method not in ("pickup", "dropoff"):
            return 422
        if method != row["method"]:
            self.rows[tenant, ident].update(method=method, version=row["version"] + 1)
        return 200

    def page(self, tenant, state="draft", size=2, token=None, now=0):
        if type(size) is not int or not 1 <= size <= 100:
            raise ValueError("Invalid page size")
        after = None
        if token is not None:
            saved = self.cursors.get(token)
            if saved is None or saved[:2] != (tenant, state) or now >= saved[3]:
                raise ValueError("Invalid or expired cursor")
            after = saved[2]
        keys = sorted(((row["created"], ident) for (owner, ident), row in self.rows.items()
                       if owner == tenant and row["state"] == state), reverse=True)
        rows = [k for k in keys if after is None or k < after]
        next_token = None
        if len(rows) > size:
            next_token = token_urlsafe(18)
            self.cursors[next_token] = (tenant, state, rows[size - 1], now + 900)
        return [ident for _, ident in rows[:size]], next_token


if __name__ == "__main__":
    api = Returns()
    for ident, created in [("r1", 10), ("r2", 20), ("r3", 20), ("r4", 30)]:
        api.seed("shop", ident, created)
    _, _, original = api.read("shop", "r3")
    print("Customer update", api.patch("shop", "r3", original, "dropoff"))
    print("Stale agent update", api.patch("shop", "r3", original, "pickup"))
    print("Current representation", api.read("shop", "r3"))
    first, cursor = api.page("shop")
    api.seed("shop", "r5", 40)
    print("First page", first)
    print("Offset page after insert", api.page("shop", size=100)[0][2:4])
    print("Cursor page after insert", api.page("shop", token=cursor)[0])
