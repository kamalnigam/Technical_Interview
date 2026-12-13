"""Exhaustive quorum pairs for one Paxos slot, two successive ballots."""
from itertools import combinations


def trials(size, width, adopt):
    groups = list(combinations(range(size), width))
    conflicts = []
    for first in groups:
        # Ballot 1 chose A. Only these acceptors have accepted a value.
        accepted = {node: (1, "A") for node in first}
        for second in groups:
            # Ballot 2 prepares on second, then uses the same set to accept.
            replies = [accepted[node] for node in second if node in accepted]
            value = max(replies)[1] if replies and adopt else "B"
            if value != "A":
                conflicts.append((first, second))
    return len(groups) ** 2, conflicts


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    for width, adopt, expected in [(3, True, 0), (2, True, 30), (3, False, 100)]:
        count, conflicts = trials(5, width, adopt)
        print("width", width, "adopt", adopt, "conflicts", len(conflicts),
              "of", count, "example", conflicts[:1])
        assert count == 100 and len(conflicts) == expected

    # Two independent five-voter configurations with three common members.
    old, new = set("ABCDE"), set("CDEFG")
    left, right = set("ABC"), set("EFG")

    def majority(votes, config):
        return len(votes & config) > len(config) // 2

    def joint(votes):
        return majority(votes, old) and majority(votes, new)

    assert majority(left, old) and majority(right, new) and left.isdisjoint(right)
    assert not joint(left) and not joint(right) and joint(set("CDE"))
    print("ABC and EFG are disjoint majorities. Only CDE of these three sets satisfies both.")
