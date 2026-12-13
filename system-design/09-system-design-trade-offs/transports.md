# Long polling vs WebSockets for a refund status screen

[Handbook](../README.md) · [← Concurrency vs parallelism](concurrency.md) · [Transport exercise](transport_lab.py) · [Batch vs stream processing →](processing.md)

**Interviewer** — One hundred thousand buyers wait for refunds. Most receive two or three status changes in two minutes. Support agents also watch a shared queue and send frequent updates. Would you standardize both clients on WebSockets?

> I would measure the two workloads separately. Buyers need infrequent, one-way updates and a reliable way to resume. Long polling is a reasonable starting point if the HTTP tier can sustain the open requests and renewal traffic. Agents who send commands and receive frequent shared updates may justify a persistent bidirectional channel. I would share the status contract, authorization and recovery model across both transports.

## 1. Explain what stays open

With ordinary polling a client asks at a fixed interval whether anything changed. With long polling the server holds a request until an eligible event arrives or the hold deadline expires. The client processes the response and opens another request. With WebSockets the client establishes a channel over which both parties can send messages while the connection is usable.

| Concern | Long polling | WebSockets |
| --- | --- | --- |
| Idle client | Usually one outstanding HTTP request | One established logical channel |
| Event while connected | Complete the held response, then renew | Send a frame without renewing the request |
| Client command | Separate HTTP request | Same channel or a separate HTTP command |
| Intermediaries | Align request timeouts and proxy behavior | Verify channel support, idle handling and draining |
| Recovery | Issue a request with the last applied cursor | Reconnect, authenticate, subscribe and resume |
| Main operational pressure | Waiting requests and periodic completion bursts | Per-connection state, fan-out, backpressure and reconnects |

A new HTTP request need not create a new TCP connection or TLS session. Conversely, one WebSocket connection does not remove application authentication, message processing or network keepalives. Measure logical requests, open streams and physical sockets independently. See [RFC 6202 on HTTP long polling](https://www.rfc-editor.org/rfc/rfc6202.html) and [RFC 6455 on WebSockets](https://www.rfc-editor.org/rfc/rfc6455.html).

**Does a 25-second long poll delay a refund by 25 seconds?** An event arriving during the hold can complete the response immediately. The 25 seconds primarily determines how often an idle request is renewed. The vulnerable interval is between response completion and the next registered wait. A replayable cursor turns that interval into delay instead of a lost update.

## 2. Compare a quiet buyer with a busy agent

Assume a 25-second hold and a 100 ms gap before renewal. For 100,000 idle clients with staggered starts, renewal demand approaches 100,000 / 25.1 ≈ 3,984 requests/s. At an illustrative 1.5 KB of request and response overhead per empty cycle, that is about 5.98 MB/s before additional transport costs. Measure actual headers and compression before pricing it.

With one update per second per client, responses can complete around 100,000 times/s if updates are staggered and the next poll is ready. That is a different gateway workload. A WebSocket path still needs to deliver 100,000 application messages/s unless it batches or suppresses redundant states. Compare CPU per delivered update and bytes per useful state change.

A channel sending an application heartbeat every 30 seconds adds about 3,333 outbound heartbeats/s for the same population, plus responses if required. This interval is an example. Choose it against the actual intermediary idle limits and failure-detection objective. Long polling and WebSockets both require capacity for idle clients. At 32 KiB of retained application state per client, 100,000 clients require about 3.05 GiB before kernel buffers, TLS state and queued payloads.

## 3. Run a two-minute delivery trace

Run `python3 system-design/09-system-design-trade-offs/transport_lab.py`. The [model](transport_lab.py) starts with a long poll open at time zero. A response includes all pending events through its completion time. If an event arrives exactly at the deadline, the timeout wins and the next poll retrieves the event. Events remain available during the renewal gap.

| Event schedule for one client | Empty responses | Data responses | Events delivered | Maximum extra wait for renewal |
| --- | ---: | ---: | ---: | ---: |
| No updates | 4 | 0 | 0 | 0 ms |
| Events at 25.05, 70 and 110 seconds | 3 | 3 | 3 | 50 ms |
| One event per second from 1 through 119 | 0 | 119 | 119 | 0 ms |
| 100 events spaced 10 ms apart starting at second 1 | 4 | 11 | 100 | 90 ms |

The first quiet update arrives 50 ms after the request times out. It waits another 50 ms until renewal. A separate assertion checks an update exactly at second 25 and finds a full 100 ms wait. During the burst, queued events share responses. Counting responses would understate the number of delivered changes.

For comparison, an already-open WebSocket has zero **poll-renewal** delay by construction. Both transports still pay for upstream processing, network transfer, scheduling and client rendering. The exercise models the additional long-poll gap and a connection recovery queue. It does not benchmark a socket library or simulate bandwidth limits.

**What would reverse the choice?** Suppose a 150 ms visible-update target leaves only 60 ms after the measured upstream and rendering budget. The 90 ms burst gap alone breaks that budget in this trace. Test a continuous stream or reduce renewal delay. A one-way browser experience can also use server-sent events. The agent’s frequent bidirectional traffic is a stronger reason to select WebSockets.

## 4. Close the registration race

A naive handler reads the latest state, sees no change, then registers a waiter. An update committed between the read and registration can sleep unnoticed until timeout. An edge-triggered notification without a durable read path can lose it altogether.

1. Authenticate the caller and bind the opaque cursor to the authorized order or subscription scope.
2. Register interest before the final durable read, or use a store that can atomically read and wait after a position. Buffer wake-ups during registration.
3. Fetch changes strictly after the last applied cursor. Return immediately if any are available. Otherwise wait with a bounded deadline and recheck on wake-up.
4. On the client, apply a response before persisting the new cursor. Ignore known duplicates. If the cursor is outside retention, obtain a current snapshot and a compatible resume position.
5. Remove the waiter on completion or cancellation. Guard against a delayed older response overwriting the state of a newer subscription.

The durable state resolves races even when a timeout response and an update cross in flight. The [WebSocket recovery chapter](../03-api-fundamentals/websockets.md) demonstrates the equivalent handoff between replay and live delivery. A wire-level acknowledgment cannot show that the user interface applied the update.

For the buyer’s current status, a newer complete snapshot can supersede intermediate states. For an agent’s audit history, preserve the required sequence or provide an explicit recovery query. Bound per-client buffers. Coalesce replaceable status updates, but disconnect and require replay for a slow consumer that must see every transition.

## 5. Rehearse the reconnect wave

A deployment interrupts 60,000 clients. The recovery path can authenticate and restore 2,000 sessions/s after reserving normal traffic. Even perfectly scheduled attempts require at least 30 seconds. The exercise assigns each client one initial attempt in a uniformly selected one-second bucket and queues excess work. It uses seed 17 and Python 3.9.6.

| Initial retry window | Busiest second | Peak queued after service | Waiting at window end |
| --- | ---: | ---: | ---: |
| One second | 60,000 | 58,000 | 58,000 |
| 30 seconds | 2,094 | 207 | 0 |
| 60 seconds | 1,092 | 0 | 0 |

The 30-second run uses the entire nominal capacity. Different arrival patterns can leave work after the window. The 60-second policy avoids queuing in this run but deliberately delays some buyers by nearly a minute. If the recovery objective is 15 seconds, randomization cannot solve the deficit. Reduce simultaneous disconnections or provide at least 4,000 successful restores/s before headroom.

The model admits excess work into an ideal queue. A production gateway may reject it or cause timeouts and repeat attempts. Stagger drains, apply randomized backoff, honor retry guidance and measure the cost of replay after authentication. If a recovered connection requests 100 messages, 2,000 successful restores/s can trigger 200,000 replayed messages/s. Protect the event store separately.

## 6. Defend the rollout

Keep one recovery contract and measure both client cohorts. For buyers, check long-poll renewal rate, open request limits, empty responses, canceled waiters and update-to-render p99. For agents, inspect active channels, messages per recipient, send-buffer age, dropped subscribers and time to restore subscriptions. Carry commands through an idempotent application path regardless of transport.

Test a proxy timeout shorter than the configured hold, a synchronized deployment, a mobile client returning after retention expires and an agent who stops reading. Include a client whose permissions change while connected. Reauthorize access and stop sending updates when access is revoked.

**Decision.** Begin with long polling for sparse buyer updates if the gateway and freshness tests pass. Use WebSockets for high-frequency agent interaction where the continuous channel earns its operational cost. Revisit the split when measured client mix, reconnect time or maintenance cost makes one shared delivery mechanism preferable.
