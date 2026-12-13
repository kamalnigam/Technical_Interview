"""One UTC day, with minute offsets relative to the following midnight."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Movement:
    key: str
    minute: int
    cents: int


# (arrival minute, immutable ledger movement). A reversal has its own ID.
a = Movement("A", -10, 1200)
feed = [(-9, a), (-1, Movement("B", -2, 800)),
        (0, Movement("C", 0, 900)), (2, a),
        (4, Movement("D", -1, 500)), (18, Movement("E", -3, 700)),
        (37, Movement("F", -1, -200))]


def unique(rows):
    seen = {}
    for row in rows:
        if row.key in seen and seen[row.key] != row:
            raise ValueError("conflicting movement identity")
        seen[row.key] = row
    return seen


def batch(cutoff):
    visible = unique(row for arrival, row in feed if arrival <= cutoff)
    return sum(row.cents for row in visible.values() if -1440 <= row.minute < 0)


def incremental():
    seen, total = {}, 0
    for arrival, row in feed:
        if row.key in seen:
            if seen[row.key] != row:
                raise ValueError("conflicting movement identity")
        else:
            seen[row.key] = row
            if -1440 <= row.minute < 0:
                total += row.cents
        yield arrival, total


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    history = list(incremental())
    for cutoff, expected in [(0, 2000), (5, 2500), (30, 3200), (60, 3000)]:
        stream = [amount for arrival, amount in history if arrival <= cutoff][-1]
        assert batch(cutoff) == stream == expected
        print("cutoff", cutoff, "batch", batch(cutoff), "stream", stream)
    assert batch(60) - batch(30) == -200
    arrival_total = sum(row.cents for arrival, row in feed if -1440 <= arrival < 0)
    assert arrival_total == 2000
    print("Arrival-day total:", arrival_total, "late adjustment after close:", -200)
    try:
        unique([a, Movement("A", -10, 999)])
    except ValueError:
        print("Rejected conflicting duplicate")
    else:
        raise AssertionError("conflicting movement accepted")
