"""Restore a local running total from a snapshot and a retained input suffix."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path
from tempfile import TemporaryDirectory


@dataclass(frozen=True)
class Snapshot:
    position: int
    cents: int


def restore(base, log, target):
    if base.position > target:
        raise ValueError("checkpoint ahead of target")
    cents = base.cents
    for position in range(base.position + 1, target + 1):
        if position not in log:
            raise ValueError(f"missing input at position {position}")
        cents += log[position]
    return Snapshot(target, cents)


def recovery_seconds(age, fixed=30, arrivals=2000, replay=5000):
    if replay <= arrivals:
        return float("inf")
    return fixed + arrivals * (age + fixed) / (replay - arrivals)


def run(folder):
    # One ordered partition. Positions are consecutive, each movement unique.
    log = {1: 1200, 2: 800, 3: 500, 4: 700, 5: -200}
    checkpoint = folder / "checkpoint.json"
    checkpoint.write_text(json.dumps(asdict(restore(Snapshot(0, 0), log, 2))))
    current = restore(Snapshot(0, 0), log, 4)
    assert current == Snapshot(4, 3200)
    # Worker loses its in-memory state. A separate broker cursor still says 4.
    del current
    saved = Snapshot(**json.loads(checkpoint.read_text()))
    recovered = restore(saved, log, 5)
    skipped = restore(Snapshot(4, saved.cents), log, 5)
    doubled = restore(Snapshot(2, 3200), log, 5)
    assert recovered == Snapshot(5, 3000)
    assert skipped.cents == 1800 and doubled.cents == 4200
    print("Correct pair:", recovered, "cursor ahead:", skipped.cents,
          "cursor behind:", doubled.cents)
    assert restore(recovered, {}, 5) == recovered
    try:
        restore(saved, {4: 700, 5: -200}, 5)
    except ValueError as exc:
        assert str(exc) == "missing input at position 3"
        print("Recovery blocked:", exc)
    else:
        raise AssertionError("gap accepted")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    with TemporaryDirectory() as directory:
        run(Path(directory))
    assert recovery_seconds(45) == 80
    assert recovery_seconds(60) == 90 < recovery_seconds(61)
    assert recovery_seconds(45, replay=2000) == float("inf")
    print("Recovery target met at checkpoint age 60 s, missed at 61 s")
