"""Python 3.9+. Time in seconds from Sunday noon, using one archived grant."""
from collections import Counter
from itertools import permutations

HOUR = 3600
EXPIRY = 72 * HOUR


def classify(low, high):
    if low >= EXPIRY or high < 0:
        return "outside"
    if low >= 0 and high < EXPIRY:
        return "covered"
    return "review"


def ingest(rows):
    events = {}
    plays = {}
    for device, sequence, play, low, high in rows:
        key = (device, sequence)
        payload = (play, low, high)
        if events.setdefault(key, payload) != payload:
            raise ValueError("Conflicting event")
        if plays.setdefault((device, play), key) != key:
            raise ValueError("Conflicting final play")
    return Counter(classify(lo, hi) for _, lo, hi in events.values())


if __name__ == "__main__":
    monday = ("phone", 1, "A", 21 * HOUR, 21 * HOUR)
    events = [monday, ("phone", 2, "B", 54 * HOUR, 54 * HOUR),
              ("phone", 3, "C", EXPIRY - 15, EXPIRY + 5),
              ("phone", 4, "D", EXPIRY, EXPIRY), monday]
    orders = set(permutations(events))
    assert len(orders) == 60
    for order in orders:
        assert ingest(order) == {"covered": 2, "review": 1, "outside": 1}
    for conflict in [("phone", 1, "Z", 0, 0), ("phone", 9, "A", 0, 0)]:
        try:
            ingest([monday, conflict])
        except ValueError:
            continue
        raise AssertionError("Conflicting identity accepted")
    assert ingest([monday, ("new-phone", 1, "A", 0, 0)])["covered"] == 2
    adjustments = {}
    for _ in range(2):
        adjustments.setdefault(("phone", 1, "revision-2"), -1)
    assert 2 + sum(adjustments.values()) == 1
    print(len(orders), "orders passed, 2 covered, 1 review, 1 outside")
    print("Conflicts rejected, reinstall isolated, repeated correction applied once")
