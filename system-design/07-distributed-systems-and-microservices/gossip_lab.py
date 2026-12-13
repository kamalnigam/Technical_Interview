"""Synchronous push simulation for one update, not a SWIM implementation."""
from random import Random


def trial(seed, fanout, loss, split_rounds, size=256):
    rng = Random(seed)
    informed = {0}
    attempts = 0
    for tick in range(1, 201):
        received = set()
        for sender in sorted(informed):
            # Uniform sample of distinct peers excluding the sender.
            for index in rng.sample(range(size - 1), fanout):
                peer = index + (index >= sender)
                attempts += 1
                dropped = rng.random() < loss
                across = (sender < size // 2) != (peer < size // 2)
                if not dropped and not (tick <= split_rounds and across):
                    received.add(peer)
        informed.update(received)
        if tick <= split_rounds:
            assert all(node < size // 2 for node in informed)
        if len(informed) == size:
            return tick, attempts
    raise RuntimeError("not converged by 200 rounds")


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("fanout loss split | p50 rounds, p95 rounds, p50 attempted sends")
    for fanout, loss, split in [(1, 0, 0), (3, 0, 0), (3, .2, 0), (3, .2, 10)]:
        runs = [trial(seed, fanout, loss, split) for seed in range(100)]
        rounds, sends = map(sorted, zip(*runs))
        assert rounds[0] > split and sends[0] >= 255
        print(fanout, loss, split, "|", rounds[49], rounds[94], sends[49])
    # No finite delivery guarantee with repeated loss.
    try:
        trial(0, 1, 1, 0)
    except RuntimeError:
        print("All packets lost: update still isolated at round 200")
    else:
        raise AssertionError("unexpected delivery")


if __name__ == "__main__":
    main()
