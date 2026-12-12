"""Enumerate minimal failure combinations in a small checkout model. Python 3."""
from itertools import combinations

ZONES = ("A", "B", "C")
EVENTS = ZONES + ("config", "identity", "controller")


def serves(failed, *, peak=12000, per_zone=7200, cached_config=False,
           fresh_credentials=False):
    """Can we serve peak after the permitted recovery interval?
    A starts as writer. B and C are eligible survivors in this simplified model.
    'identity' means token issuance is unavailable. Existing tokens may still work.
    """
    live = set(ZONES) - set(failed)
    capacity = len(live) * per_zone >= peak
    copies = len(live) >= 2
    writer = "A" in live or "controller" not in failed
    config = "config" not in failed or cached_config
    auth = "identity" not in failed or not fresh_credentials
    return capacity and copies and writer and config and auth


def minimal(**settings):
    if not serves(set(), **settings):
        raise ValueError("Baseline already fails")
    cuts = []
    for size in range(1, len(EVENTS) + 1):
        for group in combinations(EVENTS, size):
            failed = set(group)
            if any(cut <= failed for cut in cuts):
                continue
            if not serves(failed, **settings):
                cuts.append(failed)
    return [tuple(sorted(cut)) for cut in cuts]


if __name__ == "__main__":
    for name, settings in [
        ("warm", {}),
        ("renewal", dict(fresh_credentials=True)),
        ("warm with local config", dict(cached_config=True)),
        ("reduced capacity", dict(per_zone=5400)),
    ]:
        print(name, minimal(**settings))
