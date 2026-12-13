"""Deterministic client-side discovery. Seconds are relative to drain start."""
from collections import Counter


def replay(policy):
    if policy not in ("reuse", "refresh", "drain"):
        raise ValueError(policy)
    counts = Counter()
    endpoint = connection = "old"
    for second in range(45):
        # The discovery backend removed old at second 4. The client's cached
        # endpoint list, fetched at second -1 for 15 seconds, expires at 14.
        if second == 14:
            endpoint = "new"
            if policy == "refresh":
                connection = None
        # A drain signal stops new streams on the existing connection.
        if second == 5 and policy == "drain":
            connection = None
        if second == 29:  # maximum lifetime of original connection reached
            connection = None
        if connection is None:
            # A draining peer is locally excluded, even in an older snapshot.
            connection = "new" if policy == "drain" else endpoint
        # Old serves existing channels until second 20. In the reuse case
        # the old path silently drops requests until the client rotates it.
        outcome = "timeout" if connection == "old" and second >= 20 else connection
        counts[outcome] += 1
    return tuple(counts[k] for k in ("old", "new", "timeout"))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("old successes, new successes, timeouts")
    for policy, expected in [("reuse", (20, 16, 9)), ("refresh", (14, 31, 0)),
                             ("drain", (5, 40, 0))]:
        result = replay(policy)
        print(policy, result)
        assert result == expected and sum(result) == 45
