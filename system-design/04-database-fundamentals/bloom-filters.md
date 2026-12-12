# Bloom filters for a billion return receipts

[Handbook](../README.md) · [← Replication](replication.md) · [Bloom filter lab](bloom_lab.py) · [Roadmap](../ROADMAP.md) · [Caching 101 →](../05-caching-fundamentals/README.md)

**Interviewer** — We keep a billion return receipts. Most lookups for incoming request IDs miss. A team proposes a Bloom filter so we can skip the database check and issue refunds immediately. Would you approve?

> I would use a filter to avoid unnecessary searches of immutable receipt files. I would keep an atomic claim on the request ID before issuing a refund. Two workers can both observe absence before either records its decision. Even a perfect membership test cannot serialize those workers.

## 1. Define exactly what a negative proves

A standard Bloom filter represents a set with a bit array and a fixed set of hash probes. Adding a key sets every selected bit. Looking it up asks whether all those bits are set. If any bit is zero, the key was absent from the represented set, provided construction is complete, the bits are intact and both operations encode and hash the key identically.

Take a toy array with 12 positions and three probes per key.

| Operation | Positions | Interpretation |
| --- | --- | --- |
| Insert A | 1, 4, 9 | Set those bits |
| Insert B | 2, 4, 7 | Bit 4 is shared |
| Query C | 1, 2, 7 | All set by other keys, so C is a false positive |
| Query D | 1, 4, 8 | Bit 8 is zero, so D is absent from this set |

Clearing A’s bits would also clear bit 4 for B. A later query could miss a real member. This is why ordinary Bloom filters do not support arbitrary deletion. An obsolete positive after a deletion costs an extra exact lookup. A false negative can hide a receipt.

**What does “this set” mean?** A filter for a sealed January file says nothing about February, a mutable write buffer or an event arriving late. A negative result from a stale copy can be mathematically correct and still produce the wrong answer for the customer.

## 2. Size the filter from a cost target

Let `n` be the expected distinct keys, `m` the number of bits and `k` the probes per key. With approximately independent uniform probes, one bit survives all insertions as zero with probability `(1 − 1/m)^(kn)`, approximately `exp(−kn/m)`. An absent key passes if all k probes hit occupied positions.

```text
false-positive probability p ≈ (1 − exp(−kn/m))^k
bits for target p          m ≈ −n ln(p) / (ln 2)^2
near-optimal probes        k ≈ (m/n) ln 2
```

For one billion distinct keys, the approximate raw bit-array budget is as follows. Round the probe count and recompute the expected rate before deployment.

| Target false positives | Bits per key | Raw decimal storage | Probes |
| --- | ---: | ---: | ---: |
| 1% | 9.59 | 1.20 GB | 7 |
| 0.1% | 14.38 | 1.80 GB | 10 |
| 0.01% | 19.17 | 2.40 GB | 13 |

A 1% filter replicated into 40 service processes consumes about 48 GB across the fleet. Holding old and new generations during replacement can temporarily double that. A shared filter reduces copies but introduces a network dependency. Measure memory locality, serialization, network time and extra failure handling. See [Bloom filter implementation and sizing examples](https://redis.io/docs/latest/develop/data-types/probabilistic/bloom-filter/).

## 3. Ask how many reads actually disappear

Assume 100,000 lookups/s against one sealed archive. Of these, 5,000 are present and 95,000 absent. A complete 1% filter forwards all 5,000 members and about 950 nonmembers. It saves roughly 94,050 exact lookups/s. Among the 5,950 positive answers, about **16% are wrong**. The advertised 1% is conditional on a key being absent. It is not the probability that a positive answer is wrong.

Tightening the target to 0.1% reduces false positives to about 95/s. That saves another 855 lookups/s for roughly 600 MB of additional raw memory per copy and three more probes on full positive checks. Compare that marginal improvement with the cost of the archive requests.

**When would you remove it?** Suppose a local check costs 4 microseconds and the exact operation costs 40 microseconds. At 95% misses, expected work is approximately `4 + 0.0595 × 40 = 6.38` microseconds per lookup. At 2% misses, it becomes `4 + 0.9802 × 40 = 43.208` microseconds. With those assumptions the filter makes a hit-heavy path slower. These figures model average serial work. Measure tail latency separately.

## 4. Design around immutable files

Consider a log-structured store with an active memory table and sorted, immutable files. A key range check selects candidate files. For each candidate, a negative filter result can skip that file. A positive leads to an exact index and data lookup. Preserve version order and snapshot visibility across files.

1. Build each filter from the same keys as its file. Include keys carrying deletion markers. Skipping a newer deletion marker could expose an older value.
2. Publish the file, filter metadata and checksums together through a versioned manifest. Pin readers to a consistent generation. If a filter is missing or its encoding is unknown, read the file normally.
3. Search the mutable state too. A negative on every sealed file says nothing about a new receipt in memory.
4. During compaction build replacement filters from the emitted records. Retire old files and filters only after readers release their snapshots.

**How do twenty files change the calculation?** For an absent key and twenty independent candidate filters at 1% each, the chance of at least one false positive is `1 − 0.99^20 ≈ 18.2%`. Expected unnecessary file probes are 0.2 per request. The expectation follows by addition even without independence. The probability of at least one hit depends on correlation. Reduce candidate overlap or assign tighter budgets to the most expensive files before increasing memory everywhere.

## 5. Handle a filter fed by changing data

A service-level filter maintained through a change stream has a harder contract. Suppose a new receipt commits at position 201 but the consumer has covered only through 200. A negative cannot settle a lookup requiring 201. The [replication chapter](replication.md) explains why receipt of a record and visibility of its effect are separate milestones.

For an append-only receipt set, take a consistent snapshot paired with its stream position. Build a new generation while retaining later changes. Replay inserts through a contiguous checkpoint, verify known members and atomically publish the bits plus the checkpoint. Advance coverage only after all corresponding updates are visible. Use a checkpoint per shard for independent streams. A maximum observed event ID cannot reveal an intervening gap.

For a request tied to a known snapshot, bypass a filter whose coverage is insufficient. For a request asking for the latest state without a trustworthy bound, consult the authoritative path or check a complete recent-write delta as well. A process restart, missed update or incompatible hash change should increase database work until coverage is restored. Plan rate limits for that fallback.

**Can we skip the receipt insert when the filter says present?** No. Read the exact record and compare the original request payload. If no record exists, attempt the same transactional unique claim as any other request. If the filter says absent, that claim is still required. When the database already performs a cheap atomic insert on conflict, a separate filter may save no round trips.

## 6. Reproduce saturation and stale coverage

Run `python3 system-design/04-database-fundamentals/bloom_lab.py`. The [standard-library exercise](bloom_lab.py) derives seven positions from two hash values and allocates 958,506 bits for 100,000 keys. It checks all inserted members and queries a separate, deterministic set of 100,000 absent keys.

| Inserted keys | Predicted false-positive rate | Observed false positives |
| --- | ---: | ---: |
| 100,000 | 1.00% | 996 of 100,000 |
| 200,000 | 15.75% | 15,603 of 100,000 |

The final exercise introduces a key after checkpoint 200. It verifies that a negative cannot skip the lookup at snapshot 201 until the insert has been processed. The script models ordering in one process. It does not test concurrent bit updates, crash recovery or production throughput.

**Production review.** Track bit occupancy, observed false positives among confirmed absent probes, exact reads avoided, coverage lag, rebuild duration and peak memory. Sample a fraction of skipped reads against the same authoritative snapshot to detect missing members. Treat a confirmed false negative as a correctness incident and bypass the affected generation. If the set grows without a predictable bound, consider layered filters with a combined error budget. For frequent deletions, compare counting filters with exact sets and account for counter overflow and duplicate removals.

**Decision.** Keep the transactional receipt as the authority. Start with one filter per immutable archive file where misses are expensive. Expand only if measured savings justify the memory, rebuild and fallback costs.
