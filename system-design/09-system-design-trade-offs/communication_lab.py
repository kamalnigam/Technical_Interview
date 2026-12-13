"""Compare response policies on a shared, deterministic FIFO settlement trace."""
from heapq import heapreplace
from math import ceil


def timeline(workers=12, service=80):
    # Times in ms. Every request commits a durable job after 20 ms.
    free = [0] * workers
    for start, interval in [(0, 10), (10000, 5), (20000, 10)]:
        for arrived in range(start, start + 10000, interval):
            finish = max(arrived + 20, free[0]) + service
            heapreplace(free, finish)
            yield arrived, finish


def summarize(trace, wait_until, deadline=300):
    # All cutoffs measured from original arrival. None means wait for finality.
    final = pending = timeout = occupied = 0
    for arrived, finish in trace:
        elapsed = finish - arrived
        if elapsed <= min(deadline, wait_until if wait_until is not None else deadline):
            final += 1
            occupied += elapsed
        elif wait_until is not None and wait_until < deadline:
            pending += 1
            occupied += wait_until
        else:
            timeout += 1
            occupied += deadline
    return final, pending, timeout, occupied / 1000


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    trace = list(timeline())
    times = sorted(done - start for start, done in trace)
    assert len(times) == 4000
    print("Completion p99 ms, last finish ms:", times[ceil(.99 * len(times)) - 1], trace[-1][1])
    print("policy: final, pending, timeout, total open request seconds")
    for label, cutoff in [("sync", None), ("accepted", 20), ("bounded", 200)]:
        result = summarize(trace, cutoff)
        assert sum(result[:3]) == 4000
        print(label, result)
    assert summarize(trace, 20) == (0, 4000, 0, 80)
    assert summarize(trace, None)[2] > 0
    assert summarize(trace, 200)[2] == 0
    assert summarize(list(timeline(workers=16)), None) == (4000, 0, 0, 400)
    print("16 workers, synchronous:", summarize(list(timeline(workers=16)), None))
