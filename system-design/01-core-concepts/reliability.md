# Reliability after checkout says “confirmed”

[Handbook](../README.md) · [← Availability](availability.md) · [Single points of failure →](spof.md) · [Reconciliation lab](reconciliation.py)

**Interviewer** — Checkout met its one-second objective. At midnight the warehouse reports missing orders. The event broker shows no consumer lag. Would you close the incident?

> I would keep it open. The broker can tell me about records it received. It cannot count confirmations the publisher skipped. I would start with the committed order ledger, identify which orders should have produced a warehouse allocation, and compare them with durable warehouse effects. Before replaying anything, I need to distinguish a missing allocation from a missing acknowledgment.

This exercise follows the [uncertain commit case](../04-database-fundamentals/acid.md). All timings and volumes are hypothetical. A reservation becomes eligible for fulfillment once payment is authorized and the order is released. Sold-out responses and unpaid reservations are outside this particular cohort.

## 1. Define the failure in terms a customer would recognize

The earlier availability objective measures whether a buyer receives a decision within one second. This review asks whether a promise made at checkout remains true through handoff. A buyer can get a fast confirmation and still receive nothing, or receive two shipments.

Write down three separate tests.

| Test | Proposed contract | Evidence |
| --- | --- | --- |
| Timeliness | At least 99.95% of released orders receive a first durable allocation within 120 seconds over 30 days | Release and allocation commit times |
| Safety | At most one effective allocation per release line and version | Warehouse ledger, including adjustments and reversals |
| Recovery | Every unresolved release has an owner and a recorded disposition | Reconciliation history, age of oldest discrepancy and resolution record |

Assume one line per order and no cancellations for the worked example. In production, define the key as order, line and release version. A legitimate split shipment needs an explicit allocation identity and a quantity constraint. A cancellation requires its own terminal state. Deleting a late order from the denominator because it was later cancelled would hide a failure.

**Why separate safety from time?** A duplicate can appear three days after a timely allocation during a replay. Report it immediately as a correctness incident. A passing timeliness figure cannot authorize a second shipment. The [Google SRE workbook on SLOs](https://sre.google/workbook/implementing-slos/) explains how to choose indicators around user journeys.

## 2. Locate the first missing transition

```mermaid
flowchart LR
    R[(Release ledger and outbox)] --> P[Publisher]
    P --> B[Broker]
    B --> W[Warehouse consumer]
    W --> L[(Allocation ledger)]
    R -.-> J[Reconciler]
    L -.-> J
    J --> E[Exception queue]
```

The release and its outbox record share a transaction. The publisher can repeat a send if it crashes after the broker accepts it. The consumer can likewise crash after committing a warehouse effect but before acknowledging the message. A transport-level success at either boundary tells us little about the other.

| Observation for one release | Plausible explanation | Safe next action |
| --- | --- | --- |
| Release exists, outbox evidence absent | A legacy writer bypassed the transaction, or published rows were already purged | Check retention and archive evidence before reconstructing intent |
| Pending outbox record, no broker evidence | Publisher stalled or delivery outcome uncertain | Retry the same event identity through the normal delivery path |
| Broker record, no allocation | Processing failed, was skipped or is still running | Inspect consumer disposition and dead letters. Recheck the destination before replay |
| Allocation exists, consumer acknowledgment absent | Consumer died after commit | Return the recorded effect on redelivery |
| Two allocation IDs for one release | Deduplication used a message ID that changed during replay | Fence further dispatch for that release and reconcile physical picking before reversing anything |

**Design decision.** At the warehouse, enforce uniqueness on the business operation key. In one transaction, claim it, validate the payload, record the allocation and persist the outcome. On conflict, compare the requested quantity and product with the saved decision. Return the prior result only for equivalent input. If an external warehouse API owns the effect, a local inbox cannot make its call atomic. Require a provider reference and queryable outcome, or route uncertainty to manual resolution. See [saga coordination](../../microservices/07-Saga.md).

## 3. Score a cohort without inventing missing orders

Suppose the release ledger is complete through second 210 but the warehouse export is complete only through second 180. Use **180** as the comparison watermark. A release at second 100 still has 40 seconds left at that cutoff. Calling it missing would confuse slow reporting with failed fulfillment.

Use the producer’s committed event time with documented clock uncertainty. In a partitioned stream, take a defensible completeness boundary across relevant partitions. The maximum timestamp observed on a fast partition cannot prove that a quiet partition is complete. If a source stalls, surface stale measurement separately and retain unresolved work. Compare both sides against a consistent cutoff before starting automated repairs.

| Order | Released | Durable observations | At second 180 |
| --- | ---: | --- | --- |
| A | 0 | Same effect observed twice at 40 | Timely, one effect |
| B | 0 | First at 121 | Late |
| C | 0 | First at 200 | Missing at this cutoff |
| D | 0 | Distinct effects at 120 and 150 | Timely first effect, duplicate incident |
| E | 100 | None | Pending |

Run `python3 system-design/01-core-concepts/reconciliation.py` from the repository root. The [model](reconciliation.py) scores two snapshots. At 180, two of four mature releases are timely. At 240, C is late, E is missing and two of five are timely. Recovery changes C’s disposition without erasing its missed deadline. The model retains all effect IDs in memory for teaching. Production reconciliation needs durable checkpoints, bounded scans and an explicit policy for late corrections.

**Interviewer — Can you sample instead?** Sampling traces is useful for diagnosing latency. For identifying every order that needs repair, partition the complete ledger by release time and stable key, compare counts and quantities, then perform a key-level difference. Equal counts can hide one duplicate and one omission. Revisit recently closed ranges for late effects and audit older ranges beyond the maximum replay horizon.

## 4. Size the repair without triggering a second incident

Assume 600 releases/s and an eight-minute publisher pause. The backlog is 288,000 releases. The destination supports 900 successful allocations/s at the tested mix. Live traffic consumes 600/s. With every remaining slot used for repair, the best possible drain time is 288,000 / 300 = **960 seconds**.

The operations lead wants recovery in 15 minutes. That requires 320 repairs/s, or 920 total/s before overhead. The current system cannot meet that deadline. At a conservative cap of 200 repairs/s, recovery takes 24 minutes and leaves 100/s spare. Ask whether a competing campaign can be delayed or whether measured capacity can be increased. More consumer threads alone can raise database contention and lower useful throughput.

If 10% of repair attempts require one additional call, 200 successful repairs/s now consume 220 calls/s, assuming one retry succeeds and equal cost per attempt. Track attempts and unique outcomes separately. The [AWS queue backlog discussion](https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/) explores why spare throughput matters.

**Choose scheduling deliberately.** Strict FIFO spreads the incident to fresh orders. Strict priority for live traffic can starve older buyers. Reserve a repair share, order work within a release by version, and slow repair when live p99 or database lock wait rises. If an older event would reopen a cancelled order, compare it with the current state and record a superseded disposition instead.

## 5. Make the release decision falsifiable

1. **Establish the cohort.** Preserve the release range, export checkpoints and affected versions. Stop the faulty rollout. Keep evidence for orders that appear healthy as a control.
2. **Run a read-only comparison.** Separate missing effects, duplicate effects, unknown provider outcomes and late completions. Give each group a different remediation.
3. **Canary the repair.** Replay a small, representative set with original business keys. Include a record already allocated, an expired order and a duplicate event. Require zero new duplicate effects. Compare live latency and repair yield against unaffected traffic.
4. **Increase the rate in steps.** Pause if the destination cannot confirm effects, the duplicate count increases or fresh order deadlines deteriorate. Stopping replay prevents new work. It cannot undo a physical shipment.
5. **Close with evidence.** Reconcile the original cohort again after the watermark passes the repair window. Obtain explicit dispositions for remaining exceptions, preserve the missed SLO record and assign corrective work.

### Final interview challenge

**Why did staging miss this?** A test that stops when the API returns 200 misses the handoff. Add deterministic crash points between publish and acknowledgment, and between warehouse commit and offset checkpoint. Re-run each scenario with the same business key and a different transport ID. Verify durable effects against the original release ledger. For the rollout strategy, see [Google SRE on canary releases](https://sre.google/workbook/canarying-releases/).

**Which dependency worries you most now?** The reconciler and publisher may share the same incomplete export. In that case both agree precisely when they are wrong. Obtain independent evidence from the source transaction history and the destination ledger. The [next review](spof.md) examines how to find these shared dependencies before the next sale.
