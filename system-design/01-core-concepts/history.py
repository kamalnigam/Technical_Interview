"""Tiny linearizability checker for completed operations on one stock counter."""
from itertools import permutations
from typing import NamedTuple


class Op(NamedTuple):
    name: str
    start: int
    end: int
    kind: str
    result: int  # read -> remaining units, reserve -> 1 for success or 0 if empty


def witness(history, stock=1):
    """Return a valid sequential order, or None. Times are distinct trace events."""
    if stock < 0 or len(history) > 8:
        raise ValueError("Use nonnegative stock and at most eight operations")
    times = [t for op in history for t in (op.start, op.end)]
    if len(set(times)) != len(times) or len({op.name for op in history}) != len(history):
        raise ValueError("Provide distinct event positions and operation names")
    for op in history:
        if op.start >= op.end or op.kind not in ("read", "reserve"):
            raise ValueError("Invalid operation")
    for order in permutations(history):
        remaining = stock
        for i, op in enumerate(order):
            if any(other.end < op.start for other in order[i + 1:]):
                break  # This order would put a completed predecessor too late.
            expected = remaining if op.kind == "read" else int(remaining > 0)
            if op.result != expected:
                break
            if op.kind == "reserve":
                remaining -= expected
        else:
            return tuple(op.name for op in order)
    return None


if __name__ == "__main__":
    east = Op("East", 2, 5, "reserve", 1)
    cases = [
        ("overlapping read", Op("West", 1, 6, "read", 1), ("West", "East")),
        ("later stale read", Op("West", 6, 7, "read", 1), None),
        ("later fresh read", Op("West", 6, 7, "read", 0), ("East", "West")),
        ("double sale", Op("West", 3, 4, "reserve", 1), None),
        ("one winner", Op("West", 3, 4, "reserve", 0), ("East", "West")),
    ]
    for label, west, expected in cases:
        result = witness([east, west])
        assert result == expected
        print(label, result if result else "no legal order")
