# Caching 101 · How much traffic can the database afford to miss?

[Handbook](../README.md) · [← Bloom filters](../04-database-fundamentals/bloom-filters.md) · [Capacity exercise](cache_capacity.py) · [Caching strategies](strategies.md) · [Eviction policies](eviction.md) · [Distributed caching](distributed.md) · [CDN](cdn.md)

**Interviewer** — A returns dashboard polls order summaries 24,000 times a second during a sale. The database team can spare 1,800 reads per second. A pilot cache reports a 96% hit rate. Would you approve the launch?

> I would approve a limited rollout after a cold-start rehearsal. At 96% hits the dashboard sends 960 reads per second to the database. A fall to 90% sends 2,400. I need to know which requests can wait when that happens, whether a hit is fresh enough for its caller and how we will keep support traffic from consuming the capacity reserved for checkout.

## 1. Decide what a hit means

A cache keeps a reusable copy of a result closer to its consumers. This works when requests repeat before the copy expires or is displaced. The first design question is whether two requests are allowed to share the same answer.

| Request | Acceptable result | Read path |
| --- | --- | --- |
| Agent opens an order summary | A snapshot up to five seconds behind | Authorized lookup of a bounded-age summary |
| Buyer refreshes after approval | At least the order version in the acknowledgment | Check the version or use a [current reader](../04-database-fundamentals/replication.md) |
| Agent approves the final unit | Current entitlement and request identity at commit | Transactional check at the owner |
| Analyst requests last month’s totals | Report as of a named cutoff | Reusable aggregate tagged with its cutoff |

Cache a canonical summary with a key such as `summary:v3:tenant-17:order-981`. The schema version prevents an old decoder from misreading a new payload. The order’s business version belongs in the value for freshness checks. Authorize each caller, derive tenant scope from trusted identity and apply field-level redaction before returning the response. If caching a rendered response, account for permissions, locale, currency and representation. When it is hard to prove equivalence, share less.

**Would you cache a missing order?** A short-lived negative entry can absorb repeated probes for nonexistent IDs. A buyer may also request a newly created order before replication catches up. Cache absence only when the source can establish it for the required snapshot. Never turn a timeout into “not found.” A caller carrying a creation receipt should bypass an older negative entry. Compare with [Bloom filter coverage](../04-database-fundamentals/bloom-filters.md).

## 2. Budget misses before sizing memory

Assume one source query per missed request, uniform query cost, no retries and no overlapping fills in the steady-state estimate. The 1,800/s allowance is what remains after reserving capacity for commands. The numbers are hypothetical.

```text
source reads/s = requests/s × (1 − usable hit fraction) + separate refreshes/s
minimum hit fraction = 1 − (source budget − separate refreshes/s) / requests/s
```

| Usable hits | Demand on the source | Margin against 1,800/s |
| ---: | ---: | ---: |
| 96% | 960/s | +840/s |
| 92.5% | 1,800/s | 0 |
| 90% | 2,400/s | −600/s |
| Cold cache | 24,000/s | −22,200/s |

Run `python3 system-design/05-caching-fundamentals/cache_capacity.py`. The [exercise](cache_capacity.py) also adds 300 independent refreshes/s. That leaves 1,500 reads/s for misses, so the minimum rises to 93.75%. Hitting that minimum consumes every available slot. Set alerts early enough to react before saturation.

**Interviewer** — The service reports 96%, yet the writer is overloaded. What did the graph hide?

Suppose every hit would have saved a 1 ms CPU query and every miss costs 12 ms of CPU. The 960 misses consume 11.52 CPU seconds per second. The hit ratio counts requests equally, even though the database pays different prices for them. Break down misses by query fingerprint, tenant and cost. Compare database CPU saved, bytes served and actual completions. A lookup that finds an expired or unauthorized value earns no usable hit.

Averages also hide the latency distribution. With a fixed 2 ms hit and 82 ms miss, 96% hits produce a mean of 5.2 ms. The 99th percentile is still 82 ms in this two-point example. If a page needs ten independent lookups, the chance that at least one misses is about 33.5% at that same hit rate. Measure complete page latency and correlated expirations.

## 3. Choose where copies live

| Placement | Useful when | Failure to rehearse |
| --- | --- | --- |
| Process memory (L1) | A few objects dominate traffic and network overhead matters | Each deployment starts cold and invalidations may miss a process |
| Shared cache (L2) | Many instances reuse the same working set | One busy key overloads its owner or a network timeout consumes the request deadline |
| Precomputed read model | A summary is expensive to assemble even once per miss | Rebuild or event lag leaves the projection behind the source |

Start with a shared cache if broad reuse warrants the network hop. Add a small local tier only after measuring a hot key or a latency problem. With 60% local hits and 90% shared hits **among local misses**, the source sees 40% × 10% = 4% of requests. Losing the local tier sends 24,000 requests/s to the shared tier instead of 9,600. Its hit distribution may also change.

Suppose the reusable working set is two million entries averaging 1,200 bytes of payload and 300 bytes of measured key and metadata cost. One copy needs 3 GB decimal. With one replica and a 75% occupancy target, provision roughly 8 GB across the two copies. Separately budget allocator fragmentation, client buffers, failover and temporary overlap during schema migrations. Measure the working set by replaying peak traces at different capacities. A table containing a billion historical orders does not imply a billion active keys.

## 4. Spend the freshness budget once

The support contract allows five seconds of lag. A snapshot proven current through 12:00:00 reaches the shared cache at 12:00:02 and the process at 12:00:04. Its deadline remains 12:00:05. The process has at most one second left, less any allowance for clock uncertainty and response delivery. Starting a fresh five-second TTL at each hop would let the last copy survive until 12:00:09.

Record the source’s verified coverage time or a conservative bound on it. A record last edited a month ago can be perfectly current if checked now. Conversely, inserting a stale replica result into memory now does not establish freshness. When coverage is unknown, use a source that can establish the guarantee or report that the dashboard is delayed.

Use an earlier **soft deadline** to start a refresh and a **hard deadline** after which this value is ineligible. Randomize refreshes within that interval. Positive jitter beyond the hard deadline violates the promise. The [strategy exercise](strategies.md) handles a second risk when a slow refresh returns after a newer write.

## 5. Rehearse the first 80 milliseconds

One order receives 3,000 requests/s. Its cached value expires and a fetch takes 80 ms. With evenly spaced arrivals there are 240 requests before the first fill completes.

| Coordination | Source fetches started in that interval |
| --- | ---: |
| Each caller fetches | 240 |
| One fetch in flight per process across 40 busy processes | 40 |
| One shared owner for the key, under ideal coordination | 1 |

The [calculator](cache_capacity.py) assumes round-robin traffic, no timeouts and successful publication. In production, bound waiter counts and waiting time. A failed owner must release or lose its lease. A late owner must be prevented from overwriting a newer result. Coalescing helps repeated requests for one key. It does little for 24,000 distinct cold keys.

## 6. Decide what fails first

A cache outage can expose 25 times the steady-state source traffic in this example. Reserve independent connection and concurrency budgets for checkout. Limit dashboard source admission across the fleet, including retries and refreshes. At a 30 ms mean hold time, 1,800/s implies 54 concurrent operations on average. Use load tests to set the actual concurrency ceiling and watch queue age as well as rate.

During a cold start, admit bounded fills for high-demand summaries, serve still-eligible copies and ask remaining clients to slow polling with randomized backoff. If the deadline expires, show an explicit delay. Avoid a fleet-wide purge during recovery. Restore normal polling in stages as usable hit rate, database headroom and checkout latency recover.

**Launch test.** Remove the shared cache during peak replay, restart half the processes and expire the most popular key. Verify the source stays within its tested envelope, the command path meets its objective and no response exceeds the freshness contract. A high hit rate during normal operation is only one part of that decision.
