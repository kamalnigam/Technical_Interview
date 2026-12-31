# Design Kafka-style messaging when a customer moves between partitions

[Handbook](../README.md) · [← Rate limiter](rate-limiter.md) · [Problem index](README.md) · [Ordering exercise](partition_lab.py) · [Flight reservations →](flight-reservations.md)

**Interviewer** — We expanded a topic from 12 to 24 partitions. A customer's order cancellation reached the warehouse before the order creation. Both messages used the customer ID as their key. Did the broker break ordering?

**Candidate** — I would inspect the two partition IDs, offsets, routing versions and the order in which the application committed the changes. A key can map to a different partition after expansion. Each partition can preserve append order while the warehouse observes the wrong business order. Which consumers must see the sequence, and how long may an affected customer wait during a move?

This exercise designs a messaging platform with Kafka-style partitioned logs. The routing directory, sequencing service and handoff protocol are proposed application components.

## Minutes 0–5 · Define order at the point of use

Assume the business requires each customer's committed events to affect the warehouse in sequence. Customers are independent. Multiple services may propose commands, but one authoritative customer stream assigns increasing, gap-free sequence numbers to committed events. If the real ordering boundary is an order ID, narrow the key. A customer buying thousands of independent products otherwise becomes a single serial bottleneck.

| Boundary | Evidence | What remains uncertain |
| --- | --- | --- |
| Command accepted | Business mutation, customer sequence and outbox record committed together | Broker publication |
| Broker acknowledgment | Record accepted under the configured durability policy | Consumer application |
| Consumer offset committed | The consumer group has recorded a resume position | Whether an external side effect completed |
| Warehouse transaction | Domain effect and last applied customer sequence committed together | Delivery of a later external notification |

Agree to at-least-once transport and one ordered warehouse state transition per event. A warehouse that sends an external shipment request needs its own durable intent and reconciliation boundary. An offset alone cannot prove that a parcel was dispatched once.

## Minutes 5–10 · Prove expansion addresses the actual bottleneck

Assume 120,000 events/s averaging 1 KiB. Leaders ingest about 117 MiB/s. With three replicas, total stored payload grows by roughly 29 TiB/day across the cluster before compression, indexes and retention cleanup. Seven days of that workload require about 203 TiB. Measure real compression and skew before provisioning.

If each consumer can apply 8,000 events/s, 12 serial partition workers sustain 96,000/s. The backlog grows by 24,000/s. In ten minutes that is 14.4 million events. With 24 balanced workers the nominal capacity reaches 192,000/s, leaving 72,000/s for recovery. Clearing the backlog takes 200 seconds after distribution balances, assuming the sink can keep up.

A single customer generating 12,000 ordered events/s still overwhelms one 8,000/s worker. More partitions cannot parallelize an indivisible state transition. Batch adjacent events, improve the sink or revisit whether independent orders can progress separately. Check database write capacity before adding consumers.

## Minutes 10–16 · Explain exactly how the key moved

For an illustrative partitioner using a nonnegative hash of 17, the old route is 17 modulo 12, or partition 5. The new route is 17 modulo 24, or partition 17. Event 41 remains in partition 5 while event 42 lands in partition 17. The new consumer has no backlog and wins the race.

[Apache Kafka's operations guide](https://kafka.apache.org/41/operations/basic-kafka-operations/) documents the impact of adding partitions on existing keyed data. Inspect the actual producer configuration. Custom routing and explicit partition selection can behave differently.

```mermaid
flowchart LR
    C[Business commands] --> S[Customer sequence and outbox]
    S --> P[Authorized publishing service]
    D[Bucket routing directory] --> P
    P --> A[Old partition 5]
    P --> B[New partition 17]
    A --> I[Durable consumer inbox]
    B --> I
    I --> W[Ordered warehouse transactions]
    W --> X[Shipment outbox]
```

Choose a fixed set of logical buckets, for example 4,096, and hash customer IDs into those buckets. Map each bucket to a physical partition through a versioned directory. Adding partitions creates capacity. A separate, controlled operation moves selected buckets. This keeps existing customers stable until their handoff.

## Minutes 16–25 · Establish a safe steady state

| Record | Essential fields |
| --- | --- |
| Customer head | Customer ID, last committed sequence and current business revision |
| Event | Stable ID, customer ID, sequence, command ID, schema revision and payload |
| Route | Bucket, partition, generation, migration state and cutover position |
| Consumer inbox | Consumer group, customer, sequence, event ID and payload digest |
| Applied position | Consumer group, customer and last sequence committed with the domain update |

1. The authoritative writer serializes mutations per customer. Increment a transactional counter with the business update and outbox insert. A separately allocated database sequence can leave gaps after aborts. If gaps are permitted, provide explicit skip records or a different predecessor contract.
2. The publisher resolves the bucket mapping and writes to the selected partition. Restrict direct topic writes so a producer with stale metadata cannot silently choose a new partition. Use durable broker acknowledgments and producer idempotence for supported retries. Preserve business event IDs across publisher restart.
3. A consumer persists each record in a durable inbox before advancing the broker checkpoint. Commit only through the contiguous prefix of durably recorded offsets for that partition. A crash between inbox commit and checkpoint causes a replay. A unique identity absorbs it.
4. A warehouse worker serializes on the customer head. If the incoming sequence is exactly the next expected value, apply the effect and advance the head atomically. Hold future events in the inbox. Verify duplicate identity and digest before ignoring a replay. Escalate conflicting payloads under the same sequence.
5. Drain the contiguous pending sequence after every successful application. A stalled customer should not prevent unrelated customers on the same partition from progressing. Bound inbox growth and alert on the oldest unresolved gap.

The inbox lets the broker consumer advance while a business event is waiting for its predecessor. It adds storage, latency and a second progress metric. Monitor both broker lag and the age of unapplied inbox records. [Kafka's design documentation](https://kafka.apache.org/41/design/design/) explains the importance of coordinating offsets with output state.

## Minutes 25–33 · Move one bucket under traffic

**Interviewer** — Can we move the bucket without pausing all 12 partitions?

**Candidate** — Yes. I would pause publication for that bucket while continuing to accept commands into its ordered outbox. The migration needs a precise boundary and a way to fence the prior publisher. A routing cache timeout alone cannot establish either.

1. Record a move ID, old generation and cutover position in the bucket's ordered outbox. Commands after that position stay queued for the new route. Coordinate the boundary with outbox insertion so no earlier transaction can appear behind it.
2. Drain the old prefix. Resolve uncertain publication attempts using stable event IDs. Fence old publishing authority at the component enforcing writes. One implementation uses a controlled publishing gateway that rejects obsolete generations and drains outstanding sends before closing the old route.
3. Append an end marker to the old partition for that bucket after its preceding writes have been acknowledged. Record the marker offset durably. Consumers must process the marker according to their own group progress.
4. Activate the new route with a conditional directory update. Publish the queued suffix. The new partition can become readable before a slow consumer reaches the old marker. Our sequence-aware sink buffers those records. For a legacy consumer requiring ordered delivery before application, gate the new stream until that group's old prefix has been processed, or keep it on the old route.
5. Retain the move record and old log long enough for supported replay. After new writes, rollback requires another ordered move. A directory reversal alone leaves a second split history.

A marker for one bucket does not close the entire partition. Other buckets continue appending. Offsets from different partitions are incomparable. Use them as local progress indicators and use customer sequences for business order.

## Minutes 33–39 · Crash after processing the cancellation

The warehouse has applied through sequence 40. It receives 42 first and persists it. A rebalance occurs after the inbox commit and before the offset commit. The next consumer receives 42 again. When 41 arrives, the worker applies creation and cancellation in order. A duplicate 41 cannot recreate the shipment.

If 41 never arrives, query the retained outbox or archive by customer and sequence. Restore the original event and verify its digest. If the predecessor is unrecoverable, quarantine the affected stream and reconcile with the business authority. Silently skipping it to make the lag dashboard green could ship a cancelled order.

An additional business question matters here. If both events are already present, should the warehouse ever release a shipment for 41? Ordered transitions alone do not guarantee that outcome. Model dispatch as a separate decision that rechecks current order state and any required cancellation window before contacting the carrier.

## Minutes 39–45 · Test the handoff

Run `python3 partition_lab.py`. It interleaves two ordered partitions, injects duplicate deliveries and restarts the consumer from durable state. Compare arrival order with the final effect history. Then withhold one event and submit a conflicting replay.

In staging, expand a topic with active producers, delay the old partition and restart the publisher after the marker is written. Verify the route generation, consumer inbox, customer heads and actual warehouse effects. Rehearse with a second consumer group offline during the move. Track gap age, replay conflicts, outbox growth and migration duration.

**Closing recommendation** — Keep customer sequencing stable across topology changes. Move a bounded number of logical buckets at a time and prove that every affected consumer can handle the overlap before expanding the rollout.

Further practice · [Message brokers](../06-asynchronous-communication/brokers.md) · [Kafka interview guide](../../Kafka.md)
