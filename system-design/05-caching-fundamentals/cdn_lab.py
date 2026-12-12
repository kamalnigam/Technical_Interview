"""Two cold-cache passes for one public policy. No HTTP server required."""
from itertools import product


def replay(mode):
    # Origin output depends on language and encoding only. Campaign is analytics.
    edge, shield = {}, {}
    misses = wrong = 0
    for _, pop, lang, encoding, campaign in product(
            range(2), range(40), ("en", "hi", "fr"), ("br", "gzip"), range(50)):
        expected = (lang, encoding)
        key = {"missing-language": (encoding,),
               "all-parameters": (lang, encoding, campaign),
               "normalized": (lang, encoding)}[mode]
        if (pop, key) not in edge:
            misses += 1
            shield.setdefault(key, expected)
            edge[pop, key] = shield[key]
        wrong += edge[pop, key] != expected
    return misses, len(shield), wrong


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    print("24,000 requests: edge misses, origin fills, wrong variants")
    for mode, expected in [("missing-language", (80, 2, 16000)),
                           ("all-parameters", (12000, 300, 0)),
                           ("normalized", (240, 6, 0))]:
        result = replay(mode)
        print(mode, result)
        assert result == expected
    # A downstream cache inherits age. Ignore transit and clock error here.
    age, shared_lifetime, browser_lifetime = 52, 60, 15
    remaining = tuple(max(0, ttl - age) for ttl in (shared_lifetime, browser_lifetime))
    assert remaining == (8, 0)
    print("Fresh seconds remaining at the edge and browser:", remaining)
