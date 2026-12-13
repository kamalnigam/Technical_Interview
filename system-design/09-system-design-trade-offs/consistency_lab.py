"""Single object, one ordered history and instantaneous reads at fixed times."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Replica:
    name: str
    applied: tuple  # (time in ms, order version) pairs

    def at(self, now):
        return max(version for time, version in self.applied if time <= now)


writer = Replica("writer", ((0, 41), (100, 42), (200, 43)))
east = Replica("east", ((0, 41), (110, 42), (350, 43)))
west = Replica("west", ((0, 41), (260, 42), (410, 43)))


def read(now, node, minimum=0, strict=False, writer_reachable=True):
    # The writer is assumed to have validated its authority.
    if not strict and node.at(now) >= minimum:
        return node.name, node.at(now)
    if writer_reachable and writer.at(now) >= minimum:
        return writer.name, writer.at(now)
    return "unavailable", None


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    for now, node, expected in [(150, west, (41, 42, 42)),
                                (230, east, (42, 42, 43)),
                                (370, east, (43, 43, 43)),
                                (380, west, (42, 42, 43)),
                                (450, west, (43, 43, 43))]:
        answers = (read(now, node), read(now, node, 42), read(now, node, strict=True))
        assert tuple(version for _, version in answers) == expected
        print(now, node.name, "local / minimum 42 / strict:", *answers)
    assert read(380, west, 43) == ("writer", 43)
    assert read(380, west, 43, writer_reachable=False) == ("unavailable", None)
    assert read(380, west, 42, writer_reachable=False) == ("west", 42)
    assert read(380, west, strict=True, writer_reachable=False) == ("unavailable", None)
    print("At 380 ms without writer: minimum 42 succeeds, minimum 43 and strict fail")
