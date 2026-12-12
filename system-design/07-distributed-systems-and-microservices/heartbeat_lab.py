"""One observer clock, scripted arrivals and atomic ownership changes."""
from dataclasses import dataclass


def transitions(arrivals, timeout, end=20):
    # Initial heartbeat at t=0. Arrivals at a tick precede its timeout check.
    last, suspect = 0, False
    events = []
    for tick in range(1, 2 * end + 1):
        now = tick / 2
        if now in arrivals:
            last = now
        overdue = now - last >= timeout
        if overdue != suspect:
            events.append((now, "suspect" if overdue else "responsive"))
            suspect = overdue
    return events


@dataclass
class Store:
    epoch: int = 7
    state: str = "pending"

    def transfer(self, expected):
        if expected != self.epoch:
            raise ValueError("ownership already changed")
        self.epoch += 1
        return self.epoch

    def publish(self, token, state):
        if token != self.epoch:
            return False
        self.state = state
        return True


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    pause = {2, 4, 6, 13, 14, 16, 18, 20}
    crash = {2, 4, 6}
    assert transitions(pause, 6) == [(12, "suspect"), (13, "responsive")]
    assert transitions(pause, 8) == []
    assert transitions(crash, 6) == [(12, "suspect")]
    assert transitions(crash, 8) == [(14, "suspect")]
    for trace in (pause, crash):
        print("arrivals", sorted(trace), "6s", transitions(trace, 6),
              "8s", transitions(trace, 8))

    store = Store()
    old = store.epoch
    new = store.transfer(old)  # authorized coordinator, independent of suspicion
    assert not store.publish(old, "retry")  # even before first new write
    assert store.publish(new, "settled")
    assert not store.publish(old, "retry")
    assert store.state == "settled"
    print("Old generation rejected before and after replacement writes")
    unsafe = Store()
    unsafe.transfer(7)
    unsafe.state = "settled"
    unsafe.state = "retry"  # delayed unguarded write
    assert unsafe.state != store.state
    print("Without the ownership check, a delayed write restored retry")


if __name__ == "__main__":
    main()
