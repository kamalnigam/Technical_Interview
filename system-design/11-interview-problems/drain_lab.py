"""Run with Python 3.9+. Times are seconds from the retirement command."""
from typing import NamedTuple


class Result(NamedTuple):
    finished_existing: int
    late_admissions: int
    rerouted: int
    resumed: int
    forced_sessions: int


def simulate(policy):
    # Two bounded requests, two resumable subscriptions and one legacy client.
    requests = [8, 25]
    sessions = {"a": True, "b": True, "legacy": False}
    finished = late = rerouted = resumed = 0
    deadline = 0 if policy == "kill" else 300
    for second in range(deadline + 1):
        finished += requests.count(second)
        # A stale proxy dispatches through its existing channel until t=40.
        if second in (1, 10, 20, 39, 41):
            if second < 40 and policy == "discovery":
                late += 1
            else:
                rerouted += 1  # Healthy alternate, refusal before execution.
        if policy == "gate" and second in (60, 120):
            client = next(k for k, v in sessions.items() if v)
            del sessions[client]
            resumed += 1
    # After an abrupt shutdown all five later arrivals use the healthy pool.
    return Result(finished, late, 5 if deadline == 0 else rerouted, resumed, len(sessions))


if __name__ == "__main__":
    for mode, expected in [
        ("kill", Result(0, 0, 5, 0, 3)),
        ("discovery", Result(2, 4, 1, 0, 3)),
        ("gate", Result(2, 0, 5, 2, 1)),
    ]:
        actual = simulate(mode)
        assert actual == expected
        print(mode, actual)
