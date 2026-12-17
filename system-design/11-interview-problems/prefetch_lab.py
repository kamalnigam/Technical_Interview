"""Python 3.9+. Independent swipe opportunities, decimal kB and milliseconds."""
from typing import NamedTuple


class Window(NamedTuple):
    spare: int       # kB/s after current playback
    dwell: int       # ms until swipe or exit
    startup: int     # foreground kB/s once the user swipes
    outcome: str     # next, changed recommendation, or exit
    metered: bool


TRACE = [
    Window(800, 1000, 1000, "next", False),
    Window(400, 500, 500, "next", False),
    Window(100, 400, 250, "next", True),
    Window(800, 1000, 1000, "exit", False),
    Window(1000, 500, 500, "changed", False),
    Window(500, 200, 500, "next", True),
    Window(0, 1000, 250, "next", True),
    Window(600, 500, 1000, "next", False),
]
PREFIX = 200


def simulate(policy):
    sent = used = fast = starts = 0
    delays = []
    for w in TRACE:
        cap = {"none": 0, "deep": 600, "one": PREFIX,
               "bounded": 50 if w.metered else PREFIX}[policy]
        fetched = min(cap, w.spare * w.dwell // 1000)
        sent += fetched
        if w.outcome == "exit":
            continue
        starts += 1
        reused = min(PREFIX, fetched) if w.outcome == "next" else 0
        used += reused
        delay = 80 + (PREFIX - reused) * 1000 / w.startup
        delays.append(delay)
        fast += int(delay <= 300)
    return starts, fast, sent, sent - used, max(delays)


if __name__ == "__main__":
    for policy, expected in [
        ("none", (7, 2, 0, 0, 880)),
        ("deep", (7, 4, 2340, 1600, 880)),
        ("one", (7, 4, 1140, 400, 880)),
        ("bounded", (7, 3, 1090, 400, 880)),
    ]:
        actual = simulate(policy)
        assert actual == expected
        print(policy, actual)
