# WebSockets when the dashboard misses a delivery

[Handbook](../README.md) · [← REST vs GraphQL](rest-graphql.md) · [Webhooks →](webhooks.md) · [Resume exercise](resume.py)

**Interviewer** — The retailer’s delivery dashboard polls every five seconds. Operations wants updates within one second for 120,000 connected viewers. A gateway restart drops 40,000 connections while couriers are completing deliveries. Can you guarantee that every viewer sees the right state after reconnecting?

> I would promise convergence to the authoritative delivery state, with a measured freshness objective and an explicit recovery path. A WebSocket carries updates while it is alive. The application must decide what to replay after a disconnect, how to reject obsolete data and when to replace a stale view with a snapshot. I would keep the ledger and status API independently usable.

The [gateway exercise](api-gateway.md) showed how polling can amplify a backlog. Replacing polling with a persistent channel moves the cost into open connections, subscription routing, fan-out and recovery. The first question is whether the client needs every transition or just the current state.

## 1. Select the interaction model

| Requirement | Starting point | Decision that can change it |
| --- | --- | --- |
| Occasional status lookup by a mobile client | Conditional or bounded polling | Many mostly idle clients polling frequently create avoidable work |
| Browser needs only a stream of server updates | Server-sent events with an event cursor | Commands can stay on HTTP. Check the client’s reconnect and proxy behavior |
| Dispatchers change subscriptions, acknowledge batches and receive updates continuously | WebSocket with a versioned application protocol | Budget for per-session state, backpressure and reconnect recovery |
| External warehouse must receive a durable notification | [Webhook with a retrying sender](webhooks.md) | The receiver may be offline and has no interactive browser session |

For this case, dispatchers subscribe to different delivery groups while the page remains open. They send subscription changes and progress acknowledgments on the same channel. I would use WebSockets for that interaction. If the only requirement were a read-only list, I would benchmark server-sent events before accepting the operational cost of a custom bidirectional protocol.

## 2. Establish the connection and its limits

A typical secure HTTP/1.1 client establishes TLS, sends the WebSocket Upgrade handshake and expects a 101 response. The endpoints can negotiate an application subprotocol such as `delivery.v1`. Data messages may span frames. Treat a complete application message as the parsing boundary. Ping, Pong and Close are control frames. A Pong establishes responsiveness of the peer’s WebSocket implementation, not that the dashboard rendered event 44.

HTTP/2 and HTTP/3 use extended CONNECT where supported. Check the actual browser, edge and upstream protocol on each leg. An edge can terminate one transport and open another upstream. See [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455.html), [RFC 8441](https://www.rfc-editor.org/rfc/rfc8441.html) and [RFC 9220](https://www.rfc-editor.org/rfc/rfc9220.html).

Use an authenticated session over WSS. Validate the browser origin against the application’s permitted origins, authorize every subscription against current tenant and assignment data, and re-evaluate permissions on expiry or reassignment. A valid connection does not authorize every delivery ID. Scope resume tokens to the principal, stream and filter version. If the scope changes, start from a new authorized snapshot.

## 3. Design the delivery path

```mermaid
flowchart LR
    D[Delivery service] --> L[(Ledger and outbox)]
    L --> P[Publisher]
    P --> E[(Retained event stream)]
    E --> R[Subscription router]
    R --> G1[Gateway A]
    R --> G2[Gateway B]
    G1 --> V1[Dispatcher 1]
    G2 --> V2[Dispatcher 2]
    S[(Versioned status projection)] --> API[Snapshot API]
    E --> S
    API --> V1
    API --> V2
```

Each gateway owns its local sockets and send queues. The router needs to know **which gateways** have interested clients. If 200 viewers of one delivery share five gateways, send one copy to each interested gateway and fan out locally. A single competing-consumer group that sends the event to only one gateway will miss viewers on the other four unless another component redistributes the event.

Keep socket state disposable. Losing a process should discard connections, not the only copy of delivery history. Expire stale membership entries, clean up on disconnect and tolerate brief duplicate routing during ownership changes. Keep the authoritative ordering unit small enough to scale. A single delivery may have a strict version sequence without a global ordering across all deliveries.

## 4. Close the gap between replay and live events

Consider one authorized stream for delivery d42. The client has applied sequence 40. It reconnects to a different gateway. The status projection can return a consistent snapshot at sequence 43, and event 44 arrives while replay is in progress.

```json
{"type":"subscribe","stream":"delivery/d42","after":40,"session":2}
```

1. Establish a new session generation and retire the previous client callback. Authorize the subscription again.
2. Register a bounded live buffer and wait for confirmation that the subscription is active. Only then capture a high-water mark for the same stream. The snapshot and its version must describe one coherent state.
3. Fetch retained events after 40 through 43. Apply 41, 42 and 43 in order. If history has expired, install the state snapshot at 43 instead.
4. Drain buffered events. Discard a repeated 43, apply 44 and reject updates from the previous connection. If 45 arrives before 44, recover the missing interval or take a newer snapshot. Do not advance the saved cursor over the gap.
5. Switch from buffered to live processing under one serialized owner. Persist the applied state and cursor together. If the client stores only the cursor and loses its state, rebuild from a snapshot on restart.

**Why register before the snapshot?** Reading 43 and then subscribing leaves a window in which 44 can be published to nobody. A durable event log with an atomic subscription from a supplied offset can offer another solution. Merely issuing two asynchronous calls in the desired order is insufficient if the subscription becomes effective later.

**What if the projection lags?** If the snapshot is at 38 and the client already applied 40, refuse to regress. If the projection is at 43 but live routing begins at 50, the events between those points need retained replay or a newer snapshot. The client cannot detect a missing final event if no later update arrives. Compare a periodic authoritative watermark with the applied cursor, or refresh the state after a bounded silence. A transport heartbeat alone cannot discover that gap.

**A common design error.** A filtered tenant feed might legitimately skip global event numbers for other tenants. Requiring global sequence + 1 could cause an infinite resync loop. Use contiguous stream-local sequence numbers, opaque resume cursors or per-partition checkpoints. A snapshot restores current state. It cannot satisfy an audit requirement to reproduce every transition.

### Run the recovery exercise

Run `python3 system-design/03-api-fundamentals/resume.py` from the repository root. The [offline model](resume.py) accepts state updates for one contiguous stream, with a caller-supplied snapshot and a finite live buffer.

| Starting cursor | Condition | Result |
| ---: | --- | --- |
| 40 | Replay 41–43, buffered 43 and 44 | Discard duplicate 43 and finish at 44 |
| 40 | Replay starts at 42, snapshot at 43, buffered 44 | Restore snapshot and finish at 44 |
| 40 | Replay through 43, then buffered 45 | Reject incomplete handoff. Saved cursor stays 40 |
| 40 | Snapshot at 38 or buffer exceeds the bound | Request a fresh recovery attempt |
| 44 | Callback from the old session with sequence 46 | Ignore it, even though its number is higher |

The program models the application transition. It does not open sockets, synchronize a distributed subscription or demonstrate real failover. The live buffer is already captured when the function runs.

## 5. Size the fleet for reconnects and slow readers

Assume an even spread across three zones and a representative load test that permits 8,000 connected viewers per gateway. To survive one zone loss, two zones must each carry 60,000 viewers. Eight gateways per zone give 128,000 surviving slots. That leaves only 8,000 spare across both zones. With a 20% demand allowance, plan for 144,000 surviving slots, or nine gateways per zone. Validate memory, descriptors, event-loop delay, TLS setup and outbound bandwidth separately.

| Input | Calculation | Operational implication |
| --- | --- | --- |
| 120,000 sessions at 48 KiB each | About 5.49 GiB across the fleet | Include runtime, kernel and TLS overhead in measurements |
| 256 KiB send queue per session | Up to 29.3 GiB if all fill | A per-client cap still needs a fleet memory budget |
| 2,000 events/s, 15 viewers each, 600 bytes | 30,000 deliveries/s, 18 MB/s before overhead | A popular route can dominate one gateway |
| 40,000 clients reconnect over 20 seconds | 2,000 new sessions/s on average | Include authentication, resubscription and replay work |
| 50 retained updates per reconnect | 100,000 replay deliveries/s during recovery | Catch-up traffic can exceed live traffic by more than three times |

**What fails first?** If only 1,200 handshakes/s are safe, 40,000 reconnects need at least 33.3 seconds even before ordinary churn. Spread retries with randomized backoff and limit concurrent snapshot work. Choose heartbeat timing against the shortest idle timeout on the path. Synchronizing all clients on the same second creates periodic load spikes.

The [browser WebSocket API](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket) lacks automatic receive backpressure. Bound queued bytes and message age. Replace obsolete location points with the latest position. For delivery transitions, preserve a recoverable cursor and force a controlled resync when a client falls too far behind. Never silently drop a required event while reporting its cursor as applied.

## 6. Defend the launch decision

**How would you drain a gateway?** Stop new upgrades, retire connections in cohorts and verify that replacement capacity is warm. Watch successful resume rate, replay latency, snapshot fallback, old-session drops and time from committed event to rendered state. A low socket count on the retiring host proves only that clients left it.

**Would you guarantee a one-second update during zone loss?** I would define separate steady-state and recovery objectives. Measure commit-to-render delay for active clients and time to a current snapshot for reconnecting clients. Include disconnected viewers in the recovery denominator. If stakeholders require one-second continuity during a zone loss, test a second independent path and quantify its cost before making that promise.

**What would you test first?** Kill a staging gateway immediately after publishing event 44, expire the client’s replay history and delay the status projection. Compare each recovered view with the authoritative ledger. Require no cross-tenant updates, no terminal-state regression and bounded memory during the reconnect burst. Then follow the same event into the [warehouse webhook](webhooks.md).
