"""Python 3.9+. One FIFO burst, one-second ticks, capacity in writes."""
from collections import deque

CAPACITY = 500_000
NORMAL = 400_000
BURST = 12_000_000


def simulate(mode):
    # A pull plan adds no celebrity inbox writes. Track read cost separately.
    hot = 0 if mode == "pull" else BURST
    normal = deque()
    worst = 0
    for tick in range(1, 301):
        normal.append((tick, NORMAL))
        budget = CAPACITY
        hot_limit = CAPACITY if mode == "fifo" else CAPACITY - NORMAL
        writes = min(hot, hot_limit)
        hot -= writes
        budget -= writes
        while budget and normal:
            arrival, remaining = normal.popleft()
            used = min(remaining, budget)
            budget -= used
            worst = max(worst, tick - arrival)
            if used < remaining:
                normal.appendleft((arrival, remaining - used))
        if not normal and not hot:
            return worst, tick
    raise AssertionError("Backlog did not clear")


def page(inbox, shared, before, limit):
    # Integers stand for unique, immutable order keys in this example.
    keys = set(inbox) | set(shared)
    return sorted((key for key in keys if key < before), reverse=True)[:limit]


if __name__ == "__main__":
    for policy, expected in [("fifo", (24, 120)), ("reserved", (0, 120)),
                             ("pull", (0, 1))]:
        delay, tick = simulate(policy)
        assert (delay, tick) == expected
        print(policy, "max ordinary queue delay", delay, "s, first empty tick", tick)
    inbox = [105, 102, 99]
    shared = [104, 102, 101]
    first = page(inbox, shared, 106, 3)
    assert first == [105, 104, 102]
    # A late inbox copy arrives during handoff.
    second = page(inbox + [101], shared, first[-1], 3)
    assert second == [101, 99]
    print("Merged pages", first, second)
