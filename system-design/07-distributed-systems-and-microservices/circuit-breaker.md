# Circuit breakers when retrying a refund makes the outage worse

[Handbook](../README.md) · [← Gossip](gossip.md) · [Breaker lab](breaker_lab.py) · [Disaster recovery →](disaster-recovery.md)

**Interviewer** — Our provider handles 600 refund requests per second. Its response time jumps from 100 ms to two seconds. The queue grows, workers retry twice and even the order status page starts timing out. Where would you put a circuit breaker? What happens to the customer’s money when it opens?

> I would isolate refund submission from status reads immediately and gate new provider calls at the dispatch client. A job that never reached the provider stays pending. A job whose response disappeared may already have settled. I would reconcile that second group by the original refund ID. The breaker controls how much additional work we send. The job ledger records what we owe.

## 1. Diagnose the failure before choosing a threshold

At 600 attempts/s and 100 ms mean occupancy, about 60 calls are in flight on average. At two seconds that rises to 1,200 if the application sustains the same attempt rate. A shared pool of 300 slots can finish about 150 attempts/s at two seconds per attempt. The backlog then grows by at least 450 jobs/s even if every completion succeeds.

If all 600 logical jobs/s eventually use three attempts, offered demand reaches 1,800 calls/s. If an SDK underneath also tries three times, the upper bound becomes 5,400 calls/s. These are offered rates. A saturated connection pool can hide most of that demand in local queues. Measure time waiting for a slot separately from provider latency.

| Mechanism | Decision it makes | Failure if used alone |
| --- | --- | --- |
| Deadline and timeout | How long can this operation occupy a caller? | All callers can time out together after exhausting the pool |
| Bulkhead | How many concurrent calls can this dependency consume? | The isolated pool can still hammer an unavailable service |
| Rate limiter | How many attempts may begin per interval? | A slow dependency can accumulate excessive in-flight work |
| Circuit breaker | Given recent outcomes, should another attempt begin? | The first wave can saturate capacity before outcomes arrive |
| Retry policy | Is another attempt useful, safe and within budget? | Synchronized retries can delay recovery |

The first intervention is to reserve separate concurrency for customer reads, provider submission and reconciliation. A circuit breaker that observes completed calls may learn nothing during the first two seconds of a stall. A concurrency cap protects that interval. The [queue recovery exercise](../06-asynchronous-communication/queues.md) shows why delayed retries count as outstanding work.

## 2. Define what the breaker observes

Start with one circuit per provider, operation and independently failing route. If the provider’s submission API fails but its lookup API remains available, the lookup route is how we resolve uncertain refunds. If both share a fleet-wide provider quota, enforce a common rate budget across the circuits.

A circuit per customer often collects too few observations to make a timely decision. A single global circuit can let a misconfigured merchant deny service to everyone. Segment when traffic and failure evidence support it. Bound the number of live circuits and track cold starts after deployment.

| Outcome | Breaker treatment for this design | Business action |
| --- | --- | --- |
| Connection failure before transmission | Count against route health | Schedule a bounded retry |
| Timeout after transmission | Count against route health | Mark outcome unknown and query by stable ID |
| Valid refusal because the refund exceeds entitlement | Dependency responded successfully | Persist the refusal without repeating it |
| Merchant-specific quota exhausted | Apply scoped throttling and honor retry guidance | Delay that merchant’s eligible jobs |
| Local pool rejects work | Record local saturation separately | Preserve pending job and reduce admission |
| Breaker rejects before dispatch | Count a short-circuited request separately | Do not consume a provider attempt or extend the outage timer |

A 200 response carrying an upstream failure can be a failed operation. A business refusal can demonstrate a healthy provider. Classify outcomes at the client adapter where the contract is understood.

## 3. Specify a state machine someone can test

The [lab](breaker_lab.py) uses deliberately small parameters so an interviewer can trace every transition. These are teaching values. The [Resilience4j circuit breaker guide](https://resilience4j.readme.io/docs/circuitbreaker) describes count-based and time-based windows, minimum samples and slow-call thresholds. The [Azure pattern guide](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker) discusses recovery probes.

| State | Admission | Transition |
| --- | --- | --- |
| Closed | Allow eligible calls subject to the other limits | Open when at least five of the last ten completed attempts failed, after ten samples |
| Open | Defer new attempts for five seconds | On the next eligible request enter half-open |
| Half-open | Admit one probe at a time in this serial model | Reopen on a failure or close after two successive successes |

**What changes in a concurrent client?** Reserve probe permits atomically. Associate each attempt with its circuit generation. A slow success from before the trip must not count toward the two recovery probes. Return permits on cancellation and bound the duration of a probe. Reset or rotate the observation window deliberately after recovery. If no requests arrive, a demand-driven breaker may remain idle beyond the nominal wait.

At 600 calls/s a ten-call window covers about 17 ms of arrivals. At one call per minute it represents ten minutes. Select a time horizon, a minimum sample count and a slow-call threshold from observed traffic. If calls become unusably slow without failing, a failure-only breaker can stay closed throughout the incident. Watch completion latency alongside in-flight age.

## 4. Replay a twenty-second outage

Run `python3 system-design/07-distributed-systems-and-microservices/breaker_lab.py`. One logical job arrives each second from 0 through 49. The provider fails every attempt from second 10 through 29. Failures here are definite and instantaneous. The retry loop deliberately tries again immediately to expose amplification. Deferred jobs remain pending outside this observation window.

| Policy | Physical calls | Failed attempts | Jobs completed | Jobs pending |
| --- | ---: | ---: | ---: | ---: |
| One attempt | 50 | 20 | 30 | 20 |
| Up to three attempts | 90 | 60 | 30 | 20 |
| Up to three attempts, breaker around each attempt | 37 | 8 | 29 | 21 |

The first ten successes fill the window. Three failures at second 10 and two at second 11 trip it. Failed probes at 16, 21 and 26 account for the remaining three failures. The provider recovers at 30, but the circuit does not admit another probe until 31. Successful calls at 31 and 32 close it.

**Why did we complete fewer jobs?** We traded one immediate completion for 52 fewer failed calls compared with unrestricted retries. That trade buys isolation when failed calls consume scarce resources. This serial exercise cannot measure latency saved or prove that a real provider recovers faster. Compare customer completion times after draining the deferred queue in a load test.

## 5. Decide which layer retries

When the breaker wraps the entire retry loop, one recorded failure can represent three failed provider calls. When each physical attempt passes through the breaker, it can stop a retry sequence early. I would use the second arrangement for this provider, record logical job outcomes separately and prevent the retry layer from retrying an open-circuit response.

For a known transient failure, persist a future eligibility time with randomized backoff. Release the worker slot instead of sleeping while holding a connection. Cap attempts and elapsed time. For a timeout after dispatch, use a lookup or a provider-supported idempotent replay. A successful fallback for a dashboard may display a time-stamped last-known status. A fallback for a payment must never invent a settlement.

**Interviewer** — Each of 200 processes permits two probes. Are we protected?

That policy can allow 400 probe attempts in a synchronized recovery wave. If the provider permits only 40 recovery attempts/s, the fleet needs at least ten seconds to send all 400 within that rate. Spread reopen times, limit aggregate recovery traffic and reserve lookup capacity. A local circuit can react quickly to one zone’s broken network path. A shared recovery budget can protect the provider without turning every local failure into a global outage.

## 6. Close the incident deliberately

Graph logical jobs accepted, provider attempts, rejections, time spent open, probe outcomes, oldest pending job, unresolved outcomes and confirmed settlements. Keep rejected work in the customer-impact denominator. A dashboard showing 100% success on two probes while thousands of jobs wait is incomplete.

Rehearse a slow provider, a hard failure, a single-merchant quota error and a healthy lookup endpoint during submission failure. After recovery, increase dispatch gradually and verify that useful completions exceed intake. If normal traffic consumes 600 successful completions/s and total safe capacity is 800/s, a backlog of 12,000 jobs needs at least 60 seconds to clear.

**Decision.** Open the circuit early enough to protect the rest of the service, keep every accepted obligation durable and treat closing as permission to resume measured traffic. If an entire region disappears, rebuilding circuit state is easy. Reconstructing which refunds actually settled is the [disaster recovery problem](disaster-recovery.md).
