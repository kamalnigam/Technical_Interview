# Caching strategies when a draft reappears after approval

[Handbook](../README.md) · [← Caching 101](README.md) · [Race exercise](cache_race.py) · [Eviction policies →](eviction.md)

**Interviewer** — We update the database, commit and delete the cache key. A support agent still sees “draft” after approving a return. The deletion succeeded. Would switching to write-through solve it?

> I would reconstruct the order in which readers publish their results. Deleting a key removes the value stored at that instant. It cannot recall an older query already in flight. I would give the confirmation request a minimum order version, reject obsolete cache fills and retain a hard freshness deadline for other readers. Then I would choose how to populate the cache based on reuse and write volume.

## 1. Reproduce the race without a cache failure

Assume each committed order change increments its version. Two application instances share one cache. A reader starts just before the approval.

| Time | Reader | Writer | Cache after the step |
| --- | --- | --- | --- |
| 0 ms | Misses and reads draft v41 | | Empty |
| 10 ms | Paused before publication | Commits approved v42 | Empty |
| 15 ms | | Deletes the key successfully | Empty |
| 80 ms | Publishes the saved v41 | | Draft v41 |
| 90 ms | A second agent reads the key | | Draft v41 |

Writing v42 to the cache at 15 ms instead of deleting it would still allow the unconditional write at 80 ms to replace it. Deleting before the database commit opens another window during which a reader can fetch v41. A second delayed deletion can reduce the frequency, but a paused reader can resume after any fixed delay. The ordering requirement belongs at publication.

## 2. Separate the decisions hidden in “caching strategy”

These patterns answer different questions. A system can combine a read policy, a write policy and a refresh policy.

| Pattern | Who does the work? | When I would choose it | Failure to price in |
| --- | --- | --- | --- |
| Cache-aside | Application checks cache, loads on miss and publishes | Different callers require different source freshness | Multiple services may implement inconsistent keys and invalidation |
| Read-through | Cache abstraction calls a configured loader on a miss | Many callers share the same loading rules | Loader hides source latency or cannot honor a caller’s minimum version |
| Write-around | Writer persists to the source and skips cache population | Bulk imports or rarely revisited objects | Existing copies must still be invalidated or allowed to expire within contract |
| Write-through | Write layer synchronously updates backing store and cache on its success path | Newly written results are immediately read by many callers | Partial success and extra write latency |
| Write-behind | Acknowledgment precedes later persistence to the backing store | Buffered updates with explicit durability and ordering rules | Loss, reordering and backlog during a sink outage |
| Refresh-ahead | A worker refreshes likely hot entries before expiry | Repeated predictable demand and expensive cold reads | Idle entries consume source capacity and refreshes race with commands |

Terminology varies across products. Ask who acknowledges the write, which copy is durable then, and who retries if the other update fails. Compare [Microsoft’s cache-aside guidance](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside) and [Amazon ElastiCache caching strategies](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/Strategies.html).

**Decision for the returns service.** Use cache-aside for support summaries, write-around with versioned invalidation for commands, and selective refresh-ahead for frequently visited orders. Return the committed summary directly to the approving agent. If 10,000 orders change each second and only 2% are subsequently read during their cache lifetime, eagerly populating every changed order would build 9,800 unused summaries per second, assuming one change per order in that window.

## 3. Give invalidation a memory

For one order, store a minimum known version, an optional cached value with its absolute deadline and an optional unique fill token. Think of the minimum version as evidence that an older snapshot is no longer admissible. Keep that evidence when removing the payload.

1. **Read.** Authorize access. Accept a cached value only before its hard deadline and at or above both the cache’s known minimum and the caller’s required version.
2. **Start a fill.** Elect one loader for the key. Assign a unique token before querying the source. Other callers wait within their own deadlines or take an explicitly bounded alternative.
3. **Commit.** Persist the order, replay receipt and an outbox event carrying order ID and version together. After commit, try immediate invalidation. A durable consumer retries delivery if the application dies between commit and cache update.
4. **Invalidate atomically.** Advance the minimum only for a higher version, remove older data and revoke any outstanding fill on that advance. A delayed event for v41 cannot lower a minimum of v42.
5. **Publish atomically.** Require the live token to match, the source version to meet the minimum and the source deadline still to be valid. Consume the token. Store the value and raise the minimum on success. If the token is absent, reject the publication.

The check and update must be indivisible relative to competing publishers and invalidations. In Redis, a short [server-side script](https://redis.io/docs/latest/develop/programmability/eval-intro/) can serialize the cache-side operation. Keep related state in one record or co-located keys. Run the database query outside the script. Atomic cache execution cannot make the database commit and cache mutation one transaction.

**What should the first reader return if publication fails?** An invalidation may have proven the saved answer obsolete. Recheck the current value and the caller’s required version. If necessary, read the owner within the remaining budget. Never return the rejected payload automatically or retry indefinitely.

## 4. Find the remaining windows

| Failure | What the guard can establish | What the caller still needs |
| --- | --- | --- |
| Writer commits and crashes before invalidation | Nothing about the undelivered version | Confirmation carries v42, ordinary reads retain their original deadline |
| Consumer receives v43 before v42 | The minimum stays at 43 | Version ordering must hold for this object across migrations |
| Replica still returns v41 after invalidation | A retained minimum of 42 rejects even a new loader’s v41 | A current source or an explicit delay |
| Fill lease expires during a pause | An old token cannot replace its successor | Bounded retries and a new unique token on takeover |
| Eviction removes both data and minimum | A missing token rejects an old in-flight fill | A new fill needs independent freshness evidence |
| A local process misses a shared invalidation | The shared guard cannot inspect local hits | Enforce caller version and absolute deadline at every layer |

The last two cases are why cache metadata alone cannot guarantee a current confirmation. A newly elected loader after a restart can legitimately hold a new token while reading a lagging replica. For strict reads, obtain the required version from the command response or consult the authoritative owner. For bounded-staleness reads, verify the source’s coverage and propagate the remaining time. See [replica routing](../04-database-fundamentals/replication.md).

For a deleted order, retain a versioned deletion marker long enough to cover late publishers and replay. Avoid reusing the same identity with a reset version. If deletion is followed by recreation, include an incarnation identifier. An order version also cannot certify a dashboard listing hundreds of orders. A listing needs its own projection checkpoint, membership rules and invalidation plan.

## 5. Run the failure exercise

Run `python3 system-design/05-caching-fundamentals/cache_race.py`. The [script](cache_race.py) schedules events deterministically so the failure is reproducible without timing sleeps.

| Trial | Expected result |
| --- | --- |
| Delete, then publish an old response | Draft v41 reappears |
| Invalidate to 42 while a loader is active | Its token fails |
| Obtain another token and read a lagging replica | Version 41 still fails while the minimum survives |
| Publish 42 and receive events 41 and 42 again | The approved value remains until its deadline |
| Lose all cache state and attempt an old publication | The missing token prevents the write |
| Start a new fill after losing the minimum | A bounded-age draft may enter, but a caller requiring 42 gets a miss |

Each method represents one atomic operation. The exercise omits lease timing, multithreaded scheduling, event delivery and real network failures. In a deployment test, pause the loader after its database read, commit an approval, deliver its event, then release the loader. Repeat with a cache restart and with the invalidation consumer paused. Assert both what was stored and what the client actually received.

## 6. Challenge the alternative designs

**Why not write-through for approvals?** Suppose the database commits v42 and the cache times out. Returning a generic failure encourages the agent to retry an already accepted action. Keep a durable request identity, retrieve the original decision on retry and repair the cache independently. For a read-heavy catalog, the extra synchronous work may be justified. For a refund, the ledger determines success.

**Could write-behind absorb a sale?** At 8,000 updates/s, a five-minute sink outage creates 2.4 million queued updates. If the recovered sink sustains 10,000/s while 8,000/s keep arriving, catch-up takes 20 minutes. Acknowledging before durable acceptance exposes the backlog to loss. A durable log, replay identities, per-order ordering and backpressure make this a separate asynchronous persistence design. Coalescing several display changes may be acceptable. Coalescing distinct refund decisions would erase business history.

**When do you disable refresh-ahead?** The [capacity exercise](README.md) leaves 840 reads/s at 96% hits. Spending 300/s on proactive refresh leaves 540/s. As misses rise, reduce speculative work first. Measure refreshes actually used before expiry, rejected fills by reason, invalidation lag, caller-version misses, source reads and approval latency.

**Final recommendation.** Launch with bounded cache-aside reads, an authoritative command path and replayable invalidations. Add proactive refresh only where measured reuse pays for it. Rehearse losing both cached data and its version guard before claiming that a buyer always sees the approval.
