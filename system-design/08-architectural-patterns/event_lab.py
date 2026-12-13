"""Replay a single refund stream delivered in arbitrary order."""
from dataclasses import dataclass, field
from itertools import permutations


@dataclass(frozen=True)
class Fact:
    seq: int
    identity: str
    kind: str
    cents: int


reserve = Fact(1, "e1", "reserved", 2000)
release = Fact(2, "e2", "part_released", 500)
settle = Fact(3, "e3", "settled", 1500)


@dataclass
class View:
    available: int = 3000
    held: int = 0
    paid: int = 0
    position: int = 0
    seen: dict = field(default_factory=dict)
    pending: dict = field(default_factory=dict)
    intents: set = field(default_factory=set)

    def receive(self, event, live=True):
        if event.identity in self.seen:
            if self.seen[event.identity] != event:
                raise ValueError("identity reused with different content")
            return
        if event.seq <= self.position or event.seq in self.pending:
            raise ValueError("two identities for one stream position")
        self.pending[event.seq] = event
        self.seen[event.identity] = event
        while self.position + 1 in self.pending:
            item = self.pending[self.position + 1]
            n = item.cents
            if item.kind == "reserved" and 0 < n <= self.available:
                self.available -= n
                self.held += n
            elif item.kind == "part_released" and 0 < n < self.held:
                self.held -= n
                self.available += n
            elif item.kind == "settled" and n == self.held and n > 0:
                self.held -= n
                self.paid += n
                if live:
                    self.intents.add(("R1", "settlement-notice"))
            else:
                raise ValueError("invalid transition")
            self.position += 1
            del self.pending[self.position]
            assert self.available + self.held + self.paid == 3000


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    orders = set(permutations([reserve, release, settle, settle]))
    assert len(orders) == 12
    for order in orders:
        view = View()
        for fact in order:
            view.receive(fact)
        assert (view.available, view.held, view.paid) == (1500, 0, 1500)
        assert not view.pending and view.position == 3 and len(view.intents) == 1
    print("12 orderings: available 1500, held 0, paid 1500, one notice intent")
    rebuilt = View()
    for fact in [settle, reserve]:
        rebuilt.receive(fact, live=False)
    assert rebuilt.position == 1 and rebuilt.held == 2000 and 3 in rebuilt.pending
    print("Missing position 2: stopped at 1 with position 3 buffered")
    rebuilt.receive(release, live=False)
    assert rebuilt.position == 3 and rebuilt.paid == 1500 and not rebuilt.intents
    print("Rebuild caught up without scheduling a historical notice")
    for invalid in [Fact(3, "e3", "settled", 1400), Fact(3, "e4", "settled", 1500)]:
        try:
            rebuilt.receive(invalid)
        except ValueError:
            continue
        raise AssertionError("conflict accepted")
