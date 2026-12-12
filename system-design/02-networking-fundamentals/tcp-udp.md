# TCP versus UDP for live delivery tracking

[Handbook](../README.md) · [← HTTP and TLS](http-tls.md) · [Load balancing →](load-balancing.md) · [Freshness exercise](freshness.py)

**Interviewer** — The retailer now offers live delivery tracking. A courier app sends location snapshots and a final proof of delivery. On unreliable mobile links, the map occasionally freezes and then jumps. The team wants to switch everything to UDP. Would you approve?

> I would separate replaceable state from business events. A newer complete location can supersede a missing point. A later location cannot replace a delivery confirmation. I would first measure the age of the displayed position, then test whether the delay comes from ordered transport, application queues or the device itself. I would keep proof of delivery on a durable, retryable path with a stable operation identity.

The choice turns on what the receiver should do with missing, late or duplicate data. A courier’s current position, a historical route for dispute resolution and a change to order status can originate on one device yet require three different contracts.

## 1. Write the delivery contract

| Data | What can be lost? | What the receiver must do | Useful metric |
| --- | --- | --- | --- |
| Live position | An intermediate full snapshot when a newer one arrives soon | Accept a newer valid snapshot and show when it was captured | Age of displayed position and fraction of time stale |
| Route history required for audit | Gaps outside the agreed sampling policy must be recoverable | Persist numbered batches locally, upload and reconcile missing ranges | Unreconciled sequence ranges and oldest unacknowledged batch |
| Delivery confirmation | No acknowledged state transition may disappear | Deduplicate retries, validate the permitted transition and persist the result | Unresolved submissions and duplicate business effects |

**Follow-up — Could the map use the last received packet?** An older packet may arrive after a newer one. Compare a per-session sequence number, not arrival order. A device restart can reset the counter, so bind it to an authenticated session generation. Reject a delayed packet from a retired generation. Use capture time for freshness with a known clock-error allowance. Sequence establishes order but cannot tell you whether the newest point is six minutes old.

An independent snapshot must contain enough state to stand alone. If each message is a displacement from its predecessor, losing one corrupts later positions. Use complete coordinates, periodic keyframes with explicit dependencies, or a reliable stream. The data format can determine the transport decision.

## 2. Explain what the transport provides

| Property | TCP | UDP |
| --- | --- | --- |
| Unit exposed to the application | Ordered byte stream | Individual datagrams with message boundaries |
| Loss and reordering | Retransmission and sequence processing while the connection remains viable | A datagram can be missing, duplicated or reordered |
| Receiver pressure | A receive window constrains outstanding bytes | No equivalent built-in sender feedback for the application |
| Network congestion | Transport congestion control regulates sending | The application or a protocol above UDP must manage congestion |
| Delivery deadline | Old bytes may delay later bytes on the same stream | A receiver can discard stale independent messages |
| Evidence of a committed order | Requires an application-level outcome | Requires an application-level outcome |

The [TCP specification](https://www.rfc-editor.org/rfc/rfc9293.html) describes reliable ordered byte delivery. One write can arrive through several reads, and several writes can be returned together. A custom protocol needs explicit framing such as a bounded length followed by the payload. A successful write can mean the local stack accepted bytes. A TCP acknowledgment can mean the remote stack received them. Neither tells the courier whether the order ledger committed.

TCP’s **receive window** protects the receiving endpoint. Its **congestion window** limits outstanding traffic based on network conditions. In a simplified steady-state view, the smaller window constrains bytes in flight. A receiver that stops reading can stall transmission even on a fast network. A congested path can limit throughput despite a large receive buffer. Check application consumption, retransmissions, round-trip time and queue age before tuning buffers.

UDP preserves a datagram boundary, but an unrecoverable loss of one IP fragment can discard a whole fragmented datagram. Size messages against the effective path, including tunnel and protocol overhead. Avoid assuming one universal safe payload. For sustained traffic, pace transmissions and reduce load during congestion. [RFC 8085](https://www.rfc-editor.org/rfc/rfc8085.html) explains these responsibilities.

## 3. Reproduce the frozen map

The [freshness exercise](freshness.py) uses an accelerated lab trace with six full snapshots, one every 100 ms. It illustrates ordering rather than prescribing a GPS sampling rate. Run `python3 system-design/02-networking-fundamentals/freshness.py` from the repository root.

Snapshot 0 arrives at 30 ms. Snapshot 1, captured at 100 ms, is lost on the first attempt. In the ordered path its missing bytes become available at 470 ms. In the independent path the sender never retransmits it. Snapshots 2 through 5 reach the receiver at 230, 330, 430 and 530 ms. Both paths use the same simulated clock.

| Display sample | Latest usable sequence on ordered stream | Age | Latest independent snapshot | Age |
| ---: | ---: | ---: | ---: | ---: |
| 50 ms | 0 | 50 ms | 0 | 50 ms |
| 150 ms | 0 | 150 ms | 0 | 150 ms |
| 250 ms | 0 | 250 ms | 2 | 50 ms |
| 350 ms | 0 | 350 ms | 3 | 50 ms |
| 450 ms | 0 | 450 ms | 4 | 50 ms |
| 550 ms | 5 | 50 ms | 5 | 50 ms |

With a freshness limit of 150 ms inclusive, the ordered path passes **three of six** display checks. Independent snapshots pass **six of six**, despite losing a point permanently. At 470 ms the ordered receiver can catch up through sequence 4. Rendering every queued point in turn would introduce an additional application delay.

**Challenge the result.** The independent path is also stale between 150 and 230 ms, apart from the inclusive boundary. Coarse samples miss that interval. For a production objective integrate stale time over active viewing sessions, record periods with no position, measure the longest freeze and separate device capture delay from network transit. A sampled 100% result is insufficient evidence of continuous freshness.

The exercise fixes arrivals and omits congestion feedback, retransmission timers, encryption, mobile scheduling and queueing. It tests a delivery rule. It is not a benchmark of the two protocols.

## 4. Choose an architecture that the team can operate

```mermaid
flowchart LR
    C[Courier app] --> L[Latest position slot]
    L --> G[Tracking gateway]
    G --> M[Versioned location view]
    M --> V[Buyer map]
    C --> D[Durable local submission queue]
    D --> A[Authenticated order API]
    A --> O[(Order ledger and outbox)]
    O --> S[Status lookup]
```

**Start with a measured baseline.** For infrequent updates, a persistent HTTPS connection or WebSocket plus a one-item pending buffer may be adequate. Replace obsolete unsent points rather than building a queue that replays a journey after reconnect. This cannot retract bytes already ordered into the transport. Separate bulk photo uploads from the live path and measure whether the remaining freezes justify additional protocol complexity.

**If ordered recovery dominates**, consider a supported QUIC implementation with the [DATAGRAM extension](https://www.rfc-editor.org/rfc/rfc9221.html) for short-lived snapshots. Negotiate support and maximum size, and retain a tested fallback for paths where UDP is unavailable. QUIC DATAGRAM frames are congestion controlled and are not retransmitted by QUIC. Regular [QUIC streams](https://www.rfc-editor.org/rfc/rfc9000.html) provide reliable delivery within each stream. A shared connection still shares congestion capacity. HTTP/3 alone does not turn ordinary HTTP responses into unreliable datagrams.

**For proof of delivery**, write a durable local operation before transmission. Send a stable order and operation key, persist the server decision, and remove the pending record only after a definitive acknowledgment. If the link drops after commit, resolve by key. If a photo is required, upload it with a stable reference and require evidence of completion before the final order transition. See [the ambiguous commit exercise](../04-database-fundamentals/acid.md).

### Size the workload

Assume 60,000 active couriers, one 200-byte application snapshot every two seconds. That is 30,000 updates/s and 6 MB/s, or 48 Mbit/s of inbound payload. At three viewers per courier, distributing every update to every viewer produces 144 Mbit/s of outbound payload before headers, encryption and retries. If all devices reconnect and immediately send, one second can see 60,000 fresh points plus setup work. Spread reconnects and discard obsolete pending positions.

At this update rate a device can have nearly two seconds of sampling delay before networking begins. A 500 ms end-to-end freshness objective would require a different capture policy. Ask about battery, mobile data cost, privacy and the operational need for subsecond movement before changing transport.

## 5. Defend the rollout

**What happens when a phone moves from Wi-Fi to cellular?** The visible network address can change. A conventional TCP connection generally needs re-establishment when its endpoint tuple changes. QUIC can support migration using connection identities and path validation. Endpoints and routing infrastructure must support the behavior. Preserve application identity and sequence across reconnects regardless of transport.

**What if the buyer sees movement after delivery?** Make the durable delivery state authoritative. Retire the tracking session and reject late positions for the closed session. Enforce authorized viewing and retention limits independently of protocol choice.

**What would make you reject the new design?** If the dominant delay is the GPS wake interval or a broker replaying old points, a transport rewrite misses the cause. Compare capture-to-display age, stale seconds, battery use, fallback success and unresolved confirmations across equivalent network cohorts. Keep the simpler path if the improvement is immaterial.

**Next review** — Long-lived device connections look evenly distributed, yet one gateway has most of the traffic. [Choose what the load balancer should measure](load-balancing.md).
