# Question 1 — What is MVCC in PostgreSQL?

## Interview-ready answer

Multi-Version Concurrency Control maintains multiple physical versions of logical rows. Each statement or transaction uses a snapshot to determine which versions are visible. PostgreSQL tracks creating and deleting/updating transactions using tuple metadata (`xmin`, `xmax`) and transaction status. Ordinary readers do not block writers, and ordinary writers do not block readers, but conflicting writes and explicit locks still require coordination. The trade-off is version retention, vacuum work, bloat and write amplification. As an architect, I would manage isolation, transaction duration, autovacuum, index design and monitoring to balance correctness and throughput.

## Internal implementation

Heap tuples contain `xmin` (creating XID), `xmax` (deleting/updating/locking transaction information), `ctid` (physical tuple location when exposed as a system column), `cmin` and `cmax` (command IDs). A tuple header can link to a newer version; `xmax` can also represent a MultiXact, and a nonzero value does not alone mean a tuple is invisible.

### What actually happens during UPDATE?

Assume transaction 100 inserted account 1 with a balance of 10000 and committed. Transaction 200 runs the following statement.

```sql
UPDATE accounts SET balance = 8000 WHERE id = 1;
```

The heap stores a new version. In this example both versions fit on block 0. The old tuple header changes too.

```text
Heap block 0 (typically 8 KiB)
+--------------------------------------------+
| Page header                                |
| Line pointer 1 -> V1                       |
| Line pointer 2 -> V2                       |
| Free space                                 |
| V2  xmin=200  xmax=0    balance=8000       |
| V1  xmin=100  xmax=200  balance=10000      |
+--------------------------------------------+
```

### Hidden tuple metadata

| Field | Role in this update |
|---|---|
| xmin | Identifies the creator of each version, 100 for V1 and 200 for V2. |
| xmax | On V1, transaction 200 attempted to replace it. Check flags and transaction status before concluding it succeeded. |
| ctid | SQL reports each version's own location, (0,1) for V1 and (0,2) for V2. The internal header field t_ctid of V1 can point forward to V2. |
| cmin and cmax | Identify the creating and deleting commands within a transaction. PostgreSQL can encode both in a combined command ID. |
| t_infomask and t_infomask2 | Internal flags help interpret the header, including lock state and cached transaction outcomes. These are not ordinary SQL system columns. |

```sql
SELECT xmin, xmax, ctid, cmin, cmax, id, balance
FROM accounts WHERE id = 1;
```

An ordinary SELECT applies visibility checks before returning rows. Even when both versions occupy the same shared buffer, a reader sees only the version its snapshot permits. A later update may place the new version on another block. Use the primary key for application identity.

Illustrative committed updates by transactions 100, 200 and 300, assuming no cleanup:

| Version | Account | Balance | xmin | xmax |
|---|---:|---:|---:|---:|
| V1 | 1 | 10000 | 100 | 200 |
| V2 | 1 | 8000 | 200 | 300 |
| V3 | 1 | 6000 | 300 | 0 |

```mermaid
flowchart LR
  A[Old tuple: 10000] --> B[New tuple: 8000] --> C[Latest tuple: 6000]
  A --> D[Older snapshot]
  C --> E[New snapshot]
  A -. when no longer needed .-> F[Pruning / VACUUM]
  B -. when no longer needed .-> F
```

A snapshot is not a copy of the database. Its visibility information includes transaction boundaries (`xmin`, `xmax`) and in-progress transaction IDs. Visibility also depends on commit status and the current transaction's own changes.

```sql
SELECT pg_current_snapshot();
```

## Guided internals lesson 4: why a commit can remain invisible

A reconciliation job reads a balance of 10000. A payment commits, and a fresh query on the same primary returns 8000. The job still reads 10000. Both reads can be correct, even when both backends access the same shared buffer.

### The visibility algorithm

For an ordinary heap read, PostgreSQL evaluates each candidate tuple against the reader's snapshot. This decision tree covers versions created and changed by other top-level transactions. Each decision describes a logical condition. The implementation can short-circuit checks.

```mermaid
flowchart TD
    A[Candidate heap tuple] --> B{Did its creator commit before the snapshot?}
    B -->|No| H[Invisible]
    B -->|Yes| C{Does xmax represent a delete or replacement?}
    C -->|No, invalid or lock only| V[Visible]
    C -->|Yes| D{Did that transaction commit before the snapshot?}
    D -->|Yes| H
    D -->|No, aborted or outside snapshot| V
```

A transaction's outcome and its membership in a snapshot answer different questions. PostgreSQL can use tuple hint bits to avoid repeated transaction status lookups in `pg_xact`. Even a known committed creator can be too recent for a particular reader.

For the reader's own changes, command IDs help determine what earlier commands made visible. A lock-only `xmax` leaves the version readable. A MultiXact may represent several lockers and an updater, so the visibility check must identify the updating member where applicable. Frozen creator information also has a special path.

Follow [HeapTupleSatisfiesMVCC in PostgreSQL 18](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/heap/heapam_visibility.c) alongside the [heap tuple layout](https://www.postgresql.org/docs/18/storage-page-layout.html) and [tuple header flags](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/include/access/htup_details.h).

### Trace the visibility decision

Assume ordinary heap updates by other top-level transactions, with no row-only locks, subtransactions or cleanup. Transaction 100 inserted the original row and committed.

1. Transaction 200 updates the balance to 8000 and remains open.
2. Transaction 201 updates an unrelated row and commits.
3. A REPEATABLE READ report takes its first query snapshot. An illustrative value of `pg_current_snapshot()` is `200:202:200`.
4. Transaction 200 commits. The report reads the account again. A new reader takes a fresh snapshot.

The snapshot format is `xmin:xmax:xip_list`. These fields describe the reader's view. The similarly named tuple fields identify transactions acting on a specific row version.

| XID in this example | What the report knows |
|---|---|
| Below 200 | Already finished. Check whether it committed or aborted. |
| 200 | Listed as in progress when the snapshot was taken. Its later commit stays outside this snapshot. |
| 201 | Below 202 and absent from the active list. Its changes qualify because it committed. |
| 202 or higher | Outside this snapshot. |

A single XID cutoff cannot include 201 while excluding 200. PostgreSQL assigns XIDs before commit, and transactions can finish in a different order.

| Heap version | Tuple xmin | Tuple xmax | Report after 200 commits | Fresh reader after 200 commits |
|---|---:|---:|---|---|
| 10000 | 100 | 200 | Visible. The replacement is outside the snapshot. | Hidden. The replacement committed. |
| 8000 | 200 | 0 | Hidden. Its creator is outside the snapshot. | Visible. Its creator committed. |

The same XID has two jobs here. It retires the old version and creates the new one. If 200 aborts instead, the old version remains valid and the new version never becomes visible to other transactions. PostgreSQL can leave the physical cleanup for later.

### Inspect the snapshot without creating a table

```sql
SELECT xid, pg_visible_in_snapshot(xid, '200:202:200'::pg_snapshot)
            AS completed_before_snapshot
FROM (VALUES ('100'::xid8), ('200'::xid8),
             ('201'::xid8), ('202'::xid8)) AS t(xid);
```

Expected results in XID order are true, false, true, false. This function tests completion relative to a snapshot. An aborted XID can also return true. Determining tuple visibility additionally requires transaction outcome and tuple metadata.

### Design decision for a reconciliation service

Suppose a report runs two queries, one computing a ledger total and one reading a stored balance. A payment updates both atomically between queries. At READ COMMITTED, the report can combine a pre-payment total with a post-payment balance and raise a false alarm.

Use one ordinary SELECT when both values can be computed together. For multiple queries requiring one view, use a short REPEATABLE READ, READ ONLY transaction on the same connection. Its first data query establishes the snapshot. Finish database reads and release the snapshot before slow formatting or network delivery. A retained snapshot can delay reclamation of obsolete versions even while the reporting session is idle.

See [PostgreSQL 18 snapshot functions](https://www.postgresql.org/docs/18/functions-info.html#FUNCTIONS-PG-SNAPSHOT), [system columns](https://www.postgresql.org/docs/18/ddl-system-columns.html) and [transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html).

## Hands-on example: two sessions

Setup:

```sql
CREATE TABLE accounts (id INT PRIMARY KEY, balance NUMERIC(12,2));
INSERT INTO accounts VALUES (1, 10000);
```

Session 1:

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT balance FROM accounts WHERE id = 1; -- 10000
```

Session 2:

```sql
BEGIN;
UPDATE accounts SET balance = 8000 WHERE id = 1;
COMMIT;
```

Session 1:

```sql
SELECT balance FROM accounts WHERE id = 1; -- 10000
COMMIT;
SELECT balance FROM accounts WHERE id = 1; -- 8000
```

Under READ COMMITTED the second SELECT in Session 1 would instead see 8000, because each statement takes a new snapshot. A rolled-back update leaves the new tuple invisible; the old version remains valid.

### What happens during ROLLBACK?

After the two-session lab, the balance is 8000. Try a second payment and roll it back.

```sql
BEGIN;
UPDATE accounts SET balance = 6000 WHERE id = 1;
SELECT xmin, xmax, ctid, balance FROM accounts WHERE id = 1; -- 6000
ROLLBACK;
SELECT xmin, xmax, ctid, balance FROM accounts WHERE id = 1; -- 8000
```

Assume the failed payment used XID 300. Before physical cleanup, both versions can still be present.

| Version | What the visibility check finds | Result for a fresh reader |
|---|---|---|
| 8000 | Its creator committed. Its updater 300 aborted. | Visible |
| 6000 | Its creator 300 aborted. | Invisible |

For this heap update, aborting the transaction makes the earlier version usable without copying its old balance back. Crash recovery can likewise replay changes from an incomplete transaction. Without a valid commit, those changes remain invisible to ordinary readers. Pruning or VACUUM can reclaim the failed version later.

## Isolation levels

| Level | Snapshot | Dirty reads | Non-repeatable reads | Serialization anomalies |
|---|---|---|---|---|
| READ UNCOMMITTED | Statement | No | Possible | Possible |
| READ COMMITTED (default) | Statement | No | Possible | Possible |
| REPEATABLE READ | Transaction | No | No | Possible |
| SERIALIZABLE | Transaction + SSI | No | No | No for successfully committed transactions |

PostgreSQL treats READ UNCOMMITTED as READ COMMITTED. REPEATABLE READ prevents phantoms, but write skew remains possible. SERIALIZABLE detects dangerous dependencies and can abort transactions; retry the entire transaction on SQLSTATE 40001.

## Trade-offs and comparison

| PostgreSQL | MySQL InnoDB |
|---|---|
| Old versions in heap | Old version information in undo records |
| VACUUM / pruning | Purge |
| Default READ COMMITTED | Default REPEATABLE READ |
| Old snapshots retain tuple versions | Old snapshots retain undo history |

Advantages: nonblocking ordinary reads, consistent snapshots, high concurrency. Costs: storage overhead, index and heap bloat, cleanup overhead, transaction ID wraparound management. Regular VACUUM generally makes space reusable within the relation rather than returning it to the OS. HOT updates can avoid new ordinary index entries when applicable (indexed values unchanged and enough room on the page).

### What does MVCC cost?

At 10,000 updates per second, a one-hour report overlaps 36 million updates. At 500 bytes of new tuple payload each, that generates 18 GB of payload before headers, alignment, index maintenance and WAL.

This estimates version generation. Actual retained space depends on the cleanup horizon, existing free space, update patterns and how quickly eligible versions are reclaimed. A long-lived snapshot can delay cleanup even when the reporting backend consumes little CPU. More heap pages can then compete for cache space and increase I/O on the OLTP path.

Check the oldest advertised snapshot horizons first. A larger XID age means more transaction IDs have elapsed. Compare that with wall-clock age because transaction rates vary.

```sql
SELECT pid, usename, state, backend_xmin,
       age(backend_xmin) AS xid_age,
       now() - xact_start AS transaction_age,
       wait_event_type, wait_event, query
FROM pg_stat_activity
WHERE backend_xmin IS NOT NULL
ORDER BY xid_age DESC;
```

A long transaction alone does not establish snapshot retention. Correlate the results with dead tuple trends, relation growth, vacuum progress and storage reads. Check replication slots and standby feedback if client snapshots do not explain the horizon.

## Production troubleshooting scenario

A financial application suffers storage growth and increasing query latency after months of frequent updates. First investigate whether old tuple versions are accumulating faster than they can be reclaimed. Check long transactions, retained snapshots, autovacuum, index overhead and actual I/O/query plans before scaling hardware.

```sql
SELECT schemaname, relname, n_live_tup, n_dead_tup,
       last_autovacuum, autovacuum_count
FROM pg_stat_user_tables ORDER BY n_dead_tup DESC;

SELECT pid, usename, state, now() - xact_start AS transaction_age,
       backend_xmin, query
FROM pg_stat_activity WHERE xact_start IS NOT NULL
ORDER BY transaction_age DESC;

SHOW autovacuum;
SHOW autovacuum_max_workers;
SHOW autovacuum_vacuum_threshold;
SHOW autovacuum_vacuum_scale_factor;

SELECT relname, n_tup_upd, n_tup_hot_upd,
       round(100.0 * n_tup_hot_upd / nullif(n_tup_upd, 0), 2) AS hot_pct
FROM pg_stat_user_tables ORDER BY n_tup_upd DESC;
```

Dead-tuple counts are estimates; confirm actual bloat and workload characteristics before remediation.

## Architecture decisions

- Keep database transactions short; avoid idle-in-transaction sessions and slow external calls inside Spring `@Transactional` methods.
- Tune autovacuum at table level for high-churn relations; monitor age and dead tuples.
- Avoid redundant updates and unnecessary indexes; consider lower table fillfactor where HOT benefits justify reduced page density.
- Use appropriate statement/idle transaction timeouts. Evaluate read replicas or CDC for heavy reporting, accounting for lag and feedback-related retention.
- For distributed workflows, consider Saga and Transactional Outbox with idempotent consumers rather than holding a local transaction across remote payment/inventory calls.
- For cross-row business invariants, choose appropriate constraints, explicit locking or SERIALIZABLE with retry; MVCC alone does not prevent every race.

## Follow-up questions

| Question | Answer |
|---|---|
| Does MVCC eliminate locks? | No; conflicting writers and DDL can block. |
| Is a snapshot a full data copy? | No; it describes transaction visibility. |
| Does UPDATE overwrite a heap tuple? | Normally it creates a new version. |
| Does DELETE immediately free space? | No; obsolete tuples must become reclaimable. |
| Why do long transactions cause bloat? | Old snapshots can prevent cleanup. |
| Does MVCC guarantee serializability? | No, use SERIALIZABLE for that guarantee. |
| Is MVCC optimistic locking? | No; application optimistic locking detects conflicting writes, e.g. using a version column. |

## Connecting the four internals lessons

| Subsystem | Question to ask during an incident |
|---|---|
| [Process architecture](000-process-architecture.md) | Which backend holds the snapshot, and what is it waiting for? |
| [Shared buffers](003-shared-buffers.md) | Which physical pages contain the versions the workload accesses? |
| [WAL](002-wal.md) | Which changes and commit records survive a crash? |
| MVCC | Which version can this reader see, and could another reader still need the older one? |

**Physical existence, durability, visibility and reclaimability are distinct properties.** After a durable payment commit, the old balance can still exist on disk, remain visible to a report, be invisible to a new reader and be unsafe to reclaim.

**Architect takeaway:** MVCC shapes storage, concurrency, operational maintenance and transaction design, not just isolation.

References: [MVCC introduction](https://www.postgresql.org/docs/current/mvcc-intro.html), [transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html), [routine vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html). Examples are illustrative and have not been executed against a live instance.
