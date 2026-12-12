# Message brokers when a confirmed refund command goes missing

[Handbook](../README.md) · [← Message queues](queues.md) · [Failure exercise](broker_lab.py) · [Change data capture →](cdc.md)

**Interviewer** — The refund service shows 10,000 publisher confirmations. Operations finds only 9,998 refund jobs at the provider. One engineer suspects broker data loss. Another recommends moving everything to Kafka. Where do you start?

> I would reconcile unique refund IDs across the job store, publisher attempts, routing outcomes, consumer receipts and provider settlements. A retry can produce two confirmations for one command. A confirmed publication can also be unroutable. Until we identify the first missing piece of evidence for each refund, the difference of two tells us little about the broker.

## 1. Establish what each acknowledgment proves

A message queue describes how work waits for a consumer. A broker is the service that accepts publications, applies routing rules, stores or forwards records, coordinates delivery and manages recovery. A single broker can expose several delivery models. Start with the obligation that must survive a failure.

```mermaid
sequenceDiagram
    participant J as Job store
    participant R as Outbox relay
    participant B as Broker
    participant W as Worker
    participant D as Worker database
    R->>J: Read pending refund command
    R->>B: Publish refund-42
    B-->>R: Routing outcome and publisher confirm
    R->>J: Record successful handoff
    B->>W: Deliver refund-42
    W->>D: Commit receipt and dispatch job
    W-->>B: Acknowledge delivery
```

The diagram shows one possible ordering. A consumer can process a message before the relay records the confirmation. No distributed transaction forces those two timelines to advance together.

| Evidence | What it establishes | What remains uncertain |
| --- | --- | --- |
| Approval and outbox commit | The producer owes a command | Whether the broker has it |
| Publisher confirmation | The broker met the configured acceptance condition | Whether the intended route exists or any consumer has run |
| Successful routing to the intended durable destination | A delivery path exists under the configured storage policy | When the worker will finish |
| Consumer database receipt | The local transaction committed | Whether a separate provider accepted payment instructions |
| Consumer acknowledgment | The broker can advance delivery state | Whether downstream settlement has completed |
| Provider settlement reference | An external outcome can be reconciled | Whether every internal projection has caught up |

For an incident, preserve a stable business ID, stable message ID for republication, unique attempt ID, intended route, relevant broker position or delivery metadata and timestamps. A trace ID alone may change when the relay restarts.

## 2. Walk through a concrete routing failure

Assume RabbitMQ with an AMQP 0-9-1 direct exchange named `returns`, an intended quorum queue named `refund.execute` and an exact binding for routing key `refund.requested`. A release accidentally publishes `refund.request`. The exchange exists but no binding matches. Assume no alternate exchange.

With publisher confirms enabled, RabbitMQ can positively confirm an unroutable publication. When the mandatory flag is set, it returns the unroutable message before the corresponding confirmation. A relay that marks success on the positive confirmation alone can permanently clear the only pending copy. See [RabbitMQ publisher confirms and consumer acknowledgments](https://www.rabbitmq.com/docs/confirms).

**How would you change the relay?**

1. Persist the business command before the first attempt. Use the same command ID when retrying it.
2. Register confirmation and return handlers before sending. Track channel generation and publish sequence for confirmations. Carry an attempt identifier in message properties to correlate a return with the outstanding send.
3. Process returns and confirmations in protocol order. A returned message remains a routing failure even after a positive confirmation. Keep it available for repair and alert on the route. A negative confirmation or lost connection also leaves work unresolved.
4. Record handoff only when the expected acceptance and routing conditions hold. Bound pending sends and recover unresolved records from durable storage after restart.
5. Test the topology independently. If an unintended queue matches, mandatory publishing can succeed while the intended worker receives nothing. Verify expected bindings and run a harmless end-to-end canary through the intended consumer.

**What if confirmation times out?** Two histories look identical to the publisher. The send may have failed before acceptance, or the command may be durable and only its confirmation was lost. Retry with stable identity. An attempt-specific ID is useful for diagnostics but makes a poor deduplication key.

## 3. Choose the failure model before the product

For a three-member [RabbitMQ quorum queue](https://www.rabbitmq.com/docs/quorum-queues), two members form a majority. With one member unavailable the remaining two can make progress after leadership recovery, subject to connectivity. With only one reachable member, do not plan on continued quorum writes. Place replicas across the failure domains the service is expected to survive. Three members in one zone cannot establish zone resilience.

**Would five members double throughput?** Five members require three votes and can tolerate two unavailable members while retaining a majority. They also incur replication traffic and coordination. A single busy queue still has a leader. Measure acknowledgment latency, disk performance and leader placement before deciding whether to partition work across independent queues.

| Requirement | Candidate design | Trade-off to defend |
| --- | --- | --- |
| One team executes each refund command | Replicated work queue with competing consumers | Track unresolved jobs outside the transient delivery lifecycle |
| Several services react independently to an approval | Topic or exchange with one durable subscription or queue per responsibility | Slow subscribers accumulate independent backlog |
| Rebuild a projection from historical events | Retained partitioned log with consumer positions | Retention must cover recovery, and partition keys constrain parallelism |
| Managed task delivery with minimal broker administration | Managed queue with visibility leases | Model lease expiry, redelivery, service quotas and operational tooling |

In a retained log such as [Apache Kafka](https://kafka.apache.org/41/getting-started/introduction/), reading a record does not remove it for other consumers. Within a conventional consumer group, partitions are assigned across members. A hot order key can concentrate traffic on one partition. If workers process offsets 50 and 51 concurrently and 51 finishes first, committing next position 52 can skip unfinished 50 on restart. Track the contiguous completed prefix or process that partition sequentially.

A log is useful for projection rebuilds only if the retained records contain enough history. Compaction that preserves the latest value per key can be suitable for recreating current state while losing intermediate decisions needed by audit. Keep a separate authoritative history where the business requires it.

## 4. Inject failure on both sides of the broker

Run `python3 system-design/06-asynchronous-communication/broker_lab.py`. The [model](broker_lab.py) follows one refund ID, injects one fault and then allows a healthy retry. A local effect means a committed dispatch record. No real broker, provider or network participates.

| Fault | Publish attempts | Consumer deliveries | Local effects |
| --- | ---: | ---: | ---: |
| Healthy | 1 | 1 | 1 |
| Failure before acceptance | 2 | 1 | 1 |
| Unroutable publication, then repaired binding | 2 | 1 | 1 |
| Acceptance followed by lost publisher confirmation | 2 | 2 | 1 |
| Consumer fails before local commit | 1 | 2 | 1 |
| Consumer commit followed by lost acknowledgment | 1 | 2 | 1 |

The two lost acknowledgments cause duplicates in different ways. A lost publisher confirmation creates two physical messages. A lost consumer acknowledgment can redeliver the original message. Deduplicating only messages marked as broker redeliveries misses the first case. In both cases the database should enforce uniqueness on the logical command within its processing scope.

The unsafe controls deliberately ignore a routing return or disable consumer deduplication. The first produces zero effects despite a positive confirmation. The other two produce two effects each. The [SQLite lab](pubsub_lab.py) exercises the local transaction boundary using real database commits. Neither model guarantees that an external provider applies an effect once. That requires a separate [refund reconciliation design](queues.md).

## 5. Size the handoff and storage

Suppose the outbox relay must publish 4,000 messages/s. With a mean confirmation latency of 25 ms, one synchronous send at a time caps an idealized channel near 40 messages/s. At the target rate, about 100 publications are awaiting confirmation on average. Use bounded asynchronous confirms and size the window against measured tail latency. If latency reaches 250 ms for a sustained interval, the same rate would require 1,000 outstanding publications. Unlimited buffering merely moves the incident into the relay process.

A two-hour consumer outage at 4,000 messages/s accumulates 28.8 million messages. At 1,500 bytes each that is 43.2 GB decimal of logical payload for one queue. Three full copies imply 129.6 GB of payload before indexes, segment overhead, recovery transfers and headroom. A separate queue per subscriber changes the storage budget. Measure actual per-node growth for the chosen broker and topology.

**What if the broker starts applying backpressure?** Slow the relay, preserve unresolved outbox entries and surface the oldest unpublished age. Keep enough producer storage to ride through the agreed outage. A tight retry loop during disk pressure amplifies the problem. After recovery, throttle replay to downstream capacity and monitor useful completions alongside confirmations.

## 6. Answer the original incident

Start with one row per intended refund ID for a fixed acceptance interval. Join the outbox and send attempts, consumer receipts and provider references. Allow for expected processing delay. Investigate each discrepancy according to the first missing boundary.

- **No accepted route.** Inspect returned messages, bindings and relay progress. Repair routing before controlled republication.
- **Accepted but no local receipt.** Inspect ready, unacknowledged, delayed and quarantined work. Check consumer routing and delivery age before sending another copy.
- **Local receipt but no provider reference.** Inspect dispatch and unknown outcomes. Reconcile with the provider before another attempt.
- **Multiple confirmations for one ID.** Count distinct commands and check which confirmations correspond to retries. Confirm the ledger contains only the permitted effect.

**Recommendation.** Keep a replicated command queue for refund execution when individual job recovery is the primary requirement. Add a retained event stream when independent consumers need replay beyond the queue lifecycle. Before changing products, demonstrate lost confirmations, broken bindings, leader failure and consumer restart under load. The acceptance criterion is that every approved obligation is settled or explicitly tracked for recovery.
