"""One locale, immutable prefix candidates and a separate policy version."""
from collections import defaultdict
from unicodedata import normalize


def key(text):
    return normalize("NFC", " ".join(text.casefold().split()))


class Index:
    def __init__(self, rows, limit):
        self.prefix = defaultdict(list)
        for identity, label, score in sorted(rows, key=lambda r: (-r[2], r[0])):
            text = key(label)
            for length in range(1, len(text) + 1):
                bucket = self.prefix[text[:length]]
                if len(bucket) < limit:
                    bucket.append((identity, label))


class Policy:
    def __init__(self):
        self.version = 0
        self.blocked = set()
        self.until = 0

    def update(self, version, blocked, until):
        if version <= self.version:
            return False
        self.blocked = {key(label) for label in blocked}
        self.version, self.until = version, until
        return True

    def serve(self, index, query, now, count=3):
        if now >= self.until:
            return []
        result, seen = [], set()
        for identity, label in index.prefix.get(key(query), []):
            canonical = key(label)
            if canonical in self.blocked or canonical in seen:
                continue
            seen.add(canonical)
            result.append(identity)
            if len(result) == count:
                break
        return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    rows = [(1, "Café sale", 100), (2, "CAFE\u0301   SALE", 98),
            (3, "Cafe table", 90), (4, "Cafe chair", 90), (5, "Cafe mug", 80)]
    narrow, wide = Index(rows, 3), Index(rows, 5)
    local, isolated = Policy(), Policy()
    for policy in (local, isolated):
        assert policy.update(7, [], 30)
    assert local.serve(wide, "CAF", 0) == [1, 3, 4]
    assert local.update(8, ["café sale"], 40)
    assert not local.update(7, [], 60)
    assert local.serve(narrow, "caf", 12) == [3]
    assert local.serve(wide, "caf", 12) == [3, 4, 5]
    assert local.serve(wide, "cafe\u0301", 12) == []
    assert isolated.serve(wide, "caf", 29) == [1, 3, 4]
    assert isolated.serve(wide, "caf", 30) == []
    assert local.serve(wide, "caf", 40) == []
    print("Policy v8 filtered both forms. Top 3 returned [3], top 5 returned [3, 4, 5].")
    print("Old policy replay rejected. Isolated node stopped suggesting at second 30.")
