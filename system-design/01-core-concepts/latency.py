"""Illustrative link budget and FIFO queue. Standard library only."""
from math import ceil


def fifo(groups, service_per_second=1000, budget_ms=150):
    """Each group is (request count, arrivals per second). No drops or retries."""
    if service_per_second <= 0 or budget_ms < 0:
        raise ValueError("Invalid service rate or deadline")
    arrival = finish = 0.0
    times = []
    for count, rate in groups:
        if count <= 0 or rate <= 0:
            raise ValueError("Supply positive counts and rates")
        for _ in range(count):
            finish = max(arrival, finish) + 1000 / service_per_second
            times.append(round(finish - arrival, 8))
            arrival += 1000 / rate
    times.sort()
    return tuple(times[ceil(p * len(times)) - 1] for p in (0.50, 0.99, 1)), sum(
        t <= budget_ms for t in times)


if __name__ == "__main__":
    for size in (8, 12):
        print(size, "KiB", 10800 * size * 1024 * 8 / 1e6, "Mbit/s")
    for name, workload in [("steady", [(8000, 800)]),
                           ("burst", [(1600, 1600), (6400, 6400 / 9)])]:
        percentiles, timely = fifo(workload)
        print(name, "p50/p99/max ms", percentiles, "timely", timely, "of 8000")
    print("At least one slow call:", 1 - 0.99 ** 20)
