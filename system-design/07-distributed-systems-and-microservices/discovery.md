# Service discovery when the retired instance still receives traffic

[Handbook](../README.md) · [← Heartbeats](README.md) · [Drain exercise](discovery_lab.py) · [Consensus algorithms →](consensus.md)

**Interviewer** — We replaced the refund API instances during a sale. The registry shows only healthy replacements, DNS looks correct and the old deployment stopped twenty seconds after draining began. Several callers still timed out. Would you shorten the DNS TTL?

> First I would trace one failed request from the caller’s endpoint list to the actual connection it used. A resolver can return the right answer while the next HTTP/2 stream still uses yesterday’s socket. I want the withdrawal time at the registry, the time each client stopped selecting the instance and the last new request admitted to its connections. Those three measurements tell me where to intervene.

## 1. Separate membership, selection and connection lifetime

Service discovery maps a logical identity such as `refund-api` to reachable destinations. The control plane maintains membership and health information. The data plane selects a destination and sends requests. During a rollout, each participant can have a different view of membership.

| Decision | Responsible component | Evidence to capture |
| --- | --- | --- |
| May the instance serve new work? | Application readiness and registration controller | Instance identity, readiness transition and reason |
| Which endpoints are eligible? | Registry, DNS resolver or endpoint watch | Snapshot generation, age and last successful update |
| Which eligible instance receives this request? | Client picker, proxy or load balancer | Selection reason, locality and load |
| Can an existing channel carry a new request? | Connection pool or protocol implementation | Peer address, connection age, drain state and stream count |
| Can this worker commit a refund? | Authoritative job store | Current ownership generation and command identity |

An instance can disappear from discovery and still complete an accepted operation. It can also remain reachable while losing permission to commit. The [heartbeat exercise](README.md) explains why the final row needs a separate guard.

## 2. Pick where discovery runs

| Approach | Where it works well | Cost to defend |
| --- | --- | --- |
| Client-side endpoint selection | A small number of supported runtimes with capable connection managers | Every client must handle refresh, balancing, draining and stale state |
| Stable service address with a network load balancer | Many callers need a uniform destination and simple configuration | Existing flows can stay pinned, and callers may have little endpoint visibility |
| Application-aware proxy or gateway | Centralized per-request routing, retries and telemetry | Extra processing, operational ownership and another saturation point |
| Local proxy managed by a service mesh | Many languages need consistent routing and policy | Proxy resource consumption, configuration convergence and fleet-wide rollout risk |

**Kubernetes example.** For an ordinary ClusterIP Service, DNS generally resolves to the virtual service address. A Pod replacement can leave that answer unchanged. Inspect endpoint membership and flow handling. A headless Service can expose individual Pod addresses through DNS, bringing address selection and connection lifecycle into the client. See [Kubernetes DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/).

For an endpoint-aware consumer, inspect the ready, serving and terminating conditions. A terminating instance may still serve existing work. Check how the actual routing implementation treats draining endpoints, especially when all local instances are terminating. Review [EndpointSlice conditions](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/). A direct Pod client and a client calling a stable Service address need different incident diagnostics.

## 3. Reproduce the rollout one second at a time

Run `python3 system-design/07-distributed-systems-and-microservices/discovery_lab.py`. The [model](discovery_lab.py) sends one new request each second from 0 through 44. Both old and new endpoints are initially available. The old connection is already open, and the client prefers to reuse it.

| Second | Event |
| ---: | --- |
| −1 | Client obtains both endpoints for 15 seconds and opens the old connection with a 30-second maximum age |
| 0 | Retirement begins |
| 4 | Registry removes the old endpoint |
| 5 | In the proactive scenario the client receives a drain signal and locally excludes the old peer |
| 14 | The client refreshes its endpoint list and sees only the replacement |
| 20 | Traffic to the old path starts timing out |
| 29 | The original connection reaches its maximum age |

| Client policy | Old successes | New successes | Timeouts |
| --- | ---: | ---: | ---: |
| Refresh the list but retain the channel until maximum age | 20 | 16 | 9 |
| Retire the old channel from selection when the list refreshes | 14 | 31 | 0 |
| Honor the drain signal and use the known alternative | 5 | 40 | 0 |

The nine failures are requests started at seconds 20 through 28. The model assumes a silent network failure and a client that keeps assigning work until rotation. An immediate connection reset or an active failure detector would change the count. This is a controlled timing exercise, not a prediction for every HTTP library.

**Would a one-second TTL fix this trace?** The first policy still uses the old channel. Lowering TTL increases resolver traffic while leaving the decisive behavior unchanged. The second policy benefits if the resolver returns a newer snapshot sooner. The third needs a healthy alternative and reliable handling of the drain signal. Measure both graceful shutdown and sudden disappearance.

## 4. Engineer a bounded handoff

1. **Add replacement capacity first.** Verify representative operations and dependencies on the new instances before registration. Ramp traffic gradually so a new instance with empty pools does not receive a full share immediately.
2. **Withdraw and drain.** Signal retirement, update readiness and tell connection managers to stop opening work on retiring channels. For HTTP/2, use the protocol’s graceful shutdown mechanism where supported. Track requests already accepted separately from new arrivals.
3. **Keep the old process alive through the overlap.** Allow in-flight work to finish under bounded deadlines. A long-lived subscription may need an explicit resume cursor. Do not assume that a registry change closes existing streams.
4. **Handle uncertain completions.** A timeout during approval can occur after commit. Retry with the original request identity and consult the receipt. The [refund queue design](../06-asynchronous-communication/queues.md) explains how to handle unresolved provider responses.
5. **Terminate against evidence.** Watch new requests to retiring instances and outstanding streams. At the deadline, record interrupted work and let the recovery path resolve it.

Suppose withdrawal takes up to four seconds to reach the registry, consumers take up to 15 additional seconds to refresh, the pool takes two seconds to stop assigning new work and an accepted request can run eight seconds. If those stages occur serially, budget 29 seconds plus safety margin. A 20-second grace period is insufficient under those assumptions. If pool retirement depends on an unbounded stream, the calculation has no finite upper bound. Measure the end-to-end tail rather than adding unrelated percentile values and calling the result a guarantee.

## 5. Survive a discovery outage

**Interviewer** — The registry becomes unreachable for five minutes. Do all requests fail?

Keep the last validated endpoint set for a bounded interval when the operation can tolerate it. Record its age. An update failure and a successful snapshot with zero eligible endpoints carry different information. Retaining an endpoint deliberately removed for a safety or correctness issue may be unacceptable. Define the policy per operation and preserve explicit withdrawals.

A client starting cold has no previously trusted endpoints. Use an independently discoverable bootstrap address for the registry or a stable platform endpoint. Bound reconnect attempts with jitter. A thousand clients polling every two seconds average 500 refresh requests/s but can generate a synchronized wave of 1,000. Watches reduce unchanged polls while introducing long-lived connections, event ordering and reconnect state. If a watch loses history, rebuild a complete snapshot before applying later increments. Prevent an older refresh response from overwriting a newer view.

For local routing, assume three zones normally serve 4,000 requests/s each. Each has a tested safe limit of 5,000/s. Losing one leaves 10,000/s of capacity for 12,000/s of traffic. Cross-zone fallback still leaves a 2,000/s deficit. Reserve headroom or shed optional reads before enabling unrestricted spillover. Count retries in the same budget.

## 6. Present an incident decision

Compare successful registry updates with the oldest active client snapshot, endpoint removal to last new stream, connection reuse by peer, retries per logical request and completion latency by zone. Sample failed traces with instance identity as well as IP address because addresses can be reused. Drill a lost watch, a delayed update, an empty result, a partial zone outage and a rollout with one long-lived connection.

**Recommendation.** For this fleet I would retain a stable service endpoint and make connection draining observable. Introduce direct endpoint watches only where per-instance selection or stream balancing justifies the client complexity. If the retiring worker can still change a refund after ownership transfers, routing is only part of the incident. The next question is how replicas [agree on the owner](consensus.md).
