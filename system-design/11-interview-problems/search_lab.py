"""Python 3.9+. One policy partition with known aliases mapped to D."""
from itertools import permutations


class Region:
    def __init__(self):
        self.position = 40
        self.pending = set()
        self.floor = 7
        self.deadline = 45

    def receive(self, position):
        if position > self.position:
            self.pending.add(position)
        while self.position + 1 in self.pending:
            self.position += 1
            self.pending.remove(self.position)
            if self.position == 41:
                self.floor = None  # D withdrawn
            elif self.position == 43:
                self.floor = 8  # D explicitly restored

    def certify(self, checkpoint, observed):
        if checkpoint != self.position:
            return False
        self.deadline = observed + 45
        return True

    def show(self, indexed, snippet, now):
        return (now < self.deadline and self.floor is not None
                and indexed >= self.floor and snippet == indexed)


def accept_fetch(token, current_generation, withdrawn):
    return not withdrawn and token == current_generation


if __name__ == "__main__":
    assert not accept_fetch(7, 7, True)
    assert not accept_fetch(7, 8, False)
    assert accept_fetch(8, 8, False)
    for order in permutations((41, 42, 43)):
        region = Region()
        for position in order:
            region.receive(position)
            region.receive(position)
            assert region.show(7, 7, 5) == (region.position == 40)
            assert region.certify(43, 5) == (region.position == 43)
        assert region.show(8, 8, 10)
        assert not region.show(8, 7, 10)
        assert not region.show(7, 7, 10)
    isolated = Region()
    isolated.receive(42)
    assert not isolated.certify(42, 30)
    assert isolated.show(7, 7, 44)
    assert not isolated.show(7, 7, 45)
    isolated.receive(41)
    assert isolated.certify(42, 60)
    assert not isolated.show(7, 7, 61)
    print("Six event orders, duplicates, missing position and expiry passed")
    print("Old index entries and mismatched snippets suppressed after restoration")
