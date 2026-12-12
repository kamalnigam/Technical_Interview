# Question 004 | What are tablespaces in PostgreSQL?

[Interview index](README.md) · PostgreSQL 18 · [Shared buffers](003-shared-buffers.md) · [WAL](002-wal.md)

## Interview-ready answer

A tablespace is a cluster-wide name for a filesystem location where PostgreSQL can store relation files. A database can have a default tablespace, and individual tables, indexes, materialized views and partitions can use other tablespaces. One tablespace can serve multiple databases in the same cluster.

I would use a tablespace when a workload justifies a different storage capacity, cost or latency profile. The objects still share the cluster's buffer pool, WAL stream and recovery process. Every volume holding a permanent tablespace becomes part of the database's availability and recovery design.

## A design review

An order service has 4 TiB of historical orders. Most checkout requests look up recent orders by customer. Finance scans historical data at month-end. The team proposes moving all indexes to a faster volume.

Start by tracing one checkout request. A B-tree lookup might find all index pages in shared buffers and then wait on a random heap read. Moving that index would leave the expensive read on the original volume. A second workload might scan a large, poorly cached index and avoid almost all heap access. The same move could help that workload considerably.

Before choosing placement, establish which relation incurs the reads, whether they reach storage, and whether the proposed volume has independent capacity. Two mount points can share a device, a cloud instance throughput cap or a storage queue.

## How PostgreSQL finds a page

Suppose a backend needs block 87 of an ordinary table. The buffer manager identifies the page using a relation file locator, fork and block number. The locator includes the tablespace OID, database OID and relation file number. On a buffer miss, the storage layer uses that information to locate the file.

| Tablespace | Typical path relative to PGDATA | Purpose |
|---|---|---|
| pg_default | `base/<database_oid>/<filenode>` | Usual location for database-local relations |
| pg_global | `global/<filenode>` | Shared system catalogs, such as pg_database |
| User-defined | `pg_tblspc/<tablespace_oid>/<version_directory>/<database_oid>/<filenode>` | Relations assigned to a custom location |

On Unix, the entry under `pg_tblspc` is a symbolic link to the configured directory. The version directory separates incompatible server formats. The paths above show the first segment of the main fork. Large relations can span numbered segments, and auxiliary forks use suffixes such as `_fsm` and `_vm`.

~~~text
Example only, with illustrative OIDs

PGDATA/pg_tblspc/24576 -> /mnt/fast/pg_orders
                            |
                            +-- PG_18_<catalog_version>/
                                  +-- 16384/49152
                                  +-- 16385/51810
~~~

The two database directories explain why a cluster-wide tablespace can contain unrelated databases. Moving a relation can change its filenode while its logical identity remains stable. Use catalog functions to resolve live paths. Never relocate individual files by hand.

## Inspect placement before changing it

These read-only queries work without creating a custom tablespace. Size functions can require additional privileges.

~~~sql
SELECT oid, spcname, pg_tablespace_location(oid) AS location,
       pg_size_pretty(pg_tablespace_size(oid)) AS used
FROM pg_tablespace
ORDER BY spcname;
~~~

An empty location is normal for the built-in tablespaces. The size is space used across the cluster. Check free bytes and device limits separately through the operating system or storage provider.

~~~sql
SELECT n.nspname, c.relname, c.relkind,
       t.spcname AS effective_tablespace,
       pg_relation_filepath(c.oid) AS main_path,
       pg_size_pretty(pg_relation_size(c.oid)) AS main_size
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
JOIN pg_database AS d ON d.datname = current_database()
JOIN pg_tablespace AS t
  ON t.oid = CASE WHEN c.reltablespace = 0
                  THEN d.dattablespace ELSE c.reltablespace END
WHERE c.relkind IN ('r', 'i', 'm', 't')
  AND n.nspname NOT IN ('pg_catalog', 'information_schema')
ORDER BY pg_relation_size(c.oid) DESC
LIMIT 30;
~~~

The important detail is `reltablespace = 0`. It means the relation uses its database's default, which can itself be a custom tablespace. The query lists storage-bearing relations, including ordinary indexes and TOAST relations. Partitioned parents have no heap of their own. Inspect the leaf partitions. The main size excludes other forks and separately stored relations.

## Placement rules

| Choice | Effect |
|---|---|
| Database default | Provides the fallback location for objects in that database. |
| `default_tablespace` | Selects a default for newly created objects in the session. An empty setting uses the database default. |
| Explicit `TABLESPACE` | Selects the location for the specified object at creation. An index can live separately from its table. |
| `temp_tablespaces` | Selects locations for temporary objects and execution spill files such as external sorts. |
| Partitioned table default | Influences future partitions. Existing leaf files stay where they are. |

Changing a creation default leaves existing files in place. WAL remains under `pg_wal` regardless of the tablespace selected for a table. A tablespace also provides no per-tenant disk quota, CPU allocation or independent buffer pool.

## Lab: separate a heap and its index

Use an isolated, self-managed PostgreSQL 18 lab. These examples have not been executed against a live server. The administrator must provision an empty, persistent directory on the database server, owned by the PostgreSQL operating-system account. The example assumes the database default is pg_default. Managed services may restrict custom filesystem locations.

Run the following as a superuser outside a transaction block. The path is illustrative.

~~~sql
CREATE TABLESPACE lesson04_fast LOCATION '/mnt/fast/lesson04';
~~~

Use a role with CREATE privileges on the target schema and tablespaces for the remaining object creation.

~~~sql
CREATE TABLE lesson04_orders (
    order_id bigint,
    customer_id bigint,
    created_at timestamptz
) TABLESPACE pg_default;

CREATE INDEX lesson04_customer_idx
    ON lesson04_orders (customer_id, created_at DESC)
    TABLESPACE lesson04_fast;

SELECT c.oid, c.relname, pg_relation_filepath(c.oid) AS path
FROM pg_class AS c
WHERE c.oid IN ('lesson04_orders'::regclass,
                'lesson04_customer_idx'::regclass);
~~~

Expect a heap path under `base/` and an index path under `pg_tblspc/`. Now move only the heap and repeat the path query.

~~~sql
ALTER TABLE lesson04_orders SET TABLESPACE lesson04_fast;
~~~

The heap now resolves through the custom location. Its index stays at its previous path. Move the index independently and inspect the paths again.

~~~sql
ALTER INDEX lesson04_customer_idx SET TABLESPACE pg_default;
~~~

The index returns to the database's default location while the heap remains on the fast volume. The table and index OIDs remain stable across these moves.

To clean up only the disposable lab objects, drop the lab table, which owns its index. Run DROP TABLESPACE separately as the tablespace owner after confirming it is empty across all databases.

~~~sql
DROP TABLE lesson04_orders;
DROP TABLESPACE lesson04_fast;
~~~

## Production migration and failure modes

An ordinary `ALTER TABLE ... SET TABLESPACE` takes ACCESS EXCLUSIVE on the table. It blocks ordinary reads and writes while the move runs. Waiting for that lock can also create a queue behind the DDL. A lock timeout limits acquisition time. Once acquired, the copy can still run for a long time.

For a 2 TiB heap at a measured effective copy rate of 400 MiB/s, copying alone takes about 87 minutes. This estimate excludes lock acquisition, competing I/O, additional relations and replication effects. If checkout permits 30 seconds of interruption, that move cannot meet the objective. For a partitioned workload, place new partitions appropriately and schedule individual historical leaf moves within measured windows.

| Failure or constraint | Design response |
|---|---|
| Destination fills during migration | Budget for old and new copies during the move. Include associated storage, WAL growth and replica headroom. |
| Historical volume disappears | Even cold data can affect startup or recovery of the whole cluster. Give every permanent tablespace storage appropriate to the service availability objective. |
| Standby lacks the intended directory | Provision compatible paths and permissions before replaying tablespace creation. Test creation and failover on a representative topology. |
| Backup captures only PGDATA | Include every tablespace in the physical backup. For plain-format pg_basebackup, use tablespace mapping when paths differ. Rehearse a restore and read objects from every location. |
| Latency remains high after the move | Compare query plans, buffer reads, I/O timings, device queue depth, WAL flush latency and application p99 under comparable load. |

## Architect decision

For the order service, I would first measure checkout during the finance scan. If the two workloads compete for storage and orders are already time-partitioned, placing older leaf partitions on a separate capacity tier is a testable change. If the contention is CPU or shared cache pressure, moving files alone leaves those resources shared.

The acceptance test is a checkout latency improvement under realistic concurrent load, a finance report that still finishes on time, and a successful restore within the recovery objective. A tablespace changes where bytes live. The recovery plan must still account for the whole cluster.

## PostgreSQL 18 references

- [Tablespaces and operational constraints](https://www.postgresql.org/docs/18/manage-ag-tablespaces.html)
- [Database file layout](https://www.postgresql.org/docs/18/storage-file-layout.html)
- [CREATE TABLESPACE](https://www.postgresql.org/docs/18/sql-createtablespace.html)
- [ALTER TABLE](https://www.postgresql.org/docs/18/sql-altertable.html) and [ALTER INDEX](https://www.postgresql.org/docs/18/sql-alterindex.html)
- [Physical backups and tablespace mapping](https://www.postgresql.org/docs/18/app-pgbasebackup.html)
