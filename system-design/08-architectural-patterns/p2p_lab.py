"""One trusted manifest, eight synthetic chunks, no external network."""
from hashlib import sha256

parts = [f"training-video-block-{i}".encode() for i in range(8)]
manifest = [sha256(data).digest() for data in parts]


def accept(cache, piece, data):
    if sha256(data).digest() != manifest[piece]:
        return False
    cache[piece] = data
    return True


def trial(copies, repair=False):
    peers = [dict() for _ in range(8)]
    for index, block in enumerate(parts):
        for offset in range(copies):
            assert accept(peers[(index + offset) % 8], index, block)
    peers.pop(0)  # origin disconnects and peer zero leaves before exchange
    assert not accept(peers[0], 0, b"damaged")
    missing = set(range(8)) - set().union(*(p.keys() for p in peers))
    if repair:
        for piece in missing:
            assert accept(peers[0], piece, parts[piece])
    rounds = transfers = 0
    while True:
        # Each receiver pulls at most one piece per round. Senders are uncapped.
        offers = {}
        for peer in peers:
            for piece, data in peer.items():
                offers.setdefault(piece, []).append(data)
        plan = []
        for peer in peers:
            wanted = set(offers) - peer.keys()
            if wanted:
                pick = min(wanted, key=lambda i: (len(offers[i]), i))
                plan.append((peer, pick, offers[pick][0]))
        if not plan:
            break
        for peer, piece, data in plan:
            assert accept(peer, piece, data)
        rounds += 1
        transfers += len(plan)
    complete = sum(len(peer) == 8 for peer in peers)
    for peer in peers:
        if len(peer) == 8:
            assert b"".join(peer[i] for i in range(8)) == b"".join(parts)
    return sorted(missing), complete, transfers, rounds


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("copies, repair: initially missing, complete peers, transfers, rounds")
    for copies, repair, expected in [(1, False, ([0], 0, 42, 6)),
                                     (2, False, ([], 7, 42, 6)),
                                     (1, True, ([0], 7, 48, 7))]:
        result = trial(copies, repair)
        print(copies, repair, result)
        assert result == expected
