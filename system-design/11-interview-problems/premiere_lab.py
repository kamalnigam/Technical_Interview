"""Python 3.9+. Idealized one-second ticks with no departures or retries."""
from fractions import Fraction

ARRIVALS = 20_000
VIDEO_BUDGET = 4_800_000  # Mbit/s after protecting existing playback


def run(license_rate, mbps):
    waiting = sessions = 0
    first_excess = None
    for second in range(1, 61):
        waiting += ARRIVALS
        started = min(waiting, license_rate)
        sessions += started
        waiting -= started
        assert sessions + waiting == ARRIVALS * second
        if sessions * mbps > VIDEO_BUDGET and first_excess is None:
            first_excess = second
    return sessions, waiting, sessions * mbps, first_excess


if __name__ == "__main__":
    for rate, bitrate, expected in [
        (12_000, 5, (720_000, 480_000, 3_600_000, None)),
        (24_000, 5, (1_200_000, 0, 6_000_000, 49)),
        (24_000, 3.5, (1_200_000, 0, 4_200_000, None)),
    ]:
        result = run(rate, bitrate)
        assert result == expected
        print(rate, "licenses/s,", bitrate, "Mbit/s", result)
    local_viewers = 1_200_000 * Fraction(2, 5)
    local_limit = 1_200_000 / local_viewers
    assert local_limit == 2.5 and local_viewers * 3.5 > 1_200_000
    print("Local path permits", float(local_limit), "Mbit/s per viewer")
