"""Illustrative rates and one synchronized expiration. Python standard library."""
from math import ceil


def origin_load(rate, hit_fraction, budget, refreshes=0):
    """One source read per miss, plus separately scheduled refreshes per second."""
    if min(rate, budget, refreshes) < 0 or not 0 <= hit_fraction <= 1:
        raise ValueError("invalid traffic or hit fraction")
    demand = rate * (1 - hit_fraction) + refreshes
    return round(demand, 6), round(max(0, demand - budget), 6)


def burst(rate, fetch_ms, workers):
    """Round-robin arrivals during [0, fetch_ms), first arrival at time zero."""
    if min(rate, fetch_ms, workers) <= 0:
        raise ValueError("positive rate, duration and worker count required")
    arrivals = ceil(rate * fetch_ms / 1000)
    return arrivals, min(workers, arrivals), 1


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    for hit, expected in [(0.96, (960, 0)), (0.925, (1800, 0)),
                          (0.90, (2400, 600)), (0, (24000, 22200))]:
        demand, excess = origin_load(24000, hit, 1800)
        assert (demand, excess) == expected
        print(f"{hit:.1%} hits: {demand:.0f} source reads/s, {excess:.0f} over budget")
    assert origin_load(24000, 0.925, 1800, 300) == (2100, 300)
    assert origin_load(24000, 0.9375, 1800, 300) == (1800, 0)
    loads = burst(3000, 80, 40)
    assert loads == (240, 40, 1)
    assert burst(10, 10, 40) == (1, 1, 1)
    print("Single-key fills without / per-process / shared coalescing:", loads)


if __name__ == "__main__":
    main()
