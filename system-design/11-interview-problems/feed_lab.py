"""Python 3.9+. A direct post C and its reshare D share one dependency."""
from itertools import permutations

ORDER = "ABCDEF"


def page(start, size, denied, mode="all"):
    cards = ""
    while start < len(ORDER) and len(cards) < size:
        item = ORDER[start]
        start += 1
        dependencies = {item}
        if mode == "all" and item == "D":
            dependencies.add("C")
        if mode == "cached" or not dependencies.intersection(denied):
            cards += item
    return cards, start


if __name__ == "__main__":
    for mode, expected in [("cached", "CD"), ("outer", "DE"), ("all", "EF")]:
        cards, _ = page(2, 2, {"C"}, mode)
        assert cards == expected
        print(mode, cards)
    cases = 0
    for boundary in range(7):
        for size in range(1, 7):
            cursor, visible = boundary, ""
            while cursor < len(ORDER):
                cards, next_cursor = page(cursor, size, {"C"})
                assert next_cursor > cursor
                visible += cards
                cursor = next_cursor
            assert visible == "".join(c for c in ORDER[boundary:] if c not in "CD")
            cases += 1
    for events in permutations([(11, True), (12, False)]):
        revision, shown = 0, False
        for version, allowed in events:
            if version > revision:
                revision, shown = version, allowed
        assert not shown and revision == 12
    print(cases, "cursor cases and both projection orders passed")
