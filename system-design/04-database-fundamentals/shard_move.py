"""Single-threaded model of one bucket containing one three-unit order.
Each method represents an atomic transition. No storage or network is simulated.
"""
from typing import Optional
from copy import deepcopy
from dataclasses import dataclass, field


class StaleRoute(Exception):
    pass


@dataclass
class Store:
    epoch: Optional[int] = None
    remaining: int = 3
    receipts: dict = field(default_factory=dict)
    log: list = field(default_factory=list)

    def submit(self, epoch, key, units):
        if self.epoch is None or epoch != self.epoch:
            raise StaleRoute
        if units <= 0:
            raise ValueError("positive quantity required")
        if key in self.receipts:
            original, result = self.receipts[key]
            if original != units:
                raise ValueError("same request ID, different quantity")
            return result
        accepted = units <= self.remaining
        if accepted:
            self.remaining -= units
        result = (accepted, self.remaining)
        self.receipts[key] = (units, result)
        self.log.append((key, units, result))
        return result

    def activate_from(self, source, new_epoch):
        if source.epoch is not None or self.epoch is not None:
            raise RuntimeError("both stores must be fenced")
        if self.log != source.log[:len(self.log)]:
            raise RuntimeError("divergent history")
        for key, units, result in source.log[len(self.log):]:
            self.remaining = result[1]
            self.receipts[key] = (units, result)
            self.log.append((key, units, result))
        if (self.remaining, self.receipts) != (source.remaining, source.receipts):
            raise RuntimeError("snapshot mismatch")
        self.epoch = new_epoch  # Unique epoch supplied by the coordinator.


def expect_error(kind, action):
    try:
        action()
    except kind:
        return
    raise AssertionError(f"expected {kind.__name__}")


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable the exercise assertions")
    a = Store(epoch=7)
    first = a.submit(7, "A", 1)
    b = deepcopy(a)
    b.epoch = None
    lost_reply = a.submit(7, "B", 1)
    expect_error(RuntimeError, lambda: b.activate_from(a, 8))
    # Counterexample in isolation: accepting stale snapshot writes oversells.
    unsafe = deepcopy(b)
    unsafe.epoch = 8
    assert unsafe.submit(8, "C", 2)[0]
    print("Unsafe branch: accepted A + B + C = 4 units against 3")

    a.epoch = None  # Drain and fence source before publishing the new route.
    expect_error(StaleRoute, lambda: a.submit(7, "C", 2))
    expect_error(StaleRoute, lambda: b.submit(8, "C", 2))
    b.activate_from(a, 8)
    assert b.submit(8, "B", 1) == lost_reply
    assert b.submit(8, "A", 1) == first
    expect_error(ValueError, lambda: b.submit(8, "B", 2))
    assert b.submit(8, "C", 2) == (False, 1)
    assert b.submit(8, "D", 1) == (True, 0)
    print("Safe branch: replayed B, rejected C, accepted D")

    b.epoch = None
    a.activate_from(b, 9)
    expect_error(StaleRoute, lambda: a.submit(7, "E", 1))
    assert a.submit(9, "D", 1) == (True, 0)
    assert a.remaining == 0 and len(a.log) == 4
    print("Reverse move: epoch 9, four decisions, zero units remaining")


if __name__ == "__main__":
    main()
