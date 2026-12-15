"""Python 3.9+. Revocation commits immediately after observation at t=0."""
from itertools import product

TTL = 45
POLL = 5
LIMIT = 60


def expiry(authority_offset, gateway_offset, delay, from_receipt):
    # Real time at which the gateway clock reaches the decision deadline.
    if from_receipt:
        return delay + TTL
    return authority_offset + TTL - gateway_offset


def accept(now, deadline, revision, floor):
    return now < deadline and revision >= floor


if __name__ == "__main__":
    cases = list(product(range(-2, 3), range(-2, 3), range(36)))
    for receipt in (True, False):
        deadlines = [expiry(a, g, d, receipt) for a, g, d in cases]
        worst = max(deadlines)
        print("receipt" if receipt else "observation", len(cases),
              "cases, latest expiry", worst, "stream bound", worst + POLL)
        assert worst == (80 if receipt else 49)
        assert (worst + POLL <= LIMIT) == (not receipt)
    assert accept(35, 45, 7, 7)
    assert not accept(35, 45, 7, 8)
    assert not accept(45, 45, 7, 7)
    print("Revision floor and exact expiry checks passed")
