"""Score a mature checkout cohort using event time in seconds. Python 3."""
from collections import defaultdict


def reconcile(confirmed, effects, watermark, deadline=120):
    """confirmed maps order to time. effects holds (order, durable_effect_id, time).
    The watermark is the inclusive time through which both histories are complete.
    A repeated observation of the same effect is harmless.
    """
    if deadline <= 0:
        raise ValueError("deadline must be positive")
    seen = defaultdict(dict)
    for order, effect, when in effects:
        if when > watermark:
            continue
        if order not in confirmed or when < confirmed[order]:
            raise ValueError("Check orphan effects or clock ordering")
        if seen[order].setdefault(effect, when) != when:
            raise ValueError("Conflicting timestamps for one durable effect")
    result = {k: set() for k in ("good", "late", "missing", "pending", "duplicate")}
    for order, start in confirmed.items():
        if start > watermark:
            continue
        times = list(seen[order].values())
        if len(times) > 1:
            result["duplicate"].add(order)
        if start + deadline > watermark:
            result["pending"].add(order)
        elif not times:
            result["missing"].add(order)
        elif min(times) > start + deadline:
            result["late"].add(order)
        else:
            result["good"].add(order)
    return result


if __name__ == "__main__":
    starts = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 100}
    records = [("A", "a1", 40), ("A", "a1", 40), ("B", "b1", 121),
               ("D", "d1", 120), ("D", "d2", 150), ("C", "c1", 200)]
    first = reconcile(starts, records, watermark=180)
    assert first == dict(good={"A", "D"}, late={"B"}, missing={"C"},
                         pending={"E"}, duplicate={"D"})
    second = reconcile(starts, records, watermark=240)
    assert second["late"] == {"B", "C"} and second["missing"] == {"E"}
    for cutoff, result in [(180, first), (240, second)]:
        print(cutoff, {k: sorted(v) for k, v in result.items()})
