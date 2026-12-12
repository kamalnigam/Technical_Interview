"""Synthetic checkout concurrency lab. No real traffic or sleeping."""
from heapq import heappush, heappop


def release(heap, now):
    while heap and heap[0] <= now:
        heappop(heap)


def simulate(isolated, timeout_ms, slow_ms=500):
    """One request every 1/1200 s. Six ticks per ms avoids rounding drift."""
    if min(timeout_ms, slow_ms) <= 0:
        raise ValueError("Durations must be positive")
    required, optional = [], []
    results = dict(full=0, degraded=0, rejected=0, late=0)
    for n in range(12000):
        now = 5 * n
        release(required, now)
        # Compare 96 shared permits with 64 required and 32 optional.
        if len(required) >= (64 if isolated else 96):
            results["rejected"] += 1
            continue
        committed = now + 40 * 6
        release(optional, committed)
        if isolated:
            heappush(required, committed)
        if isolated and len(optional) >= 32:
            results["degraded"] += 1
            continue
        service = slow_ms if 2000 * 6 <= committed < 6000 * 6 else 20
        elapsed = min(service, timeout_ms)
        heappush(optional if isolated else required, committed + elapsed * 6)
        results["full" if service <= timeout_ms else "degraded"] += 1
        # One target for latency, independent of the optional content outcome.
        if 40 + elapsed > 300:
            results["late"] += 1
    assert sum(results[k] for k in ("full", "degraded", "rejected")) == 12000
    return results


if __name__ == "__main__":
    for split in (False, True):
        for timeout in (500, 60):
            print("split" if split else "shared", timeout, simulate(split, timeout))
