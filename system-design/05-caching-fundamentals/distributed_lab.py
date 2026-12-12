"""Rendezvous placement and expected source demand. No live cluster required."""
from collections import Counter
from hashlib import blake2b


def score(key, node):
    return blake2b(f"{key}/{node}".encode("ascii"), digest_size=16).digest()


def owner(key, nodes):
    return max(nodes, key=lambda node: score(key, node))


def demand(cold_rate, total=24000, hit=0.96):
    return round(cold_rate + (total - cold_rate) * (1 - hit), 2)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    nodes = "ABCDEFGH"
    traffic = {str(i): 1 for i in range(21000)}
    traffic["popular"] = 3000
    assert sum(traffic.values()) == 24000
    placements = {key: owner(key, nodes) for key in traffic}
    counts = Counter(placements.values())
    load = Counter()
    for key, node in placements.items():
        load[node] += traffic[key]
    print("node, entries, requests/s, expected source reads/s if cold")
    for node in nodes:
        print(node, counts[node], load[node], demand(load[node]))
    lost = placements["popular"]
    survivors = nodes.replace(lost, "")
    moved = [key for key in traffic if owner(key, survivors) != placements[key]]
    assert set(moved) == {key for key in traffic if placements[key] == lost}
    after = Counter()
    for key in traffic:
        after[owner(key, survivors)] += traffic[key]
    assert sum(after.values()) == 24000
    assert demand(0) == 960 and demand(875) == 1800
    assert demand(load[lost]) > 1800
    print("lost", lost, "moved", len(moved), "keys carrying", load[lost], "requests/s")
    print("new hot owner", owner("popular", survivors), "surviving rates", sorted(after.items()))
    print("fully cold affected traffic:", demand(load[lost]), "source reads/s")
    # Exclude the hot key from both the cold set and the warm baseline.
    hot = traffic["popular"]
    coalesced = round(demand(load[lost] - hot, total=24000 - hot) + 1, 2)
    assert coalesced == 3295.72
    print("one shared hot fill in first second:", coalesced,
          "source reads/s (all other moved keys still cold)")


if __name__ == "__main__":
    main()
