"""Offline comparison. One unit per request, integer milliseconds, no real traffic."""
from collections import deque


def compare(arrivals, limit=10, period=1000, burst=4, wait=300):
    """Return accepted (arrival, dispatch) pairs for each policy."""
    if min(limit, period, burst) <= 0 or wait < 0 or period % limit:
        raise ValueError("Use positive inputs and an integral spacing in ms")
    results = {name: [] for name in ("fixed", "rolling", "token", "shaper")}
    window, used, previous, next_free = -1, 0, 0, 0
    log = deque()
    # One token costs 'period' units. Each millisecond earns 'limit' units.
    credit = burst * period
    for t in arrivals:
        if type(t) is not int or t < previous:
            raise ValueError("Expected nondecreasing nonnegative integer times")
        if t // period != window:
            window, used = t // period, 0
        if used < limit:
            used += 1
            results["fixed"].append((t, t))
        while log and log[0] <= t - period:
            log.popleft()
        if len(log) < limit:
            log.append(t)
            results["rolling"].append((t, t))
        credit = min(burst * period, credit + (t - previous) * limit)
        previous = t
        if credit >= period:
            credit -= period
            results["token"].append((t, t))
        dispatch = max(t, next_free)
        if dispatch - t <= wait:
            results["shaper"].append((t, dispatch))
            next_free = dispatch + period // limit
    return results


def distributed(demand, budget):
    """One fixed interval. Compare replicated caps, static shares and one counter."""
    if not demand or budget < 0 or min(demand) < 0:
        raise ValueError("Invalid quota inputs")
    share, extra = divmod(budget, len(demand))
    return (sum(min(n, budget) for n in demand),
            sum(min(n, share + (i < extra)) for i, n in enumerate(demand)),
            min(sum(demand), budget))


if __name__ == "__main__":
    trace = [990] * 10 + [1010] * 10 + [1110, 1210, 1310, 1410]
    for name, pairs in compare(trace).items():
        print(name, "accepted", len(pairs), "dispatched at", [t for _, t in pairs])
    for traffic in ([1200, 0, 0], [600, 600, 600], [400, 400, 400]):
        print(traffic, "replicated, split, shared:", distributed(traffic, 1200))
