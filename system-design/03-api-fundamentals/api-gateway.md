# API gateway design when polling overwhelms checkout

[Handbook](../README.md) · [← API fundamentals](README.md) · [REST vs GraphQL →](rest-graphql.md) · [Capacity exercise](gateway_capacity.py)

**Interviewer** — The courier app submits proof of delivery. Every upload receives a fast 202, yet the status API starts timing out and unrelated checkout traffic slows down. The platform team wants twice as many gateways. Would you approve?

> First I would count outstanding operations and polling attempts per submission. If verification slows from 90 seconds to ten minutes, the same arrival rate can generate nearly seven times the polling demand. More gateways may simply deliver that overload to the status store faster. I would protect new submissions and checkout, bound status traffic at the capacity of its dependency, then work on the verification backlog.

This is a design review for the [delivery confirmation contract](README.md). The [API gateway pattern guide](../../microservices/01-API-Gateway.md) introduces the components. Here the decision is how to operate them when the downstream service is healthy enough to accept work faster than it can finish it.

## 1. Draw the boundary of authority

```mermaid
flowchart LR
    C[Courier app] --> G[Regional gateway fleet]
    B[Buyer app] --> G
    G -->|Submit proof reference| D[Delivery command service]
    G -->|Get operation| S[Status service]
    G -->|Reserve| O[Checkout service]
    D --> L[(Operation ledger)]
    L --> V[Verification workers]
    V --> L
    L -->|Versioned projection| R[(Status read model)]
    S --> R
    P[Policy and route control plane] -.-> G
```

The gateway is a logical entry point. Run multiple data-plane instances across failure domains. The data plane handles live requests. The control plane distributes policy and route versions. A control-plane outage should not make every healthy gateway unable to route existing traffic. Define the maximum acceptable age of each policy and what happens when a new instance cannot load any validated configuration.

| Decision | Owner | Consequence during failure |
| --- | --- | --- |
| Which method and route can enter the platform? | Gateway and API owner | Unknown routes do not fall through to a generic backend |
| Is this caller authenticated for the requested audience? | Identity infrastructure and gateway | If required identity evidence cannot be validated, refuse the protected operation |
| May this courier act on delivery d42 right now? | Delivery service | Check tenant, assignment and current delivery state at the point of mutation |
| Does a repeated submission create a new confirmation? | Delivery ledger | Enforce request identity and business uniqueness across all gateway replicas |
| How frequently should this app poll? | Status API contract, enforced by client and traffic policy | Advise a slower interval and bound arrivals from clients that ignore it |
| How should a mobile screen combine several resources? | Client-specific backend or composition service | Bound the dependency fan-out independently of general routing |

**Why keep the ownership check in the service?** A gateway can validate that the caller has a courier role. Assignment may change while an upload is pending. Only the domain service can evaluate the current assignment together with the state transition. Carry a verified identity context and protect the upstream connection. Never infer delivery ownership from a path parameter alone.

**What should stay out of the gateway?** The photo bytes can travel directly to a suitable upload service under a scoped upload contract. Route the immutable proof reference through the command API. Avoid buffering large uploads on the same workers that handle small checkout operations. Keep image verification, compensation and durable workflow state outside gateway plugins. Compare [gateway offloading](https://learn.microsoft.com/en-us/azure/architecture/patterns/gateway-offloading) with [gateway aggregation](https://learn.microsoft.com/en-us/azure/architecture/patterns/gateway-aggregation).

## 2. Calculate the feedback loop

Assume a regional peak of 120 new submissions/s and 1,800 other requests/s. There are three zones with six gateways each. A tested gateway sustains 1,500 requests/s for the assumed mix. Losing one zone leaves **18,000 requests/s**. The status backend is independently limited to **9,000 lookups/s**. These are illustrative operating limits.

Clients first poll after one interval, then poll until they observe a terminal outcome. Assume uniform arrival phases, a fixed time to completion, one backend lookup per status attempt and immediate visibility of a completion at a poll boundary. The model estimates offered demand after each workload has settled.

```text
polls per submission = ceiling(time to completion / poll interval)
status attempts/s    = submissions/s × polls per submission × (1 + extra retry fraction)
gateway requests/s   = other traffic + submissions + status attempts
```

| Verification time | Poll interval | Extra status retries | Status attempts/s | Gateway requests/s | First limit exceeded |
| --- | --- | ---: | ---: | ---: | --- |
| 90 s | 5 s | 0% | 2,160 | 4,080 | Neither |
| 600 s | 5 s | 0% | 14,400 | 16,320 | Status store |
| 600 s | 5 s | 20% | 17,280 | 19,200 | Both limits exceeded |
| 600 s | 15 s | 20% | 5,760 | 7,680 | Neither |

Run `python3 system-design/03-api-fundamentals/gateway_capacity.py` from the repository root. The [calculator](gateway_capacity.py) separates the two margins. At ten minutes there are about 72,000 pending operations. Their status traffic can overload the store even while the edge has 1,680 requests/s of unused capacity.

**Interviewer — Why pick fifteen seconds?** Reserve 20% of the status limit for uncertainty, leaving 7,200 attempts/s. With the retry multiplier, each submission can afford 7,200 / (120 × 1.2) = 50 scheduled polls. For 600 seconds of residence, the minimum fixed interval is 12 seconds. Fifteen gives more room. Under uniformly distributed completion phases, average discovery delay would rise from about 2.5 to 7.5 seconds. In the deterministic table the durations align exactly with the polling intervals, so the table cannot establish that delay.

**Challenge the model.** Real residence times vary. Use the measured average of the rounded poll counts rather than rounding the average residence time. If verification stops entirely, the pending population keeps growing. At 120 arrivals/s with no completions, every additional minute adds 7,200 operations, or about 480 more scheduled polls/s at a 15-second interval. A longer interval buys time. It cannot repair a stopped worker fleet.

## 3. Set route-specific policies

| Route | Policy in this design | What to do when capacity runs out |
| --- | --- | --- |
| POST confirmation request | Require a stable operation key. Preserve the caller’s remaining deadline | Reject before admission when possible. If already dispatched, recover by the original key |
| GET operation status | Isolate upstream connections and cap concurrent lookups. Apply tenant fairness | Return explicit backoff guidance. Never turn overload into a false terminal rejection |
| POST checkout reservation | Reserve an independent concurrency and queue budget | Admit only work that can reasonably finish in time |
| GET delivery history | Bound page size and composition cost | Omit optional enrichment when the published contract permits it |

A quota controls arrivals over time. A concurrency limit bounds work that is already occupying a dependency. A deadline limits how long callers wait. A route needs all three when lookup time can jump from 20 ms to 200 ms. At 5,760 attempts/s those service times imply roughly 115 and 1,152 concurrent lookups respectively in stable operation. The same requests/s can consume ten times the resources.

**Local versus shared enforcement.** Dividing 7,200 attempts/s by twelve surviving instances gives 600/s each. The same setting on eighteen healthy instances permits 10,800/s. A deployment that changes fleet size can violate the downstream budget without a single policy edit. Allocate bounded shares from a regional budget, account for rollout overlap and define what happens when the allocator is unavailable. Local shares waste capacity under uneven load. Central decisions add latency and a dependency. A practical compromise is time-limited allocations with a conservative fallback and a hard capacity check at the status service.

**429 or 503?** A client exceeding its assigned rate can receive 429 with retry guidance. A route unable to serve work because the backend is unavailable can use 503. Avoid synchronized retries by spreading the next attempt after the indicated delay. Slow polling only while an operation is pending and stop on a terminal result. See [RFC 6585 on 429](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) and [HTTP Retry-After semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3).

## 4. Walk a request through a partial failure

1. The gateway forwards the submission. The delivery service commits operation 17, but the gateway loses the 202 response. The gateway cannot infer whether a write occurred from the connection error.
2. The app repeats its saved key through a different zone. The command service recovers operation 17. Gateway-local deduplication alone would have missed the original request.
3. A fresh status projection has not yet seen operation 17. An authorized lookup can fall back to the ledger within a strict budget or use a documented pending result backed by acceptance evidence. Treating every projection miss as an unrestricted writer read defeats isolation.
4. The worker confirms delivery. The app observes the terminal result. A delayed projector must not make the app regress to pending. Use a monotonically increasing operation version and preserve terminal decisions.
5. The routing control plane becomes unavailable. Existing data planes continue with an eligible validated snapshot. A new instance without required policies stays out of rotation. Monitor remaining capacity and configuration age separately.

A gateway cache for operation status needs a precise key and invalidation contract. The current [delivery API](README.md) specifies no-store. Honor that decision. Scale the service-owned projection or change the public caching contract deliberately. Do not quietly introduce a shared cache for private responses.

## 5. Govern changes without centralizing every release

Keep a versioned route definition with a domain owner, allowed methods, authentication requirements, upstream destination, timeout, retry owner, maximum body size, admission policy and dashboard. Validate overlaps, unknown upstreams and incompatible policy combinations before release. The platform team maintains the common controls. Domain teams propose route changes and own downstream limits.

Publish a candidate configuration to a small gateway cohort. Compare active configuration versions, rejection ratios, upstream attempts, pending age and checkout success against equivalent traffic. Reverting a bad route is straightforward only while both service versions still understand in-flight operations. Do not shadow real writes to both versions. Replay synthetic commands with isolated state instead.

### What would change the architecture?

**A regional gateway has become a shared failure domain.** Separate the bulk upload path first. If polling still exhausts shared CPU, connection tables or deployment capacity despite route isolation, move status traffic to an independently scaled fleet. Keep the public operation URL stable.

**The client wants one combined dashboard request.** Define a bounded composition endpoint or a dedicated graph service. If four mandatory dependencies must all respond, the gateway inherits their latency and failure behavior. Measure useful screens rendered per second and downstream work per screen. The [next chapter](rest-graphql.md) compares REST and GraphQL under that constraint.

**Release criteria.** Rehearse a ten-minute verification backlog, one-zone loss, old mobile clients ignoring backoff and a delayed status projection. Show that checkout remains within its original deadline, status work stays bounded, duplicate business effects remain zero and workers can drain the backlog. A healthy gateway CPU chart alone cannot answer any of those questions.
