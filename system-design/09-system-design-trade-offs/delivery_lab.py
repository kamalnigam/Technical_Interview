"""One-second fluid batches. All pending records are retained at the source."""
from collections import Counter


def run(mode):
    if mode not in ("retry-all", "credit", "pull"):
        raise ValueError(mode)
    pending = accepted = attempts = requests = peak = 0
    for second in range(1, 2001):
        incoming = 600 if second <= 60 else 50
        pending += incoming
        capacity = 0 if 21 <= second <= 30 else 100
        if mode == "retry-all":
            sent = pending
            requests += sent  # one request per record
        elif mode == "credit":
            sent = min(pending, capacity)
            requests += int(sent > 0)  # one batch per positive credit grant
        else:
            sent = min(pending, capacity)
            requests += int(capacity > 0)  # one page when ready
        attempts += sent
        done = min(sent, capacity)
        pending -= done
        accepted += done
        peak = max(peak, pending)
        assert accepted + pending == 600 * min(second, 60) + 50 * max(0, second - 60)
        if second >= 60 and not pending:
            return peak, second - 60, accepted, attempts, requests
    raise RuntimeError("backlog did not drain")


def resume():
    # Notifications contain a high-water mark. One is lost, one arrives late.
    log = list(range(1, 9))
    cursor = 0
    applied = Counter()
    for hint in (3, 6, 3, len(log)):  # last value comes from scheduled reconciliation
        if hint <= cursor:
            continue
        page = log[cursor:hint]
        if hint == 6:
            page += page  # response lost, replay same page
        for record in page:
            if record > cursor:
                assert record == cursor + 1
                applied[record] += 1
                cursor = record
    assert cursor == 8 and applied == Counter(log)
    print("Stale hint, repeated page and lost last hint: eight unique records")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("peak backlog, seconds after burst, accepted, record attempts, data requests")
    for mode in ("retry-all", "credit", "pull"):
        result = run(mode)
        print(mode, result)
        assert result[:3] == (31000, 620, 67000)
        if mode != "retry-all":
            assert result[3:] == (67000, 670)
    resume()
