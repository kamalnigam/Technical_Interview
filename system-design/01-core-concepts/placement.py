"""Compare cache placement under a deterministic 8-to-9 node expansion."""
from bisect import bisect_left
from collections import Counter
from hashlib import sha256


def digest(value):
    return int.from_bytes(sha256(value.encode("utf-8")).digest()[:8], "big")


def ring(nodes, vnodes):
    if not nodes or len(set(nodes)) != len(nodes) or vnodes < 1:
        raise ValueError("Expected distinct nodes and positive token count")
    entries = sorted((digest(f"node/{n}/{v}"), n)
                     for n in nodes for v in range(vnodes))
    tokens, owners = zip(*entries)
    if len(set(tokens)) != len(tokens):
        raise ValueError("Duplicate token")
    return lambda h: owners[bisect_left(tokens, h) % len(tokens)]


def compare(keys, vnodes, hot_share=0.20):
    # keys[0] receives hot_share of all requests. The rest share the remainder.
    if len(keys) < 2 or not 0 <= hot_share <= 1:
        raise ValueError("Invalid workload")
    if vnodes:
        before, after = (ring(tuple(range(n)), vnodes) for n in (8, 9))
    else:
        before, after = (lambda h: h % 8), (lambda h: h % 9)
    old, new = [list(map(owner, keys)) for owner in (before, after)]
    changed = sum(x != y for x, y in zip(old, new))
    if vnodes:
        assert all(y == 8 for x, y in zip(old, new) if x != y)
    share = changed / len(keys)
    hot_moved = int(old[0] != new[0])
    traffic = hot_share * hot_moved + (1 - hot_share) * (changed - hot_moved) / (len(keys) - 1)
    return share, max(Counter(new).values()) / len(keys), traffic, old[0], new[0]


def origin(moved):
    # Pessimistic instant: every moved lookup misses, no coalescing or fallback.
    return 10800 * (0.05 + 0.95 * moved)


if __name__ == "__main__":
    keys = [digest(f"sku/{i}") for i in range(100_000)]
    for v in (0, 1, 32, 128, 512):
        share, largest, traffic, old, new = compare(keys, v)
        print(f"{v or 'modulo'}: moved={share:.3%} largest={largest:.3%} "
              f"hot={old}->{new} moved_traffic={traffic:.3%} "
              f"origin_uniform={origin(share):.0f} origin_skewed={origin(traffic):.0f}")
    # Keep the same key set but assign the hot traffic to a key that moves.
    ninth = ring(tuple(range(9)), 128)
    i = next(i for i, h in enumerate(keys) if ninth(h) == 8)
    keys[0], keys[i] = keys[i], keys[0]
    share, _, traffic, old, new = compare(keys, 128)
    print(f"Hot sku/{i}: {old}->{new} moved={share:.3%} "
          f"moved_traffic={traffic:.3%} origin_skewed={origin(traffic):.0f}")
