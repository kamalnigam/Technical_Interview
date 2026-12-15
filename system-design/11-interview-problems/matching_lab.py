"""Python 3.9+. Compare independent snapshots with serialized pair commands."""
from itertools import permutations


def missing_match(order):
    likes, matches = set(), set()
    observed = {}
    for step in order:
        actor = step.lower()
        if step.islower():
            observed[actor] = bool(likes - {actor})
        else:
            likes.add(actor)
            if observed[actor]:
                matches.add("pair")
    return not matches


class Pair:
    def __init__(self):
        self.generation = 1
        self.blocked = False
        self.likes, self.receipts = set(), set()
        self.active = None
        self.created = []

    def like(self, actor, request, generation):
        key = (actor, request)
        if key in self.receipts or self.blocked or generation != self.generation:
            return
        self.receipts.add(key)
        self.likes.add(actor)
        if len(self.likes) == 2 and self.active is None:
            self.active = self.generation
            self.created.append(self.active)

    def close(self, block=False):
        self.blocked = block
        self.likes.clear()
        self.active = None
        self.generation += 1


if __name__ == "__main__":
    orders = [o for o in permutations("aAbB")
              if o.index("a") < o.index("A") and o.index("b") < o.index("B")]
    missed = sum(map(missing_match, orders))
    assert (missed, len(orders)) == (4, 6)
    print(missed, "of", len(orders), "independent schedules missed a match")
    trials = set(permutations("aabb!"))
    for order in trials:
        pair = Pair()
        for event in order:
            if event == "!":
                pair.close(block=True)
            else:
                pair.like(event, "original", 1)
        before = order[:order.index("!")]
        expected = [1] if set(before) == {"a", "b"} else []
        assert pair.created == expected and pair.active is None and pair.blocked
    assert len(trials) == 30
    print(len(trials), "serialized retry and block schedules passed")
    pair = Pair()
    for actor in "abba":
        pair.like(actor, "original", 1)
    assert pair.created == [1] and pair.active == 1
    pair.close()
    for actor in "ab":
        pair.like(actor, "original", 1)
        pair.like(actor, "late", 1)
    assert pair.active is None
    for actor in "ba":
        pair.like(actor, "fresh", 2)
    assert pair.created == [1, 2] and pair.active == 2
    print("Old gestures ignored and one new match created after unmatch")
