"""One logical command, one injected fault, then a healthy recovery.
This is a state model, not a broker client. Each list item is a physical delivery.
"""
from dataclasses import dataclass, field


@dataclass
class Trial:
    pending: bool = True
    queue: list = field(default_factory=list)
    receipts: set = field(default_factory=set)
    effects: int = 0
    sends: int = 0
    deliveries: int = 0

    def publish(self, fault, ignore_return=False):
        self.sends += 1
        if fault == "before_accept":
            return
        returned = fault == "unroutable"
        if not returned:
            self.queue.append("refund-42")
        if fault == "lost_confirm":
            return
        # A positive confirm can follow a mandatory return.
        if not returned or ignore_return:
            self.pending = False

    def consume(self, fault, deduplicate=True):
        command = self.queue[0]
        self.deliveries += 1
        if fault == "before_commit":
            return
        if not deduplicate or command not in self.receipts:
            # Model a local transaction containing both writes.
            self.receipts.add(command)
            self.effects += 1
        if fault != "lost_ack":
            self.queue.pop(0)


def run(fault, ignore_return=False, deduplicate=True):
    t = Trial()
    t.publish(fault, ignore_return)
    if t.pending:
        t.publish("healthy")  # same command ID, routing repaired if necessary
    if t.queue:
        t.consume(fault, deduplicate)
    while t.queue:
        t.consume("healthy", deduplicate)
    assert not t.pending
    return t.sends, t.deliveries, t.effects


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("fault: sends, deliveries, local effects")
    for fault, expected in [("healthy", (1, 1, 1)), ("before_accept", (2, 1, 1)),
                            ("unroutable", (2, 1, 1)), ("lost_confirm", (2, 2, 1)),
                            ("before_commit", (1, 2, 1)), ("lost_ack", (1, 2, 1))]:
        observed = run(fault)
        print(fault, observed)
        assert observed == expected
    assert run("unroutable", ignore_return=True) == (1, 0, 0)
    assert run("lost_confirm", deduplicate=False) == (2, 2, 2)
    assert run("lost_ack", deduplicate=False) == (1, 2, 2)
    print("Unsafe controls: one lost command and two duplicate-effect scenarios")
