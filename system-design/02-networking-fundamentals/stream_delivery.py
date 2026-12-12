"""Offline illustration of TCP byte ordering and independent QUIC streams."""
from math import isfinite


def delivery(chunks, transport):
    """Input triples follow send order and each stream's byte order.
    Each chunk occupies a separate packet. Arrival times include recovery of loss.
    No compression dependencies, flow limits or additional application delay.
    """
    if transport not in ("tcp", "quic"):
        raise ValueError("Unknown transport")
    barrier, finished = {}, {}
    for stream, label, arrival in chunks:
        if not isfinite(arrival) or arrival < 0:
            raise ValueError("Invalid arrival")
        group = "connection" if transport == "tcp" else stream
        barrier[group] = max(barrier.get(group, 0), arrival)
        finished[stream] = barrier[group]
    return finished


if __name__ == "__main__":
    for title, recovered_at in [("healthy", 20), ("loss", 140)]:
        chunks = [("image", "part 1", recovered_at), ("price", "all", 30),
                  ("stock", "all", 35), ("image", "part 2", 45)]
        for kind in ("tcp", "quic"):
            result = delivery(chunks, kind)
            print(title, kind, result, "essential ready", max(result["price"],
                  result["stock"]), "all ready", max(result.values()))
