# Read-through vs write-through caching when the database commits first

[Handbook](../README.md) · [← Strong vs eventual consistency](consistency.md) · [SQLite cache exercise](cache_policy_lab.py) · [Push vs pull →](push-pull.md)

**Interviewer** — The returns team wants read-through caching to simplify application code. Support wants write-through so an updated order appears immediately. The database commits v42, the cache update times out and a second instance still serves v41. Which team chose the wrong pattern?

> I would ask two questions. Who loads a missing entry, and what must complete before a write is acknowledged? Read-through and write-through can coexist. Neither choice alone gives the buyer a freshness guarantee after a partial failure. I would preserve the durable approval, repair the cache and require the confirmation read to meet v42.

## 1. Separate the read contract from the write contract

A read-through cache exposes a get operation that invokes its configured loader on a miss. With cache-aside the application explicitly coordinates lookup, source read and fill. A write-through abstraction coordinates persistence and cache publication on the synchronous write path. Exact ordering, transactional coupling and error semantics vary across implementations. [Hazelcast MapStore](https://docs.hazelcast.com/hazelcast/5.5/mapstore/working-with-external-data) is one example of a cache integration with external storage.

For a controlled comparison, hold the read path constant. Both designs below use a read-through loader. Both write the database first. The difference is whether the normal write path removes the old value or publishes the new one before returning.

| Design | On a successful update | First subsequent read | Operational risk |
| --- | --- | --- | --- |
| Read-through plus invalidation | Commit v42 and remove the older copy | Loader fetches v42 from an eligible source | Concurrent misses or a stale replica can make the first read expensive |
| Read-through plus synchronous write-through | Commit v42 and publish the v42 summary | Hit if the value survives and is eligible | Cache latency joins the write path, including for values never read |

Write-through does not eliminate misses. Evictions, cache restarts, new regions and updates made outside the normal path all require a loader. Conversely, a read-through implementation needs an explicit response to source mutations. A loader invoked only on a miss cannot detect a stale hit by itself.

## 2. Define success across two stores

Assume the order database owns refund state. The cache holds a disposable summary. The API can distinguish a committed business decision from a cache publication failure through a durable receipt.

```mermaid
sequenceDiagram
    participant C as Client
    participant W as Write service
    participant D as Order database
    participant K as Shared cache
    participant R as Repair consumer
    C->>W: Approve with request R1
    W->>D: Commit v42, receipt and repair record
    D-->>W: Committed
    W->>K: Publish v42 or invalidate v41
    K--xW: Cache operation times out
    C->>W: Resolve R1 with the same key
    W->>D: Read durable receipt
    W-->>C: Approval committed at v42
    R->>K: Remove entries older than v42
```

A timeout can mean the cache never received the request or that it applied the change and lost the reply. Make the repair safe in both histories. In the healthy path, remove the repair record only after cache handling succeeds. If the process dies after the cache mutation, replaying the record should preserve a newer value.

**Why not roll back the database on cache failure?** The transaction may already be committed, visible and consumed by downstream workers. An attempted reversal is a separate business operation with its own preconditions. A cache outage cannot determine whether a refund was valid. Preserve the approval receipt and resolve ambiguity by the same business key.

A product that promises synchronous cache publication on every successful write must distinguish normal success from a committed-but-degraded result. If the application acknowledges after database commit and always updates the cache later, describe that path as asynchronous propagation. Document which behavior the client actually receives.

## 3. Run both policies through the same failure

Run `python3 system-design/09-system-design-trade-offs/cache_policy_lab.py`. The [exercise](cache_policy_lab.py) uses SQLite transactions for one order, receipts and repair records. The cache is an in-process version number. The first outage is injected after commit and before the cache is changed.

| Step | Invalidate on write | Publish on write |
| --- | --- | --- |
| Start | Database 41, cache 41 | Database 41, cache 41 |
| R1 commits, cache operation fails | Database 42, cache 41 | Database 42, cache 41 |
| Unconstrained read | Returns 41 | Returns 41 |
| Retry R1 with the same identity | Receipt returns 42, no new mutation | Receipt returns 42, no new mutation |
| Read requiring at least 42 | Loader fetches 42 | Loader fetches 42 |
| R2 commits successfully | Cache empty | Cache 43 |
| Late repair for 42 runs | Cache remains empty | Cache preserves 43 |
| Next ordinary read | Load 43 | Hit 43 |

A final trial commits R3 at v44 and loses the acknowledgment after the cache mutation. Retrying R3 and replaying the repair preserve v44. The exercise checks that R1 changes the version once and that the delayed repair cannot discard v43. It assumes stable request content, one sequential caller and an authoritative loader. Production receipts must bind identity to the normalized request. An actual cache must implement the version check and mutation atomically. The model does not simulate simultaneous writers, cache replication or network timing.

**Can a delayed loader undo the repair?** Yes. A reader may have fetched v41 before the invalidation and attempt to publish it afterward. Guard publication with a fill token and minimum known version. Keep the caller’s required version independent of volatile metadata. The [stale fill exercise](../05-caching-fundamentals/strategies.md) tests a cache restart that loses the local version floor.

## 4. Calculate when eager publication pays

Suppose we observe 10,000 distinct updated versions. Count a version as reused only if a caller needs it before it is superseded or expires. Repeated reads of an already-loaded version do not create another first-fill saving.

Assume the following illustrative marginal costs, expressed in one common resource-cost unit. Exclude the database mutation and ordinary cache lookup because both paths pay them.

- Invalidate an old entry for 0.1 units per update.
- Construct and publish the new summary directly from the write result for 0.6 units per update.
- Load a missing summary from the database and fill the cache for 2.5 units per reused version.

```text
lazy cost  = writes × 0.1 + reused versions × 2.5
eager cost = writes × 0.6
break-even reuse fraction = (0.6 − 0.1) / 2.5 = 20%
```

| Versions read before replacement | Reuse fraction | Invalidate and load | Publish eagerly |
| ---: | ---: | ---: | ---: |
| 200 | 2% | 1,500 | 6,000 |
| 2,000 | 20% | 6,000 | 6,000 |
| 8,000 | 80% | 21,000 | 6,000 |

**Why can a 99% hit rate mislead?** Imagine 100 hot orders generating almost every read while thousands of cold orders are updated once and never opened. A high global hit rate can coexist with very low reuse of newly written versions. Measure the fraction of published versions that earn at least one eligible hit, segmented by order state and tenant.

The calculation assumes a coalesced first load and no eviction before reuse. If only 80% of eagerly published values survive until their first read, the avoided cost per reused version falls to 0.8 × 2.5 = 2 units. The break-even reuse fraction becomes 25%. If constructing an eager summary requires the same expensive database join as a miss, recalculate the 0.6 input. A cheaper total cost can still violate the write latency objective.

## 5. Find the hidden work in a cache hit

A summary may be a join of order, payment and shipping state. An order version alone cannot certify a later payment update. Either maintain a projection with its own progress contract or store the relevant dependency versions. Prevent a write-through handler from publishing a partial object that silently erases fields from another owner.

A cache keyed by order ID cannot directly maintain every sorted merchant queue, filtered search and page cursor that contains the order. For broad queries, consider short-lived results and a separately maintained read model. Enumerating thousands of dependent keys synchronously can make one write fan out across the cache fleet.

**What if the loader reads a replica?** After invalidation, a replica can still return v41 and repopulate the cache. A buyer presenting v42 needs a qualifying reader or a bounded fallback. A support agent may accept an older view within a verified time budget. Preserve the original freshness deadline when copying a value into a local tier. See [consistency contracts](consistency.md).

## 6. Roll out by cohort and test the reversal

1. Measure distinct updated versions, first-read latency, publication cost, eviction before first use and source load for each cohort.
2. Compare one eager cohort with a comparable invalidation cohort. Keep expiry, payload, memory budget and workload mix stable. Include cache operation latency in write p99.
3. Inject a cache timeout before publication and a lost acknowledgment after publication. Delay repairs, evict metadata and replay a duplicate command. Verify committed versions, eligible reads and pending repair age.
4. Disable eager publication for the cohort and keep invalidation active. Check that source capacity can absorb the new misses before switching the whole fleet. Avoid a global purge during rollback.

**Recommendation.** For rarely reopened orders, invalidate and load on demand. For frequently viewed summaries built cheaply from a committed result, test eager publication when measured reuse exceeds the workload-specific threshold and write latency stays acceptable. Keep a common recovery path for both policies. The choice of cache population should never decide whether a financial command succeeded.
