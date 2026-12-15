"""Python 3.9+. Two provider histories with identical local timeout evidence."""
from itertools import permutations


class Provider:
    def __init__(self):
        self.accepted = 0
        self.keys = {}

    def send(self, key, hour):
        if hour >= self.keys.get(key, -1):
            self.accepted += 1
            self.keys[key] = hour + 24


def recover(first_arrived, policy, permitted=True):
    primary, alternate = Provider(), Provider()
    if first_arrived:
        primary.send("K", 0)  # Response lost.
    # The recovery worker has no access to first_arrived.
    if permitted:
        if policy == "same":
            primary.send("K", 1)
        elif policy == "expired":
            primary.send("K", 25)
        elif policy == "failover":
            alternate.send("K", 1)
    return primary.accepted + alternate.accepted


def observe(state, event):
    if event == "delivered":
        return "delivered"
    if event == "accepted" and state != "delivered":
        return "accepted"
    return state


if __name__ == "__main__":
    for policy, expected in [("wait", (0, 1)), ("same", (1, 1)),
                             ("expired", (1, 2)), ("failover", (1, 2))]:
        outcomes = tuple(recover(arrived, policy) for arrived in (False, True))
        assert outcomes == expected
        print(policy, "acceptances if first lost / accepted:", outcomes)
        assert recover(False, policy, permitted=False) == 0
        assert recover(True, policy, permitted=False) == 1
    for order in permutations(("timeout", "accepted", "delivered")):
        state = "unknown"
        for event in order:
            state = observe(state, event)
            assert observe(state, event) == state
        assert state == "delivered"
    print("Preference withdrawal and six callback orders passed")
