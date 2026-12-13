# Event-driven architecture when settlement arrives before approval

[Handbook](../README.md) · [← Serverless architecture](serverless.md) · [Event replay lab](event_lab.py) · [Peer-to-peer architecture →](peer-to-peer.md)

**Interviewer** — Support sees a refund settled for 1,500 cents before it sees the original reservation for 2,000. Finance receives the settlement twice. Marketing wants to replay last month’s events after fixing a dashboard bug. Can all three teams use the same stream?

> They can share the facts if they agree on their meaning, identity and retention. They need different processing rules. Support wants a trustworthy current view. Finance must account for every movement exactly once in its ledger. Rebuilding a view must never send a historical customer notification. I would make those distinctions explicit before choosing a broker.

## 1. Choose what the event means

The returns service owns the refundable balance. The payments service supplies verified provider outcomes. For this exercise, a single refund ledger accepts those outcomes and emits an ordered sequence of **committed balance changes**. Other consumers can receive them in different orders. Separate producers cannot invent a common sequence by comparing their clocks.

| Interaction | Example | Consequence for the receiver |
| --- | --- | --- |
| Command | Settle refund R1 for 1,500 cents | One designated owner must accept or reject the requested action |
| Event notification | Refund R1 changed | A lookup may be needed and could return a later state |
| Event carrying current state | R1 at version 3 has 1,500 paid and zero held | A current-state view can replace an older complete snapshot |
| Event carrying a delta | Release 500 cents from the reservation | The projection needs the prior state and must apply the movement once |

The notification contract is small but can couple consumers to the source’s availability. A state-carrying contract permits local queries and creates additional copies that require schema and retention controls. A delta supports reconstruction only with a complete baseline and history. Compare [Martin Fowler’s discussion of event-driven patterns](https://martinfowler.com/articles/201701-event-driven.html).

**Are we event sourcing?** Only if the event history is the authoritative record from which domain state is derived. A service can persist ordinary relational state and publish integration events from an outbox. A downstream projection can replay those events without changing the upstream persistence model. Likewise, separating a read model from commands does not require every service to adopt event sourcing.

## 2. Draw the transaction and replay boundaries

```mermaid
flowchart LR
    P[Verified provider result] --> L[Refund ledger]
    L --> T[(Balance and outbox)]
    T --> R[Relay]
    R --> E[Committed refund events]
    E --> A[Finance consumer]
    E --> B[Support projection]
    E --> C[Notification planner]
    C --> J[(Unique notification jobs)]
    E --> D[Isolated rebuild]
    D --> V[Compare and switch reads]
```

The ledger verifies that the proposed transition is legal and records the balance and outbox event in one local transaction. The relay can publish twice if it loses the broker response. Each logical subscriber owns independent progress. For a durable implementation, see [the SQLite inbox and outbox exercise](../06-asynchronous-communication/README.md) and [broker acknowledgment failures](../06-asynchronous-communication/brokers.md).

An illustrative CloudEvents-style envelope for the final movement follows.

```json
{
  "specversion": "1.0",
  "id": "e3",
  "source": "/returns/ledger",
  "type": "com.example.refund.settled.v1",
  "subject": "refund/R1",
  "datacontenttype": "application/json",
  "data": {
    "refund_id": "R1",
    "sequence": 3,
    "amount_minor": 1500,
    "currency": "USD"
  }
}
```

Use the source and event ID to recognize a retransmission. The sequence orders changes for this refund. The event type version tells consumers which payload meaning to expect. The refund ID links the business operation across services. A [trace ID](../07-distributed-systems-and-microservices/tracing.md) helps investigate latency but need not survive a replay. The [CloudEvents specification](https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md) describes the common context fields. The business sequence is an application contract.

## 3. Resolve the apparent contradiction

Assume this order has one refund and 3,000 eligible cents. Available, held and paid must remain nonnegative and sum to 3,000. A final inspection releases part of the reservation before the provider settles the remaining amount.

| Ledger position | Fact | Available | Held | Paid |
| ---: | --- | ---: | ---: | ---: |
| 0 | Initial balance | 3,000 | 0 | 0 |
| 1 | Reserve 2,000 | 1,000 | 2,000 | 0 |
| 2 | Release 500 | 1,500 | 1,500 | 0 |
| 3 | Settle 1,500 | 1,500 | 0 | 1,500 |

Suppose the consumer receives positions **3, 1, 3, 2**. Store 3 in a pending buffer. Apply 1, but leave the applied position at 1 because 2 is missing. Recognize the repeated 3 by its identity. Once 2 arrives, apply 2 and then 3. Advancing the applied position to the largest sequence ever seen would silently discard the reservation and release.

**Can we acknowledge 3 while waiting for 2?** Yes, if a durable inbox has taken responsibility for the bytes and a recovery worker will resume pending work. Distinguish the broker delivery checkpoint from the per-refund applied sequence. An in-memory buffer followed by acknowledgment loses the event on process failure. Blocking the whole broker partition on R1 may also delay thousands of unrelated refunds. Bound pending bytes and gap age, recover missing records and quarantine unresolved streams with an owner.

This rule assumes consecutive positions for the exact stream being consumed. A subscription filtered to settlements alone legitimately skips reservations. Give it a contract that does not depend on seeing those intermediate positions. If multiple refunds share an order balance, use the authoritative order-level sequence for the shared balance or consume complete order snapshots. Independent refund sequences cannot establish order-wide serialization.

## 4. Test the design against all arrival orders

Run `python3 system-design/08-architectural-patterns/event_lab.py`. Three distinct events and a second identical delivery of the settlement produce 4! / 2! = 12 distinct orderings. The [exercise](event_lab.py) checks every one.

- All orderings reach 1,500 available, zero held and 1,500 paid, with one logical notification intent.
- With position 2 absent, the view stops at position 1 and retains position 3 for later.
- Supplying the missing release in rebuild mode completes the projection without scheduling a historical notification.
- Reusing an event identity with different content or assigning two identities to one sequence raises a conflict.

The exercise uses one in-memory stream and a set of notification intents. It does not establish crash durability or exactly-once email delivery. In production, persist the receipt, pending state, projection update and applicable notification intent under appropriate local transactions. Serialize concurrent updates to one projection. A separate dispatcher needs a stable effect identity and a policy for ambiguous provider responses.

## 5. Decide when to orchestrate

Keep independent reactions such as support indexing and analytics in separate subscriptions. For a mandatory sequence such as inspection, reservation, provider submission and settlement, assign a workflow owner. Persist deadlines and expected outcomes. If the provider times out, a timer may request reconciliation. It must not manufacture a decline that releases money already paid. The [microservices exercise](microservices.md) tests that distinction.

**Who handles a schema change?** An additive optional display field can be introduced after testing old readers. Changing the meaning of amount from cumulative paid to incremental payment is a different contract even if the JSON type stays integer. Publish a new event type or version, compare both projections and retire the old path after the replay horizon. During overlap, prevent both versions from independently triggering the same customer action.

## 6. Price a replay and plan the cutover

At 2,000 events/s and 1,000 bytes per event, seven days produce 1,209,600,000 events, about 1.21 TB decimal before replication and indexes. A new consumer applying 10,000 events/s while 2,000/s keep arriving drains the initial backlog at 8,000/s. Catch-up takes 151,200 seconds, or 42 hours.

That estimate assumes the first required event survives until the reader reaches it. A seven-day retention setting leaves little margin when starting exactly seven days back. Verify retention per partition and use a validated snapshot or archive if necessary. Rehearse the slowest partition. Aggregate throughput can hide a single stalled merchant.

Build a separate projection generation, disable outward effects, compare balances at a common checkpoint and switch reads only after freshness and reconciliation checks pass. Retain the prior view during the rollback window. Track oldest unapplied fact, gap age, duplicate rate, conflicting IDs, outbox lag and unresolved business outcomes. A broker reporting zero lag may only mean the inbox has accepted all deliveries.

**Decision.** Publish committed facts for independent consumers, keep one explicit owner for mandatory transitions and prove that replay reconstructs the intended state without repeating external actions. The decisive interview question is what the system can still prove after a duplicate, a gap and a restart.
