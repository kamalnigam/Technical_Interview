"""Deterministic one-second buckets. Standard library, no external service."""
from collections import deque


def recover(failure_percent, delay=30, seconds=3600):
    if not 0 <= failure_percent <= 100 or delay < 1 or seconds < 1:
        raise ValueError("invalid failure percentage, delay or duration")
    ready = 600 * 600  # ten-minute outage with intake still open
    later = deque([0] * delay)
    completed = attempted = 0
    for elapsed in range(1, seconds + 1):
        ready += 600 + later.popleft()
        attempts = min(ready, 1000)
        ready -= attempts
        failed = attempts * failure_percent // 100
        later.append(failed)
        attempted += attempts
        completed += attempts - failed
        assert ready + sum(later) + completed == 360000 + 600 * elapsed
        if not ready:
            break
    return elapsed, ready, sum(later), completed, attempted


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("failure % | seconds, ready, delayed, completed, attempts")
    for percent, expected in [(0, (900, 0, 0)), (20, (1770, 0, 6000)),
                              (40, (3600, 348000, 12000)),
                              (50, (3600, 705000, 15000))]:
        result = recover(percent)
        print(percent, result)
        assert result[:3] == expected
