"""Python 3.9+. Two ordered partitions and a single customer's durable inbox."""
from copy import deepcopy
from itertools import permutations


class Sink:
    def __init__(self):
        self.head = 40
        self.records = {}
        self.effects = []

    def receive(self, seq, payload):
        # One serialized transaction in this model. Retain receipts for replay.
        if self.records.setdefault(seq, payload) != payload:
            raise ValueError("Conflicting sequence")
        while self.head + 1 in self.records:
            self.head += 1
            self.effects.append(self.head)


if __name__ == "__main__":
    assert (17 % 12, 17 % 24) == (5, 17)
    events = (41, 42, 43, 44)
    orders = [p for p in permutations(events)
              if p.index(41) < p.index(42) and p.index(43) < p.index(44)]
    trials = 0
    for order in orders:
        for restart in range(4):
            sink = Sink()
            for index, seq in enumerate(order):
                sink.receive(seq, str(seq))
                if index == restart:
                    sink = deepcopy(sink)
                    sink.receive(seq, str(seq))
                assert sink.effects == list(range(41, sink.head + 1))
            assert tuple(sink.effects) == events
            trials += 1
    assert trials == 24
    print(trials, "restart trials passed,", sum(p != events for p in orders),
          "of six arrival orders would reorder effects")
    sink = Sink()
    for seq in (42, 43, 44):
        sink.receive(seq, str(seq))
    assert sink.head == 40 and not sink.effects
    sink.receive(41, "41")
    try:
        sink.receive(42, "changed")
    except ValueError:
        pass
    else:
        raise AssertionError("Conflicting replay accepted")
    assert tuple(sink.effects) == events
    print("Missing predecessor held, gap repaired and conflicting replay rejected")
