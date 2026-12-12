# Database replication when the confirmation screen says “missing”

[Handbook](../README.md) · [← Sharding](sharding.md) · [Replication lab](replica_lab.py) · [Bloom filters →](bloom-filters.md)

**Interviewer** — A customer receives a successful return response. The confirmation page says the return does not exist. Seconds later the writer fails. Support asks whether to resubmit the request. You have two replicas and synchronous replication enabled. What can you promise?

> I would preserve the original request ID and treat the missing read as inconclusive. I need three facts before authorizing another decision. Which copies made the commit durable? Which reader has applied it? Which server is allowed to accept the retry? A synchronous acknowledgment can answer the first question while leaving the other two open.

## 1. Write down the failure contract

For this exercise, an acknowledged return must survive the loss of any **one** database host. A confirmation must show at least the version just acknowledged. Support can browse a queue up to five seconds behind. We aim to restore command processing within 60 seconds of a writer outage. These are distinct acceptance tests.

| Promise | Mechanism to evaluate | Evidence that would break the promise |
| --- | --- | --- |
| Zero acknowledged loss for one host failure | Durable local commit plus durable remote copy on an independent host | Promotion discards a committed suffix |
| Read your writes | Route to the writer or a reader proven current for the request | A successful submission followed by a stale 404 |
| Bounded queue staleness | Measure progress through replication, projection and cache | Database caught up while the projection is minutes behind |
| Recovery within 60 seconds | Timed fencing, recovery, routing and client reconnection | Database promoted in 20 seconds but pools still target the old host |

A recovery point objective (RPO) describes tolerable data loss. A recovery time objective (RTO) describes tolerable disruption. Neither specifies what a user sees during a healthy read. Two hosts sharing one failure domain cannot substantiate a claim about losing that entire domain.

## 2. Trace a commit before discussing topology

PostgreSQL records changes in write-ahead log (WAL). A physical standby receives log records, writes them to the operating system, flushes them to durable storage and replays them into database state. These milestones can be far apart. Assume functioning durable storage and a configured set of eligible synchronous standbys.

| PostgreSQL synchronous_commit | What the writer waits for, beyond local flush | Remaining exposure |
| --- | --- | --- |
| local | No remote progress | Losing the writer can lose the latest acknowledged work |
| remote_write | Required standby writes to its operating system | A standby operating-system crash can lose unflushed bytes |
| on | Required standby flushes WAL durably | A query can still see older data |
| remote_apply | Required standby replays the commit | Another standby or a pre-existing snapshot can still be stale |

With an empty synchronous standby configuration, selecting `on` alone supplies no remote durability guarantee. Verify the actual session setting, eligible members and their live state. See [PostgreSQL commit settings](https://www.postgresql.org/docs/18/runtime-config-wal.html#GUC-SYNCHRONOUS-COMMIT) and [synchronous standbys](https://www.postgresql.org/docs/18/warm-standby.html#SYNCHRONOUS-REPLICATION).

**Whiteboard exercise.** Treat the numbers as contiguous positions on the same log history. The writer has durably flushed through 105, the end of our transaction.

| Standby | Written | Flushed | Applied |
| --- | ---: | ---: | ---: |
| A | 105 | 105 | 101 |
| B | 105 | 103 | 103 |

Run `python3 system-design/04-database-fundamentals/replica_lab.py`. The [model](replica_lab.py) evaluates the same snapshot under two acknowledgment policies.

- **ANY 1** with remote flush can acknowledge through A. Neither reader can show 105 yet. B is more advanced for queries and less advanced for durable recovery.
- **ANY 2** with remote flush must wait for B. With remote write both qualify, but after loss of volatile buffers B may recover only to 103.
- **ANY 1** with remote apply must wait. Once A replays 105 a fresh query on A can observe the transaction. A random load balancer can still send it to B.

The model assumes one history and distinct healthy participants. It does not implement leader election, measure disk behavior or simulate PostgreSQL networking.

## 3. Route the confirmation

The simplest policy sends the first confirmation to the authoritative writer. If those reads become expensive, return an order-scoped version in the submission response. Read the order and its version in the same snapshot. If the version is too old or the row is missing, retry with a fresh snapshot within the request deadline, then use a reserved writer pool. If no authoritative path is available, show a pending confirmation and preserve the request ID.

A log-position token can cover a transaction touching several tables. Obtain a safe upper bound on the same writer **after** commit. A position captured inside the transaction may precede its commit record. A later position can include unrelated writes and cause extra waiting. Check the replica’s replay progress before opening the read snapshot. Bind the token to its cluster, shard and history. After a [shard move](sharding.md) or divergent promotion, comparing raw positions across unrelated histories can falsely certify freshness.

**Why not send the user to the writer for ten seconds?** That usually covers normal lag. It fails exactly when replay stalls beyond ten seconds. Use the timer to limit waiting and the version to establish correctness. A dashboard assembled asynchronously also needs its own progress check.

## 4. Defend the failover decision

The writer disappears at the point shown above. Standby B responds fastest. A can be reached only after a network route recovers.

1. **Exclude the previous writer.** A client timeout does not prove the host stopped serving other clients. Require an authoritative leadership decision and a fence that prevents old commits. Pause submissions if exclusivity cannot be established.
2. **Establish the recoverable prefix.** A has durable evidence through 105. B only proves 103 from its flush position. Recover and validate the available log, including whether a later acknowledged transaction exists. Without a safe bound, promoting B immediately risks violating the promise. A quorum for replication acknowledgments does not perform an election.
3. **Recover before serving.** Replay the selected history, validate representative receipts and establish the new synchronous protection required for subsequent writes. Repoint clients, drain stale pools and test a command plus its confirmation. Rebuild or reconcile the old writer before rejoining.
4. **Resolve ambiguous outcomes.** A transaction may have committed even though the response timed out. Retry with the original idempotency key and payload. Check durable receipts and downstream refund identities. Missing local evidence after data loss cannot establish that an external refund never happened.

**What if A remains unreachable?** Losing the writer and access to the only proven remote copy exceeds the assumed single-host scenario. I would delay affected commands, retain a pending state and escalate any proposed relaxation of the loss objective. A 60-second goal does not grant permission to discard accepted returns.

A rehearsal might allocate 10 seconds for detection, 10 for fencing, 15 for recovery, 10 for reconnecting and 15 for validation. These sum to 60 seconds with no slack. At a measured 80 MiB/s of replay, a 2 GiB durable backlog alone needs 25.6 seconds. Measure restart replay under load and set alerts against the recovery budget as well as the queue freshness objective.

## 5. Choose the replication model and cost

| Approach | Where I would use it | Design review question |
| --- | --- | --- |
| Physical streaming | Closely matched standby for whole-cluster recovery | Can it replay peak WAL while serving reads? |
| Logical change replication | Selected tables, downstream models or a staged migration | How are schema changes, deletes and consumer restarts handled? |
| Independent writable regions | Operations with explicit ownership or a proven conflict rule | Can concurrent decisions spend the same entitlement? |

If two regions independently approve the last unit, selecting the later timestamp cannot cancel a refund already issued. Keep one owner per order or allocate disjoint rights with a safe transfer protocol. Read locality is easier to distribute than the right to spend.

For a first estimate, suppose local flush takes 3 ms and the two remote flush confirmations arrive 8 and 42 ms after the same starting point. With overlapping work, ANY 1 completes the gate around 8 ms and ANY 2 around 42 ms. Losing the faster standby moves ANY 1 toward 42 ms. If all qualifying standbys disappear, synchronous commits can wait indefinitely without intervention. Test timeout behavior, pool saturation and the cost of a degraded topology before signing off.

**Closing answer.** I would keep an independent synchronous copy for the command path, route confirmations by version and use asynchronous readers for support within its freshness budget. I would separately test point-in-time restore from backups. Replication can faithfully propagate an accidental deletion to every healthy copy.
