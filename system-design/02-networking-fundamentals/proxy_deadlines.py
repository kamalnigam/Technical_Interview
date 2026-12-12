"""Offline timeline for one hypothetical checkout. All durations are milliseconds."""
from math import isfinite
from typing import NamedTuple


class Trace(NamedTuple):
    caller: str
    commit_at: float
    edge_response_at: float
    received_at: float
    committed_before_timeout: bool


def trace(queue=40, to_service=10, commit=130, after_commit=35, to_edge=15,
          to_caller=20, edge_limit=200, caller_limit=300):
    """Both clocks start at edge ingress. A timeout does not cancel the writer.
    All writes eventually commit. A reply at exactly the deadline wins.
    """
    times = (queue, to_service, commit, after_commit, to_edge, to_caller,
             edge_limit, caller_limit)
    if any(not isfinite(t) or t < 0 for t in times):
        raise ValueError("Use finite nonnegative durations")
    if queue + to_service >= edge_limit:
        raise ValueError("Model requires dispatch and arrival before edge timeout")
    committed = queue + to_service + commit
    ready = committed + after_commit + to_edge
    issued = min(ready, edge_limit)
    received = issued + to_caller
    status = "201" if ready <= edge_limit else "504"
    if received > caller_limit:
        status = "caller timeout"
    return Trace(status, committed, issued, received, committed < edge_limit)


if __name__ == "__main__":
    for title, changes in [
        ("baseline", {}),
        ("late commit", dict(commit=180)),
        ("shorter queue", dict(queue=10)),
        ("longer edge wait", dict(edge_limit=250)),
        ("short caller", dict(caller_limit=210)),
    ]:
        print(title, trace(**changes))
