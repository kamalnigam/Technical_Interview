"""Python 3.9+. Abstract one-minute tasks with prevalidated audio and policy."""
from itertools import product

BASE = {360, 720}
ALL = BASE | {1080}
REQUIRED = set(product(ALL, range(40)))
LAST = (1080, 39)


class Pipeline:
    def __init__(self):
        self.source = 1
        self.attempt = dict.fromkeys(REQUIRED, 7)
        self.accepted = {}
        self.current = frozenset()

    def complete(self, source, task, attempt, digest):
        if source != self.source or self.attempt.get(task) != attempt:
            return False
        return self.accepted.setdefault(task, digest) == digest

    def publish(self, source, previous, tracks, required):
        if source != self.source or previous != self.current:
            return False
        if not required <= tracks or not self.current < tracks:
            return False
        if not set(product(tracks, range(40))) <= self.accepted.keys():
            return False
        self.current = frozenset(tracks)
        return True


if __name__ == "__main__":
    p = Pipeline()
    for task in REQUIRED - {LAST}:
        assert p.complete(1, task, 7, str(task))
    assert len(p.accepted) == 119
    assert not p.publish(1, set(), ALL, ALL)
    assert not p.publish(1, set(), BASE, ALL)
    assert p.publish(1, set(), BASE, BASE)
    first_session = p.current
    p.attempt[LAST] = 8
    assert not p.complete(1, LAST, 7, "late")
    assert not p.complete(2, LAST, 8, "wrong source")
    assert p.complete(1, LAST, 8, "verified")
    assert p.complete(1, LAST, 8, "verified")
    assert not p.complete(1, LAST, 8, "changed")
    assert p.publish(1, BASE, ALL, ALL)
    assert not p.publish(1, set(), BASE, BASE)
    assert first_session == BASE and p.current == ALL
    replacement = Pipeline()
    replacement.source = 2
    assert not replacement.complete(1, LAST, 7, "old")
    assert not replacement.publish(1, set(), BASE, BASE)
    print("119 tasks retained, 1 retried, 2 complete releases, stale writes rejected")
