# Forward and reverse proxies when checkout returns 504

[Handbook](../README.md) · [← DNS](dns.md) · [HTTP and TLS →](http-tls.md) · [Deadline exercise](proxy_deadlines.py)

**Interviewer** — A buyer sees a gateway timeout. The order service records a successful commit. Our team operates an ingress gateway and an outbound proxy for the payment provider. Which component failed, and should the client retry?

> I would first identify who generated the timeout and which upstream operation it was waiting for. The order could already exist, the payment could be unresolved, or both could be complete. Preserve the original operation key, look up its durable outcome and stop independent retries at other layers. Then reconstruct the time each intermediary spent waiting for a connection, a response and the caller.

The important distinction is **whose choice of destination the intermediary represents**. A forward proxy acts for a client reaching an origin. A reverse proxy presents an origin-facing endpoint to clients and selects a backend on the service owner’s behalf. The same software can play either role. [RFC 9110 on intermediaries](https://www.rfc-editor.org/rfc/rfc9110.html#section-3.7) describes proxies, gateways and tunnels.

## 1. Follow one order across two boundaries

```mermaid
flowchart LR
    U[Buyer] -->|checkout.shop.example| G[Reverse proxy]
    G -->|Order API| A[Java checkout service]
    A --> DB[(Order ledger and outbox)]
    A -->|Provider operation| F[Forward proxy]
    F --> P[Payment provider]
```

The diagram shows connectivity. It does not prescribe holding a database transaction open during a provider call. Persist the operation and its durable intent, then coordinate the provider action using a stable reference. Independently record whether authorization, capture or cancellation occurred.

| Question | Forward proxy on egress | Reverse proxy on ingress |
| --- | --- | --- |
| Who selects the logical destination? | The calling service requests a provider origin | The buyer addresses checkout. The gateway chooses a backend |
| What does the operator manage? | Outbound destinations, connection policies and capacity shared by callers | Public service identity, route selection, backend capacity and rollout |
| Where can DNS run? | The proxy may resolve a named tunnel destination | The client resolves the front door. The gateway discovers upstream endpoints separately |
| What can the intermediary observe? | A tunnel endpoint can observe the target and transport activity without reading encrypted HTTP content | A TLS-terminating gateway can inspect HTTP fields and build a distinct upstream request |
| What is the main shared risk? | One slow partner consumes outbound capacity needed by other partners | One overloaded route consumes shared workers, streams or connections |

**Whiteboard challenge.** If a corporate buyer uses a forward proxy, the buyer’s outbound proxy and the retailer’s reverse proxy can both appear on the same request path. The name comes from the relationship to the caller or origin. Network location alone is insufficient.

### What actually happens with HTTPS?

For a conventional HTTP/1.1 forward proxy tunnel, the client requests a connection to a host and port using [CONNECT](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.3.6). After successful establishment the proxy relays bytes. In this design, the Java client authenticates the provider through TLS inside the tunnel. A successful tunnel response says nothing about the subsequent payment outcome. A proxy that merely tunnels an established encrypted session cannot generate an HTTP status inside that session.

At a TLS-terminating reverse proxy, the buyer’s secure connection ends at the gateway. The gateway can use a separate authenticated TLS connection to the service, with a different negotiated protocol and certificate. If the gateway instead passes encrypted traffic through at the transport layer, the backend terminates TLS and owns HTTP routing. Decide which component needs to interpret each field before choosing termination points.

### Which identity should the application trust?

Keep the immediate network peer, authenticated service identity and end-user identity separate. At the managed entry point, normalize forwarding metadata according to the trust boundary. Accept assertions about original address or scheme only from the expected intermediary path. Avoid authorizing a purchase based on a forwarded IP. Record a request ID per attempt and an operation ID across attempts. Avoid logging tokens, full payment data or arbitrary request bodies. [RFC 7239](https://www.rfc-editor.org/rfc/rfc7239.html#section-8) discusses integrity and privacy of forwarding information.

## 2. Reconstruct the missing response

Assume a single reservation POST, one upstream attempt, a 200 ms absolute gateway deadline and a 300 ms caller deadline. Set zero at gateway acceptance and assume no earlier caller time for this lab. The service continues working after the gateway gives up.

| Time from ingress | Event | What is known |
| ---: | --- | --- |
| 0 ms | Gateway accepts request | Caller has a durable operation key |
| 40 ms | Gateway obtains an upstream slot | One fifth of the gateway budget is spent |
| 50 ms | Request reaches the handler | Service has 150 ms left under the edge budget |
| 180 ms | Order and outbox commit | The reservation exists |
| 200 ms | Gateway emits 504 | No timely upstream response arrived |
| 215 ms | Service finishes assembling its response | Local success does not prove delivery |
| 220 ms | Buyer receives 504 | Buyer still lacks the authoritative outcome |
| 230 ms | Upstream response would reach the gateway if the path stays open | The gateway has already answered |

Run `python3 system-design/02-networking-fundamentals/proxy_deadlines.py` from the repository root. The [model](proxy_deadlines.py) intentionally assumes eventual commit and no cancellation. It demonstrates ambiguity, not the likelihood of any particular outcome. A real attempt may also abort.

| Variation | Commit | Caller observes | Interpretation |
| --- | ---: | --- | --- |
| Baseline | 180 ms | 504 at 220 ms | Already committed |
| Handler takes 50 ms longer | 230 ms | 504 at 220 ms | Commit happens after the buyer sees failure |
| Pool wait drops to 10 ms | 150 ms | 201 at 220 ms | Upstream arrives exactly at deadline. The model lets it win |
| Gateway deadline increases to 250 ms | 180 ms | 201 at 250 ms | This request succeeds but holds resources longer |
| Caller deadline falls to 210 ms | 180 ms | Local timeout at 210 ms | Even the gateway’s error arrives too late |

**Interviewer — The status lookup at 221 ms returns no row. Can we resubmit with a fresh key?** In the second history the original transaction is still in flight. Even a read of the current writer can legitimately find nothing. Re-enter through the same unique operation claim, check payload equivalence and recover the existing result or take ownership after a confirmed abort. A lagging replica introduces additional uncertainty. See [ACID and uncertain commits](../04-database-fundamentals/acid.md).

## 3. Decide who owns the failure

| Observation | First question | Evidence that resolves it |
| --- | --- | --- |
| 502 Bad Gateway | Did the gateway receive an invalid upstream response? | Upstream connection state, protocol errors and the gateway’s own error classification |
| 503 Service Unavailable | Which hop reported temporary inability to serve the request? | Admission rejection, healthy destination count, saturation and any Retry-After guidance |
| 504 Gateway Timeout | Which upstream response missed whose deadline? | Generating hop, queue time, attempt timeline and response milestones |
| Client timeout with no HTTP result | Was any intermediary able to return a response? | Client cancellation, gateway arrival and upstream completion records |

These [HTTP status meanings](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6) do not provide a transaction outcome. A gateway can pass on an upstream status unchanged. Record generated and received statuses separately. A 201 in the handler log and a 504 at ingress can both be accurate.

**Budget the whole path.** Suppose the client allows 300 ms. Reserve 30 ms for returning the response and a 20 ms scheduling margin. This leaves 250 ms from ingress under the exercise assumptions. Spending 40 ms in a pool and 10 ms reaching the service leaves at most 200 ms for service work **and** the return to the gateway. With 15 ms reserved for that return, the service has 185 ms. Deduct earlier client work in a real deployment. A socket inactivity timeout that resets on every read does not enforce this end-to-end limit.

**Do not fund retries twice.** If the client, ingress and outbound SDK each issue up to two attempts, one logical operation can reach eight provider attempts when no layer deduplicates. Assign a retry owner per operation, require evidence that replay is safe, use the same provider reference and fit retries within the remaining deadline. If a safe retry cannot fit, return a status reference when the API contract allows it.

## 4. Size the proxy before changing its timeout

Assume the route receives 1,200 requests/s and has 240 upstream slots. At 150 ms average occupancy per admitted attempt it needs 180 slots in steady state. At 220 ms it needs 264. Under sustained demand, 240 / 0.220 gives a theoretical ceiling of about 1,091 attempts/s. Raising a deadline can rescue a single request while the route loses capacity under load.

Measure occupancy from slot acquisition through release. Separate the wait to acquire a slot. For HTTP/2, a slot may mean an available stream governed by peer and local limits. For a tunnel it may mean a long-lived connection. Separate slow partners with [bulkheads](../../microservices/09-Bulkhead.md), bound pending work and watch useful completions alongside errors.

**When would you buffer?** Buffering a small request can release a slow client’s hold on an upstream connection and allow validation before forwarding. Buffering 2,000 simultaneous 2 MiB bodies requires about 3.91 GiB just for payloads if all are resident. Streaming large uploads reduces that footprint but requires backpressure, partial-upload cleanup and explicit replay semantics. A buffered POST is mechanically repeatable. Its business effect may still be unsafe to repeat.

## 5. Close the architecture review

I would keep the ingress and egress roles operationally independent where a shared limit could couple checkout to an unrelated provider incident. Give each route a named owner, a bounded resource budget, a trusted identity contract and a measured drain procedure. Share infrastructure where the team can demonstrate isolation instead of deploying a new proxy for every service.

**Rehearsal.** Use synthetic orders and a provider stub. Hold the reply after commit, repeat the same buyer key, delay pool acquisition and drain a gateway during an in-flight request. Require one order, one durable handoff intent, a trace for every attempt and an explicit disposition for any uncertain payment. An error-rate improvement alone is insufficient if duplicate effects increase.

**Next challenge** — The vendor proposes HTTP/3 to remove the 504. [Identify which connection actually benefits](http-tls.md) before approving the migration.
