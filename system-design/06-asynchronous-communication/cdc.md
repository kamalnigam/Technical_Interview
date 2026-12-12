# Change data capture without losing a refund during a rebuild

[Handbook](../README.md) · [← Message brokers](brokers.md) · [SQLite recovery lab](cdc_lab.py) · [Heartbeats →](../07-distributed-systems-and-microservices/README.md)

**Interviewer** — A support dashboard polls the orders database every minute. We need updates within five seconds, including deletes. The table has 400 million rows, checkout cannot stop and the initial copy will take hours. How do you prove that a refund approved during the copy appears exactly once in the resulting view?

> I would build a new projection alongside the existing one. Pair a consistent source snapshot with a recoverable change position, retain changes during the copy and apply committed transactions after that boundary. In the destination, persist each transaction’s changes and progress together. Before cutover I want evidence that the projection agrees with the source at a common boundary, including records that disappeared.

## 1. Choose the source of truth for the feed

Change data capture (CDC) makes database changes available to another system. The first decision is what the downstream system needs to know. A dashboard wants current state. An auditor may need every transition. A notification service needs the business decision that authorized an email. One feed can serve all three only if it actually preserves those facts.

| Capture mechanism | Useful when | Failure to design around |
| --- | --- | --- |
| Poll an indexed modification column | Low update volume and relaxed freshness | Hard deletes vanish, long transactions can commit behind the cursor |
| Trigger writes a change table | Explicit before/after fields are needed and source changes are permitted | Trigger cost, cleanup, schema coupling and write-path failure |
| Decode the database transaction log | Many writers modify tables and committed row changes are needed | Retention, snapshot coordination, identity and decoding compatibility |
| Capture a transactional outbox | Consumers need named business events | Applications must write the event in the same transaction as the decision |

**Why does a timestamp plus primary key still miss data?** Transaction A sets its timestamp at 10:00 and remains open. B sets 10:01 and commits. A poll sees B and advances to 10:01. A commits at 10:02 with its original 10:00 timestamp. The next strictly increasing query skips A. A tie-breaker resolves equal timestamps but cannot repair this commit inversion. Overlapping polls help only if their lookback covers the actual delay and repeats are safe.

For this dashboard I would decode committed order changes. For refund dispatch I would capture the [transactional outbox](README.md) so that an administrative correction to a row cannot accidentally authorize another refund. These choices can coexist. Log decoding can transport the outbox.

## 2. Establish a gap-free starting point

Suppose a copier reads draft A at 09:00, the writer approves A at 09:01 and the connector starts at the current end of the log at 09:05. No later event corrects A. Reversing the order introduces a different risk. A fast consumer might apply the approval before a slow snapshot worker overwrites it with the old draft.

```mermaid
flowchart LR
    P[(Order writer)] -->|Consistent snapshot at S| B[Build new projection]
    P -->|Changes following S| L[Retained change stream]
    B --> R[Apply committed changes in order]
    L --> R
    R --> V[Validate at a common boundary]
    V --> D[Switch dashboard reads]
```

1. **Establish the boundary.** Use the source’s supported snapshot and stream handoff. PostgreSQL logical slot creation can export a snapshot corresponding to the start of its change stream. Import it into the readers while it is valid. Independently sampling a log position and opening a later transaction does not provide that guarantee. See [PostgreSQL logical decoding concepts](https://www.postgresql.org/docs/18/logicaldecoding-explanation.html).
2. **Build in isolation.** Copy disjoint primary-key ranges from that snapshot. Track chunk completion and checksums. Keep the existing dashboard serving. Monitor how long the snapshot holds back cleanup. If the snapshot disappears, a restarted chunk cannot silently use a new source view.
3. **Retain the intervening history.** Either retain it at the source or continuously move it into a durable stream that can replay from the boundary. Account for which component now carries the recovery obligation.
4. **Apply the tail.** In this design, finish the base copy before mutating it with newer events. Preserve source transaction boundaries where readers require related changes together. If a connector streams fragments of a large transaction, keep uncommitted fragments invisible and discard them on abort.
5. **Compare equivalent states.** Use another coordinated snapshot and stream boundary for validation. Pause the candidate projection at that boundary while later changes remain buffered. Compare by tenant and key range, including missing keys, totals by status and sampled decision IDs. Resume and catch up before switching traffic.

A snapshot reconstructs state at a point in time. It cannot recreate every transition that preceded it. A rebuild from today’s orders may repair the dashboard while leaving an audit gap. Preserve a separate immutable history when that distinction matters.

## 3. Place the checkpoint where it can be trusted

There can be three independent progress records. The connector tells the source how far it may reclaim history. The broker records which events are durable. The projection records which changes are locally committed. A connector can safely advance after durable broker acceptance only if the broker retains enough history to recover downstream consumers.

For one ordered input stream, apply a complete source transaction and advance its destination checkpoint inside one database transaction. Acknowledge upstream after commit. If the sink commits but the acknowledgment disappears, the saved position identifies a replay. Advancing the checkpoint before writing the data can lose a change permanently.

**Interviewer** — We process eight partitions concurrently. Can we persist the largest observed position?

Only within an ordering domain where all earlier work has completed. Keep a contiguous completed prefix per partition. A larger position on partition 7 proves nothing about partition 2. If one business transaction spans partitions, decide whether the view can expose intermediate state. Where atomic visibility is required, co-locate related changes or stage by transaction identity until the expected fragments and commit marker arrive.

A PostgreSQL log sequence number (LSN) is a byte position, and adjacent logical changes need not have adjacent numeric positions. Several records can belong to the same transaction. Retain connector-specific resume metadata and source identity. Never deduplicate individual rows solely by a shared commit position.

## 4. Break the projection and recover it

Run `python3 system-design/06-asynchronous-communication/cdc_lab.py`. The [exercise](cdc_lab.py) creates a temporary SQLite destination. The numbered source transactions are a simulated, deliberately consecutive sequence. SQLite performs the actual commit, rollback and database reopen.

| Test | Expected evidence |
| --- | --- |
| Start at 100 with drafts A and B | Both rows and the baseline checkpoint exist |
| Interrupt 101 after approving A but before inserting C | A remains a draft, C is absent and progress stays at 100 |
| Commit 101, reopen and replay 101 | A is approved and C is pending exactly once |
| Receive 103 before 102 | Stop at 101 and recover missing history |
| Apply 102 deleting B, then 103 settling C | Only A and C remain at checkpoint 103 |
| Deliver 101 again | C stays settled |

The gap check is a teaching device for the numbered fixture. A real decoder needs an explicit continuity contract, not arithmetic on WAL offsets. This exercise covers a local projection. Sending a refund to an external provider still needs the [independent effect identity](queues.md) described in the queue chapter.

## 5. Price retention and recovery before enabling capture

Assume the database generates 24 MiB/s of WAL and the initial copy takes three hours. If nothing advances the retention boundary, that produces 259,200 MiB, about 253 GiB. A 180 GiB disk allowance lasts only 7,680 seconds, or 128 minutes. The plan fails before the copy finishes.

A decoder processing 40 MiB/s of equivalent source WAL after that three-hour pause drains at 16 MiB/s while new writes continue. Catch-up takes 16,200 seconds, another 4.5 hours. Measure rates in the same units. Filtered JSON output bytes and source WAL bytes are different quantities. Streaming into a broker during the copy can reduce source retention while shifting the backlog downstream.

In PostgreSQL inspect [replication slot state](https://www.postgresql.org/docs/18/view-pg-replication-slots.html). The restart LSN identifies the oldest WAL the slot may still require. The confirmed flush LSN records consumer-confirmed progress. Neither proves that the dashboard has applied a change. Alert on remaining disk runway, slot validity, oldest unapplied commit and end-to-end freshness. If required history is gone, rebuild from a trustworthy baseline or recover from another retained copy. Moving the cursor to the present hides the gap.

## 6. Defend the production handoff

- **Deletes and key changes.** Include sufficient old-row identity to find the destination record. Model a changed key as removal of the old identity and creation of the new one where appropriate. Preserve deletion evidence if delayed snapshots could resurrect an old row.
- **Schema evolution.** Deploy tolerant consumers and destination columns first, then change producers. Migrate old values before removing the old field. PostgreSQL built-in logical replication does not automatically replicate DDL. See [logical replication restrictions](https://www.postgresql.org/docs/18/logical-replication-restrictions.html).
- **Failover.** Verify the promoted source has the required slot, history and resume point. A healthy connection to a new writer does not establish continuity. Fence the previous connector before two instances can update one checkpoint.
- **Rollback.** Keep the old view updated through the observation period. Route back only if it still satisfies the advertised freshness contract. A legacy one-minute poller requires an explicit degraded mode if the customer now expects five seconds.

**Release decision.** I would require a successful interrupted rebuild, a verified delete, a source failover rehearsal and proof that peak catch-up beats incoming work. An idle source raises one more question. How can support tell the difference between a quiet business and a stalled pipeline? That is where [heartbeats](../07-distributed-systems-and-microservices/README.md) become useful.
