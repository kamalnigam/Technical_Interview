"""Compare ordered delivery with independent snapshots on a fixed offline trace."""
from math import isfinite


def score(sent, arrivals, samples, ordered, max_age=150):
    """Times are ms on one simulated clock. None means a missing update."""
    if len(sent) != len(arrivals) or max_age < 0:
        raise ValueError("Invalid trace size or freshness threshold")
    if any(not isfinite(t) or t < 0 for t in sent + samples):
        raise ValueError("Invalid time")
    if any(x >= y for x, y in zip(sent, sent[1:])):
        raise ValueError("Expected strictly increasing send times")
    events = []
    barrier = 0
    for seq, (start, arrival) in enumerate(zip(sent, arrivals)):
        if arrival is not None and (not isfinite(arrival) or arrival < start):
            raise ValueError("Invalid arrival time")
        if ordered:
            # An unrecovered gap prevents delivery of all later bytes.
            barrier = max(barrier, float("inf") if arrival is None else arrival)
            events.append((barrier, seq))
        elif arrival is not None:
            events.append((arrival, seq))
    results = []
    for now in samples:
        latest = max((seq for time, seq in events if time <= now), default=None)
        age = now - sent[latest] if latest is not None else None
        results.append((now, latest, age, age is not None and age <= max_age))
    return results


if __name__ == "__main__":
    starts = [0, 100, 200, 300, 400, 500]
    checks = [50, 150, 250, 350, 450, 550]
    for mode, arrival in [(True, [30, 470, 230, 330, 430, 530]),
                          (False, [30, None, 230, 330, 430, 530])]:
        rows = score(starts, arrival, checks, mode)
        print("ordered" if mode else "snapshots", rows)
        print("fresh samples:", sum(row[3] for row in rows), "/", len(rows))
