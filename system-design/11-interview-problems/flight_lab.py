"""Python 3.9+. One seat with a hard deadline at logical second 300."""
from itertools import permutations


class Seat:
    def __init__(self):
        self.owner = "H7"
        self.outcome = "held"
        self.intents = []

    def expire_original(self, now):
        if self.owner == "H7" and self.outcome == "held" and now >= 300:
            self.outcome = "expired"
            self.owner = None

    def compete(self, now):
        self.expire_original(now)
        if self.owner is None:
            self.owner = "H8"

    def approve_original(self, now):
        self.expire_original(now)
        if self.outcome == "held":
            assert self.owner == "H7" and now < 300
            self.outcome = "committed"
        if not self.intents:
            self.intents.append("capture" if self.outcome == "committed" else "release")


if __name__ == "__main__":
    trials = 0
    for now in (299, 300, 301):
        for order in permutations(("expire_original", "compete", "approve_original")):
            seat = Seat()
            for action in order:
                getattr(seat, action)(now)
            # Replay both old operations after the deadline, including a lost reply.
            seat.approve_original(310)
            seat.expire_original(310)
            assert seat.owner == ("H7" if now < 300 else "H8")
            assert seat.intents == (["capture"] if now < 300 else ["release"])
            trials += 1
    seat = Seat()
    seat.compete(301)
    seat.approve_original(303)
    seat.approve_original(304)
    assert seat.owner == "H8" and seat.intents == ["release"]
    print(trials, "boundary schedules passed. Late approval preserved H8.")
