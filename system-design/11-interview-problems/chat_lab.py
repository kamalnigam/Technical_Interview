"""Python 3.9+. Explore all arrival orders across two device inboxes."""
from itertools import permutations, product


def commit(disk, offset):
    cursor, stored = disk
    stored = stored | {offset}
    while cursor + 1 in stored:
        cursor += 1
    return cursor, stored


def main():
    events = list(product(("phone", "laptop"), (41, 42, 43)))
    unsafe = total = 0
    for order in permutations(events):
        disks = {device: (40, set()) for device in ("phone", "laptop")}
        gap = False
        for device, offset in order:
            other = "phone" if device == "laptop" else "laptop"
            before = disks[other]
            disks[device] = commit(disks[device], offset)
            cursor, stored = disks[device]
            gap |= max(stored) > cursor
            assert set(range(41, cursor + 1)) <= stored
            assert cursor + 1 not in stored
            # Restart with just the persisted cursor and rows, then redeliver.
            assert commit((cursor, stored.copy()), offset) == disks[device]
            assert disks[other] == before
        assert all(d == (43, {41, 42, 43}) for d in disks.values())
        unsafe += gap
        total += 1
    assert (total, unsafe) == (720, 700)
    print(total, "orders passed,", unsafe, "would acknowledge a gap using max offset")


if __name__ == "__main__":
    main()
