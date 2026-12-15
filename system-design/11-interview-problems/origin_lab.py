"""Python 3.9+. Count overlapping cold fills in a single one-second burst."""


def demand(mode, renditions=1):
    fills = set()
    for pop in range(120):
        shield = pop // 20
        owner = ("shield", shield)
        if mode == "edge" or (mode == "bypass" and shield == 0):
            owner = ("pop", pop)
        if mode == "remap" and shield == 0:
            owner = ("shield", 1 + pop % 5)
        # Each viewer requests four segments from one rendition.
        for viewer in range(500):
            variant = viewer % renditions
            token = (pop, viewer) if mode == "fragmented" else None
            for segment in range(4):
                fills.add((owner, variant, segment, token))
    return len(fills)


if __name__ == "__main__":
    for policy, variants, expected in [
        ("fragmented", 1, 240000),
        ("edge", 1, 480),
        ("shield", 1, 24),
        ("bypass", 1, 100),
        ("remap", 1, 20),
        ("shield", 3, 72),
    ]:
        starts = demand(policy, variants)
        assert starts == expected
        mib = starts * 2
        print(policy, variants, starts, mib, "MiB",
              "within budget" if starts <= 80 and mib <= 128 else "over budget")
