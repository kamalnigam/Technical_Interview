# Design a distributed key-value store that preserves deletes during a range move

[Handbook](../README.md) · [← Vending machine](vending-machine.md) · [Problem index](README.md) · [Migration exercise](range_lab.py) · [Distributed cache →](distributed-cache.md)

**Interviewer** — You move a range to relieve a busy storage group. A customer deletes a key during the copy. After cutover the value reappears. Both groups have healthy replicas. What did the design miss?

**Candidate** — I would ask for the snapshot position, the delete's committed position and the final position the destination proved it had applied. Three replicas can faithfully preserve the same incomplete migration. My acceptance test is that a read starting after a successful delete sees absence until a later write recreates the key, including across ownership changes.

## Minutes 0–5 · State the contract a client can test

Start with a single region spanning three zones. Offer linearizable point reads, writes, deletes and compare-and-set on one key. Values are at most 64 KiB. No multi-key transaction or globally consistent scan is required. During a partition, refuse operations that cannot establish authority. Ask whether clients tolerate a brief retry during migration. This design assumes they do.

| Operation | Caller supplies | Observable outcome |
| --- | --- | --- |
| GET | Tenant and key | Value and opaque version, or absence |
| PUT | Key, bytes, optional expected version, request ID | New version or failed precondition |
| DELETE | Key, optional expected version, request ID | Recorded deletion outcome, including already absent |
| Retry | Original identity and identical payload | Original result within the agreed retry window |

Use versions that survive migration. One option is an increasing per-range ownership generation paired with a commit position within that generation. Copy existing versions unchanged. Recreating a deleted key must never reuse its earlier version. Otherwise a delayed conditional write can overwrite a different incarnation of the object.

## Minutes 5–10 · Quantify the move before choosing a protocol

Assume 400 million live keys averaging 1 KiB including metadata. That is about 381 GiB logical and 1.12 TiB across three replicas before indexes, write logs, temporary copies and compaction. At 80,000 mutations/s of 1 KiB, leaders ingest about 78 MiB/s. Two followers add roughly 156 MiB/s of replication payload across the fleet.

Now isolate one hot range. These are measured rates assumed for the interview, with independent snapshot and replay phases.

| Quantity | Calculation | Result |
| --- | --- | ---: |
| Snapshot transfer | 24 GiB at 128 MiB/s | 192 s |
| Log retained during copy | 192 s × 12 MiB/s | 2,304 MiB |
| Net catch-up speed | 36 MiB/s replay minus 12 MiB/s incoming | 24 MiB/s |
| Time to drain initial backlog | 2,304 MiB ÷ 24 MiB/s | 96 s |

Budget at least 288 seconds plus verification and handoff. If the replay rate falls to 10 MiB/s, lag grows by 2 MiB/s. Postpone cutover, increase replay capacity or throttle incoming writes with an explicit customer budget. A faster snapshot alone cannot make sustained replay converge.

## Minutes 10–16 · Separate routing from authority

```mermaid
flowchart LR
    C[Client with cached range map] --> A[Source group A]
    C --> B[Destination group B]
    D[Replicated range directory] --> C
    M[Move coordinator] --> D
    M --> A
    M --> B
    A -->|Snapshot and ordered changes| B
```

Hash the tenant and key into a fixed space and assign contiguous hash intervals to storage groups. This distributes unrelated keys and sacrifices efficient business-key scans. If sorted scans become central, reconsider the partition key. Moving an interval containing one dominant write key only transfers the bottleneck.

Each group runs a replicated log with one voter per zone. Commit a mutation through a majority, apply the conditional check and persist its receipt in the same state transition. A leader serving a strong read establishes current authority with a quorum, waits until it has applied through the read barrier and checks range ownership in that state. A former leader isolated from the majority cannot serve a successful strong read. See [Raft, section 8](https://raft.github.io/raft.pdf) and [consensus fundamentals](../07-distributed-systems-and-microservices/consensus.md).

The directory stores interval, owner, generation and move ID. Routers cache it. Each group independently enforces its persisted serving state. A fresh directory response cannot compensate for an old owner still accepting writes.

## Minutes 16–25 · Move a range between existing groups

If we only need to replace a physical replica, use the group's membership-change protocol. Here A also owns other ranges and B has its own log. Their local log positions cannot be compared directly.

1. **Prepare.** Conditionally register one move for generation 17. Create an isolated staging namespace on B. Pin a consistent snapshot on A at position 100 and retain changes after it. Include receipts still within the retry window.
2. **Copy.** Transfer chunks with move ID, manifest, checksums and chunk IDs. Record completed chunks durably. Seal the snapshot before replay. Reject delayed copy workers after sealing. Never overlay a new attempt onto an old staging directory.
3. **Replay.** Stream committed mutations including deletions and receipts. For a filtered group log, supply contiguous source intervals covering skipped unrelated entries too. B commits each batch and its covered source position together. Acknowledge only the highest contiguous applied position. A high observed position alone proves nothing about gaps.
4. **Fence.** When lag fits the pause budget, commit a freeze for this range in A's log. Check ownership when applying commands so queued writes behind the freeze cannot succeed. A stops serving new reads and writes for the range. Record the final source barrier F.
5. **Activate.** B durably applies through F and verifies the manifest and incremental state digest against A at F. The directory conditionally changes owner from A/17 to B/18 using the recorded freeze and readiness evidence. B verifies this committed decision and commits activation locally. Requests arriving in the intervening gap receive a retryable response.
6. **Retire.** Keep A fenced across restarts. Redirect old clients and retain recovery artifacts until verification completes. A retry for a lost response finds its migrated receipt before evaluating the conditional write again.

## Minutes 25–33 · Reconstruct the resurrection

At 100, the snapshot contains blue. At 101, A commits a delete. At 102, it changes an unrelated key. A faulty destination observes 102, reports itself caught up and returns blue. Another implementation applies 101 correctly but accepts a delayed snapshot chunk afterward. Both faults pass a test that compares only the greatest position received.

A delete can be represented by a versioned tombstone. A late value at 100 loses to the deletion at 101. If compaction drops that marker too early, the stale value can win again. [Cassandra's tombstone documentation](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html) describes a related replica repair hazard.

**Interviewer** — Can we purge the marker after 24 hours?

**Candidate** — Only if we can exclude every older input that might still be accepted. Seal the snapshot, reject old move generations, establish a durable replay floor and require replicas behind the retained history to rebuild from a current snapshot. Restore old backups in isolation and replay through the required barrier before serving. Retain separate retry receipts for their promised lifetime. A duration alone proves none of these conditions.

## Minutes 33–39 · Kill the coordinator after the freeze

A replacement coordinator reads the move record and both groups' durable states. If A is frozen and B is behind, resume replay. If the directory already selected B, finish activation on B. If the directory is unavailable, wait. Never reactivate A on a timeout.

Before ownership changes, an abort requires an exclusive directory decision that permanently invalidates that move's activation, followed by a logged unfreeze on A. After B accepts writes, returning to A requires a new migration that includes B's writes. Restoring A's old snapshot would discard acknowledged operations.

Suppose the pause budget is 250 ms and control operations consume 150 ms. At 36 MiB/s, only 3.6 MiB of final replay fits in the remaining 100 ms under ideal conditions. Set a lower trigger using measured tail latency. Maintain incremental digests ahead of the freeze. A full 24 GiB rescan during that pause is infeasible.

## Minutes 39–45 · Make the failure reproducible

Run `python3 range_lab.py`. Predict the value after each permutation of snapshot delivery, deletion and an unrelated write. Then remove the delete from the stream. The destination must refuse promotion even when it has seen the final position. Finally recreate the key and replay the earlier delete.

In staging, pause snapshot workers, lose the acknowledgment of a committed delete and restart the coordinator at every transition. Record request start and completion times, versions, results and ownership generations. Verify histories against a single-key reference model, including operations that timed out. Compare values, absence and receipts at the same source barrier.

**Closing recommendation** — Approve a move only with measurable replay headroom, a durable source fence and proof of contiguous application. If temporary unavailability violates the service objective, revisit the migration mechanism before promising a zero-pause transfer.

Further practice · [Shard movement and request receipts](../04-database-fundamentals/sharding.md)
