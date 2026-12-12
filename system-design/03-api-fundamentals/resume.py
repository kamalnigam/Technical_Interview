"""Offline WebSocket application protocol. One authorized, contiguous stream."""
from dataclasses import dataclass


@dataclass
class View:
    epoch: int
    cursor: int
    state: str

    def accept(self, epoch, seq, state):
        if epoch != self.epoch:
            return "old session"
        if seq <= self.cursor:
            return "duplicate"
        if seq != self.cursor + 1:
            return "gap"
        self.cursor, self.state = seq, state
        return "applied"


def resume(view, history, snapshot, live, buffer_limit=8):
    """Caller starts a new epoch before subscribing. Snapshot is (high_water, state).
    history contains retained events up to high_water. live may overlap replay.
    Work on a copy so a failed handoff cannot move the saved cursor.
    """
    high, state = snapshot
    if high < view.cursor:
        return "retry: stale snapshot"
    if len(live) > buffer_limit:
        return "retry: buffer full"
    candidate = View(view.epoch, view.cursor, view.state)
    mode = "replay"
    for seq, value in history:
        if seq > high:
            raise ValueError("History exceeds the snapshot boundary")
        if candidate.accept(view.epoch, seq, value) == "gap":
            break
    if (candidate.cursor, candidate.state) != snapshot:
        candidate = View(view.epoch, high, state)
        mode = "snapshot"
    for seq, value in live:
        if candidate.accept(view.epoch, seq, value) == "gap":
            return "retry: live gap"
    view.cursor, view.state = candidate.cursor, candidate.state
    return mode


if __name__ == "__main__":
    history = [(41, "assigned"), (42, "in_transit"), (43, "arrived")]
    snapshot = (43, "arrived")
    for name, retained, live in [
        ("overlap", history, [(43, "arrived"), (44, "delivered")]),
        ("expired", history[1:], [(44, "delivered")]),
        ("gap", history, [(45, "archived")]),
    ]:
        client = View(2, 40, "created")
        action = resume(client, retained, snapshot, live)
        print(name, action, client, client.accept(1, 46, "obsolete"))
