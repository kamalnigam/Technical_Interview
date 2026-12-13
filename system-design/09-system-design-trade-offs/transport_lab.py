"""Deterministic long polls versus a continuously connected stream."""
from collections import Counter
from random import Random


def polls(events, until=120000, hold=25000, gap=100):
    # Start with one request open at t=0. Time is in ms. A timeout wins a tie.
    start = idx = expired = responses = 0
    waits = []
    while start <= until:
        deadline = start + hold
        next_event = events[idx] if idx < len(events) else float("inf")
        finish = min(deadline, max(start, next_event))
        if finish > until:
            break
        if finish == deadline:
            expired += 1
        else:
            responses += 1
            while idx < len(events) and events[idx] <= finish:
                waits.append(finish - events[idx])
                idx += 1
        start = finish + gap
    return expired, responses, idx, max(waits, default=0)


def reconnect(window, clients=60000, capacity=2000):
    rng = Random(17)
    arrivals = Counter(rng.randrange(window) for _ in range(clients))
    pending = peak = 0
    for second in range(window):
        pending = max(0, pending + arrivals[second] - capacity)
        peak = max(peak, pending)
    return max(arrivals.values()), peak, pending


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("empty responses, data responses, events delivered, max extra wait (ms)")
    for events in [[], [25050, 70000, 110000], list(range(1000, 120000, 1000)),
                   list(range(1000, 2000, 10))]:
        result = polls(events)
        assert result[2] == len(events) and result[3] <= 100
        print(result)
    assert polls([25000]) == (4, 1, 1, 100)
    assert polls([25050, 25060], until=26000) == (1, 1, 2, 50)
    assert reconnect(1) == (60000, 58000, 58000)
    print("retry window (s): busiest second, max waiting, remaining at window end")
    for window in (1, 30, 60):
        print(window, reconnect(window))
