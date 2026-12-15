"""Python 3.9+. First-wave demand model with a shared interval quota."""
from collections import Counter


def requests():
    for process in range(100):
        for _ in range(200):
            yield process, "hot"
        for offset in range(4):
            for _ in range(5):
                yield process, (process, offset)


def wave(owners, budget):
    # Hot key straddles membership views. Each cold key has one caller process.
    fills = Counter((process % owners, key) for process, key in requests())
    ordered = fills.most_common()  # Assume hot fills scheduled first.
    return min(budget, len(fills)), sum(n for _, n in ordered[budget:])


def install(current_epoch, floor, response_epoch, revision):
    return current_epoch == response_epoch and revision >= floor


if __name__ == "__main__":
    raw = list(requests())
    assert len(raw) == 22000 and len(set(raw)) == 500
    print("Raw requests", len(raw), "process-local fills", len(set(raw)))
    for owners, quota, expected in [
        (1, 22000, (401, 0)),
        (1, 200, (200, 1005)),
        (2, 200, (200, 1010)),
        (1, 40, (40, 1805)),
        (1, 0, (0, 22000)),
    ]:
        started, fallback = wave(owners, quota)
        assert (started, fallback) == expected
        print(owners, "views", quota, "quota", started, "starts", fallback, "fallbacks")
    assert not install(8, 42, 7, 42)
    assert not install(8, 42, 8, 41)
    assert install(8, 42, 8, 42)
    print("Obsolete owner and stale revision rejected")
