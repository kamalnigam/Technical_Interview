# Design a distributed rate limiter when three regions lose contact

[Handbook](../README.md) · [← Airbnb-style rentals](airbnb-rentals.md) · [Problem index](README.md) · [Quota exercise](quota_lab.py) · [Kafka-style messaging →](kafka-messaging.md)

**Interviewer** — A partner pays for 60,000 API units per minute worldwide. Mumbai loses contact with Frankfurt and Virginia. Can all three keep admitting requests without exceeding the limit?

**Candidate** — They can spend capacity allocated before the split. If Mumbai needs another unit and cannot establish whether Virginia already spent it, Mumbai must wait or reject. I would ask which promise the contract prioritizes when capacity is stranded. Then I would show how many requests we expect to reject even while the global counter is below its limit.

## Minutes 0–5 · Define exactly what consumes a unit

Assume a hard ceiling of 60,000 units per tenant per UTC calendar minute. A lookup costs one unit and an export costs 20. Charge when the gateway authorizes an attempt. A downstream failure still consumed capacity. Internal retries of the same admission RPC reuse its recorded decision. A fresh external attempt is chargeable even if the business operation has an idempotency key.

| Question | Decision for this design |
| --- | --- |
| Can a client burst across a minute boundary? | Yes. A separate local concurrency limit protects the service. |
| Is a batch partially accepted? | No. Debit its full cost atomically or reject the batch. |
| Can an idle region lend capacity? | Yes, after durably surrendering the unspent portion. |
| What happens during a prolonged split? | Spend known valid grants. Stop when exhausted or expired. |

Two adjacent windows can admit 120,000 units in a short interval. If the actual contract is 60,000 in every rolling 60 seconds, this design fails that requirement. The [rate limiting fundamentals](../03-api-fundamentals/rate-limiting.md) compare fixed windows, sliding windows and token buckets. Here the difficult decision is how to distribute spending authority.

## Minutes 5–10 · Quantify the cost of locality

Start with allocations of 30,000 units to Mumbai, 18,000 to Frankfurt and 12,000 to Virginia. During one isolated minute, assume one-unit requests and the following demand.

| Region | Demand | Allowed | Rejected | Unused allocation |
| --- | ---: | ---: | ---: | ---: |
| Mumbai | 45,000 | 30,000 | 15,000 | 0 |
| Frankfurt | 8,000 | 8,000 | 0 | 10,000 |
| Virginia | 7,000 | 7,000 | 0 | 5,000 |
| Total | 60,000 | 45,000 | 15,000 | 15,000 |

Utilization falls to 75% even though total demand exactly matches the contract. That is a commercial cost worth reporting. If the regions were connected, transferring 15,000 unused units could recover every rejection in this trace, provided the transfer completed before the customers gave up.

At a fleet peak of two million one-unit admissions/s, blocks of 500 units would require about 4,000 grant operations/s if fully consumed. Small tenants and partially used blocks raise the actual rate. A region consuming 20,000 units/s burns a 500-unit block in 25 ms. A 100 ms grant round trip needs at least 2,000 units of runway plus safety margin. Size blocks by measured demand and cap the outstanding allowance per tenant.

## Minutes 10–16 · Separate allocation from admission

```mermaid
flowchart LR
    C[API clients] --> G[Regional gateways]
    G --> R[Regional admission shards]
    R --> D[(Replicated spend journal)]
    R --> A[Global allocator by tenant]
    A --> L[(Window and grant ledger)]
    G --> S[Protected service]
```

Route a tenant to a single logical allocator shard backed by a replicated state machine. Only a quorum can commit a new grant. Regional shards use local durability to serialize debits. The global allocator stays outside the ordinary request path. A gateway autoscaling event creates no additional rights.

| Record | Critical fields |
| --- | --- |
| Window | Tenant, UTC start, quota, policy revision, unallocated balance |
| Grant | Stable grant ID, window, region, owner incarnation and issued amount |
| Local balance | Grant ID, remaining units, surrendered amount and spend revision |
| Admission receipt | Gateway attempt ID, request digest, cost, decision and deadline |

For every open window, maintain this conservation rule.

> Unallocated units + units in transfer + unspent regional balances + committed debits = window quota.

Count each unit in one category. A grant committed globally but awaiting installation belongs to the transfer category. Operational dashboards may lag. The ledger transitions must preserve conservation independently of dashboard freshness.

## Minutes 16–25 · Follow a request and a capacity transfer

1. Authenticate the tenant and classify cost from trusted route configuration. Use the same weight revision throughout the window. Bind an internal admission ID to a single regional owner. A client-supplied ID must never act as a reusable permission to forward arbitrary requests.
2. The regional shard checks window validity and looks up the receipt. In one durable transaction, decrement the available balance if sufficient and record the outcome. A lost response returns the same decision on retry. The gateway must also ensure one decision cannot dispatch two upstream attempts. If dispatch is uncertain after a crash, treat further execution as a separate recovery problem.
3. Refill before exhaustion. The allocator atomically deducts the requested block from unallocated capacity and records a grant keyed by the refill request. A retry returns that grant. The region installs it exactly once, preserving its current remaining balance across restart.
4. To return 5,000 units, the donor first removes them from its spendable balance and records a unique surrender. The allocator credits that surrender once, then issues a new grant to the recipient. A lost reply can strand units temporarily. It cannot create a second spendable copy.
5. A crashed regional leader recovers the committed journal before resuming. If its state is irretrievable, leave its outstanding rights unavailable until expiry. A fresh process starting from the original grant amount could spend the same allowance twice.

For a hot tenant, subdivide regional grants across several local shards with the same transfer discipline. One expensive request may exceed any individual shard's balance. Route it to a designated large-request pool or coordinate a transfer before deciding. Exposing a misleading global remaining count would hide this fragmentation.

## Minutes 25–33 · Lose Mumbai after the final grant

Mumbai spends 29,000 units, reports that balance, then loses contact. It can still spend the last 1,000. Frankfurt requests more capacity. An operator proposes reclaiming Mumbai's last reported balance after three missed heartbeats.

**Interviewer** — Surely the new allocator generation invalidates the old grant?

**Candidate** — Mumbai cannot observe that generation while isolated. If it spends its remaining 1,000 and Frankfurt receives replacement units, the platform could admit 61,000. Either Mumbai must durably give them up or the old spending authority must end. A heartbeat timeout proves neither.

Assume each region has a trusted estimate of UTC with error bounded by two seconds. For a window from S inclusive to E exclusive, spend only when the local clock minus its error bound is at least S and the local clock plus its bound is below E. With that assumption, every possible true admission time falls within the window. Use the clock at the debit decision. A delayed grant arriving after expiry stays unusable.

This conservative policy leaves a four-second gap around each minute boundary for a perfectly aligned clock reporting two seconds of uncertainty. That may be unacceptable. Measure actual uncertainty, route boundary decisions to a trusted time authority where feasible or renegotiate window semantics. Stop local spending if the bound becomes unreliable.

## Minutes 33–39 · Change the quota during the incident

A customer downgrades from 60,000 to 30,000 units after 42,000 have already been admitted. A retroactive hard cap is impossible. Schedule ordinary changes for a future window with no conflicting grants. If next-minute grants were distributed in advance, honor them or obtain explicit surrender before promising the lower ceiling.

Return [HTTP 429](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) when the applicable allocation is exhausted. For an unavailable decision service with unknown capacity, use [HTTP 503](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.4). Give clients realistic retry guidance and spread reconnect attempts. Distinguish local exhaustion from confirmed global exhaustion in diagnostics.

## Minutes 39–45 · Verify the invariant

Run `python3 quota_lab.py`. It compares isolated and coordinated demand, replays a grant after simulated restart, and enumerates competing spend and surrender orders. It also checks the clock guard over discrete offsets. The exercise models atomic transitions and assumes durable state.

In staging, interrupt communication after global grant commit, after local installation and after donor surrender. Restore the journal and replay messages. Reconcile issued rights against actual debits by window. Measure overspend, rejected units alongside idle capacity, refill latency and time lost to clock uncertainty.

**Closing recommendation** — Offer a strict quota only with an explicit isolation policy. Let the customer decide how much unused capacity is acceptable in exchange for continued regional admission.
