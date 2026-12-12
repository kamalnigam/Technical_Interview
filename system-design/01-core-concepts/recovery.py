"""Tabletop exercise only. No network connections or database operations."""
from typing import NamedTuple, Optional


class Evidence(NamedTuple):
    fenced: bool
    lineage_verified: bool
    required: Optional[int]  # proven upper bound of acknowledged commits
    durable: int          # positions are consecutive in this fictional history
    applied: int
    protection_ready: bool
    keyed_probe_ok: bool


def gate(e):
    if not 0 <= e.applied <= e.durable or (e.required is not None and e.required < 0):
        raise ValueError("Inconsistent evidence")
    if not e.fenced:
        return "HOLD: old writer may still accept work"
    if not e.lineage_verified or e.required is None:
        return "HOLD: commit history unverified"
    if e.durable < e.required:
        return "HOLD: acknowledged history missing"
    if e.applied < e.required:
        return "WAIT: replay incomplete"
    if not e.protection_ready:
        return "WAIT: protection for new commits missing"
    if not e.keyed_probe_ok:
        return "WAIT: application verification incomplete"
    return "READY for limited traffic"


if __name__ == "__main__":
    c = Evidence(False, True, 105, 102, 102, False, False)
    b = Evidence(True, True, 105, 105, 103, False, False)
    replayed = b._replace(applied=105)
    protected = replayed._replace(protection_ready=True)
    for sec, candidate, state in [
        (5, "C", c), (12, "C", c._replace(fenced=True)),
        (18, "B", b), (22, "B", replayed), (35, "B", protected),
        (39, "B", protected._replace(keyed_probe_ok=True)),
    ]:
        print(sec, candidate, gate(state))
