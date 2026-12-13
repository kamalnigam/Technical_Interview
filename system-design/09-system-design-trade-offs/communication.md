# Synchronous vs asynchronous communication when approval takes 20 ms and settlement takes seconds

[Handbook](../README.md) · [← REST vs RPC](rest-rpc.md) · [Response policy lab](communication_lab.py) · [Latency vs throughput →](throughput.md)

**Interviewer** — The mobile app has a 300 ms response deadline. Our payment provider normally answers in 80 ms, but customers see timeouts during a sale. The team proposes putting a queue in front of the provider and returning success immediately. Would you approve?

> I would ask what the buyer believes “success” means. We can promise that the refund request is durably recorded within the response deadline if the order transaction succeeds. We can only promise settlement after the provider confirms it. I would measure those outcomes separately and compare waiting for settlement, acknowledging acceptance and waiting briefly before returning a pending operation.

## 1. Separate three decisions that often get conflated

**Does the caller need an answer before it can proceed?** A checkout service may need an eligibility decision before accepting a return. A notification service can learn about the acceptance later. The business dependency determines which result belongs on the immediate path.

**Does the implementation occupy a thread while waiting?** An asynchronous HTTP client can release its thread during a remote call while the user still waits for the response. That changes resource use. The dependency and the user's deadline remain.

**Who owns unfinished work after the response?** A queue can carry a command to another process. A durable job table can also let workers claim work later. Even a broker-based request that blocks until a reply arrives is synchronous from the caller’s perspective. An in-memory task scheduled after an HTTP response can disappear with the process.

| Customer action | Required immediate evidence | Work that may continue |
| --- | --- | --- |
| Submit a return | Authorization, balance reservation and recoverable operation ID | Provider settlement and notifications |
| Request a refund status | Latest eligible state under the caller’s consistency contract | Refreshing a separate support projection |
| Cancel a pending refund | Whether cancellation was accepted and which transition won | Provider cancellation or reversal if supported |
| Download a settlement export | Authorized job ID and reporting cutoff | File generation and delivery |

## 2. Place the acknowledgment on the right side of the commit

```mermaid
sequenceDiagram
    participant C as Buyer
    participant A as Returns API
    participant D as Order store
    participant W as Worker
    participant P as Payment provider
    C->>A: Submit refund K1
    A->>D: Commit reservation, receipt and job
    D-->>A: Operation R1 accepted
    A-->>C: 202 with operation URL
    W->>D: Claim R1
    W->>P: Submit with stable refund identity
    P-->>W: Confirm settlement
    W->>D: Record verified result
    C->>A: Read R1
    A-->>C: Settled with reference
```

HTTP 202 indicates acceptance for processing. Durability is an additional application promise. Commit the operation, reservation and dispatch obligation before replying. If the commit outcome is ambiguous, resolve the original key against the authoritative store. If a broker sits between the store and worker, recover publication from an outbox. See [RFC 9110 on 202 Accepted](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.3) and [asynchronous request-reply design](https://learn.microsoft.com/en-us/azure/architecture/patterns/async-request-reply).

A bounded-wait variant uses the same durable operation. After commit the API waits for an outcome until an earlier internal deadline. Return a completed representation if the result is known. Otherwise return the operation URL. The wait must observe the existing job, never create a second dispatch path. If the status changes while the pending response is in flight, the client can read the same operation and apply the newer revision.

## 3. Compare three policies against exactly the same jobs

Run `python3 system-design/09-system-design-trade-offs/communication_lab.py`. The [exercise](communication_lab.py) schedules 4,000 requests over thirty seconds. Intake is 100/s for ten seconds, 200/s for ten seconds and 100/s for the last ten seconds. Durable acceptance takes 20 ms. Twelve FIFO workers each complete one job every 80 ms. Requests continue processing after the caller stops waiting.

This experiment holds the internal job pipeline fixed. It isolates the choice of **when to reply**. The synchronous policy waits for the final result of the same queued work. A direct RPC implementation could have a different timeline.

| Policy | Final results in first response | Pending responses | Caller timeouts | Cumulative open-request seconds |
| --- | ---: | ---: | ---: | ---: |
| Wait for completion up to 300 ms | 1,193 | 0 | 2,807 | 980.80 |
| Return at durable acceptance, 20 ms | 0 | 4,000 | 0 | 80.00 |
| Wait up to 200 ms from arrival | 1,101 | 2,899 | 0 | 694.88 |

The settlement p99 is **3,380 ms for every row**. All jobs eventually complete. The first row’s 2,807 timeouts represent lost opportunities to report the outcome, not 2,807 failed payments. Open-request seconds sum the time callers wait for their initial response. They exclude follow-up reads and do not imply that a thread or database connection was occupied for that entire interval.

**Why does the tail grow so sharply?** Twelve workers supply 150 completions/s. The peak produces 50 excess jobs/s for ten seconds, roughly 500 jobs. At 150/s, the back of that queue waits about 3.33 seconds. When intake drops to 100/s the backlog drains at 50/s. The API can look healthy long before that queue disappears.

The control run uses sixteen workers. With perfectly regular arrivals and constant service time, capacity reaches 200/s and all 4,000 requests finish in 100 ms each. That leaves no peak throughput margin. Test variability, provider quotas, retries and cold starts before spending money on additional workers. The lab assumes every provider attempt succeeds and does not model transport or polling costs.

## 4. Decide whether bounded waiting pays for itself

Compared with immediate acceptance, waiting up to 200 ms saves 1,101 clients from receiving a pending response. It consumes 614.88 additional open-request seconds. If direct completion avoids an expensive status lookup or substantially improves buyer confidence, this may be worthwhile. If the client receives a reliable notification anyway, the additional waiting may buy little.

Suppose every pending client immediately starts polling once per second. Four thousand pending responses do not imply 4,000 simultaneous pollers. Estimate concurrent pending operations from the arrival trace, completion distribution and polling schedule. A deployment that simultaneously wakes 4,000 clients can still create a synchronized spike. Use an initial delay, randomized follow-ups and an authenticated recovery endpoint. Compare [push and pull delivery](push-pull.md).

**What if the downstream service is already failing?** Disable the optional wait when few jobs can finish before its cutoff. Keep accepting only while the oldest pending operation, storage runway and promised settlement deadline remain within policy. If the system can no longer honor a new obligation, reject before reserving funds. An accepted job cannot be dropped simply because the queue later becomes full.

## 5. Resolve the failure cases explicitly

| Failure | Evidence to inspect | Safe next action |
| --- | --- | --- |
| Client disconnects before the API response | Original request identity and committed receipt | Resolve or retry the same operation |
| Worker loses the provider response | Stable provider reference and outcome lookup | Reconcile the uncertain attempt before another payment |
| Job committed but dispatch stopped | Oldest unpublished outbox record and job age | Resume publication with the original identity |
| Cancellation races settlement | Current state and transition revision | Atomically accept one valid transition and reconcile any in-flight effect |
| Consumer commits but loses acknowledgment | Durable inbox entry or unique job record | Deduplicate redelivery and acknowledge |

A cancellation request deserves its own observable outcome. While a job is unclaimed, a conditional transition can prevent execution. Once the provider has received a request, the API may only be able to record cancellation requested. A settled transfer can require a separate compensating operation. Test those races against the [two-store refund exercise](../08-architectural-patterns/microservices.md).

## 6. Give the architecture board a measurable decision

Report the percentage of requests durably accepted within 300 ms, the percentage settled within the business deadline, unresolved outcomes by age and external effects per refund ID. Track both clocks from the original request. Count retries under the original identity. A fast acknowledgment cannot reset the settlement timer.

**Recommendation.** Use durable asynchronous acceptance for this burst profile if the product permits pending refunds. Introduce bounded waiting only after measuring the value of immediate final answers. If settlement within 300 ms is mandatory, the twelve-worker plan fails regardless of response policy. Revisit downstream capacity, deadlines and the [latency-throughput trade-off](throughput.md).
