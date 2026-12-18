"""Python 3.9+. Serialized decisions for one physical rental unit."""
from datetime import date, timedelta
from itertools import combinations, permutations, product


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1]


def nights(stay):
    start, end = stay
    return {start + timedelta(days=i) for i in range((end - start).days)}


class Calendar:
    def __init__(self):
        self.active = {}

    def reserve(self, key, span, state="confirmed", deadline=None):
        if key in self.active or span[0] >= span[1]:
            return False
        if any(overlaps(span, row[0]) for row in self.active.values()):
            return False
        self.active[key] = (span, 1, state, deadline)
        return True

    def cancel(self, key, revision):
        row = self.active.get(key)
        if row and row[1:3] == (revision, "confirmed"):
            del self.active[key]

    def amend(self, key, span):
        old, version, state, deadline = self.active[key]
        if span[0] >= span[1] or any(
                k != key and overlaps(span, r[0]) for k, r in self.active.items()):
            return False
        self.active[key] = (span, version + 1, state, deadline)
        return True

    def confirm(self, key, now):
        row = self.active.get(key)
        if not row or row[2] != "held" or now >= row[3]:
            return False
        self.active[key] = (row[0], row[1] + 1, "confirmed", None)
        return True


if __name__ == "__main__":
    days = [date(2028, 2, 26) + timedelta(days=i) for i in range(8)]
    spans = list(combinations(days, 2))
    for a, b in product(spans, repeat=2):
        assert overlaps(a, b) == bool(nights(a) & nights(b))
    print(len(spans) ** 2, "interval pairs agree with the nightly calendar")
    orders = set(permutations("XXBC"))
    for order in orders:
        cal = Calendar()
        assert cal.reserve("A", (12, 15))
        for action in order:
            if action == "X":
                cal.cancel("A", 1)
            else:
                cal.reserve(action, (13, 16))
        after_cancel = [k for k in order[order.index("X"):] if k != "X"]
        assert list(cal.active) == after_cancel[:1]
    print(len(orders), "duplicate cancellation and competing guest orders passed")
    cal = Calendar()
    assert cal.reserve("D", (10, 12)) and cal.reserve("E", (12, 15))
    assert not cal.reserve("empty", (15, 15))
    assert not cal.amend("D", (10, 13)) and cal.active["D"][0] == (10, 12)
    assert cal.amend("D", (9, 12))
    cal.cancel("D", 1)
    assert "D" in cal.active
    assert cal.reserve("F", (15, 17), "held", 600)
    assert not cal.confirm("F", 600)
    del cal.active["F"]  # Expiry worker releases the old entry.
    assert cal.reserve("G", (15, 17)) and not cal.confirm("F", 601)
    assert "G" in cal.active
    print("Adjacency, amendment, stale cancellation and late authorization passed")
