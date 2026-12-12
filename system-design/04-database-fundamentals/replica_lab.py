"""Model contiguous log prefixes on one history. No network or database needed."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Replica:
    name: str
    written: int
    flushed: int
    applied: int

    def __post_init__(self):
        if not 0 <= self.applied <= self.flushed <= self.written:
            raise ValueError("invalid log positions")


def ready(local_flush, replicas, position, mode, required=1):
    """Would this commit satisfy local durability and the selected remote gate?"""
    if local_flush < position:
        return False
    if mode == "local":
        return True
    if required < 1 or len({r.name for r in replicas}) != len(replicas):
        raise ValueError("use distinct replicas and a positive threshold")
    field = {"remote_write": "written", "on": "flushed",
             "remote_apply": "applied"}[mode]
    return sum(getattr(r, field) >= position for r in replicas) >= required


def route(replicas, minimum, writer_available):
    for replica in replicas:
        if replica.applied >= minimum:
            return replica.name
    return "writer" if writer_available else "retry"


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    commit = 105
    a = Replica("A", 105, 105, 101)
    b = Replica("B", 105, 103, 103)
    pair = [a, b]
    for mode, expected in [("remote_write", (True, True)),
                           ("on", (True, False)),
                           ("remote_apply", (False, False))]:
        result = tuple(ready(105, pair, commit, mode, n) for n in (1, 2))
        assert result == expected
        print(mode, "ANY 1 / ANY 2", result)
    assert ready(105, [], commit, "local")
    assert not ready(104, pair, commit, "on")
    assert not ready(105, [], commit, "on")
    assert route(pair, commit, True) == "writer"
    assert route(pair, commit, False) == "retry"
    # After loss of volatile buffers, B can recover only through 103.
    recovered_b = Replica("B", b.flushed, b.flushed, b.flushed)
    assert route([recovered_b], commit, False) == "retry"
    caught_up = Replica("A", 105, 105, 105)
    assert ready(105, [caught_up, b], commit, "remote_apply")
    assert route([b, caught_up], commit, False) == "A"
    print("Before replay: writer or retry. After replay: A")


if __name__ == "__main__":
    main()
