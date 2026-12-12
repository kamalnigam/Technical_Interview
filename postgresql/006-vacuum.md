# VACUUM and tuple reclamation

Guided internals lesson 5 | Interview question 006 | PostgreSQL 18

[Series index](README.md) · [Previous lesson on MVCC](001-mvcc.md)

## Why did VACUUM finish without freeing space?

A payment service replaces an account balance of 10000 with 8000. New requests see 8000. An older reconciliation report still sees 10000. The database has already made the payment durable. When can PostgreSQL reuse the bytes occupied by 10000?

There are three separate decisions.

1. **Visibility.** Could any protected snapshot still need the old version?
2. **Address reuse.** Could an index entry still lead a scan to the old tuple identifier?
3. **File size.** After reclaiming space inside pages, can PostgreSQL return contiguous blocks at the end of the file to the filesystem?

A successful VACUUM can leave the file size unchanged at each of these stages. The distinction matters when choosing between fixing a long transaction, increasing cleanup capacity and scheduling a table rewrite.

## 1. From obsolete to removable

Continue the [MVCC example](001-mvcc.md). Transaction 100 inserted V1. Transaction 200 replaced it with V2. The report acquired a snapshot while 200 was active.

| Event | What a fresh reader sees | What the report sees | Can V1 be reclaimed? |
|---|---:|---:|---|
| 200 is updating | 10000 | 10000 | No. The update might abort. |
| 200 commits | 8000 | 10000 | No. The report still needs V1. |
| Report ends | 8000 | Closed | Eligible once the cleanup horizon passes 200, assuming no other retention. |
| Cleanup runs | 8000 | Closed | The tuple bytes can be reused. Index references may still constrain its slot. |

PostgreSQL avoids checking every live snapshot for every tuple. It computes conservative transaction ID boundaries for cleanup. For this ordinary committed update, if the updating XID precedes the applicable oldest nonremovable XID, the old version is safe to remove. PostgreSQL uses wraparound-aware comparisons internally.

For example, a horizon of 200 still protects the version retired by 200. A horizon of 205 permits its removal. A version can remain protected even if the report never actually reads that particular account. PostgreSQL must preserve what the report could still read.

In the source, look for the distinction between `HEAPTUPLE_RECENTLY_DEAD` and `HEAPTUPLE_DEAD` in [heapam_visibility.c](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/heap/heapam_visibility.c). The former describes a version whose deletion committed but whose removal may still be unsafe. A dead-tuple estimate in a monitoring view cannot tell you how many versions are removable now.

## 2. Why index cleanup matters

Assume the balance is indexed with a B-tree. Changing it requires a new index entry. Each entry points to a heap tuple identifier (TID), a block and line-pointer number.

~~~text
Before cleanup, after the payment commits

Balance index                     Heap block 42
  8000  -> (42,7)  ------------> slot 7 -> V2, balance 8000
 10000  -> (42,3)  ------------> slot 3 -> V1, balance 10000
~~~

Once V1 is removable, pruning can recover its tuple bytes. PostgreSQL can leave slot 3 marked dead while the old index entry still points to it. Reassigning that slot prematurely would let an old index entry point to an unrelated row.

The usual indexed-table cleanup proceeds as follows.

~~~mermaid
flowchart TD
    A[Scan eligible heap pages] --> B[Prune removable versions and record dead TIDs]
    B --> C[Remove matching entries from indexes]
    C --> D[Revisit heap pages and release dead line pointers]
    D --> E[Record available space for future writes]
~~~

The dead TID collection has a memory budget. If it fills, VACUUM can alternate between the heap scan and index cleanup several times. On a table with many large indexes, repeated index passes can dominate runtime. Check the number of cycles before adjusting maintenance memory. PostgreSQL can also defer index cleanup when the expected benefit is small.

**The HOT exception.** When an update leaves ordinary indexed columns unchanged and the new tuple fits on the same page, a heap-only tuple update can reuse the original index path. Page pruning can turn the root line pointer into a redirect and remove intermediate versions without visiting every index. Ordinary backends can perform opportunistic pruning during page access. VACUUM provides broader maintenance across the relation.

For a payment service, an index on a frequently changing balance can make every balance change ineligible for HOT. Measure the read benefit against extra index writes, WAL and cleanup work. Lowering fillfactor only helps when lack of page space is the limiting factor.

## 3. Where the reclaimed space goes

| Structure | What it records | Why it matters |
|---|---|---|
| Heap page | Free bytes and available line pointers | Future writes can reuse space inside the relation. |
| Free space map (FSM) | Approximate available space by page | Inserts can locate candidate pages without scanning the heap. |
| Visibility map (VM) | All-visible and all-frozen bits per heap page | Index-only scans can skip heap visibility checks on all-visible pages. VACUUM can skip eligible pages. |

VACUUM also freezes sufficiently old transaction information to protect against XID wraparound. A table with few dead tuples may still require vacuuming. A write can clear an all-visible bit, so a covering index can still generate heap fetches on an actively updated table.

Suppose a 500 GiB table has 100 GiB free across partially occupied pages. Ordinary VACUUM can make that space available for future writes while the relation still occupies 500 GiB. If the application will refill it next week, retaining the capacity may be desirable. If the database volume is nearly full and another relation needs the space, the same outcome may be insufficient.

## 4. VACUUM versus VACUUM FULL

| Decision | VACUUM | VACUUM FULL |
|---|---|---|
| Mechanism | Cleans existing pages in place | Rewrites the table and rebuilds indexes |
| Main table lock | SHARE UPDATE EXCLUSIVE, compatible with ordinary reads and writes | ACCESS EXCLUSIVE, blocks ordinary reads and writes |
| Filesystem effect | Can truncate empty trailing pages, usually leaves interior free space in place | Can compact scattered free space into a smaller file |
| Temporary capacity | No full table copy required | Old and new storage coexist during the rewrite. Budget for indexes and WAL too. |
| Operational use | Routine maintenance and space reuse | Exceptional compaction after lasting contraction |
| Progress view | pg_stat_progress_vacuum | pg_stat_progress_cluster |

Ordinary VACUUM may briefly seek ACCESS EXCLUSIVE for tail truncation. Where that lock is unacceptable, evaluate `VACUUM (TRUNCATE FALSE)` and accept that the operation will retain the tail.

Before approving a rewrite, estimate durable space savings, available disk, WAL generation, replica catch-up time and the lock window. A waiting exclusive lock can also cause new readers to queue behind it. On an almost-full volume, arrange headroom before starting a rewrite.

## 5. Two-session lab

Use a disposable PostgreSQL 18 database with two connections to the same database and autocommit enabled outside the explicit transaction. The example is illustrative and has not been run against a live server. Run each VACUUM as a standalone statement.

**Session B** creates a small indexed table. The balance index forces a non-HOT update.

~~~sql
CREATE TABLE vacuum_lesson_05 (
    id integer PRIMARY KEY,
    balance integer NOT NULL
);
CREATE INDEX vacuum_lesson_05_balance_idx ON vacuum_lesson_05 (balance);
INSERT INTO vacuum_lesson_05 VALUES (1, 10000);
~~~

**Session A** establishes the reporting snapshot. Keep this transaction open only for the experiment.

~~~sql
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT pg_backend_pid(), pg_current_snapshot(), ctid, balance
FROM vacuum_lesson_05;
-- 10000
~~~

**Session B** commits a payment and requests cleanup.

~~~sql
UPDATE vacuum_lesson_05 SET balance = 8000 WHERE id = 1;
SELECT ctid, balance FROM vacuum_lesson_05;
-- 8000
VACUUM (VERBOSE, INDEX_CLEANUP ON) vacuum_lesson_05;
~~~

Inspect the verbose messages for versions that are dead but still protected. Even forced index cleanup cannot override a retained snapshot.

**Session A** verifies the old version and releases its snapshot.

~~~sql
SELECT ctid, balance FROM vacuum_lesson_05;
-- Still 10000
COMMIT;
SELECT ctid, balance FROM vacuum_lesson_05;
-- Now 8000
~~~

**Session B** repeats cleanup.

~~~sql
VACUUM (VERBOSE, INDEX_CLEANUP ON) vacuum_lesson_05;
SELECT pg_relation_size('vacuum_lesson_05') AS heap_bytes;
~~~

Expect the old version to become removable once all relevant horizons advance. Prior pruning, autovacuum and unrelated snapshots can change the exact counters. With a live row remaining on the first page, the heap can still occupy one full block. The key observation is that the first VACUUM preserved a version that Session A could still read.

After the experiment, remove only the lab table you created.

~~~sql
DROP TABLE vacuum_lesson_05;
~~~

## 6. Production diagnosis

Start by distinguishing retained versions from a maintenance throughput problem. These read-only queries target PostgreSQL 18. Some fields require monitoring privileges.

~~~sql
-- Candidate sessions holding an old snapshot or assigned transaction ID.
SELECT pid, datname, application_name, state,
       clock_timestamp() - xact_start AS transaction_duration,
       age(backend_xmin) AS snapshot_age_xids,
       age(backend_xid) AS transaction_age_xids,
       wait_event_type, wait_event
FROM pg_stat_activity
WHERE backend_xmin IS NOT NULL OR backend_xid IS NOT NULL
ORDER BY greatest(age(backend_xmin), age(backend_xid)) DESC NULLS LAST;

-- Other sources of retention.
SELECT slot_name, slot_type, active, xmin, catalog_xmin
FROM pg_replication_slots;
SELECT application_name, backend_xmin FROM pg_stat_replication;
SELECT gid, prepared, database, transaction AS xid FROM pg_prepared_xacts;

-- Compare estimates over successive intervals.
SELECT schemaname, relname, n_live_tup, n_dead_tup,
       n_tup_upd, n_tup_hot_upd, last_autovacuum, autovacuum_count,
       pg_relation_size(relid) AS heap_bytes,
       pg_total_relation_size(relid) AS total_bytes
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC
LIMIT 20;

-- Current vacuum phase in this database.
SELECT pid, relid::regclass, phase, heap_blks_total,
       heap_blks_scanned, heap_blks_vacuumed, index_vacuum_count
FROM pg_stat_progress_vacuum
WHERE datname = current_database();
~~~

| Evidence | Interpretation and action |
|---|---|
| Many versions reported as protected and an old reporting snapshot | Check report duration and release snapshots before slow external work. More workers cannot bypass visibility rules. |
| An old slot xmin or standby feedback horizon | Check consumer or standby health. A slot's catalog_xmin specifically protects catalog rows. Review recovery requirements before changing replication settings. |
| Horizons advance but dead tuple estimates climb over several completed cycles | Compare write rate and cleanup rate. Investigate vacuum start frequency, available I/O, workers and index maintenance. |
| Several index vacuum cycles during one run | Check dead TID memory pressure and index size. Budget worker memory across concurrent operations before raising it. |
| Dead tuple estimates fall and file size stays flat | Check reuse during subsequent writes. Estimate reclaimable disk separately before planning compaction. |

The scanned block count describes the heap scan phase. It cannot predict elapsed time for remaining index passes. For a busy system, measure whether file growth stabilizes under comparable write volume while foreground latency stays within its objective.

## Interview takeaway

When a team reports that VACUUM failed, ask which outcome they measured. A protected old version calls for investigating snapshot lifetime. A growing backlog of removable versions calls for measuring cleanup throughput. Free space trapped inside a relation calls for a capacity decision. Each has a different operational remedy.

## PostgreSQL 18 references

- [Routine vacuuming and visibility maps](https://www.postgresql.org/docs/18/routine-vacuuming.html)
- [VACUUM options and locking](https://www.postgresql.org/docs/18/sql-vacuum.html)
- [Heap-only tuples](https://www.postgresql.org/docs/18/storage-hot.html)
- [Vacuum progress reporting](https://www.postgresql.org/docs/18/progress-reporting.html#VACUUM-PROGRESS-REPORTING)
- [Heap vacuum implementation and phase descriptions](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/heap/vacuumlazy.c)
