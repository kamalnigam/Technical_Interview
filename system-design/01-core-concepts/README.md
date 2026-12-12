# Scalability under contention

[Handbook](../README.md) · Core concepts 01 · [Availability](availability.md) · [Reliability](reliability.md) · [Single points of failure](spof.md) · [Latency](latency.md) · [Consistent hashing](consistent-hashing.md) · [CAP and PACELC](cap-pacelc.md) · [Failover](failover.md) · [Fault tolerance](fault-tolerance.md) · [Database selection →](../04-database-fundamentals/README.md)

**Interview prompt** — A retailer expects 12,000 requests per second at launch. A single product drives 15% of reservation traffic. The platform team proposes doubling the Java fleet. Would you approve the launch?

**My opening answer**

> I would approve a rehearsal and hold the launch. We can size the stateless fleet for a zone failure, but the reservation path has a separate limit. If the busiest stock record receives 180 updates per second and each holds its lock for 8 ms, that one record can sustain at most about 125 updates per second. Adding servers will let more requests wait for the same lock. I would first shorten the transaction, bound admission per product, and test the last unit under concurrent retries.

All figures below describe a hypothetical workload. They are inputs to an interview exercise, not benchmark results. The point of the exercise is to identify which measurement would change the launch decision.

## 1. Define the customer promise

A system scales when it handles a stated increase in useful work within agreed latency, correctness and cost limits. Always name the dimension that grows. Ten times as many products may stress storage, while ten times as many buyers of one product may leave storage nearly idle.

Ask the interviewer three questions before drawing components.

1. **What does success mean?** A reservation is confirmed only after its authoritative transaction commits. A product page may show availability up to five seconds out of date. The final decision must never sell the same unit twice.
2. **What load must survive a failure?** Assume a ten-minute peak, loss of any one of three application zones, and no reduction in offered traffic. The database failover objective needs a separate test.
3. **May we defer the decision?** Assume buyers need an immediate confirmed or sold-out result. A waiting room changes that contract and requires product approval.

For the rehearsal, propose p99 below 150 ms for product reads and 300 ms for reservations measured at the edge in each rolling minute. Require at least 99.9% of valid reservation attempts to get a definitive response within one second. Count timeouts and overload rejections against that target. Track confirmed reservations and legitimate sold-out outcomes separately. Returning a fast error to everyone cannot pass.

## 2. Draw the work, including the shared resource

```mermaid
flowchart LR
    U[Buyer] --> E[Edge and admission control]
    E --> A[Java service across three zones]
    A -->|Browse| C[Product cache]
    C -->|Coalesced miss| R[Read model]
    A -->|Reserve with request key| W[(Inventory writer)]
    W -->|Committed outbox| P[Publisher]
    P --> Q[Event stream]
    Q --> R
    Q --> N[Notifications]
```

The read model is expendable and rebuildable. An outbox row and its reservation commit together. A publisher may deliver an event twice, so consumers record event IDs or apply monotonic versions. A late event must never overwrite a newer stock projection. If event lag plus cache age exceeds five seconds, suppress the availability number or label it unknown. Resetting the cache TTL on an already stale read extends the error.

## 3. Quantify four independent limits

Assume 90% browse and 10% reserve. One browse miss costs one read. One reservation attempt uses one writer transaction in the baseline. The hot item has enough inventory for sustained contention. These are deliberately simplified assumptions to verify in traces.

| Resource | Offered work per second | Assumed operating limit | Decision |
| --- | ---: | ---: | --- |
| Application fleet after one zone loss | 12,000 | 14 surviving instances × 900 = 12,600 | Narrow margin |
| Read model at 95% hit rate | 10,800 × 0.05 = 540 | 2,000 reads | Comfortable while warm |
| Writer across well-distributed keys | 1,200 | 1,800 transactions | Aggregate test passes |
| Hottest stock record | 1,200 × 0.15 = 180 | 1,000 ms / 8 ms = 125 | Unstable queue |

**Fleet.** Suppose a representative load test establishes 900 requests/s per instance while meeting the latency objective. With equal placement, each of two surviving zones needs ceil(12,000 / 1,800) = 7 instances. Deploy 21 across three zones as a mathematical minimum. The remaining 600 requests/s amount to only 5% of demand. For a 20% burst allowance, use eight per zone, or 24 total, then test the routing imbalance during evacuation. These limits assume the request mix stays comparable.

**Read path.** The minimum hit rate at saturation is 1 − 2,000 / 10,800 ≈ 81.5%. At a 70% hit rate, the read model receives 3,240 queries/s. If 20% of browse requests retry once with the same miss probability, that becomes 3,888. Correlated misses can be worse. Coalesce loads for the same key, spread expiration times and cap concurrent cache fills. Do not bypass the cache into an unbounded database queue.

**Writer.** The 1,800 transaction figure came from a uniform-key workload in this scenario. It cannot establish the hot-key limit. Ask for the distribution of lock hold time, key popularity, WAL flush latency and transaction retries. Check that the read model and writer truly have independent budgets.

**Hot key.** One exclusive critical section at a time gives a theoretical ceiling of 125/s even before scheduling overhead. The queue grows by at least 55 attempts/s while demand persists. After ten seconds, 550 queued attempts would take at least 4.4 seconds to drain if arrivals stopped. A larger queue consumes memory and hides the breach. With timeouts the queue may look stable while customers repeatedly fail.

Run [the capacity model](capacity.py) with `python3 system-design/01-core-concepts/capacity.py` from the repository root. Change one input at a time. A load ratio above one identifies an infeasible stage. A ratio below one does not predict p99.

## 4. Diagnose before redesigning

A common interview twist is low CPU alongside severe latency. In a stable interval, Little’s Law gives average in-flight work as arrival rate times average time in the system. At 1,200 reservations/s and a mean of 50 ms, expect 60 in flight. At 250 ms, sustaining the same throughput requires 300. Neither number gives a safe JDBC pool size. Only part of that interval holds a database connection, and a growing queue violates the steady-state assumption.

| Observation | Next measurement | Action if confirmed |
| --- | --- | --- |
| Service CPU low, pool acquisition slow | Compare connection checkout duration with SQL execution and lock waits | Locate idle transactions and calls made while holding a connection |
| One product slows unrelated orders | Group sampled traces by contention class and inspect blocking transactions | Isolate the hot path with bounded permits and a separate queue |
| Read latency spikes on the minute | Align expirations, origin requests and fill concurrency | Spread expiry and collapse simultaneous fills |
| Traffic rises after a timeout deployment | Count attempts per logical request at each hop | Give one layer retry ownership, cap retries and add jitter |

Keep product IDs in sampled traces or a bounded top-key report. Per-product metric labels can overwhelm the monitoring system. Compare attempted work, completed unique orders and abandonment on the same time axis.

## 5. Choose the least disruptive change that can work

**First, shorten the serialized section.** Move remote pricing calls and notification delivery outside the transaction. Bind the request to a versioned price quote and validate it before accepting the order. Keep deduplication, stock mutation, reservation and outbox insertion atomic. Instrument lock acquisition to commit separately from time waiting for the lock.

Reducing hold time to 4 ms gives an ideal ceiling of 250/s and 72% utilization at 180/s. That is a candidate for testing. If the product reaches 25% of requests to reserve, demand reaches 300/s and this approach fails again.

**Second, protect unrelated orders.** Admit only a bounded number of outstanding attempts per hot product. A per-instance limit grows as the fleet scales. Allocate a global budget across workers or route a key to one bounded owner with fenced failover. Admission reduces wasted work. The database remains the final authority. A rejected request must never be labelled sold out.

**Third, split ownership only if the evidence demands it.** Distribute a fixed inventory allocation across independent buckets. For 1,000 units, four buckets might each own 250. Enforce a nonnegative balance per bucket and ensure transfers debit the donor exactly once before the recipient can spend the allocation. A depleted bucket can produce a false sell-out while other buckets retain stock. Probe a bounded number of alternatives or return a pending result if the business permits it. Randomly duplicating the total into four counters would allow 4,000 sales.

If most load is spread across many products, sharding by product may help. With one dominant product, the same key still routes to a single shard. The distinction changes the investment decision.

## 6. Run the launch review

Use a load generator that schedules arrivals independently of response completion. A client that waits for each response before sending the next request reduces offered load precisely when the system starts failing. Record scheduled, sent and completed requests so generator saturation is visible.

| Rehearsal | Intervention | Evidence required |
| --- | --- | --- |
| Control | Run the same mix first uniformly, then at 15% skew for ten minutes | Compare per-class p99, useful throughput and lock queues |
| Cache incident | Flush a test cache at peak and hold hit rate near 70% | Bound origin work and measure lost freshness and errors |
| Zone loss | Drain the busiest application zone during peak | Surviving instances meet targets without waiting for scale-out |
| Lost response | Drop client replies after commit and retry the original keys | One logical reservation and one stock decrement per key |
| Recovery | Restore the zone and replay delayed events out of order | No stale projection regression or second surge from retries |

Reconcile opening stock plus restocks against remaining units plus active reservations and fulfilled units. Count each unit in exactly one state. An oversell or a duplicate confirmed reservation stops rollout immediately. If the latency target fails, stop increasing traffic, restore the last safe admission rate and drain outstanding work. Keep request-key records through rollback so a retry can recover an earlier result.

**Cost challenge.** Going from 21 to 24 instances costs three extra instance-hours per wall-clock hour while provisioned, about 14.3% more application compute at identical rates. Compare that with the cost per thousand successful reservations under the same mix. Buying those instances before removing the hot lock does nothing for its 125/s ceiling.

## 7. Principal interview follow-ups

**Interviewer — Why not put Kafka in front of inventory?**

A queue buys time when bursts are temporary. At 180 arrivals/s and 125 completions/s for ten minutes, the backlog reaches 33,000. With no further arrivals, it still needs 264 seconds to drain. If we accept pending orders, I would give customers an operation ID, state the expiry policy and define fairness. If the promise remains immediate confirmation, the queue cannot meet it.

**Interviewer — What changes when inventory is nearly exhausted?**

The workload becomes mostly negative lookups. A versioned sold-out hint can shed traffic if false negatives are acceptable until a restock propagates. A reservation expiry can return stock. I would explicitly test that transition and measure lost sales before enabling rejection at the edge.

**Interviewer — Can you sign off on the launch?**

Only after a skewed run meets the edge objectives, inventory reconciles, and the team demonstrates recovery from lost responses and a zone failure. If the lock remains above budget, I would cap the affected product or negotiate a waiting room. I would document the commercial impact and who can change that limit during the event.

## Further study

- [Database selection and reservation correctness](../04-database-fundamentals/README.md) follows the write through a timeout and retry.
- [Java concurrency](../../Java-Concurrency.md) and [bulkhead isolation](../../microservices/09-Bulkhead.md) explain local concurrency controls.
- [Google SRE on overload](https://sre.google/sre-book/handling-overload/) covers admission and criticality. [AWS on retries and jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) explains retry amplification and timeout selection.
