"""Deterministic routing comparison. Times are integer milliseconds."""
from heapq import heappop, heappush
from math import ceil


def simulate(policy, service=(20, 20, 20, 100), count=12000, slots=10,
             deadline=100):
    """One arrival per ms. Each backend has a private FIFO and identical slots."""
    if policy not in ("round_robin", "least_outstanding", "weighted"):
        raise ValueError("Unknown policy")
    if len(service) != 4 or min(service) <= 0 or min(count, slots, deadline) <= 0:
        raise ValueError("Invalid scenario")
    workers = [[0] * slots for _ in service]
    pending = [[] for _ in service]
    assigned = [0] * len(service)
    latencies = []
    # Static 5:5:5:1 weights calibrated to the default service times.
    cycle = (0, 1, 2) * 5 + (3,)
    for now in range(count):
        for q in pending:
            while q and q[0] <= now:
                heappop(q)
        if policy == "round_robin":
            dest = now % len(service)
        elif policy == "weighted":
            dest = cycle[now % len(cycle)]
        else:
            # Rotate tie preference. All in-flight and queued work is visible.
            dest = min(range(len(service)),
                       key=lambda i: (len(pending[i]), (i - now) % len(service)))
        start = max(now, heappop(workers[dest]))
        end = start + service[dest]
        heappush(workers[dest], end)
        heappush(pending[dest], end)
        assigned[dest] += 1
        latencies.append(end - now)
    latencies.sort()
    return assigned, latencies[ceil(0.99 * count) - 1], sum(
        value <= deadline for value in latencies)


if __name__ == "__main__":
    for times in [(20, 20, 20, 100), (100, 20, 20, 20), (20, 20, 20, 20)]:
        for name in ("round_robin", "weighted", "least_outstanding"):
            print(times, name, simulate(name, times))
