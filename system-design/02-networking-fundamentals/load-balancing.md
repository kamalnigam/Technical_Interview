# Load balancing when equal traffic creates unequal queues

[Handbook](../README.md) · [← TCP versus UDP](tcp-udp.md) · [Routing experiment](balancing.py) · [Checksums →](checksums.md)

**Interviewer** — Four checkout backends each receive 25% of requests. All pass health checks. Fleet capacity is 1,600 requests/s, demand is only 1,000/s, but customers wait seconds. Would you add instances, change the algorithm or remove a backend?

> I would ask for arrival rate, service time, queued work and timely completions per backend. Fleet capacity is usable only if requests can reach the available slots. If one backend can serve 100 requests/s but receives 250, its queue grows by 150 every second while other machines sit partly idle. I would contain that queue, verify survivor headroom and find out why the backend slowed before choosing permanent weights.

The numbers below are a synthetic review of one checkout route. The same retailer also has long-lived courier sessions. The right unit of balancing differs between these two workloads.

## 1. Decide where routing happens

```mermaid
flowchart TD
    U[Buyer or courier] --> G[Global entry point]
    G --> R[Regional flow distribution]
    R --> E[HTTP gateway fleet]
    E -->|Reservation requests| C[Checkout pool]
    E -->|Live sessions| T[Tracking pool]
    C --> W[(Inventory writer)]
    T --> M[Location view]
```

| Decision | Unit the router can choose | Useful signal | Constraint |
| --- | --- | --- | --- |
| Global DNS steering | Address answer for a resolver or client | Regional health, geography, capacity | Cache lifetime and existing connections delay traffic movement |
| Layer 4 distribution | Transport flow | Flow identity, endpoint eligibility and configured weights | An established flow normally remains on its chosen path |
| Layer 7 reverse proxy | HTTP request or stream where protocol termination permits | Host, path, active requests, response time and route budgets | Decryption, parsing, buffering and proxy queues cost resources |
| Client-side selection | RPC or connection, depending on the client | Local observations and discovered endpoints | Each caller has an incomplete view and may refresh at a different time |

A Layer 4 device can forward encrypted flows without interpreting checkout semantics. For example, [AWS Network Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/introduction.html) describes flow-based target selection. An HTTP-aware proxy can receive multiple requests over one downstream HTTP/2 connection and dispatch them independently upstream. This requires a request-aware implementation. It cannot freely move an already-running stream or a live WebSocket between application processes.

**Interviewer — Why do equal connection counts mislead?** Suppose one gateway has 100 connections carrying one request/s each. Another has 100 carrying 20 requests/s each. The same count hides a 20-fold workload difference. For tracking, also measure fan-out bytes, pending writes and slow consumers. For checkout, measure outstanding requests, queue wait and completed reservations within deadline.

## 2. Prove the capacity mismatch

Each backend has ten independent processing slots. A, B and C each take 20 ms per request. D takes 100 ms. Assume no shared bottleneck, constant service times and no retry amplification. One request arrives each millisecond for twelve seconds. The modeled deadline is 100 ms inclusive, measured only at this backend stage.

| Backend | Capacity per second | Round-robin arrivals/s | Consequence |
| --- | ---: | ---: | --- |
| A, B and C, each | 10 / 0.020 = 500 | 250 | Half of each node’s capacity is unused |
| D | 10 / 0.100 = 100 | 250 | Offered work is 250% of capacity |
| Fleet | 1,600 | 1,000 | Aggregate offered load is 62.5% of capacity |

D receives about 3,000 requests in twelve seconds and can finish roughly 1,200 during that interval. About 1,800 remain outstanding at the end, enough for approximately 18 seconds of additional work. A client with a 100 ms deadline would already have abandoned most of them. Continuing that work can keep the system impaired after demand falls.

The routing target for equal utilization is proportional to service capacity. The ratio 500:500:500:100 reduces to **5:5:5:1**. At 1,000 requests/s this sends 312.5/s to each fast backend and 62.5/s to D. All four then operate at 62.5% in the idealized average.

**Question the assumptions.** If D is slow because it serves every expensive basket, shifting identical baskets elsewhere may simply move the cost. Compare service times for equivalent request classes. If all backends wait for one database lock, application capacity is not additive. The [hot inventory case](../01-core-concepts/README.md) shows how that changes the decision.

## 3. Choose an algorithm by its failure mode

| Policy | When it earns its place | How it can mislead |
| --- | --- | --- |
| Round robin | Similar capacity and request cost, short independent requests | Equal shares overload a slow target |
| Weighted round robin | Stable differences in instance size or measured capacity | Weights persist after capacity changes |
| Least connections | Connections have comparable cost and duration | Multiplexing and idle sessions distort the count |
| Least outstanding requests | Service time changes while requests are active | A backend returning immediate errors can appear attractive |
| Power of two choices | Large eligible pools where scanning every host is costly | Sampling and local observations miss work assigned elsewhere |
| Locality or consistent hashing | Cache affinity or owner-specific state matters | A popular key can dominate one owner |
| Latency-aware selection | A representative, recent latency signal exists | A newly restored host has little history, and fast failures bias raw latency |

Power of two choices samples two eligible targets and chooses the less loaded by the configured metric. It reduces selection work and can damp the tendency of many independent callers to converge on a single apparently idle host. Check the exact implementation. For example, [Envoy’s load-balancer documentation](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancers) distinguishes sampled least-request selection from weighted behavior. The exercise below uses a full scan with perfect visibility. It is not a reproduction of a production proxy.

## 4. Move the fault and rerun the same experiment

Run `python3 system-design/02-networking-fundamentals/balancing.py` from the repository root. The [simulator](balancing.py) tracks the next free time of every processing slot and all outstanding work per backend. Each target has a private FIFO queue. No jobs are dropped, cancelled or retried. p99 includes the time to drain jobs that finish after the twelve-second arrival period.

| Slow target | Policy | Requests sent to slow target | p99 | Completed within 100 ms |
| --- | --- | ---: | ---: | ---: |
| D | Round robin | 3,000 | 17,320 ms | 9,010 / 12,000 |
| D | Static 5:5:5:1 | 750 | 100 ms | 12,000 / 12,000 |
| D | Least outstanding | 840 | 100 ms | 12,000 / 12,000 |
| A | Round robin | 3,000 | 17,320 ms | 9,010 / 12,000 |
| A | Unchanged 5:5:5:1 | 3,750 | 24,716 ms | 8,260 / 12,000 |
| A | Least outstanding | 840 | 100 ms | 12,000 / 12,000 |

**Why did exactly ten slow requests meet the deadline under round robin?** The first ten acquire free slots. Every later request waits before starting a 100 ms service, which already consumes the entire budget. In the real system even small scheduling overhead would leave D unable to meet the target. The modeled success is sensitive to the inclusive boundary.

**What happens after recovery?** When all four return to 20 ms, every policy meets the deadline at this offered rate. Static weights still send only 750 requests to D while peers receive 3,750 each. A passing latency dashboard can hide wasted capacity. Test the next demand step as well as the current one.

**What does the model omit?** Real proxies can see only their own in-flight work, requests vary in cost, and health information arrives late. Unbounded queues here make overload visible. In production I would reject excess work before irreversible changes, bound queue age by the remaining deadline and score rejected requests against the [customer objective](../01-core-concepts/availability.md).

## 5. Design health checks that do not remove the fleet

A process can respond to a lightweight probe while every checkout worker is blocked. Conversely, a shared database problem can fail every deep probe at once. Separate the questions below.

| Signal | Decision | Example |
| --- | --- | --- |
| Liveness | Would restarting this process help? | A local event loop stops making progress |
| Readiness | Should this target receive new work? | Required local initialization is incomplete |
| Passive observations | Is this target worse than comparable peers? | One instance times out on ordinary requests while others succeed |
| End-to-end synthetic check | Can the business operation complete? | A synthetic reservation cannot be read back through the normal path |

Assume probes start every five seconds, each failed probe times out after two seconds, and three consecutive failures remove a target. A failure just before a probe takes roughly 12 seconds to detect. One just after a successful probe can take almost 17 seconds. Add dissemination and connection draining. At 250 new requests/s, about 3,000–4,250 requests could be assigned during that window if no other signal intervenes.

Use passive failures to respond faster, cap concurrent ejections and require recovery evidence before restoring full weight. A shared dependency outage calls for admission control and bounded degradation. Ejecting every target may destroy the service that could otherwise return useful status. Inspect the product’s all-unhealthy behavior. [AWS Application Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html) documents a fail-open case when all registered targets are unhealthy. Health status alone is therefore insufficient to enforce a business rule such as exclusive inventory ownership.

## 6. Handle a zone loss and a global shift

Remove D and the fast survivors have 1,500 requests/s capacity at current service times. Removing A instead leaves 1,100. That second scenario has only 100 requests/s spare. A 15% retry increase takes offered traffic to 1,150/s and overloads it. A fleet with four instances has no single meaningful “one-node loss” number when the instances have different capacities.

For regional routing, suppose East normally handles 700 requests/s and West 300. West can sustain 850. Losing East creates a 150/s shortfall in West even before retries. Reweighting DNS cannot create the missing capacity. Pre-position more capacity, divert eligible work to another region or explicitly shed lower-priority work. Verify whether West is authorized to make inventory decisions before shifting any writes.

[DNS steering](dns.md) affects future lookups. A stable global entry point can choose a region for new requests more directly, but it still needs current health and capacity data. Existing sessions require an explicit reconnect strategy. For [courier tracking](tcp-udp.md), retain a session generation and latest accepted sequence so a reconnect cannot make an old position authoritative.

## 7. Give the deployment team a drain procedure

1. **Stop new assignments.** Mark the backend draining and verify that gateways and client-side selectors have observed the change. Watch new streams on existing connections as well as new sockets.
2. **Finish bounded work.** Allow eligible in-flight transactions to finish. For multiplexed connections, use protocol-specific shutdown signaling. Long-lived sessions need a reconnect policy and an upper bound on drain duration.
3. **Resolve uncertainty.** A disconnected order can still commit. Preserve operation keys and use the [proxy recovery procedure](proxies.md) before retrying a mutation.
4. **Restore gradually.** Warm required state, start at limited weight and compare actual outcomes with healthy peers. A restarted host with zero outstanding work can attract a surge before it is warm.
5. **Validate the next fault.** Move the slow workload, remove the fastest host, force a widespread dependency delay and test an all-unhealthy pool. Record the maximum queue age, timely successes and amplification from retries.

**Final recommendation.** I would use request-aware balancing with bounded queues for checkout, plus passive outlier handling that distinguishes quick failures from successful work. For tracking I would distribute new sessions using measured connection and fan-out costs, then drain existing sessions deliberately. Judge both designs by useful work completed within the customer deadline. [Google SRE’s datacenter load-balancing chapter](https://sre.google/sre-book/load-balancing-datacenter/) provides further discussion of load signals and distributed selection.
