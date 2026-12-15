"""Python 3.9+. Model version ordering and coverage, not a consensus engine."""
from itertools import permutations

SNAPSHOT = (100, "color", "blue")
DELETE = (101, "color", None)
OTHER = (102, "size", "large")
RECREATE = (103, "color", "green")


class Stage:
    def __init__(self):
        self.rows = {}
        self.covered = set()

    def receive(self, event):
        position, key, value = event
        if position > self.rows.get(key, (-1, None))[0]:
            self.rows[key] = (position, value)
        self.covered.add(position)

    def ready(self, barrier):
        # One snapshot record and one event per source position in this model.
        return set(range(100, barrier + 1)) <= self.covered


def main():
    wrong = 0
    for order in permutations((SNAPSHOT, DELETE, OTHER)):
        naive = {}
        stage = Stage()
        for event in order:
            _, key, value = event
            naive[key] = value
            stage.receive(event)
        wrong += naive["color"] == "blue"
        assert stage.ready(102) and stage.rows["color"] == (101, None)
        stage.receive(RECREATE)
        stage.receive(DELETE)
        assert stage.rows["color"] == (103, "green")
    assert wrong == 3
    print("Resurrections across six orders: arrival order", wrong, "versioned", 0)
    stage = Stage()
    stage.receive(SNAPSHOT)
    stage.receive(OTHER)
    assert max(stage.covered) == 102 and not stage.ready(102)
    stage.receive(DELETE)
    assert stage.ready(102) and stage.rows["color"] == (101, None)
    print("Promotion blocked until missing delete arrived")
    del stage.rows["color"]  # Deliberately unsafe tombstone collection.
    stage.receive(SNAPSHOT)
    assert stage.rows["color"] == (100, "blue")
    print("Premature marker removal reproduced stale resurrection")


if __name__ == "__main__":
    main()
