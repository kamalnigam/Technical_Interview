"""Serial requests with instantaneous outcomes. No real payment requests."""
from collections import Counter, deque


class Breaker:
    def __init__(self):
        self.window = deque(maxlen=10)
        self.state = "closed"
        self.until = self.probes = 0
        self.transitions = []

    def move(self, now, state):
        self.transitions.append((now, state))
        self.state = state
        self.probes = 0
        self.window.clear()
        if state == "open":
            self.until = now + 5

    def allow(self, now):
        if self.state == "open" and now >= self.until:
            self.move(now, "half-open")
        return self.state != "open"

    def record(self, now, success):
        if self.state == "half-open":
            if not success:
                self.move(now, "open")
            else:
                self.probes += 1
                if self.probes == 2:
                    self.move(now, "closed")
        elif self.state == "closed":
            self.window.append(success)
            if len(self.window) == 10 and sum(self.window) <= 5:
                self.move(now, "open")
        else:
            raise AssertionError("rejections must not enter the outcome window")


def simulate(attempts, protected):
    gate, counts = Breaker(), Counter()
    for now in range(50):
        healthy = not 10 <= now < 30
        for _ in range(attempts):
            if protected and not gate.allow(now):
                counts["blocked"] += 1
                break
            counts["calls"] += 1
            if protected:
                gate.record(now, healthy)
            if healthy:
                counts["done"] += 1
                break
            counts["failed"] += 1
            if protected and gate.state == "open":
                break
    return (counts["calls"], counts["failed"], counts["done"], 50 - counts["done"]), gate.transitions


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("attempt limit, breaker: calls, failed attempts, completed jobs, pending jobs")
    for limit, protected, expected in [(1, False, (50, 20, 30, 20)),
                                       (3, False, (90, 60, 30, 20)),
                                       (3, True, (37, 8, 29, 21))]:
        result, events = simulate(limit, protected)
        print(limit, protected, result, events)
        assert result == expected
        if protected:
            assert events[0] == (11, "open") and events[-1] == (32, "closed")
