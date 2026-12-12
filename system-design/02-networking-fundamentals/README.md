# The OSI model in a checkout latency investigation

[Handbook](../README.md) · Networking fundamentals 01 · [← Fault tolerance](../01-core-concepts/fault-tolerance.md) · [Timing experiment](timings.py) · [IP addressing →](ip-addressing.md) · [DNS](dns.md) · [Proxies](proxies.md) · [HTTP and TLS](http-tls.md) · [TCP versus UDP](tcp-udp.md) · [Load balancing](load-balancing.md) · [Checksums](checksums.md)

**Interviewer** — The checkout client reports a 500 ms recommendation call. The recommendation service reports 20 ms. Both teams insist their dashboards are correct. Where did the other 480 ms go?

> Before assigning blame, I would match a single request across the caller, gateway and upstream service. The caller may start its clock before acquiring a connection. The service may start its timer only after a worker accepts the request. A proxy between them may terminate one connection and create another. I want to account for the intervals each team excludes, then test the largest unexplained interval.

This chapter follows the [fault-tolerance exercise](../01-core-concepts/fault-tolerance.md). The first goal was protecting checkout. Now we need to explain the underlying delay. The timings are illustrative, and the accompanying program runs entirely offline.

## 1. Draw the connections before naming the layers

```mermaid
flowchart LR
    J[Java checkout client] --> P[Local connection pool]
    P -->|Connection A| G[Regional gateway]
    G --> Q[Upstream pool]
    Q -->|Connection B| S[Recommendation service]
    S --> D[(Feature store)]
```

Assume the gateway terminates HTTPS, reads an HTTP request and makes another HTTPS request upstream. The two connections have independent handshakes, congestion, timeouts and reuse. A successful TCP connection from checkout to the gateway proves nothing about the gateway’s ability to obtain a connection to the recommendation service. A service mesh can add more such boundaries.

Start with one operation ID and distinct attempt IDs. A retry can reach a different gateway and a different backend. Compare a slow attempt with a healthy attempt from the same zone, route, protocol and payload class. Record elapsed durations with a monotonic clock locally. Use trace relationships to connect hosts. Subtracting unrelated wall clocks can invent delays.

## 2. Use all seven layers as diagnostic questions

The [ITU-T X.200 reference model](https://www.itu.int/rec/T-REC-X.200-199407-I/en) separates responsibilities. The Internet architecture in [RFC 1122](https://www.rfc-editor.org/rfc/rfc1122.html) groups them differently. Real software frequently implements several responsibilities in one component.

| Layer | Responsibility | Question that narrows the incident | Evidence to request |
| --- | --- | --- | --- |
| 7 · Application | Request semantics, HTTP, DNS and application behavior | Did the gateway queue, retry or synthesize the response? | Route, status, retry count, upstream wait and handler spans |
| 6 · Presentation | Representation, serialization, compression and encryption concerns | Did a response format or compression change consume more CPU or bytes? | Encoded size, encode/decode time, TLS negotiation details |
| 5 · Session | Dialog state, continuity and resumption | Are we repeatedly establishing state that used to be reused? | Session resumption, reconnect patterns and negotiated lifetimes |
| 4 · Transport | Ports, delivery, loss recovery, flow and congestion control | Is a sender waiting for acknowledgments or a receiver that cannot drain data? | Connection timing, retransmissions, receive windows and resets |
| 3 · Network | IP addressing, routing and packet size along a path | Did the affected cohort take a longer path, cross a region or select a different address family? | Selected destination, route changes, path MTU and per-zone latency |
| 2 · Data link | Local frame delivery and next-hop reachability | Are drops or neighbor-resolution delays concentrated on one local segment? | Interface counters, neighbor state and virtual switch telemetry |
| 1 · Physical | Signal transmission and link capacity | Does the issue follow a physical link or host despite workload movement? | Link transitions, physical errors and provider incident evidence |

Treat the session and presentation rows as conceptual prompts. TLS spans several concerns. HTTP connection pooling is generally a library or proxy behavior. DNS is an application protocol even when an operator describes the symptom as a network failure. In a managed cloud, physical evidence may be available only from the provider. Give the provider timestamps, affected zones and a healthy comparison group.

### Follow one request through encapsulation

For HTTP/1.1 over TLS over TCP, the client encodes the request, TLS protects records, TCP carries a byte stream, IP routes packets, and each local link carries frames. A router forwards IP traffic over a new link with different link-layer addressing. The next frame’s destination can be a local gateway rather than the service host. A normal router does not need to parse the product ID. An HTTP reverse proxy terminates the application conversation and can choose the upstream using the request path.

One HTTP response can span many TLS records and TCP segments. A TCP acknowledgment means bytes reached the receiving transport stack. It does not prove that an application read them, committed a reservation or returned a business response. This is why a dropped response still needs [request-key reconciliation](../04-database-fundamentals/acid.md).

## 3. Account for the missing 480 ms

Suppose a sampled trace gives the following **exclusive, non-overlapping** intervals. The initial call uses an existing connection to the gateway. The gateway has to establish a new upstream connection.

| Interval | Duration | Running total |
| --- | ---: | ---: |
| Checkout waits for a pooled connection | 35 ms | 35 ms |
| Request reaches the gateway and is routed | 15 ms | 50 ms |
| Gateway waits for an upstream slot | 310 ms | 360 ms |
| Upstream TCP and TLS setup | 70 ms | 430 ms |
| Recommendation handler including feature lookup | 20 ms | 450 ms |
| Response transfer and client decoding | 50 ms | 500 ms |

The 310 ms upstream wait accounts for 62% of total time. Speeding up the handler by half would save only 10 ms **if the other intervals stayed fixed**. In practice, shorter handler times might also free pooled connections earlier. Test that indirect effect before dismissing service changes.

**Why is the pool full?** If 1,200 calls/s occupy one exclusive upstream slot for an average of 50 ms, the offered work requires 60 concurrent slots in steady state. At 90 ms it requires 108. A pool capped at 80 cannot sustain the second workload. Exclude the wait to acquire a slot from its hold time. With HTTP/2 multiplexing, use the effective stream budget and other concurrency limits rather than assuming one call per socket.

Ask for active and pending counts, connection creation rate, reuse ratio, endpoint distribution and the reason connections close. An idle-timeout mismatch may cause repeated reconnects. A rollout may concentrate work on fewer endpoints. Increasing the pool can merely transfer the queue to the backend. The [latency chapter](../01-core-concepts/latency.md) shows how to test a proposed bottleneck at fixed offered load.

## 4. Practice with five equally slow requests

Run `python3 system-design/02-networking-fundamentals/timings.py`. This [separate exercise](timings.py) uses synthetic cumulative milestones for one fresh, direct HTTPS request over TCP, without redirects, proxies, retries or interim responses. The values resemble [curl timing fields](https://curl.se/docs/manpage.html) converted from seconds to milliseconds.

| Phase | Subtract these cumulative marks | What the interval includes |
| --- | --- | --- |
| Lookup | time_namelookup | Resolver work through name resolution |
| TCP | time_connect − time_namelookup | Connection establishment in this simplified path |
| TLS | time_appconnect − time_connect | Secure handshake interval |
| After TLS to first byte | time_starttransfer − time_appconnect | Request transfer, intermediate waits, server work and return transit |
| Remaining response | time_total − time_starttransfer | Delivery after the first byte through completion |

| Sample | Lookup | TCP | TLS | After TLS to first byte | Remaining response | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 8 | 20 | 27 | 57 | 20 | 132 |
| A | 188 | 20 | 27 | 57 | 20 | 312 |
| B | 8 | 200 | 27 | 57 | 20 | 312 |
| C | 8 | 20 | 207 | 57 | 20 | 312 |
| D | 8 | 20 | 27 | 237 | 20 | 312 |
| E | 8 | 20 | 27 | 57 | 200 | 312 |

All five regressions add 180 ms. For D, the cumulative first-byte time is 292 ms. Calling all 292 ms server execution would include lookup, connection setup, handshake and transit. In A the cumulative first-byte time is also 292 ms, but its entire regression occurred during lookup.

**What would you check next?**

- **A** — Compare resolver cache hits, lookup attempts, chosen addresses and cold versus warm clients.
- **B** — Group by zone and address family. Compare connection establishment with transport retransmissions and listener saturation.
- **C** — Compare resumed and full handshakes, negotiated protocol, certificate processing and termination CPU.
- **D** — Correlate gateway upstream queue time with application arrival, worker scheduling and downstream spans.
- **E** — Compare compressed bytes, streaming gaps, receiver consumption, flow control and actual goodput.

Do not apply the subtraction mechanically to reused connections, redirects or an HTTP/3 trace. A zero handshake measurement can mean reuse. A proxy connection can measure a different peer. A negative calculated phase means the measurement assumptions or event order require review.

## 5. Respond to protocol changes during the interview

**Would HTTP/2 solve the queue?** Multiple streams can share a TCP connection, reducing the need for separate connections. A peer can cap simultaneous streams. A missing TCP segment can delay delivery of later bytes for multiple streams on that connection. Compare active streams, pending stream acquisition, connection counts and loss before migrating.

**Would HTTP/3 solve it?** [HTTP/3](https://www.rfc-editor.org/rfc/rfc9114.html) uses QUIC over UDP. QUIC provides reliable streams and integrates TLS. Packet loss affecting one stream need not block delivery of unrelated stream data, although shared congestion control, flow limits and application dependencies still matter. If HTTP/3 terminates at the edge while the 310 ms wait is in the upstream pool, changing the client-facing protocol leaves the measured bottleneck in place.

**What does a 504 establish?** Under [HTTP semantics](https://www.rfc-editor.org/rfc/rfc9110.html#name-504-gateway-timeout), a gateway did not obtain a timely upstream response. Identify the gateway that generated the status and inspect its attempt history. The upstream may still have finished a mutation. Use the existing operation key before considering another attempt.

## 6. Give a recommendation the team can verify

Keep the optional widget isolated. On a staging cohort, change only the suspected connection lifetime mismatch and leave the offered workload, zone mix and backend capacity fixed. Compare queue p99, new handshakes per thousand calls, downstream utilization, useful checkout throughput and total time. If handshake churn falls while the queue persists, inspect stream limits and endpoint skew next. Roll back if backend saturation or checkout errors rise.

The final incident record should name the connection leg, the interval that expanded, the evidence tying it to a cause and the comparison after intervention. “Layer 4 issue” alone does not tell the next on-call engineer what to change.
