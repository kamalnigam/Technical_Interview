"""Python 3.9+. Each event contains voter, version, choice and source delta."""
from itertools import permutations


def project(events, absolute=True):
    rows = {}
    score = 0
    for voter, version, choice, delta in events:
        prior, old = rows.get(voter, (0, 0))
        if version <= prior:
            continue
        score += choice - old if absolute else delta
        rows[voter] = (version, choice)
        if absolute:
            assert score == sum(value for _, value in rows.values())
    return score, rows


if __name__ == "__main__":
    up = ("A", 1, 1, 1)
    down = ("A", 2, -1, -2)
    clear = ("A", 3, 0, 1)
    other = ("B", 1, 1, 1)
    orders = set(permutations([up, down, down, clear]))
    wrong = 0
    for order in orders:
        wrong += project(order, absolute=False)[0] != 0
        assert project(order) == (0, {"A": (3, 0)})
        assert project(order + (other, up, other)) == (1, {"A": (3, 0), "B": (1, 1)})
    assert len(orders) == 12 and wrong > 0
    print(len(orders), "orders,", wrong, "incorrect delta totals, zero absolute-state failures")
    print("Withdrawal, duplicate and independent voter checks passed")
