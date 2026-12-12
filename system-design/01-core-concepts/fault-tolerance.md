# Fault tolerance when an optional service stalls checkout

[Handbook](../README.md) · [← Failover](failover.md) · [OSI troubleshooting →](../02-networking-fundamentals/README.md) · [Isolation experiment](isolation.py)

**Interviewer** — Checkout commits reservations in 40 ms. A new recommendation widget adds 20 ms to the confirmation page. During a sale that call takes 500 ms. The inventory database is healthy, yet buyers cannot reserve stock. Would you roll back the widget, raise the timeout or add workers?

> I would disable the widget for new requests, preserve the committed reservation result for retries and measure whether admissions recover. The immediate question is which scarce resource a completed sale still holds while waiting for optional content. For the permanent design, I would return the confirmation independently and give recommendations a separate, bounded capacity allocation.

This hypothetical incident closes the core concepts series. In the [failover exercise](failover.md) we restored a failed writer. Here every component can still reply, but one slow dependency prevents useful work. The objective is to preserve a defined customer operation while the fault persists.

## 1. Specify the fault the design must tolerate

A fault is the underlying problem, such as a stalled dependency. The resulting error state might be an exhausted worker pool. The externally visible failure is a buyer receiving a rejection or missing a deadline. Breaking the chain at the pool can protect buyers even while the dependency stays unhealthy.

For this rehearsal, offer 1,200 distinct orders/s for ten seconds. Each requires exactly one reservation. The required stage takes 40 ms. The response target is 300 ms, with a separate [one-second availability objective](availability.md). During four seconds of the run, optional calls take 500 ms instead of 20 ms. No inventory conflict, client retry or connection setup is included. These are model assumptions, not measured production limits.

| Failure | What must remain true | Permissible degradation |
| --- | --- | --- |
| Recommendations slow or unavailable | Buyer receives the actual reservation outcome | Omit the widget |
| Payment outcome unknown | Never issue a second charge merely because a response was lost | Show a pending status tied to the same operation if the contract permits it |
| Inventory ownership uncertain | Never allocate the same unit twice | Pause affected confirmations until ownership is established |
| Event delivery delayed | Persist the handoff intent with the committed decision | Delay notifications and track unresolved releases |

**Principal-level distinction.** Choosing a fallback is a business decision. A missing carousel has a different consequence from an invented price or an assumed payment approval. Every fallback needs an owner, a maximum duration and an observable signal that it is active.

## 2. Find the resource that couples the two paths

Suppose the API has 96 concurrent permits and holds one from admission through response assembly. The database transaction ends after 40 ms. The handler still owns its permit.

```mermaid
flowchart LR
    A[Arrival] --> G{Required permit available?}
    G -->|No| X[Reject before mutation]
    G -->|Yes| R[Reserve and save result]
    R --> F[Release required permit]
    F --> O{Optional permit and time left?}
    O -->|No| C[Return confirmation only]
    O -->|Yes| W[Bounded recommendation call]
    W -->|Success| D[Confirmation with widget]
    W -->|Timeout| C
```

For a stable stream, mean concurrency equals completion rate multiplied by mean residence time. Use this to calculate the concurrency needed to sustain the offered rate. During overload the actual admitted rate drops.

| Scenario | Residence time | Required concurrency at 1,200/s |
| --- | ---: | ---: |
| Shared path, healthy | 60 ms | 72 |
| Shared path, impaired | 540 ms | 648 |
| Shared path, 60 ms optional timeout | 100 ms | 120 |
| Reservation stage alone | 40 ms | 48 |

At 540 ms, a fleet with 96 shared slots can sustain at most about 178 completions/s during a prolonged uniform slowdown. Even the shorter timeout leaves a theoretical ceiling of 960/s. If the shared pool must handle 1,200/s, its average occupancy budget is 96 / 1,200 = 80 ms per operation. After the reservation, only 40 ms remains at full utilization, with no allowance for variation.

**Why a thread dump can mislead.** A Java service may have thousands of parked virtual threads while a small HTTP connection pool or database pool governs throughput. Inspect permit acquisition time, active connections, pending requests, remaining deadlines and time between database commit and final response. Check whether the ORM transaction actually ends before the remote call.

## 3. Change one control at a time

Run `python3 system-design/01-core-concepts/isolation.py` from the repository root. The [deterministic experiment](isolation.py) uses six clock ticks per millisecond, one arrival every five ticks, no waiting queue and immediate rejection if required capacity is exhausted. The optional service becomes slow for calls starting in seconds [2, 6). A response at exactly the timeout counts as successful.

The split design uses 64 required permits and 32 optional permits. If the optional pool is full, checkout skips the call. A timeout also returns the saved confirmation without the widget. The total permit count stays at 96.

| Design | Widget deadline | Full responses | Confirmation only | Rejected | Accepted but over 300 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared | 500 ms | 7,584 | 0 | 4,416 | 768 |
| Shared | 60 ms | 7,200 | 3,840 | 960 | 0 |
| Split | 500 ms | 7,456 | 4,544 | 0 | 256 |
| Split | 60 ms | 7,176 | 4,824 | 0 | 0 |

The final column overlaps the response counts. In the first row, 7,584 full responses include 768 late ones, leaving 6,816 timely confirmations. Reporting only the latency of admitted requests would hide the second row’s 960 rejections. The third row prevents rejection but still leaves buyers waiting. Only the fourth meets both test criteria for this input.

**Interviewer — Why are there 4,824 degraded responses when the slow window contains 4,800 arrivals?** Some slow calls retain optional permits after second six. Healthy calls arriving immediately afterward can still find the pool full. Recovery of a dependency and recovery of its callers happen at different times.

The model assumes local permits are released at timeout. The remote service may keep working. Measure remote cancellations, outstanding work and completed calls after client abandonment. A faster local timeout can increase downstream work if callers immediately launch replacements.

## 4. Design the production change

**Preferred boundary.** Return a durable operation ID and reservation outcome as soon as the commit is known. Fetch recommendations separately after rendering the confirmation. If the client cannot make another request, allow a bounded enrichment stage as in the experiment. Preserve the response schema when the widget is absent. A failure rendering the optional field must not turn a committed order into a generic checkout failure.

**Bound work across the fleet.** A local semaphore limits one process. If 20 instances each allow 32 calls, the aggregate ceiling is 640. Doubling the fleet can double downstream pressure. Allocate a fleet budget using the downstream service’s measured capacity, account for rolling deployment overlap and avoid synchronizing half-open probes across instances. Recheck budgets after a zone loss.

**Keep the controls distinct.** A [bulkhead](../../microservices/09-Bulkhead.md) bounds work already in flight. A deadline limits how long the caller waits. A [circuit breaker](../../microservices/03-Circuit-Breaker.md) suppresses new attempts when evidence suggests they would fail. A breaker alone can trip after shared permits are already gone. A fallback that scans the primary database can turn an optional outage into a critical one.

**Assign retry ownership.** If three layers each allow three attempts including the original, one request can generate 27 attempts at the deepest dependency. For an optional widget I would skip synchronous retries during impairment. A reservation with an uncertain commit must follow the [original request-key protocol](../04-database-fundamentals/acid.md). See [AWS on timeout and retry selection](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) and [Google SRE on overload](https://sre.google/sre-book/handling-overload/).

## 5. Rehearse what the model omits

Use synthetic inventory and a controlled dependency stub in staging. Keep the offered load independent of response speed. Compare against an unaffected cohort running the same product mix.

| Injected condition | Evidence to collect | Stop or investigate when |
| --- | --- | --- |
| Extend optional latency from 20 ms to 500 ms | Permit occupancy by pool, timely confirmations and skipped widgets | Required permits remain held after commit |
| Let remote work continue after client timeout | Remote in-flight count, abandoned work and cancellation delay | Remote backlog grows despite healthy local latency |
| Slow the required stage to 60 ms | Reservation throughput and admission failures | The 64-slot pool now needs 72 concurrent permits at peak |
| Restore all optional endpoints at once | Probe rate, reconnection work and p99 | Simultaneous recovery traffic breaches the downstream budget |
| Drop the reply after commit | Unique stock decrements and replayed decisions | A retry changes the previous outcome or consumes inventory again |

**What would you report to the business?** For the stated model, isolation plus a short deadline preserves 12,000 timely confirmations at the cost of 4,824 omitted widgets. I would compare the lost recommendation revenue with the recovered checkout volume using a controlled rollout. I would not claim tolerance of a slower inventory writer, a full zone failure or remote work that ignores cancellation until those cases pass separately.

**Next interview question** — The recommendation team says its handler still takes 20 ms. The checkout client reports 500 ms. [Trace both sides of the connection using the OSI model](../02-networking-fundamentals/README.md).
