"""Python 3.9+. One funded quote. Logical seconds and amounts in paise."""
from itertools import permutations


class Checkout:
    def __init__(self):
        self.expiry = 300
        self.quote = (108000, 72000)
        self.hold = "held"
        self.orders = []
        self.receipts = {}

    def submit(self, key, basket, now):
        if basket != "reviewed":
            raise ValueError("Changed basket")
        if key in self.receipts:
            return self.receipts[key]
        if not self.orders:
            if now >= self.expiry or self.hold != "held":
                return None
            self.orders.append(sum(self.quote))
            self.hold = "assigned"
        self.receipts[key] = 1
        return 1

    def expire(self, now):
        if now >= self.expiry and self.hold == "held":
            self.hold = "released"


if __name__ == "__main__":
    cases = 0
    for now in (299, 300, 301):
        for order in permutations(("tap1", "tap2", "expire")):
            ledger = Checkout()
            for action in order:
                if action == "expire":
                    ledger.expire(now)
                else:
                    ledger.submit(action, "reviewed", now)
            assert ledger.orders == ([180000] if now < 300 else [])
            assert ledger.hold == ("assigned" if now < 300 else "released")
            cases += 1
    ledger = Checkout()
    ledger.submit("tap1", "reviewed", 120)  # Response lost.
    ledger.expire(360)
    assert ledger.submit("tap1", "reviewed", 360) == 1
    assert ledger.submit("tap2", "reviewed", 360) == 1
    try:
        ledger.submit("tap1", "changed", 360)
    except ValueError:
        pass
    else:
        raise AssertionError("Changed basket accepted")
    assert ledger.orders == [180000] and ledger.orders[0] - ledger.quote[1] == 108000
    print(cases, "deadline cases passed. One order, stable total and return allocation.")
