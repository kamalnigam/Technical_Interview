"""Analyze a synthetic fork/join request. All offsets use the same clock."""
from random import Random


def covered(intervals):
    total = end = 0
    for start, finish in sorted(intervals):
        if not 0 <= start <= finish:
            raise ValueError("invalid interval")
        total += max(0, finish - max(start, end))
        end = max(end, finish)
    return total


def request(policy_ms, order_ms):
    # Prefix 20, two parallel reads, 30 ms coordination, 80 ms commit, 20 ms reply.
    reads = [(20, 20 + policy_ms), (20, 20 + order_ms)]
    join = max(stop for _, stop in reads)
    spans = reads + [(join + 30, join + 110)]
    elapsed = join + 130
    return elapsed, sum(b - a for a, b in spans), covered(spans), elapsed - covered(spans)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    assert covered([]) == 0 and covered([(4, 8), (0, 10), (12, 14)]) == 12
    print("elapsed, sum of direct children, covered, uncovered (ms)")
    for policy, order, expected in [(180, 350, 500), (80, 350, 500),
                                    (180, 250, 400), (180, 100, 330)]:
        result = request(policy, order)
        assert result[0] == expected and result[-1] == 70
        print(policy, order, result)
    assert request(180, 350) == (500, 610, 430, 70)

    # Keep slow traces plus a 1% random sample of normal traces.
    rng = Random(42)
    normal_kept = sum(rng.random() < .01 for _ in range(9900))
    slow_kept = 100
    print("Slow requests: 1% of traffic,", round(100 * slow_kept /
          (slow_kept + normal_kept), 2), "% of retained traces")
