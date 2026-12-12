"""Request-weighted checkout SLO arithmetic. Examples, not production telemetry."""
from decimal import Decimal
from math import floor


def budget(total, target, already_bad, incidents):
    """Each incident is (seconds, unique operations/s, fraction missing deadline).
    Use disjoint cohorts of operations. Counts here assume constant rates.
    """
    target = Decimal(str(target))
    if not (0 < target < 1 and total > 0 and 0 <= already_bad <= total):
        raise ValueError("Check target and operation counts")
    allowed = floor(total * (1 - target))
    incident_bad = Decimal(0)
    seen = 0
    for seconds, rate, fraction in incidents:
        fraction = Decimal(str(fraction))
        if seconds < 0 or rate < 0 or not 0 <= fraction <= 1:
            raise ValueError("Check incident inputs")
        seen += seconds * rate
        incident_bad += seconds * rate * fraction
    if already_bad + seen > total:
        raise ValueError("Cohorts exceed the total")
    bad = already_bad + incident_bad
    return allowed, incident_bad, allowed - bad, 100 * (1 - bad / total)


if __name__ == "__main__":
    cases = {
        "peak": [(45, 1200, 1)],
        "quiet": [(45, 40, 1)],
        "partial": [(45, 1200, 0.25)],
        "recovery tail": [(45, 1200, 1), (60, 1200, 0.10)],
    }
    for label, events in cases.items():
        limit, lost, left, pct = budget(120_000_000, "0.999", 70_000, events)
        print(f"{label:14} limit={limit} incident={lost} remaining={left} SLI={pct:.6f}%")
