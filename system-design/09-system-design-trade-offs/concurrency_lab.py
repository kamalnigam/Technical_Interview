"""Deterministic closed batch. Each job holds a slot through CPU and I/O."""
from heapq import heapify, heappop, heappush


def batch(slots, cores, jobs=1000, cpu_ms=10, wait_ms=90):
    if min(slots, cores, jobs, cpu_ms) < 1 or wait_ms < 0:
        raise ValueError("positive counts and CPU time, nonnegative wait required")
    free_slots = [0] * slots
    free_cores = [0] * cores
    heapify(free_slots)
    heapify(free_cores)
    for _ in range(jobs):
        admitted = heappop(free_slots)
        start = max(admitted, heappop(free_cores))
        end = start + cpu_ms
        heappush(free_cores, end)
        heappush(free_slots, end + wait_ms)
    makespan = max(free_slots)
    return makespan, round(jobs * 1000 / makespan, 2)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("slots cores | elapsed ms, completions/s")
    for slots, cores in [(1, 1), (10, 1), (40, 1), (10, 4), (40, 4), (80, 4)]:
        elapsed, rate = batch(slots, cores)
        assert rate <= min(slots * 10, cores * 100)
        print(slots, cores, "|", elapsed, rate)
    assert batch(1, 1) == (100000, 10)
    assert batch(10, 1) == batch(40, 1)
    assert batch(40, 4) == batch(80, 4)
    assert batch(40, 4, wait_ms=0) == (2500, 400)
    assert batch(40, 4, wait_ms=190)[0] > batch(40, 4)[0]
    print("40 slots, 4 cores, 190 ms wait:", batch(40, 4, wait_ms=190))
