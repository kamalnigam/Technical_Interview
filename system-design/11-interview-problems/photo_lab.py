"""Python 3.9+. Removal commits just after t=0. All times are seconds."""
from itertools import product

TTL = 20


def permits(viewer, revision_floor, now, expiry):
    # Existing approval for viewer A at revision 17.
    return viewer == "A" and revision_floor <= 17 and now < expiry


def publish(job_generation, current_generation, active):
    return active and job_generation == current_generation


if __name__ == "__main__":
    cases = violations = 0
    worst = 0
    for age, authority, edge, issued in product(
            range(20), range(-2, 3), range(-2, 3), range(25)):
        parent = -age + authority + TTL
        local_now = issued + edge
        if local_now >= parent:
            continue
        cases += 1
        fresh = local_now + TTL
        inherited = min(fresh, parent)
        worst = max(worst, inherited - edge)
        violations += permits("A", 17, 30 + edge, fresh)
        assert not permits("A", 17, 30 + edge, inherited)
    assert worst == 24 and violations > 0
    assert not permits("B", 17, 1, 20)
    assert not permits("A", 18, 1, 20)
    assert permits("A", 17, 1, 20)
    assert not publish(6, 6, False)
    assert not publish(6, 7, True)
    assert publish(7, 7, True)
    print(cases, "valid issuance cases,", violations, "unsafe renewals at t=30")
    print("Inherited expiry bound", worst, "seconds. Identity and generation checks passed.")
