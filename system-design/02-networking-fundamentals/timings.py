"""Decompose synthetic cumulative timings for one fresh direct HTTPS/TCP request."""
from math import isfinite

PHASES = ("lookup", "tcp", "tls", "after_tls_to_first_byte", "body")
SAMPLES = {
    "baseline": (8, 28, 55, 112, 132),
    "slow_lookup": (188, 208, 235, 292, 312),
    "slow_connect": (8, 208, 235, 292, 312),
    "slow_handshake": (8, 28, 235, 292, 312),
    "slow_first_byte": (8, 28, 55, 292, 312),
    "slow_body": (8, 28, 55, 112, 312),
}


def phases(marks):
    if len(marks) != len(PHASES):
        raise ValueError("Expected five cumulative timings in ms")
    previous = 0
    result = {}
    for label, value in zip(PHASES, marks):
        if not isfinite(value) or value < previous:
            raise ValueError("Expected finite, nondecreasing timestamps")
        result[label] = value - previous
        previous = value
    return result


if __name__ == "__main__":
    base = phases(SAMPLES["baseline"])
    for name, marks in SAMPLES.items():
        parts = phases(marks)
        changes = {k: v - base[k] for k, v in parts.items() if v != base[k]}
        print(name, "total_ms", marks[-1], "phase_ms", list(parts.values()),
              "delta_ms", changes)
