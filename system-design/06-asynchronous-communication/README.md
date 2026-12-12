# Publish/subscribe when the consumer crashes before acknowledgment

[Handbook](../README.md) · [← Content delivery networks](../05-caching-fundamentals/cdn.md) · [SQLite replay lab](pubsub_lab.py) · [Message queues](queues.md) · [Message brokers](brokers.md) · [CDC](cdc.md)

**Interviewer** — A return is approved. The dashboard must show it, audit must preserve the decision and the customer should receive one notification. The dashboard worker commits its database update, crashes and never acknowledges the message. Can we safely deliver it again?

> Yes, if the dashboard records its receipt and updates its view in one local transaction. A retry can find that receipt and acknowledge without applying the effect again. Audit needs a separate receipt for the same event. The notification crosses an external boundary, so I would ask what evidence the provider can return after a timeout before promising one delivery.

## 1. Draw the subscriptions before counting workers

Publish/subscribe lets a producer announce a fact once while interested consumers progress independently. For this design, choose a broker with durable subscriptions, at-least-once delivery and sufficient retention for the recovery window. A transient in-memory broadcast would lose events while a subscriber was disconnected.

```mermaid
flowchart LR
    O[Order service] --> D[(Decision and outbox)]
    D --> R[Relay]
    R --> T[Return state topic]
    T --> S[Dashboard subscription]
    T --> A[Audit subscription]
    T --> N[Notification subscription]
    S --> W1[Dashboard worker 1]
    S --> W2[Dashboard worker 2]
    A --> L[(Audit history)]
    N --> X[(Notification jobs)]
```

There are three independent delivery obligations. The two dashboard workers share one subscription and divide the work. If one crashes, another may receive the same event. Putting audit and dashboard workers on a single competing subscription would let one consume a message the other needed. Giving every dashboard instance its own subscription would multiply processing on each deployment. See [Google Cloud Pub/Sub delivery concepts](https://docs.cloud.google.com/pubsub/docs/pubsub-basics).

The same pattern can deliver a policy publication to a CDN invalidator, a search indexer and an audit trail. Keep policy changes on a separate topic when payload access, ownership and retention differ from return decisions. The [CDN rollout](../05-caching-fundamentals/cdn.md) still needs a freshness bound if an invalidation is delayed.

**Is this a command or an event?** “Return was approved” is a fact with multiple interested parties. “Issue refund for decision 42” has one designated owner responsible for completion. If a refund must complete before the product calls the process finished, persist that workflow explicitly and track its outcome. A published event alone proves no downstream completion.

## 2. Close the publisher’s failure window

If the service commits first and publishes second, a crash between them leaves an approval nobody hears about. Publishing first can announce an approval that later rolls back. Store the decision and an outbox row together. A relay publishes committed rows, waits for the broker’s required acceptance confirmation and records publication progress. A crash after acceptance but before recording progress can cause another publication. Reuse the original event identity across attempts. See the [transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html).

An example for a projection that needs only the current display state follows.

```json
{
  "event_id": "e42",
  "type": "return.state_changed",
  "schema_version": 1,
  "order_id": "order-1",
  "order_version": 42,
  "state": "approved"
}
```

Assume order IDs and event IDs are unique across this topic and exactly one state snapshot is emitted per order version. In a tenant-scoped system, include tenant identity in routing and persistence keys. A retry keeps the event ID. A new business change gets another one. The schema version selects a decoder. The order version establishes business order. Neither is a broker delivery attempt number.

Choose an order key when changes to one order must be serialized. Confirm what the broker actually orders, how a retry affects later deliveries and whether concurrent publishers can send v42 before v41. No broker can infer the intended business sequence from arrival times alone.

## 3. Put the acknowledgment on the correct side of commit

For a database-backed consumer, use a unique receipt key such as (logical subscription, event ID). In the same database transaction, claim the receipt and apply the local change only if the claim succeeds. Acknowledge after commit. Concurrent workers must rely on the database uniqueness rule, since both could pass a preliminary existence check.

| Failure point | Durable evidence | Recovery |
| --- | --- | --- |
| Before consumer commit | Neither receipt nor effect | Retry the transaction |
| After commit, before acknowledgment | Both receipt and effect | Recognize duplicate, then acknowledge |
| After acknowledgment, before commit in an unsafe design | Broker may consider delivery complete | Reconcile or replay from retained history |
| After external provider accepts a request, before the worker records success | Local state may still say pending | Query the provider or retry with the original effect identity |

Use a stable logical subscriber name across restarts. A receipt keyed by worker hostname loses its purpose when another machine handles the retry. Retain receipts for the longest supported redelivery and replay interval. If operators can replay older events, define a separate rebuild procedure or retain permanent business-level uniqueness where required.

**Can the broker’s exactly-once feature remove this work?** Ask which operations are inside its transaction. A broker may coordinate message progress with another broker write. An independent SQL commit or email provider generally sits outside that boundary. For notifications, atomically create a job with a unique business key, for example approval ID plus recipient plus channel. Let a dispatcher call the provider with a stable idempotency key. If the provider offers neither lookup nor deduplication, an ambiguous response requires a conscious choice between possible omission and possible duplication.

## 4. Replay the failure in SQLite

Run `python3 system-design/06-asynchronous-communication/pubsub_lab.py`. The [lab](pubsub_lab.py) uses a temporary SQLite file, real local transactions and simulated message deliveries. It closes and reopens the database between commit and redelivery. It does not start a broker or terminate a live process.

| Experiment | Verified outcome |
| --- | --- |
| Raise an exception after writing the receipt and summary | Both writes roll back |
| Retry approval e42, commit, lose acknowledgment and reopen | The dashboard recognizes the duplicate |
| Deliver e42 to audit | Audit accepts it because the subscription identity differs |
| Deliver draft e41 after approval e42 | Dashboard remains approved, audit contains both versions |
| Deliver e41 again to audit | No second audit record appears |

A dashboard stores the newest **complete snapshot** of the displayed fields. A conditional update can ignore an older version. Audit preserves every distinct decision and reconstructs order from the business version. A global receipt keyed only by event ID would silently suppress one consumer’s work.

**Change the event to a delta.** Suppose v41 adds two units and v42 removes one. Applying only v42 loses the earlier addition. For a projection requiring every delta, track the expected next sequence, hold later events durably and recover gaps from retained history or a trusted snapshot. If the subscription filters out some order changes, an ordinary order-version gap can be legitimate. Use a sequence defined over the events this consumer must process.

## 5. Size recovery per subscription

Assume 4,000 events/s, 1,000 bytes each and three subscriptions receiving every event. Producer payload is 4 MB/s. Successful deliveries total 12 MB/s before retries, protocol overhead and replication. A slow audit consumer should not dictate dashboard worker count, although both may compete for broker resources.

A dashboard outage of 15 minutes accumulates 3.6 million messages. At 6,000 successful applications/s with 4,000 new arrivals/s, net drain is 2,000/s. Recovery takes 1,800 seconds, or 30 minutes after restart. To clear the backlog in ten minutes requires 4,000 + 3,600,000 / 600 = **10,000 successful applications/s**. Validate that the database and the hottest ordering key can sustain that rate before adding workers.

For a five-second dashboard objective, waiting 30 minutes for normal throughput to return is unacceptable. Show a delayed indicator and route critical confirmations to an authoritative read path. Consider rebuilding from a consistent snapshot plus a stream checkpoint when replay is too slow. Do not skip historical audit events merely because the dashboard can reconstruct its latest state.

## 6. Operate retries and replay

- **Bound in-flight work.** Size delivery batches and concurrency to database capacity. If processing exceeds the acknowledgment deadline, another worker can start the same event. Extend the lease while making progress and limit total processing time.
- **Separate transient failures from invalid events.** Retry temporary dependencies with bounded backoff and jitter. Quarantine unsupported payloads with the original identity, schema, failure reason and attempt count. Assign an owner and a redrive procedure. For ordered deltas, resolve the gap before advancing dependent work.
- **Measure the right delay.** Track oldest unpublished outbox age, broker backlog age, receipt duplicates, sequence gaps and end-to-end commit-to-visible time by subscription. An empty broker backlog can hide a stalled publisher.
- **Rebuild without repeating side effects.** Populate a new dashboard projection under a separate consumer identity, compare source versions and switch readers after catch-up. Keep notification dispatch disabled for historical rebuilds. A new inbox identity makes every replay look new.

**Decision to defend.** Acknowledge the buyer after the business decision and outbox commit if the product promises approval at that point. Track refund settlement and notification separately. Test lost publisher confirmations, consumer crashes and out-of-order delivery before relying on a broker setting to protect a business outcome.
