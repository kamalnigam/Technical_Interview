"""Offline capacity model for periodic delivery-status polling. Python 3.9+."""
from math import ceil


def model(residence, interval, *, submissions=120, zones=2, instances=6,
          per_instance=1500, status_limit=9000, retries=0, other=1800):
    """Deterministic residence. First poll at interval, final poll sees completion.
    Each status attempt uses one backend lookup. No cache or request coalescing.
    """
    if min(residence, interval, submissions, zones, instances, per_instance,
           status_limit) <= 0 or min(retries, other) < 0:
        raise ValueError("Invalid demand or capacity")
    polls = submissions * ceil(residence / interval)
    attempts = polls * (1 + retries)
    demand = other + submissions + attempts
    return dict(polls=polls, status_attempts=round(attempts, 3),
                total=round(demand, 3),
                edge_margin=round(zones * instances * per_instance - demand, 3),
                status_margin=round(status_limit - attempts, 3))


if __name__ == "__main__":
    for label, duration, period, retries in [
        ("normal", 90, 5, 0), ("backlog", 600, 5, 0),
        ("backlog plus retries", 600, 5, 0.2),
        ("slower polling", 600, 15, 0.2),
    ]:
        print(label, model(duration, period, retries=retries))
