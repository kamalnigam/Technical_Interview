"""Python 3.9+. One-second service budgets in connection-milliseconds."""
BUDGET = 144_000
ORDINARY_COST = 60


def allocate(ordinary, launch, launch_cost, policy):
    # One-second batches. Unused ordinary capacity is immediately borrowable.
    if policy == "launch-first":
        large = min(launch, BUDGET // launch_cost)
        small = min(ordinary, (BUDGET - large * launch_cost) // ORDINARY_COST)
    else:
        small = min(ordinary, 600)
        remaining = BUDGET - small * ORDINARY_COST
        large = min(launch, remaining // launch_cost)
        if policy == "fixed":
            large = min(large, 1800)
        small += min(ordinary - small, (remaining - large * launch_cost) // ORDINARY_COST)
    assert small * ORDINARY_COST + large * launch_cost <= BUDGET
    return small, large


if __name__ == "__main__":
    for ordinary, launch, cost, policy, expected in [
        (600, 4000, 60, "launch-first", (0, 2400)),
        (600, 4000, 60, "fixed", (600, 1800)),
        (600, 4000, 120, "shared", (600, 900)),
        (100, 4000, 60, "fixed", (100, 1800)),
        (100, 4000, 60, "shared", (100, 2300)),
        (1200, 0, 60, "shared", (1200, 0)),
    ]:
        result = allocate(ordinary, launch, cost, policy)
        assert result == expected
        print(policy, cost, "ms per launch order, ordinary and launch served", result)
    assert 600 * 60 + 1800 * 120 == 252_000
    assert (4000 - 1800) * 60 == 132_000
