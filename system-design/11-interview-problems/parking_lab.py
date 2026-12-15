"""Python 3.9+. Enumerate last-space races and model one durable right."""
from itertools import permutations


def admissions(order, strategy):
    free = 1
    seen = {}
    count = 0
    for op in order:
        lane = op.lower()
        if op.islower():
            seen[lane] = free
            continue
        grant = {"snapshot": seen[lane], "atomic": free,
                 "delegated": lane == "e"}[strategy]
        if grant:
            count += 1
            free -= 1
    return count


class Journal:
    """The supplied dictionary models durable state across process restarts."""
    def __init__(self, disk):
        self.disk = disk

    def grant(self, generation):
        if generation > self.disk.get("generation", -1):
            self.disk.update(generation=generation, state="free", visit=None)

    def spend(self, visit):
        if self.disk["state"] != "free":
            return False
        self.disk.update(state="pending", visit=visit)
        return True

    def surrender(self):
        if self.disk["state"] != "free":
            return False
        self.disk["state"] = "disabled"
        return True


def departure(active, event_visit):
    return None if active == event_visit else active


if __name__ == "__main__":
    orders = [o for o in permutations("eEwW")
              if o.index("e") < o.index("E") and o.index("w") < o.index("W")]
    assert len(orders) == 6
    for strategy, expected in [("snapshot", 4), ("atomic", 0), ("delegated", 0)]:
        results = [admissions(o, strategy) for o in orders]
        assert min(results) == 1 and results.count(2) == expected
        print(strategy, results.count(2), "oversold schedules out of", len(orders))
    disk = {}
    east = Journal(disk)
    east.grant(9)
    assert east.surrender()
    east = Journal(disk)
    east.grant(9)
    assert not east.spend("old")
    west = Journal({})
    west.grant(10)
    assert west.spend("new")
    west = Journal(west.disk)
    west.grant(10)
    assert not west.spend("duplicate") and not west.surrender()
    assert departure("new", "old") == "new"
    assert departure("new", "new") is None
    print("Replay, restart, surrender and stale departure checks passed")
