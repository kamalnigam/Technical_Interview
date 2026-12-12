"""Deterministic Bloom filter exercise. Standard library only."""
import hashlib
import math


class Bloom:
    def __init__(self, capacity, error):
        if capacity <= 0 or not 0 < error < 1:
            raise ValueError("invalid sizing inputs")
        self.m = math.ceil(-capacity * math.log(error) / math.log(2)**2)
        self.k = max(1, round(self.m * math.log(2) / capacity))
        self.bits = bytearray((self.m + 7) // 8)

    def positions(self, key):
        digest = hashlib.blake2b(key.encode("utf-8"), digest_size=16).digest()
        a = int.from_bytes(digest[:8], "big")
        step = int.from_bytes(digest[8:], "big") % self.m or 1
        for i in range(self.k):
            yield (a + i * step) % self.m

    def add(self, key):
        for pos in self.positions(key):
            self.bits[pos // 8] |= 1 << (pos % 8)

    def maybe(self, key):
        return all(self.bits[p // 8] & (1 << (p % 8)) for p in self.positions(key))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    n = 100000
    f = Bloom(n, 0.01)
    print(f.m, "bits,", len(f.bits), "bytes,", f.k, "probes")
    for start in (0, n):
        for i in range(start, start + n):
            f.add(f"receipt/{i}")
        size = start + n
        assert all(f.maybe(f"receipt/{i}") for i in range(size))
        hits = sum(f.maybe(f"absent/{i}") for i in range(n))
        expected = (1 - math.exp(-f.k * size / f.m)) ** f.k
        print(size, "members:", hits, "false positives out of", n,
              "expected rate", format(expected, ".2%"))

    # Choose a deterministic new key with a negative result before insertion.
    key = next(f"new/{i}" for i in range(1000) if not f.maybe(f"new/{i}"))
    required_snapshot = 201
    covered = 200
    assert not f.maybe(key)
    skip_lookup = covered >= required_snapshot and not f.maybe(key)
    assert not skip_lookup
    f.add(key)
    covered = 201
    assert covered >= required_snapshot and f.maybe(key)
    print("Stale negative at 200 bypassed, key visible at 201")


if __name__ == "__main__":
    main()
