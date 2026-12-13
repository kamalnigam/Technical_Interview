"""Open-loop arrivals and one serial batch writer. Times in microseconds."""
from bisect import bisect_right
from math import ceil


def simulate(rate, limit, timer_ms, seconds=10):
    arrivals = [i * 1000000 // rate for i in range(rate * seconds)]
    free = index = batches = 0
    latency = []
    while index < len(arrivals):
        last = min(index + limit, len(arrivals)) - 1
        deadline = arrivals[index] + timer_ms * 1000
        ready = min(deadline, arrivals[last]) if last - index + 1 == limit else deadline
        start = max(free, ready)
        stop = min(index + limit, bisect_right(arrivals, start))
        assert stop > index
        free = start + 4000 + 1000 * (stop - index)
        latency.extend(free - a for a in arrivals[index:stop])
        index = stop
        batches += 1
    latency.sort()
    timely = bisect_right(latency, 50000)
    return (batches, round(latency[ceil(.99 * len(latency)) - 1] / 1000, 2),
            round(timely * 100 / len(latency), 2), round(max(0, free / 1000 - seconds * 1000), 2))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("rate size timer_ms | batches p99_ms within_50ms_pct drain_after_test_ms")
    for rate in (100, 500, 900):
        for size, timer in [(1, 0), (8, 50), (8, 10), (32, 50), (32, 10)]:
            print(rate, size, timer, "|", *simulate(rate, size, timer))
    assert simulate(100, 1, 0) == (1000, 5, 100, 0)
    assert simulate(500, 1, 0)[-1] == 15000
    assert simulate(500, 32, 10)[2] == 100
    assert simulate(900, 32, 10)[1] > 50
    for rate in (100, 500):
        assert simulate(rate, 8, 10) == simulate(rate, 32, 10)
    # Two independently scheduled writers under an even and a skewed split.
    for split in [(450, 450), (630, 270)]:
        results = [simulate(r, 32, 10) for r in split]
        assert all(row[2] == 100 for row in results)
        print("independent writers", split, "p99 ms", [row[1] for row in results])
