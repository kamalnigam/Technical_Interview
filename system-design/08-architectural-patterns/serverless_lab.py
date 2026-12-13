"""Fluid capacity model using one-second intervals and full batches."""
from fractions import Fraction
from math import ceil


def burst(concurrency, batch_ms, ramp=0, batch_size=10):
    backlog = 0
    for second in range(60):
        active = min(concurrency, ramp * (second + 1)) if ramp else concurrency
        capacity = Fraction(active * batch_size * 1000, batch_ms)
        backlog = max(0, backlog + 1200 - capacity)
    steady = Fraction(concurrency * batch_size * 1000, batch_ms)
    drain = steady - 400
    recovery = 0 if not backlog else (ceil(backlog / drain) if drain > 0 else None)
    return steady, backlog, recovery


def record_attempts(partial):
    remaining = list(range(10))
    attempts = 0
    for delivery in range(1, 4):
        attempts += len(remaining)
        failed = [item for item in remaining if item == 7 and delivery < 3]
        if not failed:
            return attempts
        if partial:
            remaining = failed
    raise AssertionError("unfinished batch")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("concurrency, ms, ramp: capacity/s, queued at 60s, seconds after burst to clear")
    for args, expected in [((40, 500, 0), (800, 24000, 60)),
                           ((40, 500, 5), (800, 26800, 67)),
                           ((40, 800, 0), (500, 42000, 420)),
                           ((40, 1000, 0), (400, 48000, None)),
                           ((60, 500, 0), (1200, 0, 0))]:
        result = burst(*args)
        assert result == expected
        print(*args, ":", *result)
    # A single bad item becomes processable on the third delivery.
    whole = record_attempts(False)
    partial = record_attempts(True)
    assert (whole, partial) == (30, 12)
    print("Record attempts with whole vs partial retry:", whole, partial)
