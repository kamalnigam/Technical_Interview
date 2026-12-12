# Rate limiting when three gateways share one quota

[Handbook](../README.md) · [← Idempotency](idempotency.md) · [Limiter experiment](rate_limits.py) · [API design →](api-design.md)

**Interviewer** — A retailer has a partner contract for 1,200 requests per second. Three gateway instances each enforce 1,200/s. A partner reports 1,800 requests in a second while every instance claims compliance. Where is the defect?

> The configuration enforces three local budgets. The partner observes the aggregate. Before choosing a counter, I would establish whether the contract means an aligned second, every rolling second or a sustained rate with an allowed burst. Then I would identify where attempts actually reach the partner, including worker retries that bypass the public gateway.

The [gateway capacity review](api-gateway.md) showed a status backend saturating ahead of the gateway fleet. This chapter focuses on a different decision. Exactly which work may start, when, and what happens to the quota when the system is partitioned?

## 1. Define the unit and its owner

| Objective | Charge for | Enforcement point |
| --- | --- | --- |
| Protect edge capacity | Incoming attempts, including malformed or repeated traffic under the chosen policy | Before expensive application work |
| Allocate tenant entitlement | Authorized operations or weighted work units | After identity and route classification |
| Protect payment partner quota | Every outbound provider attempt, including retries and reconciliation calls covered by the contract | Shared egress path or coordinated dispatch workers |
| Protect connection pools | Concurrent in-flight work and queue age | Immediately before the constrained dependency |
| Bill for successful captures | Authoritative business outcomes | Durable accounting ledger |

One customer action can consume multiple attempt tokens and exactly one billable capture. Charging only successful responses gives a failing dependency no protection. Charging every status retry as another purchase violates the customer contract. Keep the two counters separate.

**Follow-up — Can a rate limiter protect the database pool?** At 1,200 requests/s and 50 ms mean occupancy, steady-state concurrency is 60. At 500 ms it is 600. If only 200 slots are available, the same rate is no longer feasible. Add a concurrency cap, a finite queue and a remaining-deadline check. Use [fault isolation](../01-core-concepts/fault-tolerance.md) so optional work cannot consume the final slots for checkout.

## 2. Draw the four algorithms against one clock

Suppose the nominal rate is ten unit requests per second. Ten arrive at 990 ms, ten at 1,010 ms, then one each at 1,110, 1,210, 1,310 and 1,410 ms. No retries are generated. The policies below intentionally express different contracts.

### Fixed window

Increment a counter for the current aligned second. Admit while the count is below ten. The first ten consume the interval from 0 through just before 1,000 ms. The next ten occupy a fresh interval. **Twenty requests start within 20 ms** without violating either aligned counter. This policy is easy to explain for calendar quotas. It cannot enforce a hard rolling-second ceiling.

### Exact sliding window

Retain timestamps for accepted requests. At time t, remove timestamps at or before t minus 1,000 ms. Admit only if fewer than ten remain. This defines a window open on the left and closed on the right. At 1,010 ms the original ten are still present. At 1,990 ms they expire together. Preserve distinct entries for requests with identical timestamps.

An exact log stores up to the accepted limit per active key in one window. A two-counter approximation estimates the remaining contribution from the previous interval by weighting it according to elapsed time. That assumes a distribution within the previous interval. When requests cluster at the end, the estimate can undercount. For a hard contractual ceiling, verify whether any approximation error is permitted.

### Token bucket

Use a capacity of four tokens, initially full, and refill continuously at ten tokens/s. Each accepted request consumes one token. At 990 ms four requests pass. Twenty milliseconds later only 0.2 tokens have accumulated, so the next burst is refused. At 1,110 ms the balance is 1.2 before admission. Each later 100 ms supplies another token.

For a bucket of capacity B and refill rate r, admissions over elapsed time T are bounded by the starting credit plus rT, at most B + rT. A nominal 1,200/s bucket with 300 stored tokens can allow more than 1,200 within a rolling second. That is useful for bursts and inappropriate when the downstream contract forbids them. [AWS API Gateway](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-throttling.html) documents its own token-bucket throttling as best effort.

### Leaky bucket as a paced queue

This exercise uses a traffic shaper. Give each admitted request the next free dispatch time, at least 100 ms after the previous dispatch. If the projected wait exceeds 300 ms, reject instead of queueing. The first four receive slots at 990, 1,090, 1,190 and 1,290 ms. The next available slot is 1,390 ms, too late for a 1,010 ms arrival. The 1,110 ms arrival can wait 280 ms and is admitted.

A different design called a leaky-bucket meter can reject immediately without scheduling a queue. Specify whether the system delays or refuses work. In a checkout path, queue wait consumes the caller’s deadline before the provider has even started processing.

## 3. Reproduce the burst

Run `python3 system-design/03-api-fundamentals/rate_limits.py` at the repository root. The [offline simulator](rate_limits.py) prints every admitted dispatch time. All clocks are integer milliseconds and one token costs a fixed number of integer credit units.

| Policy | Admitted out of 24 | First dispatch | Final dispatch | Worst wait among admitted |
| --- | ---: | ---: | ---: | ---: |
| Fixed one-second window | 20 | 990 ms | 1,010 ms | 0 ms |
| Exact rolling second | 10 | 990 ms | 990 ms | 0 ms |
| Token bucket, capacity four | 8 | 990 ms | 1,410 ms | 0 ms |
| Paced queue, 300 ms maximum wait | 8 | 990 ms | 1,690 ms | 300 ms |

**The two eight-request policies are operationally different.** The token bucket sends four simultaneously. The shaper sends one immediately and queues three. If the partner can process only one expensive request at a time, a four-request burst may be unsafe. If the user has 150 ms remaining, a 300 ms wait is unusable. Test the dispatch pattern and the completed work, not just the admission count.

**An interview variation.** Change the rolling limit from ten requests to ten work units. A summary query costs one and a large dashboard query costs five. Store the accepted weights and evict them with their timestamps. Reserve a defensible upper bound before work starts or enforce runtime limits. Charging only after an expensive [GraphQL query](rest-graphql.md) completes cannot protect the current burst.

## 4. Resolve the three-gateway paradox

Consider one aligned interval with a global allowance of 1,200. The following results use the second function in the exercise. The shared column assumes perfect coordination with zero overhead.

| Demand at gateways A, B, C | Full quota on each | Static shares of 400 | Shared counter |
| --- | ---: | ---: | ---: |
| 1,200 / 0 / 0 | 1,200 | 400 | 1,200 |
| 600 / 600 / 600 | 1,800 | 1,200 | 1,200 |
| 400 / 400 / 400 | 1,200 | 1,200 | 1,200 |

Static shares avoid overspending at the price of stranding capacity. Replicated full budgets tolerate skew but can admit up to 3,600 in one second. A shared decision removes this particular imbalance and introduces coordination latency, availability and hot-key costs.

```mermaid
flowchart LR
    A[Gateway A] --> L[Local burst control]
    B[Gateway B] --> L
    C[Gateway C] --> L
    L --> Q[Coordinated partner quota]
    W[Retry workers] --> Q
    Q --> F[Bounded outbound concurrency]
    F --> P[Partner endpoint]
```

The local control is per instance. The partner quota covers every outbound path. Place the final decision close to actual dispatch. A permit acquired before a long queue can be spent in a later interval and collide with a fresh budget. Even perfectly spaced sends can arrive closer together after variable network delay. Establish whose clock and observation point define compliance and leave a measured safety margin.

### Option A · One coordinated decision per attempt

For a strict rolling policy, an authority must read time, evict expired entries, check the running count and record the newly accepted attempt as one atomic operation. With Redis, a short server-side script can avoid the race between a separate read and increment. [Redis scripting documentation](https://redis.io/docs/latest/develop/programmability/eval-intro/) explains execution isolation and why long scripts block other work.

Atomic execution on one server does not establish durability through failover. A promoted replica missing recent grants can admit a second allowance. A timed-out quota request may already have consumed capacity. Give the quota decision its own attempt identifier when retries need to recover an uncertain grant. A new actual partner call still consumes a new allowance. Never reuse the payment’s business key as an unlimited egress permit.

Use an agreed clock for coordinated windows. Handle clock corrections conservatively, use distinct members for simultaneous attempts and retain state for at least the relevant interval. If a global and tenant limit must both pass, define a coordinated decision or accept and quantify stranded capacity from partial reservations. Separate checks on independent nodes cannot provide an atomic joint guarantee by assumption.

### Option B · Allocate bounded local rights

For an aligned window, the authority can distribute non-overlapping grants that sum to at most 1,200. For example, allocate 300 to each gateway and hold 300 centrally for skew. A busy gateway can request an additional share. During a partition it may spend only valid rights it already owns. If a gateway fails with 80 unused rights, do not immediately reissue them unless the former holder can no longer spend them.

Bind every grant to a quota key, owner, interval and generation. A process restart must not restore a fresh copy of previously spent rights. Enforce expiry conservatively under clock uncertainty. Carrying unused rights across an interval boundary changes the contract. This design does not by itself implement an exact sliding window. Compare [Envoy’s local and global rate-limiting discussion](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/other_features/global_rate_limiting).

## 5. Handle clients, outages and fairness

**What should a client do after a refusal?** For a caller exceeding a documented quota, return [429 Too Many Requests](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) with useful guidance. For a shared service outage, 503 can communicate a different failure. A Retry-After delay is not a guaranteed reservation. Respect it, spread retries and stop when the caller’s overall deadline expires. Do not hold a database connection while sleeping.

**What if the quota authority is unreachable?** For the strict partner contract, consume only valid local grants or pause dispatch. If accepted work is durable, publish its pending state and bound queue age. For a low-cost public catalogue, a conservative local fallback may be acceptable if capacity testing supports it. Do not apply a universal fail-open rule.

**What prevents one tenant from taking the whole budget?** Separate assured tenant shares from a borrowable pool. Use weighted fair scheduling when work is queued. Reserve capacity for status resolution and recovery so fresh submissions do not starve reconciliation. Distinguish a tenant that submits too much work from a healthy tenant whose upstream partner is slow.

## 6. Run the architecture review

Measure offered work, grants, rejections by reason, actual outbound attempts, queue wait, in-flight occupancy, retry amplification and partner-side responses. Reconcile the sender’s accepted grants with the partner’s counters over the same interval. Record high-cardinality operation identifiers in traces instead of metric labels.

| Rehearsal | Evidence required |
| --- | --- |
| Burst straddles a boundary | Maximum starts in any rolling second and in each aligned second |
| Three gateways scale to six during traffic | No new independent full budgets appear |
| Quota decision times out after a grant | Retry recovers the original decision without issuing another spendable permit |
| One region loses coordination | Bounded operation on existing rights, then documented refusal or durable deferral |
| Partner latency increases tenfold | Concurrency remains bounded and critical status operations still make progress |

**Recommendation.** For a contractual rolling limit I would coordinate the final dispatch decision and keep a local burst guard ahead of it. For an aligned entitlement with tolerable stranded capacity I would evaluate interval-scoped grants. I would approve a token bucket for a sustained-rate contract that explicitly allows bursts. The algorithm follows the promise we have to prove.
