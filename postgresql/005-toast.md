# Question 005 | Explain TOAST in PostgreSQL

[Interview index](README.md) · [004 Tablespaces](004-tablespaces.md) · [006 VACUUM](006-vacuum.md)

## Interview-ready answer

TOAST stands for **The Oversized-Attribute Storage Technique**. PostgreSQL requires each heap tuple to fit on one page, typically 8 KiB. To accommodate large variable-length values such as text, bytea and jsonb, PostgreSQL can compress individual attributes, store them in chunks in a related table, or do both. An externally stored value leaves an 18-byte pointer in the main tuple.

The key design question is how often a request needs the large value and how often it changes. A status lookup can read a compact heap tuple without fetching the payload. Replacing a single field inside a large JSONB document can require rebuilding the document, writing new chunks and eventually cleaning up the old ones.

## 1. Follow a 64 KiB event through storage

Consider an event consumer that saves an immutable message and updates its delivery status after each attempt.

~~~sql
CREATE TABLE delivery_event (
    event_id bigint PRIMARY KEY,
    status text NOT NULL,
    attempts integer NOT NULL DEFAULT 0,
    payload jsonb NOT NULL
);
~~~

Assume the JSONB value occupies 64 KiB before compression. The following sizes are illustrative.

1. PostgreSQL forms the heap tuple. With the usual 8 KiB build, TOAST processing starts when the **whole tuple** exceeds roughly 2 KiB. Several medium-sized attributes can trigger it together.
2. Under the usual EXTENDED policy, PostgreSQL tries compression. Suppose the payload compresses to 12 KiB. The tuple is still too large, so PostgreSQL moves the compressed value out of line.
3. It splits the stored representation into chunks of roughly 2,000 bytes each. A 12 KiB representation needs about seven chunks. Each chunk is a row in the table's associated TOAST relation.
4. The main tuple retains the small external pointer. The pointer identifies the TOAST relation and value and records size and compression information.

~~~text
Main heap row
+----------+---------+----------+------------------+
| event_id | status  | attempts | payload pointer  |
| 4711     | PENDING | 0        | value ID 913     |
+----------+---------+----------+---------+--------+
                                          |
                        TOAST index (chunk_id, chunk_seq)
                                          |
                +----------+-----------+----------------+
                | chunk_id | chunk_seq | chunk_data     |
                +----------+-----------+----------------+
                |      913 |         0 | first bytes    |
                |      913 |         1 | next bytes     |
                |      ... |       ... | ...            |
                |      913 |         6 | remaining bytes|
                +----------+-----------+----------------+
~~~

The unique index lets PostgreSQL locate one value's chunks in sequence. Multiple chunks can share a page. Seven chunks therefore do not imply seven physical reads. Both the TOAST heap and its index use [shared buffers](003-shared-buffers.md).

A highly repetitive 64 KiB value might compress enough to remain inline. An already compressed payload might move out of line with little size reduction. **Compression and external storage are separate decisions.** The approximate 2 KiB threshold is neither a per-column limit nor a guarantee of external storage.

## 2. Which operations pay for the payload?

| Operation | Typical work for an external payload |
|---|---|
| SELECT status, attempts | Reads the requested metadata. The payload can stay external. |
| SELECT payload returned to a client | Fetches chunks, reconstructs the value, decompresses if needed and converts it to the requested output format. |
| SELECT payload->>'tenant_id' | Ordinary JSONB field extraction generally detoasts the document even for a short result. |
| UPDATE attempts = attempts + 1 | Creates a new heap version and normally reuses the unchanged external pointer. |
| UPDATE payload = jsonb_set(...) | Constructs a replacement JSONB value. If stored externally, it generally gets a new set of chunks. |

Detoasting means obtaining the representation that a function needs. Some operations can use the pointer metadata alone. For instance, PostgreSQL can determine the byte length of external text without reconstructing the entire string. Other operations require the full value.

### Why a fast execution plan can accompany a slow endpoint

A plain EXPLAIN ANALYZE can discard a projected payload before converting it to client output. A production request must pay for that conversion. PostgreSQL 18 supports SERIALIZE TEXT or SERIALIZE BINARY to measure this work. Neither option measures network transfer, driver decoding or application JSON parsing.

## 3. Storage policies

| Policy | Compression | External storage | Use case |
|---|---|---|---|
| PLAIN | No | No | Fixed-width types or values guaranteed to fit inline |
| MAIN | Yes | Last resort | Prefer inline access when the value usually compresses well |
| EXTERNAL | No | Yes | Already compressed bytes or frequent slices of large text or bytea |
| EXTENDED | Yes | Yes | Usual starting point for text, bytea and jsonb |

EXTERNAL can make a substring operation cheaper because PostgreSQL can fetch the relevant range of an uncompressed external value. The trade-off is potentially more storage and I/O for full reads. It does not give JSONB arbitrary field-level access to external chunks.

~~~sql
-- Illustrative alternatives for future writes, evaluated independently.
ALTER TABLE delivery_event ALTER COLUMN payload SET STORAGE EXTENDED;
ALTER TABLE delivery_event ALTER COLUMN payload SET COMPRESSION lz4;
~~~

LZ4 requires a PostgreSQL build with LZ4 support. PostgreSQL also supports pglz. Check `SHOW default_toast_compression` for the default method. Policy changes leave existing values in their current representation. An update that reuses an external pointer can preserve the old compression method.

The table option `toast_tuple_target` adjusts the tuple size PostgreSQL aims for during TOAST processing. A smaller target can increase main-heap density at the cost of additional external access. Measure both metadata-only and payload-heavy paths before changing it.

## 4. Lab | Observe compression, placement and reads

These PostgreSQL 18 examples have not been executed against a live server. Run the lab in one fresh session. The temporary tables disappear when the session ends.

### Build a controlled comparison

~~~sql
CREATE TEMP TABLE toast05 (
    id integer PRIMARY KEY,
    status text,
    payload text
);

-- Highly compressible text, 64 KiB.
INSERT INTO toast05 VALUES (1, 'NEW', repeat('A', 65536));

-- Same logical length, with less repetition.
INSERT INTO toast05
SELECT 2, 'NEW', string_agg(md5(n::text), '' ORDER BY n)
FROM generate_series(1, 2048) AS g(n);

-- Remove the compression option for a new copy of row 1.
ALTER TABLE toast05 ALTER COLUMN payload SET STORAGE EXTERNAL;
INSERT INTO toast05 VALUES (3, 'NEW', repeat('A', 65536));

SELECT id, octet_length(payload) AS logical_bytes,
       pg_column_size(payload) AS stored_value_bytes,
       pg_column_compression(payload) AS compression
FROM toast05 ORDER BY id;
~~~

Expect 65,536 logical bytes for all three rows. Row 1 should compress substantially. Row 2 usually compresses poorly. Row 3 must use external storage because its uncompressed value cannot fit on the page. Changing the policy before row 3 leaves row 1 intact.

For an external column, pg_column_size reports the stored value size, excluding the overhead of chunk rows and their index. It does not return the 18-byte pointer size. A null compression method alone cannot distinguish an inline value from an external one.

### Find the associated relation

~~~sql
SELECT c.oid::regclass AS main_table,
       c.reltoastrelid::regclass AS toast_table,
       pg_relation_size(c.oid) AS main_heap_bytes,
       pg_relation_size(c.reltoastrelid) AS toast_heap_bytes,
       pg_indexes_size(c.reltoastrelid) AS toast_index_bytes,
       pg_total_relation_size(c.oid) AS total_bytes
FROM pg_class AS c
WHERE c.oid = 'toast05'::regclass;
~~~

The main heap can occupy a single page while its external data spans many pages. The total already includes TOAST storage, indexes and auxiliary forks. Adding the TOAST size to that total would double-count it.

### Compare the same row with different projections

~~~sql
EXPLAIN (ANALYZE, BUFFERS, SERIALIZE TEXT)
SELECT id, status FROM toast05 WHERE id = 3;

EXPLAIN (ANALYZE, BUFFERS)
SELECT id, status, payload FROM toast05 WHERE id = 3;

EXPLAIN (ANALYZE, BUFFERS, SERIALIZE TEXT)
SELECT id, status, payload FROM toast05 WHERE id = 3;
~~~

Compare the second and third plans first. They project identical columns. The final plan also performs output conversion, which forces the external text to be fetched. Look for serialization time, output volume and additional buffer accesses. Temporary relations report **local** buffers. A warm cache can turn reads into hits while leaving reconstruction and output work intact.

The first and third plans show the effect of changing the API projection. Repeat with representative production payloads before drawing latency conclusions from a three-row lab.

## 5. Write amplification and MVCC

Suppose the service updates 2,000 delivery attempts per second. The average stored external document is 32 KiB. Putting the retry counter inside the JSONB document means each attempt can replace the whole value.

~~~text
2,000 replacements/s x 32 KiB = 62.5 MiB/s
62.5 MiB/s x 3,600 s          = 219.7 GiB/hour
~~~

This estimates newly stored payload bytes before chunk headers and indexes. WAL volume, physical device traffic and net growth require separate measurements. If old snapshots keep prior versions visible, [VACUUM](006-vacuum.md) must defer reclaiming the corresponding obsolete chunks.

Keeping attempts in a separate scalar column on the same row lets PostgreSQL normally reuse the immutable payload. A new main-heap tuple is still required by [MVCC](001-mvcc.md). Whether that update also avoids new main-table index entries depends on HOT eligibility. Reusing an external value and performing a HOT update are independent optimizations.

## 6. Production diagnosis

Start with the relations that own the most TOAST storage. This read-only query covers ordinary user tables, including leaf partitions.

~~~sql
SELECT s.schemaname, s.relname,
       pg_size_pretty(pg_relation_size(c.oid)) AS main_heap,
       pg_size_pretty(pg_total_relation_size(c.reltoastrelid)) AS toast_with_index,
       t.n_dead_tup AS estimated_dead_chunks,
       t.last_autovacuum AS toast_last_autovacuum,
       io.toast_blks_read, io.toast_blks_hit,
       io.tidx_blks_read, io.tidx_blks_hit
FROM pg_stat_user_tables AS s
JOIN pg_class AS c ON c.oid = s.relid
LEFT JOIN pg_stat_all_tables AS t ON t.relid = c.reltoastrelid
LEFT JOIN pg_statio_user_tables AS io ON io.relid = c.oid
WHERE c.reltoastrelid <> 0
ORDER BY pg_total_relation_size(c.reltoastrelid) DESC
LIMIT 20;
~~~

Compare counter deltas over the same workload interval. A single document can produce many dead chunks. A large TOAST relation can also contain perfectly healthy live data. Use changes in storage, dead tuples, vacuum activity and request latency together.

| Observation | Next test |
|---|---|
| List endpoint slows down after an ORM change | Inspect the generated projection. Compare metadata-only and full-output plans with serialization enabled. |
| WAL increases after adding a retry field to JSONB | Replay the same updates against a scalar counter in staging. Compare WAL bytes per update and TOAST growth. Use a regular logged table for this test. |
| TOAST grows while the main heap stays small | Check payload size distribution, retention horizons and the TOAST relation's own vacuum statistics. |
| Fast lookup still consumes high CPU | Measure decompression, JSONB extraction, output conversion and application decoding separately. |

## Architect decision

For the event consumer, keep the immutable message in the same row initially. Store mutable delivery state and frequently filtered identifiers in typed columns. Use explicit projections for lists and fetch the payload only on the detail path. A separate payload table becomes useful when access controls, retention periods or ownership differ. Moving bytes to object storage introduces a separate consistency and recovery problem that needs an explicit design.

The most revealing benchmark holds the business operation constant and changes only the data model. Compare one retry recorded inside JSONB with one retry recorded in a scalar column. Measure p99 latency, WAL bytes per retry, TOAST growth and vacuum work over a sustained run.

## PostgreSQL 18 references

- [TOAST storage, pointers and policies](https://www.postgresql.org/docs/18/storage-toast.html)
- [ALTER TABLE storage and compression options](https://www.postgresql.org/docs/18/sql-altertable.html)
- [EXPLAIN serialization and buffers](https://www.postgresql.org/docs/18/sql-explain.html)
- [Relation and column size functions](https://www.postgresql.org/docs/18/functions-admin.html#FUNCTIONS-ADMIN-DBSIZE)
- [Table and index I/O statistics](https://www.postgresql.org/docs/18/monitoring-stats.html)
- [Heap TOAST implementation](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/heap/heaptoast.c) and [detoasting implementation](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/common/detoast.c)
