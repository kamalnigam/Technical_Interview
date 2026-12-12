"""Deterministic interleavings for one key. Each cache method is an atomic step."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Record:
    version: int
    state: str
    deadline: int  # absolute time in simulated seconds


class Cache:
    def __init__(self):
        self.value = None
        self.floor = 0
        self.token = None

    def begin_fill(self):
        # Object identity stands in for a unique, never reused token.
        self.token = object()
        return self.token

    def invalidate(self, version):
        if version > self.floor:
            self.floor = version
            self.token = None
            if self.value and self.value.version < version:
                self.value = None

    def publish(self, token, row, now):
        if token is None or token is not self.token:
            return False
        self.token = None
        if row.version < self.floor or now >= row.deadline:
            return False
        self.value = row
        self.floor = row.version
        return True

    def get(self, now, minimum=0):
        row = self.value
        if row and now < row.deadline and row.version >= max(self.floor, minimum):
            return row
        return None


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    old = Record(41, "draft", 5)
    new = Record(42, "approved", 6)
    naive = {"order": old}
    delayed = old
    naive.pop("order")  # commit 42 then invalidate
    naive["order"] = delayed
    assert naive["order"].version == 41
    print("Unconditional fill after deletion restored version 41")

    cache = Cache()
    token = cache.begin_fill()
    cache.invalidate(42)
    assert not cache.publish(token, delayed, 2)
    assert not cache.publish(cache.begin_fill(), old, 2)  # lagging replica
    assert cache.publish(cache.begin_fill(), new, 2)
    cache.invalidate(41)
    cache.invalidate(42)
    assert cache.get(2) == new and cache.get(2, minimum=43) is None
    assert cache.get(6) is None
    print("Rejected old fill and stale replica, preserved 42 until expiry")

    # In a separate run the cache disappears while the old fill is in flight.
    cache = Cache()
    token = cache.begin_fill()
    cache = Cache()  # eviction or restart loses the guard as well as the data
    assert not cache.publish(token, old, 3)
    assert not cache.publish(cache.begin_fill(), old, 5)
    # A replacement loader revokes its predecessor's token.
    first = cache.begin_fill()
    second = cache.begin_fill()
    assert not cache.publish(first, new, 5)
    assert cache.publish(second, new, 5)

    # A new token cannot recover a lost floor. Rewind in a separate scenario.
    cold = Cache()
    assert cold.publish(cold.begin_fill(), old, 3)
    assert cold.get(3) == old and cold.get(3, minimum=42) is None
    print("Cold cache accepted 41 without a floor, minimum version 42 forced a miss")


if __name__ == "__main__":
    main()
