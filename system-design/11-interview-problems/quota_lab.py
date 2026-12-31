"""Python 3.9+. Model one fixed window. Ledger transitions are atomic."""
from itertools import permutations, product


class Window:
    def __init__(self):
        self.free = 60_000
        self.balance = dict.fromkeys("MFV", 0)
        self.spent = 0
        self.receipts = {}

    def apply(self, key, kind, region, amount):
        assert amount > 0
        command = (kind, region, amount)
        if key in self.receipts:
            previous, result = self.receipts[key]
            assert previous == command
            return result
        if kind == "grant":
            ok = self.free >= amount
            if ok:
                self.free -= amount
                self.balance[region] += amount
        else:
            assert kind in ("spend", "return")
            ok = self.balance[region] >= amount
            if ok:
                self.balance[region] -= amount
                if kind == "spend":
                    self.spent += amount
                else:
                    self.free += amount
        self.receipts[key] = (command, ok)
        assert self.free + self.spent + sum(self.balance.values()) == 60_000
        return ok


def begin():
    w = Window()
    for region, amount in zip("MFV", (30_000, 18_000, 12_000)):
        assert w.apply(region, "grant", region, amount)
    return w


if __name__ == "__main__":
    from copy import deepcopy
    w = begin()
    for region, amount in zip("MFV", (30_000, 8_000, 7_000)):
        assert w.apply("use" + region, "spend", region, amount)
    assert w.spent == 45_000 and not w.apply("extra", "spend", "M", 1)
    w = deepcopy(w)  # Recover all committed state, including receipts.
    assert w.apply("M", "grant", "M", 30_000) and w.balance["M"] == 0
    for _ in range(2):
        assert w.apply("retF", "return", "F", 10_000)
        assert w.apply("retV", "return", "V", 5_000)
        assert w.apply("new", "grant", "M", 15_000)
        assert w.apply("retry", "spend", "M", 15_000)
    assert w.spent == 60_000
    for order in permutations(("spend", "return")):
        w = begin()
        assert w.apply("first", "spend", "M", 29_000)
        results = [w.apply(op, op, "M", 1000) for op in order]
        assert results == [True, False]
    for true_time, offset in product(range(-5, 66), range(-2, 3)):
        local = true_time + offset
        if local - 2 >= 0 and local + 2 < 60:
            assert 0 <= true_time < 60
    print("45,000 isolated, 60,000 coordinated. Replay, transfer races and clocks passed.")
