# HTTP, HTTPS and TLS across a mixed-protocol checkout

[Handbook](../README.md) · [← Forward and reverse proxies](proxies.md) · [Stream delivery exercise](stream_delivery.py) · [TCP versus UDP →](tcp-udp.md)

**Interviewer** — The vendor says HTTP/3 will eliminate checkout timeouts. Mobile clients already use HTTPS, the gateway terminates TLS, and the Java order API uses HTTP/1.1 upstream. Would you approve the migration?

> I would pilot HTTP/3 on the mobile-to-edge leg if traces show loss or connection setup delaying essential responses. I would treat the gateway’s upstream queue and the order API’s commit latency as separate work. A transport change cannot tell us whether a timed-out reservation committed. The release gate is a measurable improvement in customer-visible completion with unchanged correctness and a working fallback.

## 1. Establish the request contract before tuning transport

HTTP defines request and response semantics. HTTPS protects the HTTP exchange using an authenticated secure channel. HTTP/1.1, HTTP/2 and HTTP/3 carry comparable semantics with different framing and transport behavior. Changing versions does not redefine what a POST means. See [HTTP semantics, RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html).

| Checkout operation | Contract to defend | Retry and caching decision |
| --- | --- | --- |
| GET product representation | Safe read. Product description can tolerate limited staleness | Use explicit freshness and validators. Validate stock when reserving |
| POST reservation | Create a decision for one business intent | Bind a stable application key to buyer and payload. Reuse it on an uncertain outcome |
| PUT delivery preferences | Replace a named resource | A repeated identical request has the same intended effect. Use a version precondition to avoid overwriting another update |
| DELETE reservation | Remove or cancel a named reservation under the agreed lifecycle | A second call can return a different status while preserving the same final intent |
| GET order status | Return an authorized, current decision | Prevent shared reuse of private responses and define behavior during replica lag |

**Safe versus idempotent.** A safe method asks for a read-only effect. An idempotent method permits repeating the same request with the same intended effect as one execution. The responses need not match. A POST with deduplication is safe to retry only within the service’s documented scope, retention interval and payload rules. A general intermediary cannot infer that contract from the presence of a header.

### A conditional update that survives a lost response

A client reads delivery preferences with strong ETag `"v17"`. It sends a PUT with `If-Match: "v17"`. The update commits as version 18 but its reply is lost. A retry now finds a changed validator and may receive 412 Precondition Failed. Fetch the current state and reconcile the intended change. Do not erase the precondition and overwrite a later edit. The validator detects a state change. A separate operation record may be necessary to prove who made it.

For catalogue GETs, `If-None-Match` can yield 304 Not Modified so the client reuses a stored representation without downloading a new body. A 304 still costs a round trip. Use appropriate freshness for reusable descriptions and represent variants correctly with `Vary`. For sensitive order responses, consider `Cache-Control: no-store`. By contrast, `no-cache` permits storage but requires validation before reuse. See [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html).

## 2. Trace the two secure connections

```mermaid
flowchart LR
    M[Mobile client] -->|HTTP/3 over QUIC| E[Edge TLS endpoint]
    B[Browser fallback] -->|HTTP/2 over TLS and TCP| E
    E --> Q[Upstream pool]
    Q -->|HTTP/1.1 over TLS and TCP| J[Java order API]
    J --> D[(Order ledger)]
```

The edge decrypts and processes the HTTP request. It creates a new upstream exchange. The origin sees the edge as its transport peer. The public certificate authenticates the public service name to the buyer. The upstream needs its own authenticated connection and identity policy. Mutual TLS can authenticate a calling workload. The application still has to authorize the buyer’s operation.

### What happens during a typical TLS 1.3 handshake over TCP?

1. The client chooses a destination and establishes TCP. It sends a ClientHello with supported versions, key-sharing material and application protocol choices. Server Name Indication commonly identifies the requested service name.
2. The server chooses parameters and sends its key share. In a full certificate-based handshake, it supplies its certificate chain and proof that it controls the corresponding private key. The client validates the chain, service identity and validity under its configured trust policy.
3. The handshake authenticates its transcript through Finished messages. Both endpoints derive traffic keys. HTTP can then flow over the negotiated connection. Application-Layer Protocol Negotiation (ALPN) selects a protocol such as h2 for this connection.
4. Subsequent requests can reuse the established channel. A later connection may resume a session, subject to server and client policy. Reuse avoids a new handshake entirely. Resumption still establishes a new connection.

For protocol details, see [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html), [ALPN](https://www.rfc-editor.org/rfc/rfc7301.html) and [service identity verification](https://www.rfc-editor.org/rfc/rfc9525.html).

**Certificate rotation challenge.** A healthy pool of long-lived connections can conceal a broken certificate rollout. Check fresh handshakes with the actual client trust configuration on both legs, alongside reused connections. During a trust-root migration, establish overlap before changing the serving chain. Retire the old trust only after verifying all intended clients. Stagger reconnects to avoid overwhelming the edge and upstream pools together.

## 3. Price a cold connection

Assume an 80 ms client-to-edge round trip, a known destination, no packet loss, no early data, no retry challenge and an edge response ready after 20 ms of local work. Ignore payload transmission time and assume the client already knows whether HTTP/3 is available.

| Client connection | Setup before ordinary request | Approximate first byte |
| --- | --- | ---: |
| Fresh TCP plus full TLS 1.3 | One RTT for TCP and one for TLS | 80 + 80 + 80 + 20 = 260 ms |
| Fresh QUIC with integrated TLS 1.3 | One RTT in this example | 80 + 80 + 20 = 180 ms |
| Reused, immediately available connection | No new setup | 80 + 20 = 100 ms |

With 90% reuse on both paths, an 80 ms saving on the remaining 10% reduces the mean by 8 ms under these assumptions. That arithmetic cannot predict p99. Cold starts might cluster among the slowest users. Segment the results by mobile network, connection reuse, region and negotiated protocol.

**Do we send checkout in 0-RTT early data?** I would exclude reservation, capture and cancellation mutations. Early data can be replayed. A protocol optimization must not introduce an additional path for duplicate business effects. Restrict early data to reviewed replay-tolerant operations. A server unwilling to process early data can return 425 Too Early. An appropriate retry then waits for handshake completion and does not use early data. See [RFC 8470](https://www.rfc-editor.org/rfc/rfc8470.html).

## 4. Compare multiplexing and loss recovery

| Property | HTTP/1.1 | HTTP/2 | HTTP/3 |
| --- | --- | --- | --- |
| Typical secure transport | TLS over TCP | TLS over TCP | QUIC over UDP with integrated TLS 1.3 |
| Concurrent work | Commonly multiple connections, one outstanding exchange per connection without pipelining | Multiple framed streams on one connection | Multiple QUIC streams on one connection |
| Ordering constraint | Pipelined responses follow request order | A missing TCP byte can delay later bytes carrying other streams | Missing stream data normally delays that stream’s ordered delivery |
| Header representation | Text fields | HPACK | QPACK |
| Capacity questions | Pool size, reuse and socket churn | Stream limits, flow control and TCP loss | Stream limits, shared congestion, UDP reachability and endpoint CPU |

In HTTP/2, the receiver can parse only the ordered bytes TCP delivers. If a lost segment contains part of a large image, a later TCP segment carrying a complete price frame can be present at the receiver but unavailable to HTTP/2. In HTTP/3, QUIC tracks delivery within each stream. Receiving price bytes need not depend on receiving the missing image bytes. A packet can contain multiple streams, and connection-level congestion or header-compression dependencies can still couple them.

References for deeper study include [HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html), [HTTP/2](https://www.rfc-editor.org/rfc/rfc9113.html), [QUIC](https://www.rfc-editor.org/rfc/rfc9000.html) and [HTTP/3](https://www.rfc-editor.org/rfc/rfc9114.html).

### Run the stream experiment

Run `python3 system-design/02-networking-fundamentals/stream_delivery.py` from the repository root. The [offline model](stream_delivery.py) treats each chunk as one packet. Data is sent in the order image part 1, price, stock, image part 2. In the loss case the first image chunk is recovered at 140 ms instead of arriving at 20 ms. The other arrival times remain 30, 35 and 45 ms. The clock starts after setup.

| Scenario | Price usable | Stock usable | Image complete | All complete |
| --- | ---: | ---: | ---: | ---: |
| Healthy, either transport | 30 ms | 35 ms | 45 ms | 45 ms |
| Loss, ordered TCP connection | 140 ms | 140 ms | 140 ms | 140 ms |
| Loss, independent QUIC streams | 30 ms | 35 ms | 140 ms | 140 ms |

If the UI enables a purchase decision once price and stock are displayed, essential information becomes usable **105 ms earlier** in the QUIC loss scenario. If the frontend waits for every response before rendering, the gain is zero. The API still revalidates inventory at checkout. The example isolates ordering and makes no prediction about actual packet loss, recovery timing, rendering or congestion.

## 5. Decide whether the migration solves the incident

**Interviewer — The gateway waits 310 ms for an HTTP/1.1 connection upstream. Will HTTP/3 remove that delay?** The 310 ms occurs on the second leg. Measure queue wait, connection occupancy, active streams, destination skew and handler time there. Changing the mobile leg can bring work to the same queue sooner. Consider upstream HTTP/2 only after verifying support, capacity controls and failure isolation at both ends.

**What happens when a multiplexed connection closes during a deployment?** Many in-flight operations may lose responses together. Stop assigning new streams to a draining connection, establish replacement capacity gradually and respect protocol-specific shutdown signals. Distinguish operations known to be unprocessed from operations with unknown outcomes. For an ambiguous order, recover by the existing key using the [proxy timeline](proxies.md). Blindly retrying all streams risks both duplication and a load spike.

**Would you enable HTTP/3 for everyone?** Begin with comparable cohorts eligible for both protocols. Track negotiation attempts, successful use, fallback delay, fresh versus reused connections, p95 and p99 for essential data, checkout completion, bytes and CPU per successful transaction. Include clients that attempted HTTP/3 and fell back. Reporting only successful QUIC connections selects for favorable networks.

**Release decision.** Preserve HTTP/2 fallback, verify certificate rotation and simulate a network where QUIC is unavailable. Roll back the preference if fallback costs outweigh the improvement or error rates rise for a material cohort. Record the benefit separately for cold setup and loss isolation. A transport upgrade earns its place when the measured customer path improves.
