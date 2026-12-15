# Design a load balancer that can retire a busy host

[Handbook](../README.md) · [← Search autocomplete](autocomplete.md) · [Problem index](README.md) · [Drain exercise](drain_lab.py) · [CDN →](cdn.md)

**Interviewer** — We deploy several times a day. A backend still has open connections an hour after discovery removed it. Operations wants a five-minute shutdown guarantee. Can you promise uninterrupted service?

**Candidate** — I can keep serving new requests if we reserve capacity and close admission on the retiring backend. I can let bounded requests finish. For a session that might last eight hours, I need a client that can reconnect and an application that can replay missed events. If either is missing, the five-minute deadline implies a possible disconnect. Which clients do we control?

## Minutes 0–5 · Define what the customer observes

Assume a regional service across three zones. Browsers and mobile clients send short HTTP requests and hold WebSockets for order updates. We control the current clients. A legacy integration cannot resume. The team wants to patch one application host at a time. The public endpoint and the proxy fleet stay up.

Write three acceptance criteria on the board.

* Once a host acknowledges the admission barrier, it accepts zero new application requests, including streams on an existing connection. Count attempts separately.
* A request admitted before that barrier has up to 30 seconds to finish. An order submission whose outcome is unknown must be reconciled by operation ID before the caller considers submitting it again.
* At 300 seconds the process exits. Measure the number of legacy sessions cut off and the time until a current client receives its first continuous update after reconnecting.

A successful TCP handshake tells us little about these criteria. Ask whether a WebSocket message can itself place an order. For this exercise the socket is read-only. Bidirectional commands would need the same admission and deduplication contract as the HTTP write path.

## Minutes 5–10 · Reserve capacity for the event we promise to survive

Use measured limits from a hypothetical mixed-workload test. Each application host can sustain 2,400 requests/s **while** holding 10,000 sockets within the latency objective. Peak demand is 36,000 requests/s and 180,000 sockets. After losing one zone, the busiest survivor takes up to 60% of each.

| Constraint in busiest survivor | Demand | Hosts |
| --- | ---: | ---: |
| Requests | 21,600/s | 9 |
| Connected clients | 108,000 | 11 |
| One additional host draining | | 1 spare |

Provision 12 per zone, 36 total. With 11 serving hosts, only 2,000 socket slots remain in that zone. At a 65% share we would need 117,000 slots. I would cap the share or add capacity before approving the deployment. A request-only calculation would have approved ten hosts per zone including the spare.

Size proxies independently. At a tested 6,000 requests/s and 30,000 sockets per proxy under the same mix, four active proxies cover the busiest survivor. Use five per zone to tolerate one proxy being serviced. Measure TLS handshakes, memory per connection and outbound bandwidth during a reconnect burst before accepting these figures. Steady-state socket capacity alone cannot certify recovery.

## Minutes 10–16 · Put each decision at the right layer

```mermaid
flowchart LR
    C[Clients] --> V[Regional virtual IP]
    V --> P[Zone proxy fleet]
    P --> A[Serving hosts]
    P -. Existing work .-> D[Draining host]
    M[Membership controller] --> P
    M --> D
    A --> E[Ordered event log]
    D --> E
```

The front tier assigns flows to proxies. Each proxy terminates TLS, validates the route and selects an application endpoint for each HTTP request. A WebSocket stays pinned after upgrade. With end-to-end opaque TLS I could steer connections, but the application would have to enforce stream admission itself. Explain the cost of TLS termination to the security and platform owners before choosing it.

For short work, sample two eligible local hosts and choose the lower active-request count relative to capacity. Exclude saturated hosts first. For upgrades, reserve a socket slot and consider connection age and memory pressure. A host serving idle sockets can still be a good HTTP target. Spill across zones within the tested limit. Bound the queue by remaining request deadline and reject excess demand early.

See [Load balancing fundamentals](../02-networking-fundamentals/load-balancing.md) for the scheduling trade-offs. Here the harder question is who can override a stale scheduling decision.

## Minutes 16–25 · Design a retirement protocol

Give each process a unique incarnation. Recycling an address must never let a delayed shutdown command kill its replacement.

| Interface or record | Contract |
| --- | --- |
| `POST /hosts/{incarnation}/drains` | Supply operation ID, expected revision and deadline. Repeating the same operation returns its original status. Conflicting revisions require a fresh read. |
| Membership snapshot | Pool, increasing revision, endpoint incarnations, addresses, weights and desired states. A proxy validates a whole snapshot before swapping it in. |
| `GET /drains/{id}` | Report local gate acknowledgement, proxy acknowledgements, in-flight work, open sessions, forced closes and elapsed time. |

1. The controller verifies spare capacity and atomically records drain intent and a deployment slot. Another controller recovering after a crash can resume that operation.
2. Send the command directly to the host and publish the pool change. At the host, checking the gate and incrementing the in-flight counter share one critical section. Close the gate in that same section. An acknowledgement now has a precise meaning even if the membership feed is partitioned.
3. Proxies remove the endpoint from selection, mark pooled channels unavailable for new streams and release them when idle. Reject snapshots older than the installed revision. A successful health probe cannot override administrative drain intent.
4. If a stale proxy reaches the closed gate, return a trusted internal refusal before invoking any handler. The proxy may reselect once if it retained the body, has time left and can prove the original attempt never executed. Charge this to a shared retry budget. A timeout provides no such proof.
5. Ask resumable clients to reconnect in jittered batches. Keep existing streams alive until completion or deadline. Record the final counts before releasing the deployment slot. If the host never acknowledges, flag an unconfirmed drain and pause the rollout. A mandatory infrastructure shutdown counts as forced.

The control plane can disappear while proxies continue from their last valid snapshots. That preserves serving capacity, but an isolated proxy may keep trying the retired host. Suppress it locally on a trusted refusal and demand a newer snapshot before readmission.

## Minutes 25–33 · Inject the pooled connection race

At second 10, proxy P has selected backend B. At second 11, B closes admission. At second 12, P opens another stream on a connection established yesterday. Removing B from DNS cannot affect that stream. A second eligibility check at dispatch narrows the race. B's gate resolves it.

For HTTP/2, distinguish the two transport legs. B can send GOAWAY to P on their upstream connection. P can still serve its downstream browser connection through other hosts. When retiring P itself, withdraw it from new flows and initiate graceful shutdown toward clients too. The last stream ID bounds which peer-initiated streams the sender might have processed. A lower numbered stream with a lost response can still have committed a write. See [RFC 9113 §6.8](https://www.rfc-editor.org/rfc/rfc9113.html#section-6.8).

**Interviewer** — The customer saw an error, yet their order exists. Would you disable retries?

**Candidate** — I would trace the operation ID through both attempts. Persist the ID, payload digest and resulting order in one transaction with a uniqueness constraint scoped to the customer. On replay return the stored result, and reject reuse with a different payload. If a payment provider participates, carry the operation ID into its idempotency mechanism and reconcile uncertain outcomes separately. A proxy cannot infer transaction state from a reset.

## Minutes 33–39 · Change the session contract

A client last applied order event 842. It reconnects to a new host with its authenticated subscription and cursor. The host authorizes the subscription again, starts reading the durable partition at 843 and continues into live delivery from that same ordered source. The client ignores duplicates and detects gaps. If 843 has aged out, fetch a snapshot with a consistent watermark and resume after that watermark.

If 10,000 clients must move in 200 seconds, plan for 50 successful resumes/s on average plus retries. Cap concurrency and reserve time for a second attempt. Monitor replay lag and authentication capacity. A reconnect storm that saturates identity services can break ordinary requests despite ample backend slots.

For legacy clients, offer a separate pool with a longer maintenance window if the business permits it. Otherwise publish the expected interruption and count it. Extending the timeout alone gives no finite guarantee for an unbounded session.

## Minutes 39–45 · Demonstrate the decision

Run `python3 drain_lab.py` from this directory. Predict which policy appears healthy when the dashboard only measures failed requests. Compare the number of **late admissions** with the number of **forced disconnects**. The model fixes event order and assumes spare capacity and successful replay. It does not measure network timing.

For the staging test, hold one proxy on an old revision, keep a multiplexed channel open and submit uniquely identified writes across the barrier. Verify zero admissions after acknowledgement, one durable result per operation and continuous event sequence numbers after resume. Kill the controller halfway through and verify the next leader retains the original deadline.

Stop the rollout on any late admission, duplicate order or unexplained sequence gap. For elevated reconnect latency, pause new drains and add serving capacity. Restore a retired host only through an explicit newer revision after readiness and capacity checks.

**Closing recommendation** — Fund the socket headroom and the resumable client contract together. If we can only ship the proxy change this quarter, promise continuity for bounded HTTP work and report long-session interruptions separately.
