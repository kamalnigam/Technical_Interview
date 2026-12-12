"""Illustrative steady-state CPU budgets. No database or external packages needed."""
from math import ceil, isfinite


def capacity(list_ms, *, multiplier=1, writes=900, status=800, lists=3600,
             write_ms=6, status_ms=1, writer_cores=16, reader_cores=8,
             target=0.65, unavailable=1):
    """Input times are CPU milliseconds per operation, not elapsed response time.
    Readers are dedicated to list queries. Writer capacity is reserved separately.
    """
    values = (list_ms, multiplier, writes, status, lists, write_ms, status_ms,
              writer_cores, reader_cores, target)
    if (not all(isfinite(x) for x in values) or min(values) < 0
            or not 0 < target <= 1 or min(writer_cores, reader_cores) <= 0
            or type(unavailable) is not int or unavailable < 0):
        raise ValueError("Check workload, CPU budget and failure assumptions")
    primary = multiplier * (writes * write_ms + status * status_ms) / 1000
    read = multiplier * lists * list_ms / 1000
    limit = writer_cores * target
    active = ceil(read / (reader_cores * target))
    return dict(primary_cpu=round(primary, 4), list_cpu=round(read, 4),
                writer_margin=round(limit - primary, 4),
                fallback_margin=round(limit - primary - read, 4),
                readers_for_lists=active + unavailable if active else 0,
                writer_fits=primary <= limit)


if __name__ == "__main__":
    for label, cost, scale in [("baseline", 4, 1), ("indexed", 0.8, 1),
                               ("indexed 1.5x", 0.8, 1.5), ("indexed 2x", 0.8, 2)]:
        print(label, capacity(cost, multiplier=scale))
