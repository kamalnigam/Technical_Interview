"""Illustrative steady-state bounds for the flash-sale interview. Python 3."""
from math import ceil


def model(rps=12000, write_share=0.10, hit_rate=0.95, hot_share=0.15,
          retry_fraction=0.0, lock_ms=8.0, replica_limit=900, zones=3,
          read_limit=2000, write_limit=1800):
    """Retries here are extra read attempts only. Each miss costs one read."""
    assert rps > 0 and zones >= 2 and min(lock_ms, replica_limit, read_limit, write_limit) > 0
    assert all(0 <= p <= 1 for p in (write_share, hit_rate, hot_share, retry_fraction))
    writes = rps * write_share
    reads = (rps - writes) * (1 + retry_fraction)
    misses = reads * (1 - hit_rate)
    hot = writes * hot_share
    per_zone = ceil((reads + writes) / ((zones - 1) * replica_limit))
    return dict(instances=per_zone * zones, misses=round(misses, 2),
                writes=round(writes, 2), hot=round(hot, 2),
                hot_limit=round(1000 / lock_ms, 2),
                read_load=round(misses / read_limit, 3),
                write_load=round(writes / write_limit, 3),
                hot_load=round(hot * lock_ms / 1000, 3))


if __name__ == "__main__":
    for name, changes in [
        ("peak", {}), ("cold", dict(hit_rate=0.70)),
        ("retries", dict(hit_rate=0.70, retry_fraction=0.2)),
        ("shorter lock", dict(lock_ms=4)),
    ]:
        print(name, model(**changes))
