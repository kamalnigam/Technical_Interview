# Question 1 — What is MVCC in PostgreSQL?

## Interview-ready answer

Multi-Version Concurrency Control maintains multiple physical versions of logical rows. Each statement or transaction uses a snapshot to determine which versions are visible. PostgreSQL tracks creating and deleting/updating transactions using tuple metadata (`xmin`, `xmax`) and transaction status. Ordinary readers do not block writers, and ordinary writers do not block readers, but conflicting writes and explicit locks still require coordination. The trade-off is version retention, vacuum work, bloat and write amplification. As an architect, I would manage isolation, transaction duration, autovacuum, index design and monitoring to balance correctness and throughput.

## Internal implementation

Heap tuples contain `xmin` (creating XID), `xmax` (deleting/updating/locking transaction information), `ctid` (physical tuple location when exposed as a system column), `cmin` and `cmax` (command IDs). A tuple header can link to a newer version; `xmax` can also represent a MultiXact, and a nonzero value does not alone mean a tuple is invisible.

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

**Architect takeaway:** MVCC shapes storage, concurrency, operational maintenance and transaction design, not just isolation.

References: [MVCC introduction](https://www.postgresql.org/docs/current/mvcc-intro.html), [transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html), [routine vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html). Examples are illustrative and have not been executed against a live instance.
