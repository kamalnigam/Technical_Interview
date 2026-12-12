"""Equal-size entries. Counts misses over deterministic phases, without TTLs."""
from collections import OrderedDict


class Cache:
    def __init__(self, policy, capacity):
        self.policy = policy
        self.capacity = capacity
        self.entries = OrderedDict()
        self.history = OrderedDict()

    def access(self, key):
        if key in self.entries:
            self.entries[key] += 1
            self.entries.move_to_end(key)
            return True
        if self.policy == "second-touch":
            if key not in self.history:
                self.history[key] = None
                if len(self.history) > 2 * self.capacity:
                    self.history.popitem(last=False)
                return False
            del self.history[key]
        if len(self.entries) == self.capacity:
            if self.policy == "LFU":
                # Least recent wins the tie among minimum resident counts.
                del self.entries[min(self.entries, key=self.entries.get)]
            else:
                self.entries.popitem(last=False)
        self.entries[key] = 1
        return False


def run(policy):
    cache = Cache(policy, 100)
    old = list(range(100))
    scan = list(range(100, 1100))
    new = list(range(1100, 1200))
    misses = []
    for phase in (old * 10, scan, old * 2, new * 10):
        misses.append(sum(not cache.access(key) for key in phase))
        assert len(cache.entries) <= 100 and len(cache.history) <= 200
    return misses


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("policy: warm, scan, revisit, new working set (misses)")
    for name, expected in [("LRU", [100, 1000, 100, 100]),
                           ("LFU", [100, 1000, 1, 1000]),
                           ("second-touch", [200, 1000, 0, 200])]:
        result = run(name)
        print(name, result)
        assert result == expected
