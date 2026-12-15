# Design a distributed cache when the hottest key expires during failover

[Handbook](../README.md) · [← Key-value store](key-value-store.md) · [Problem index](README.md) · [Refill exercise](refill_lab.py) · [Authentication →](authentication.md)

**Interviewer** — One cache node disappears at noon. The most popular product expires at the same instant. The database team says it can take only 200 extra reads per second. How do you keep checkout alive?

**Candidate** — I would separate the product page from the purchase decision. A thumbnail and description can tolerate a bounded delay. The order service must validate the offer and stock against their authorities. Then I would bound database work across the entire fleet, including cold keys displaced by the failure. Collapsing requests for the celebrity product alone will leave the long tail unprotected.

## Minutes 0–5 · Decide what an expired value means

Assume a shared regional cache for public catalog data. A hundred application processes have small local caches. The distributed tier has 12 nodes across three zones. A catalog database is authoritative. Checkout has a separate connection budget. Cache traffic must never consume that reserve.

For the interview, agree to refresh descriptive data after 30 seconds and stop serving it at age 45 seconds. Preserve the original validation time when copying between tiers. A promotion to a new cache owner cannot grant another 45 seconds. Assume bounded clock uncertainty and subtract a safety margin in production.

| Data | Degraded behavior | Owner of correctness |
| --- | --- | --- |
| Product description | Serve a previously validated copy within its allowed age, then omit the panel | Catalog |
| Display price | Show a timestamped estimate only if the business allows it, otherwise request a fresh quote | Pricing |
| Stock and purchase limit | Require authoritative validation when accepting an order | Order service |
| Withdrawn product | Check a separate, current suppression decision before display | Policy service |

If the business forbids stale descriptions, remove that fallback from the design and estimate the resulting rejected requests. Availability is a product decision with a measurable cost.

## Minutes 5–10 · Budget memory and the first second of failure

Assume 30 million entries averaging 2 KiB including metadata. Two copies consume about 114.4 GiB. At a target occupancy of 70%, provision at least 163.5 GiB before accounting for other process memory. Twelve nodes with 16 GiB each allocated to cache data provide 192 GiB. After losing one node, rebuilding both copies evenly across eleven nodes consumes about 65% of 176 GiB. Losing a full four-node zone would raise that to about 89%. Do not promise the same rebuild behavior for both events.

During the first second, 20,000 requests target one expired key. Another 2,000 requests target 400 distinct cold keys, five requests per key. Assume the cold keys are disjoint across application processes and duplicates for each key reach the same process. Each process sees the hot key. All duplicates overlap their initial fetch.

| Suppression scope | Hot reads | Cold reads | Total potential database starts |
| --- | ---: | ---: | ---: |
| None | 20,000 | 2,000 | 22,000 |
| Per application process | 100 | 400 | 500 |
| One healthy owner per key | 1 | 400 | 401 |
| Owner plus shared admission budget | 1 | 199 | 200 |

The last row assumes the hot refresh gets priority. The remaining 201 cold keys represent 1,005 requests requiring a fallback. A database that survives by silently putting those requests into an unlimited queue has only deferred the incident.

## Minutes 10–16 · Draw the data and control paths

```mermaid
flowchart LR
    U[Catalog requests] --> L[Local cache and request join]
    L --> P[Primary cache owner]
    L --> R[Alternate owner]
    P --> B[Budgeted refill service]
    R --> B
    B --> D[(Catalog database)]
    D --> I[Change stream]
    I --> P
    I --> R
    M[Versioned membership] --> L
    M --> B
```

Use rendezvous hashing over a stable membership view to select a primary and a different-zone alternate. Include tenant, product ID, locale and representation version in the key. Keep private data out of this shared cache. Each record includes source revision, validated time, refresh deadline, hard deadline and payload. Preserve a deletion marker or minimum permitted revision when processing invalidations.

Clients watch membership changes and install complete, increasing generations. An isolated client can briefly use the previous map. An alternate may be behind because replication is asynchronous. Inspect age and revision before using it. For popular keys, replicate reads into small local caches with the same deadlines. Otherwise one owner may still saturate its network serving hits.

See [distributed caching fundamentals](../05-caching-fundamentals/distributed.md) for placement and traffic movement. Here the design challenge starts after the owner has been selected.

## Minutes 16–25 · Trace one read through expiry

1. Check the policy decision and local entry. A fresh hit returns immediately. For an eligible stale hit, return the value and arrange one background refresh. A caller with no usable copy joins a bounded wait.
2. Join identical requests within the process. A primitive such as [Go singleflight](https://pkg.go.dev/golang.org/x/sync/singleflight#Group.Do) shares concurrent work within a group. A hundred independent processes still have a hundred independent groups.
3. The current cache owner checks its entry again, elects one refill worker per key and limits waiter count and buffered bytes. Give the worker its own deadline. The first browser disconnecting should not cancel work needed by other customers.
4. The refill service admits work under a shared rate limit and a separate in-flight limit. Route each request through this service even on cache timeouts. Disable direct database fallback in application libraries. Reserve capacity for important refreshes while bounding any one tenant's share.
5. Read the value and revision together. Publish only if the owner generation is current and the revision meets the key's minimum allowed version. Notify waiters and replicate the record. A missing product can receive a brief negative entry. A database timeout cannot establish absence.

Assume an average database read takes 40 ms. At 200 starts/s that implies eight active reads on average. If latency rises to 400 ms, the same rate implies 80 active reads. With a 16-read concurrency cap, sustainable throughput at 400 ms falls to roughly 40/s. Shed excess work rather than waiting for the rate limiter to react.

For a strict rolling-second limit, serialize admissions through a regional scheduler with a sliding window, or partition the allowance into non-overlapping worker budgets. On scheduler failover preserve recent admissions or wait out the window before issuing fresh capacity. A per-replica limit of 200 would multiply load during autoscaling.

## Minutes 25–33 · Fail the primary while a fill is in flight

At 11:59:59.990 the old owner starts reading revision 41. Its response is delayed. At noon the application fleet begins switching to the alternate. At 12:00:00.020 the catalog commits revision 42 and its invalidation reaches the alternate. At 12:00:00.050 the delayed response arrives.

Deleting the cached value on invalidation creates an empty slot that accepts the older fill. Instead, record a minimum revision of 42 and compare it atomically when installing a result. Reject fills from an obsolete ownership generation as well. Keep the revision floor through eviction for at least the maximum lifetime of outstanding work, or fence all pre-restart workers before accepting results. If invalidation delivery itself is delayed, the floor cannot yet protect readers. The age limit and the separate purchase validation remain necessary.

**Interviewer** — Could we put a distributed lock around every miss?

**Candidate** — A stalled worker may continue after its lease expires. A second worker then performs the same read. I would allow a small amount of duplicate work within the shared budget, fence stale publication and measure duplicate starts per key. A strict lock on every read would add another coordination dependency to the busiest path.

## Minutes 33–39 · Remove the stale fallback

At age 45 seconds the hot entry becomes unusable. With 20,000 requests/s and a 100 ms refill, about 2,000 requests arrive before completion. If the owner allows 500 waiting requests, the rest need an immediate degraded response unless the application processes have already joined them locally. Bound local waiters too. Compare the customer's experience of a partial page with a full-page timeout.

Spread refresh times earlier than the hard deadline. Randomize across keys and coordinate refresh for each individual key. Jitter cannot rescue a single key whose only usable copy disappeared. Keep recently popular entries on the alternate and warm them under the same budget. When restoring the failed node, invalidate its former ownership generation, seed from healthy peers and ramp traffic while measuring database headroom.

If the refill service is unreachable, serve eligible local copies until their hard deadlines. Then omit optional data or reject dependent requests. Preserve a separately provisioned path for checkout. A cache incident should not prevent a customer with a valid quote from completing an order.

## Minutes 39–45 · Run the failure drill

Run `python3 refill_lab.py`. The model counts overlapping first-wave requests and allocates a one-second quota. It assumes evenly paced starts can finish within the interval. It does not simulate queueing or implement a production rate limiter. Repeat with two simultaneous ownership generations and check which requests lose capacity.

In staging, delay invalidations, partition half the clients from membership updates, stop the owner and slow the database. Observe admitted starts in rolling windows, active reads, waiters, response age, declined fills and checkout success. Report fallback requests as well as distinct keys. One rejected hot key can affect more people than hundreds of rejected cold keys.

**Closing recommendation** — Put a hard boundary around database work before increasing the hit ratio. Then tune local replication, early refresh and waiter limits against measured customer impact. The launch gate is successful checkout under owner loss, with documented degradation of the catalog.
