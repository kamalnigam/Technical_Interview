# Cache eviction policies when a report displaces the dashboard

[Handbook](../README.md) · [← Caching strategies](strategies.md) · [Eviction lab](eviction_lab.py) · [Distributed caching →](distributed.md)

**Interviewer** — A reporting job reads a million historical orders once. Five minutes later the support dashboard is slow. Cache memory stayed flat, the database is healthy and every order has a five-minute TTL. Should we increase memory, extend the TTL or switch to LFU?

> I would separate requests by reuse. If the export can be identified reliably, I would let it read existing entries but keep its one-time misses out of the dashboard cache. Then I would replay a second scenario where support actually switches to a new set of orders. A policy that protects yesterday’s winners can make today’s audience pay for every read.

## 1. Diagnose what “full” means

A full cache can be working exactly as intended. The evidence I want is the sequence of insertions, removals and subsequent misses by request class. Start by comparing the same peak interval with and without the export. Tag misses by endpoint, sample the time since each displaced key’s previous use and measure database CPU per completed dashboard response.

| Decision | Question | Example |
| --- | --- | --- |
| Admission | Is this candidate worth storing? | Bypass a one-time export result |
| Eviction | Which resident should give up space? | Remove a cold summary to admit a hot one |
| Expiration | Until when may this copy be used? | Reject a summary past the five-second freshness deadline |
| Invalidation | Which change makes a copy obsolete? | Approval v42 supersedes draft v41 |

Extending a TTL can reduce expiry misses when the freshness contract allows it. It cannot guarantee residency under memory pressure. A five-minute TTL would itself be insufficient to enforce the [five-second support contract](README.md) without an independent deadline or proven invalidation mechanism. Check whether the deployment is serving data that is too old even before addressing performance.

**What would falsify the scan hypothesis?** If the hit rate falls before the report starts, removals are dominated by synchronized expiration or the reporting path bypasses this cache already, investigate refresh scheduling, deployment churn or a change in key encoding. Flat memory usage alone cannot distinguish these cases.

## 2. Reason about the victim

Imagine three entries A, B and C inserted in that order. Read A fifty more times, then B once and C once. A fourth entry D arrives.

| Policy | Victim or outcome | Why this can hurt |
| --- | --- | --- |
| First in, first out (FIFO) | A, the oldest insertion | Frequent reads do not protect it |
| Least recently used (LRU) | A, the oldest last access | One pass through other keys can erase evidence of repeated reuse |
| Least frequently used (LFU), oldest access breaks ties | B, tied with C at two uses | A’s old count can protect it after demand disappears |
| Uniform random | Each resident has a one-third chance | Cheap bookkeeping, unpredictable loss of high-value entries |
| Earliest expiry | Depends on remaining TTL | Expiration time may have little relationship to reload cost |

Exact LRU needs a lookup structure plus a recency order. Even a hit can mutate shared metadata. Under contention, measure synchronization, allocation and CPU overhead. Exact LFU must track counts and locate a low-count victim. A naive scan costs linear time per replacement. Frequency buckets can reduce that search at the expense of more bookkeeping. Decide how to age counts, handle ties and account for keys that leave and later return.

## 3. Replay the same traffic under three policies

Run `python3 system-design/05-caching-fundamentals/eviction_lab.py`. The [lab](eviction_lab.py) holds exactly 100 equal-size objects. There is no expiration, invalidation or concurrency. Each phase starts with the previous phase’s state. Every loop visits its keys in the same order.

| Phase | Requests | LRU misses | Resident LFU misses | Second-touch admission with LRU misses |
| --- | ---: | ---: | ---: | ---: |
| Visit 100 popular orders ten times each | 1,000 | 100 | 100 | 200 |
| Scan 1,000 unrelated orders once | 1,000 | 1,000 | 1,000 | 1,000 |
| Revisit the original orders twice | 200 | 100 | 1 | 0 |
| Switch to 100 entirely new orders for ten passes | 1,000 | 100 | 1,000 | 200 |

**Why did LFU lose exactly one old key?** Each original entry has a frequency count of ten from one insertion and nine hits. The first scanned item displaces the oldest tied resident. That candidate enters with count one and is immediately cheaper to evict than the remaining 99. Each following scan item replaces the previous one. On return, the missing original displaces the last scan item.

**Why did LFU then miss a thousand times?** All returning originals have counts of at least two. The first new order gets a slot, but the next new order evicts it before it can earn a second reference. The counters in this model exist only while an entry is resident. The entire new working set cycles through one slot. A globally tracked popularity estimate or aging can change that result. This experiment does not predict the miss count of a production LFU implementation.

**What did the third policy buy?** A first miss records the key in a separate history capped at 200 identifiers. A repeat while that evidence remains admits the value. One-time scans consume history space without evicting payloads. Genuine demand pays two misses per new key. If the reuse interval exceeds the history capacity, a repeated key may never enter. The extra history also costs memory, so compare policies again under the same total byte budget.

## 4. Improve admission before buying more memory

If the report endpoint is known, bypass admission there first. Rate-limit the export separately. All three policies still paid for its 1,000 source reads. If demand is mixed and callers cannot predict reuse, consider a small recency window plus a frequency estimate that also observes misses.

In Window TinyLFU, new items get a chance in a small window. A candidate leaving that window competes with a resident from the main cache using estimated recent frequencies. A compact sketch lets the policy retain some history beyond resident entries. Collisions can inflate estimates and old evidence must be aged. A larger window helps sudden bursts and admits more scan traffic. Compare the [Caffeine policy overview](https://github.com/ben-manes/caffeine/wiki/Efficiency) with the deliberately simpler second-touch model.

**What if entries differ in size?** One 1 MiB report can displace 256 summaries of 4 KiB each. Suppose the report is reused twice per minute and costs 80 ms of source CPU per reload. It saves 160 ms/minute. If each displaced summary would be reused once per minute and saves 2 ms, their combined value is 512 ms/minute. Under these assumptions the larger object loses by 352 ms/minute. Account separately for user latency, network bytes and serialization. A report with a strict deadline might warrant an isolated pool instead.

## 5. Map the design to Redis

Redis approximates LRU by sampling candidates. Its LFU policy uses probabilistic counters and decay. Tuning the sample size or decay changes both overhead and adaptation. The [Redis eviction reference](https://redis.io/docs/latest/develop/reference/eviction/) describes the policies and memory accounting.

- **All keys eligible.** A reasonable starting point for a dedicated, reconstructible cache. Compare recency and frequency using workload traces that include a real shift in popularity.
- **Only expiring keys eligible.** If non-expiring records occupy most memory, a small eligible set absorbs the churn. With no eligible keys the policy behaves like no eviction. Verify that intended candidates actually carry an expiry.
- **No eviction.** Writes requiring additional memory can fail. Decide whether a failed cache fill can be skipped and how to prevent aggressive retries. Keep durable receipts and correctness-critical coordination outside a disposable payload pool.

Leave headroom for process overhead, fragmentation, replication and persistence buffers. A configured dataset ceiling and the host’s physical memory limit are separate constraints. Review the [stale fill exercise](strategies.md) before treating eviction of version metadata as harmless.

## 6. Make a rollout decision

Replay ordinary traffic, a scan, a sudden popularity change and simultaneous expiration. Preserve ordering and object sizes. Compare dashboard misses per second, database CPU, byte hit rate, p99, rejected inserts and time to recover after each transition. A global hit ratio can fall during a harmless export even while every dashboard lookup hits.

Start with a small isolated traffic cohort. Hold its memory budget constant and include the period after the report. With the earlier 1,800 reads/s source allowance, a 96% baseline at 24,000 requests/s leaves 840 reads/s for additional misses before refresh work. If a policy saves memory but pushes the source past that boundary, stop expanding the cohort. Avoid flushing every node to reverse the experiment.

**Recommendation.** Bypass one-time admissions first. If unpredictable scans remain, test an aging admission policy against LRU. Buy more memory when the measured reusable working set merits it. Then repeat the experiment per node, because a fleet average can hide a [single overloaded owner](distributed.md).
