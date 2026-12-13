"""Illustrative three-zone fleet sizing with exact arithmetic. No cloud access."""
from fractions import Fraction
from math import ceil


# Safe requests/s per instance, hourly cost in tenths of a unit, DB pool limit.
SHAPES = {"small": (1200, 10, 10), "large": (3400, 28, 24)}


def size(shape, peak, busiest_percent=55, spare=0, session_budget=210):
    if peak <= 0 or not 50 <= busiest_percent <= 100 or spare < 0:
        raise ValueError("Check peak, surviving-zone share and spare count")
    rate, price, pool = SHAPES[shape]
    demand = Fraction(peak * busiest_percent, 100)
    per_zone = ceil(demand / rate) + spare
    fleet = 3 * per_zone
    sessions = fleet * pool
    margin = (per_zone - spare) * rate - demand
    return fleet, fleet * price / 10, sessions, sessions <= session_budget, margin


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("shape peak busiest% spare | fleet cost sessions fits busy-zone-margin")
    for peak, share, spare in [(12000, 50, 0), (12000, 55, 0),
                               (12000, 60, 0), (12000, 55, 1), (13600, 55, 0)]:
        for shape in SHAPES:
            print(shape, peak, share, spare, "|", *size(shape, peak, share, spare))
    assert size("small", 12000) == (18, 18, 180, True, 600)
    assert size("large", 12000) == (6, 16.8, 144, True, 200)
    assert size("large", 12000, 55, 1) == (9, 25.2, 216, False, 200)
    assert size("small", 13600) == (21, 21, 210, True, 920)
    for shape, boundary in [("large", 12363), ("small", 13090)]:
        assert size(shape, boundary + 1)[0] == size(shape, boundary)[0] + 3
    print("Both one-request-per-second boundary checks passed")
    # Separate sensitivity case: 20% of requests hold a connection for 40 ms.
    demand = 12000 * Fraction(55, 100) * Fraction(20, 100) * Fraction(40, 1000)
    for shape in SHAPES:
        slots = size(shape, 12000)[0] // 3 * SHAPES[shape][2]
        print(shape, "busy zone:", float(demand), "mean checkouts vs", slots, "slots")
        assert (demand < slots) == (shape == "small")


if __name__ == "__main__":
    main()
