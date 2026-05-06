# Database Performance Expert Q&A — SQL & NoSQL (100 Questions)

> **Scope:** Covers performance tuning, optimization, and best practices across **SQL** (PostgreSQL, MySQL) and **NoSQL** (MongoDB, Redis, Cassandra, DynamoDB, Elasticsearch).

---

## General Database Performance Concepts

### 1. What is query latency vs throughput?
**Answer:** Latency: time for a single query to complete (ms/μs). Throughput: queries processed per second (QPS/TPS). Often inversely related — optimizing one may hurt the other. Monitor both. P99 latency (99th percentile) more meaningful than average. SLA typically defines acceptable latency.

### 2. What is the working set?
**Answer:** Subset of data actively accessed by queries. If working set fits in memory (buffer pool, cache), performance is good. If not, disk I/O dominates. SQL: `shared_buffers` (PostgreSQL), `innodb_buffer_pool_size` (MySQL). NoSQL: WiredTiger cache (MongoDB), Redis memory. Monitor cache/buffer hit ratios.

### 3. What is a database bottleneck?
**Answer:** Resource limiting overall performance. Common bottlenecks: CPU (complex queries, sorting), Memory (cache misses, swapping), Disk I/O (random reads, writes), Network (replication lag, large result sets), Locks/Contention (concurrent writes). Identify with profiling tools before optimizing.

### 4. What is IOPS and why does it matter?
**Answer:** Input/Output Operations Per Second — measure of storage speed. Random IOPS critical for databases (index lookups, random reads). HDD: ~100-200 IOPS. SSD: 10,000-100,000+ IOPS. NVMe: 100,000-1,000,000+ IOPS. Directly impacts query performance for disk-bound workloads.

### 5. What is the difference between random and sequential I/O?
**Answer:** Sequential: reading/writing contiguous blocks (table scans, WAL writes) — HDDs handle well. Random: accessing scattered blocks (index lookups, joining) — SSDs dramatically faster. Database design affects I/O pattern. Clustered indexes improve sequential access. SSDs reduce random I/O penalty.

### 6. What is database caching?
**Answer:** Storing frequently accessed data in memory. Layers: database internal cache (buffer pool), application cache (Redis, Memcached), query result cache, OS page cache. Cache hit ratio = (cache hits) / (cache hits + misses). Target >99% for hot data. Invalidation strategy critical.

### 7. What is connection pooling?
**Answer:** Reusing database connections instead of creating new ones per request. Each connection consumes memory (5-10MB for PostgreSQL). Tools: PgBouncer (PostgreSQL), ProxySQL (MySQL), driver-level pooling (MongoDB, Redis). Pool sizes: typically CPU cores × 2-4. Essential for high-concurrency applications.

### 8. What is database profiling?
**Answer:** Identifying slow queries and resource usage. SQL: `EXPLAIN ANALYZE`, slow query log, `pg_stat_statements`, Performance Schema. NoSQL: MongoDB profiler, Redis `SLOWLOG`, Cassandra tracing. Steps: identify slow queries → analyze execution plan → optimize (index, rewrite, schema change).

### 9. What is vertical vs horizontal scaling?
**Answer:** Vertical (scale up): bigger machine — more CPU, RAM, faster storage. Simpler, limited ceiling. Horizontal (scale out): more machines — sharding, replicas. Complex, nearly unlimited scale. SQL traditionally vertical (read replicas for reads). NoSQL designed for horizontal (MongoDB sharding, Cassandra, DynamoDB).

### 10. What is read vs write optimization trade-off?
**Answer:** Read-optimized: more indexes, denormalization, materialized views, caching — faster reads, slower writes, more storage. Write-optimized: fewer indexes, normalized schema, append-only — faster writes, slower reads. Most systems are read-heavy (80-90% reads). Choose based on workload profile.

## Indexing Performance

### 11. What is the cost of maintaining indexes?
**Answer:** Every INSERT/UPDATE/DELETE must update all affected indexes. More indexes = slower writes. Each index consumes storage. Index maintenance (fragmentation, rebuild). Rule: add indexes for query patterns, remove unused ones. Monitor unused indexes: `pg_stat_user_indexes` (PostgreSQL), `$indexStats` (MongoDB).

### 12. How to identify missing indexes?
**Answer:** SQL: `EXPLAIN` shows sequential scans, `pg_stat_user_tables.seq_scan` count (PostgreSQL), `sys.statements_with_full_table_scans` (MySQL). MongoDB: `explain()` shows `COLLSCAN`. Slow query logs reveal candidates. Automated: `pg_qualstats` + `hypopg` (PostgreSQL), MongoDB Atlas Performance Advisor.

### 13. How to identify unused indexes?
**Answer:** PostgreSQL: `SELECT * FROM pg_stat_user_indexes WHERE idx_scan = 0`. MySQL: `sys.schema_unused_indexes`. MongoDB: `db.col.aggregate([{$indexStats: {}}])` — check `accesses.ops`. Remove unused indexes to improve write performance. Monitor for several weeks before dropping.

### 14. What is index selectivity?
**Answer:** Ratio of distinct values to total rows. High selectivity (close to 1.0): good for indexing (e.g., email, user_id). Low selectivity (e.g., boolean, gender): poor index candidate — optimizer may prefer table scan. Composite indexes can improve selectivity: `(low_selectivity, high_selectivity)`.

### 15. What is a composite/compound index ordering strategy?
**Answer:** SQL: most selective column first for equality, then range columns. Use leftmost prefix rule. MongoDB ESR rule: Equality → Sort → Range. PostgreSQL: order affects covering index and index-only scans. Test with `EXPLAIN ANALYZE` / `explain("executionStats")`. Column order significantly impacts performance.

### 16. What is index-only scan / covered query?
**Answer:** Query satisfied entirely from index without accessing table/document. PostgreSQL: "Index Only Scan" in EXPLAIN. MySQL: "Using index" in Extra. MongoDB: `totalDocsExamined: 0`. Requires all SELECT/projected fields in index. Fastest read pattern. Use `INCLUDE` clause (PostgreSQL) for non-key columns.

### 17. What is partial/filtered index?
**Answer:** Index only a subset of rows/documents. PostgreSQL: `CREATE INDEX idx ON t(col) WHERE status = 'active'`. MongoDB: `createIndex({email: 1}, {partialFilterExpression: {status: "active"}})`. Smaller, faster, less maintenance. Query must match filter to use index.

### 18. What is index bloat and how to fix it?
**Answer:** Wasted space in indexes from UPDATE/DELETE operations. PostgreSQL: monitor with `pgstattuple`, fix with `REINDEX CONCURRENTLY`. MySQL: `OPTIMIZE TABLE` or `ALTER TABLE ... FORCE`. MongoDB: `db.col.reIndex()` (blocking) or compact. Bloated indexes waste memory and slow queries.

### 19. What is a covering index with INCLUDE columns?
**Answer:** PostgreSQL 11+: `CREATE INDEX idx ON t(a, b) INCLUDE (c, d)`. Key columns (a, b) for lookup, included columns (c, d) for data retrieval without heap access. Included columns not used for sorting/filtering. Smaller than full compound index. MySQL equivalent: just add columns to compound index.

### 20. How does index type affect performance?
**Answer:** B-tree: general purpose, range queries, sorting — default choice. Hash: equality only, O(1) lookup (PostgreSQL, MongoDB hashed). GIN: multi-value (arrays, JSONB, full-text) — PostgreSQL. GiST: geometric, range types. BRIN: sequential data (timestamps) — tiny index, great for time-series. Choose type matching query pattern.

## Query Optimization — SQL

### 21. How to read an EXPLAIN plan?
**Answer:** Key elements: access type (Seq Scan, Index Scan), cost estimates (startup..total), rows estimate, actual time (with ANALYZE), buffers (with BUFFERS). Look for: sequential scans on large tables, high row estimates vs actual, nested loop with large outer, Sort/Hash operations exceeding work_mem.

### 22. What causes a query to ignore an index?
**Answer:** Reasons: low selectivity (optimizer prefers seq scan), function on indexed column (`WHERE UPPER(name) = 'X'`), type mismatch, outdated statistics, small table (seq scan cheaper), `OR` conditions across different columns. Fix: expression index, update statistics (`ANALYZE`), rewrite query.

### 23. What is query plan caching?
**Answer:** PostgreSQL: prepared statements cache plans (generic vs custom after 5 executions). MySQL: no query cache in 8.0 (removed). Cached plans skip parsing/planning overhead. Risk: generic plan suboptimal for skewed data. `plan_cache_mode` controls behavior. Monitor with `pg_prepared_statements`.

### 24. What are common SQL anti-patterns that hurt performance?
**Answer:** `SELECT *` (fetches unnecessary columns), `OR` conditions (prevents index use), correlated subqueries (row-by-row execution), `NOT IN` with NULLs, implicit type conversion, `LIKE '%prefix'` (no index), `ORDER BY RAND()` (full scan + sort), missing LIMIT on large result sets. Rewrite using joins, EXISTS, proper indexing.

### 25. How to optimize JOIN performance?
**Answer:** Ensure join columns are indexed. Choose correct join type (INNER vs LEFT). Order matters for nested loops (small driving table). PostgreSQL: Hash Join for equi-joins, Merge Join for sorted data, Nested Loop for small sets. MySQL 8.0: Hash Join for no-index joins. Avoid joining on expressions.

### 26. What is a materialized view for performance?
**Answer:** Pre-computed query results stored as table. PostgreSQL: `CREATE MATERIALIZED VIEW mv AS SELECT...`. `REFRESH MATERIALIZED VIEW CONCURRENTLY` (no lock). MySQL: simulate with tables + scheduled refresh. Trade-off: storage and refresh cost vs read speed. Ideal for complex aggregations, dashboards.

### 27. How to optimize GROUP BY and aggregation?
**Answer:** Index on GROUP BY columns enables index scan. HashAggregate if `work_mem` sufficient, else disk sort. PostgreSQL: parallel aggregation for large datasets. Partial aggregation with partitioning. Pre-aggregate in materialized views. Avoid `HAVING` for filtering that can be in `WHERE`.

### 28. How to optimize LIKE queries?
**Answer:** `LIKE 'prefix%'`: uses B-tree index (range scan). `LIKE '%suffix'`: no index, full scan. `LIKE '%middle%'`: no index. Solutions: trigram index (`pg_trgm` extension, GIN), full-text search index, reverse index for suffix search. MySQL: FULLTEXT index for text search.

### 29. What is the impact of data types on performance?
**Answer:** Integer joins/indexes faster than string. `UUID` indexes larger and slower than `BIGINT` (random inserts, page splits). `TIMESTAMP` more efficient than `TEXT` dates. `NUMERIC` slower than `INTEGER`/`FLOAT`. Fixed-length types avoid overhead. Choose smallest sufficient type. Affects index size, cache efficiency.

### 30. How does table partitioning improve SQL performance?
**Answer:** Partition pruning: planner skips irrelevant partitions (dramatic improvement for range queries on partition key). Parallel operations per partition. Independent maintenance (VACUUM, reindex per partition). Data lifecycle (DROP old partitions vs DELETE). PostgreSQL: declarative partitioning. MySQL: RANGE, LIST, HASH.

## Query Optimization — NoSQL

### 31. How to optimize MongoDB queries?
**Answer:** Use `explain("executionStats")` for every slow query. Target: `totalDocsExamined` close to `nReturned`. Create compound indexes matching query patterns (ESR rule). Use projections to limit returned fields. Avoid `$where` and JavaScript execution. Use `$match` early in aggregation pipelines.

### 32. What is the MongoDB query planner?
**Answer:** Evaluates candidate plans by running them in parallel (race). Winning plan cached. Cache invalidated on: index changes, collection changes, `planCacheClear()`. `explain("allPlansExecution")` shows all candidates. If wrong plan wins: check index hints, review data distribution.

### 33. How to optimize MongoDB aggregation pipelines?
**Answer:** Place `$match` and `$project` early (reduces documents through pipeline). `$match` first stage can use indexes. Avoid `$unwind` on large arrays (creates document explosion). Use `$group` with `$sum`/`$avg` for aggregation (not `$push` all documents). Memory limit: 100MB per stage (use `allowDiskUse` for larger).

### 34. How to optimize Redis performance?
**Answer:** Use appropriate data structures (Hashes vs separate keys for objects). Pipeline commands to reduce round-trips (5-10x throughput). Avoid `KEYS *` (use `SCAN`). Use `EXPIRE` aggressively. Monitor: `INFO memory`, `SLOWLOG GET`. Avoid large keys/values. Use Lua scripts for atomic multi-step operations.

### 35. How to optimize Cassandra read performance?
**Answer:** Design tables around query patterns (one table per query). Use partition key in WHERE clause (avoids scatter-gather). Keep partitions bounded (<100MB). Use clustering keys for range queries within partition. Avoid `ALLOW FILTERING` (full table scan). Use prepared statements. Choose appropriate consistency level.

### 36. How to optimize DynamoDB performance?
**Answer:** Design for access patterns (single-table design). Use partition key in every query. GSI for alternate access patterns. Avoid scans — use queries. Use `ProjectionExpression` to limit returned attributes. Batch operations (`BatchGetItem`). Enable DAX for read-heavy caching. Monitor consumed capacity.

### 37. How to optimize Elasticsearch queries?
**Answer:** Use `filter` context instead of `query` (cacheable, no scoring). Avoid wildcards at beginning of terms. Use `keyword` fields for exact matching. Limit returned fields with `_source`. Use `routing` for data locality. Increase `refresh_interval` for write-heavy indexes. Pre-warm caches.

### 38. What is denormalization for NoSQL performance?
**Answer:** Duplicate data to avoid joins/lookups. MongoDB: embed frequently-read related data. Cassandra: one table per query pattern with duplicated data. DynamoDB: composite sort keys for multiple access patterns. Trade-off: write complexity and storage for read speed. Update all copies on changes.

### 39. What is the N+1 query problem in NoSQL?
**Answer:** Fetching a list (1 query), then individually fetching related data for each item (N queries). Example: get users, then get each user's orders separately. Solutions: embed related data, batch reads (`$lookup` in MongoDB, `BatchGetItem` in DynamoDB), application-level batch joining.

### 40. How to handle hot partitions/keys?
**Answer:** MongoDB: choose high-cardinality shard key, use hashed sharding. Cassandra: avoid low-cardinality partition keys, add bucket suffix. DynamoDB: write sharding (add random suffix to partition key), adaptive capacity handles some skew. Redis: split hot keys across multiple keys. Monitor and redesign if needed.

## Memory & Buffer Management

### 41. How to tune PostgreSQL shared_buffers?
**Answer:** Main cache for data pages. Start: 25% of RAM (dedicated server). Monitor cache hit ratio: `SELECT sum(blks_hit)/(sum(blks_hit)+sum(blks_read)) FROM pg_stat_database`. Target >99%. Too high: reduces OS page cache. Combined with `effective_cache_size` (50-75% RAM, hint to planner, not allocation).

### 42. How to tune MySQL InnoDB buffer pool?
**Answer:** `innodb_buffer_pool_size`: 70-80% of RAM on dedicated server. Monitor: `SHOW ENGINE INNODB STATUS` → Buffer pool hit rate. `innodb_buffer_pool_instances` (default 8 if >1GB): reduces mutex contention. `innodb_buffer_pool_dump_at_shutdown/load_at_startup` for warm restart. Most critical MySQL tuning parameter.

### 43. How to tune MongoDB WiredTiger cache?
**Answer:** Default: 50% of (RAM − 1GB). Don't exceed 80% of RAM (leave room for OS cache, connections). Monitor: `db.serverStatus().wiredTiger.cache` — `bytes currently in the cache` vs `maximum bytes configured`. High eviction rate = cache too small. OS filesystem cache also helps (double caching).

### 44. What is memory pressure in databases?
**Answer:** When working set exceeds available cache, causing excessive disk I/O. Symptoms: high disk read IOPS, increasing query latency, swap usage, cache eviction rate spikes. Solutions: increase memory, reduce working set (archiving), add read replicas, optimize queries to access less data, add indexes for targeted access.

### 45. How to tune work_mem / sort_buffer_size?
**Answer:** PostgreSQL `work_mem`: memory per sort/hash operation. Default 4MB, often too low. Set per session for large queries. Total: `work_mem × concurrent operations × joins per query`. MySQL `sort_buffer_size`: per-session sort memory. Too high × many connections = OOM. Monitor Sort_merge_passes (MySQL), disk sorts in EXPLAIN (PostgreSQL).

### 46. What is Redis memory optimization?
**Answer:** Choose right data structure (Hashes with `hash-max-ziplist-entries` for small objects). Set `maxmemory` with eviction policy (`allkeys-lru` for cache). Compress values application-side. Use short key names at scale. `MEMORY USAGE key` for per-key analysis. `redis-cli --bigkeys` to find large keys. Monitor fragmentation ratio.

## Write Performance

### 47. How to optimize bulk inserts in SQL?
**Answer:** PostgreSQL: `COPY` command (fastest), multi-row INSERT, disable indexes during load, increase `maintenance_work_mem`, `wal_level=minimal` during bulk load, `synchronous_commit=off`. MySQL: `LOAD DATA INFILE`, multi-row INSERT, disable keys (`ALTER TABLE DISABLE KEYS`), increase `innodb_log_buffer_size`. Batch commits.

### 48. How to optimize write-heavy workloads in PostgreSQL?
**Answer:** Tune: `wal_level`, `synchronous_commit` (off for speed, risk 1s data), `checkpoint_timeout` (increase for fewer checkpoints), `max_wal_size`. Use `UNLOGGED` tables for ephemeral data. Batch commits. Reduce index count. Partitioning for concurrent writes. Async commit for non-critical writes.

### 49. How to optimize write-heavy workloads in MySQL?
**Answer:** `innodb_flush_log_at_trx_commit=2` (flush per commit, fsync per second). Increase `innodb_log_file_size` (reduce checkpoint frequency). `innodb_io_capacity` and `innodb_io_capacity_max` for SSDs. `innodb_flush_method=O_DIRECT` (avoid double buffering). Group commits. Reduce secondary indexes.

### 50. How to optimize MongoDB write performance?
**Answer:** Use `insertMany()` with `ordered: false` for parallel inserts. Lower write concern `{w: 1}` if durability trade-off acceptable. Use bulk operations (`bulkWrite()`). Avoid large array pushes (document migration). Pre-allocate documents. Shard for write scaling. Use hashed shard key for even distribution.

### 51. How does write amplification affect performance?
**Answer:** Single logical write causes multiple physical writes. SQL: data page + index pages + WAL + doublewrite buffer. MongoDB: journal + data + indexes. Cassandra: memtable + commit log + compaction. More indexes = more amplification. SSDs have write endurance limits. Minimize indexes for write-heavy tables.

### 52. What is WAL/journal tuning for write performance?
**Answer:** PostgreSQL: increase `max_wal_size` (fewer checkpoints), `checkpoint_completion_target=0.9` (spread writes). MySQL: increase `innodb_log_file_size`. MongoDB: journal commits every 100ms (configurable via `storage.journal.commitIntervalMs`). Larger WAL/journal = less frequent flushes = better write throughput, longer recovery.

### 53. What is batch commit optimization?
**Answer:** Commit multiple operations in single transaction instead of one-by-one. Reduces fsync overhead dramatically. PostgreSQL: `BEGIN; INSERT...; INSERT...; COMMIT;`. MongoDB: `bulkWrite()`. Redis: `MULTI/EXEC` or pipelining. Trade-off: larger transactions hold locks longer. Optimal batch: 100-1000 operations.

## Read Performance

### 54. How to optimize read-heavy workloads?
**Answer:** Add read replicas (SQL replication, MongoDB secondaries). Implement caching layer (Redis, Memcached). Use covering indexes/index-only scans. Materialized views for complex aggregations. Connection pooling. Query result pagination (LIMIT/OFFSET or cursor-based). CDN for static content.

### 55. What is cursor-based vs offset-based pagination?
**Answer:** OFFSET: `SELECT * FROM t ORDER BY id LIMIT 10 OFFSET 10000` — slow for large offsets (scans 10010 rows). Cursor-based: `WHERE id > last_seen_id ORDER BY id LIMIT 10` — consistent O(1) performance using index. MongoDB: `find({_id: {$gt: lastId}}).limit(10)`. Always prefer cursor-based for large datasets.

### 56. How to optimize count queries?
**Answer:** `SELECT COUNT(*)` requires full table/index scan. PostgreSQL: `pg_class.reltuples` for estimate. MySQL InnoDB: approximate count. MongoDB: `estimatedDocumentCount()` (metadata) vs `countDocuments()` (accurate but slower). Cassandra: avoid COUNT (scatter-gather). Maintain counter tables for exact counts.

### 57. How to optimize EXISTS vs IN vs JOIN?
**Answer:** `EXISTS`: stops at first match (good for checking existence). `IN` with subquery: may materialize entire subquery. `JOIN`: returns all matches. For "does related record exist?": use `EXISTS`. For filtering by set of values: `IN` with literal list. PostgreSQL optimizer often converts between them. Test with EXPLAIN.

### 58. What is predicate pushdown?
**Answer:** Pushing filter conditions down to the storage engine or earlier in the query plan. SQL: optimizer pushes WHERE conditions before JOIN. PostgreSQL: FDW pushdown to remote server. MongoDB: `$match` before `$lookup` in aggregation. DynamoDB: KeyConditionExpression vs FilterExpression (filter doesn't reduce RCU).

### 59. How to optimize full-text search performance?
**Answer:** PostgreSQL: GIN index on `tsvector` column, pre-compute tsvector with trigger. MySQL: FULLTEXT index. MongoDB: Atlas Search (Lucene-based, preferred) or text index. Elasticsearch: purpose-built, inverted indexes, BM25 scoring. Avoid `LIKE '%term%'` for full-text — always use proper full-text indexes.

### 60. What is query result caching strategy?
**Answer:** Cache-aside: check cache → miss → query DB → store in cache. TTL-based expiration. Invalidation: on write (event-driven) or time-based. Redis/Memcached as cache layer. Cache keys based on query parameters. Avoid caching highly dynamic or large result sets. Cache warm-up on deployment.

## Concurrency & Locking

### 61. How does MVCC improve read performance?
**Answer:** Multi-Version Concurrency Control: readers don't block writers, writers don't block readers. Each transaction sees consistent snapshot. PostgreSQL: tuple versions with xmin/xmax. MySQL InnoDB: undo log for previous versions. MongoDB: WiredTiger document-level MVCC. Enables high concurrency without read locks.

### 62. What is lock contention and how to reduce it?
**Answer:** Multiple transactions competing for same locks. Symptoms: increasing wait times, deadlocks, throughput drops. Solutions: shorter transactions, access rows in consistent order, use appropriate isolation level (READ COMMITTED vs REPEATABLE READ), reduce hot rows, partition hot tables, use `SKIP LOCKED` for queue patterns.

### 63. How to handle deadlocks?
**Answer:** PostgreSQL/MySQL: detected automatically, one transaction rolled back. Prevention: consistent access ordering, short transactions, minimal lock scope. Detection: `SHOW ENGINE INNODB STATUS` (MySQL), `log_lock_waits` (PostgreSQL). MongoDB: WiredTiger detects and retries. Application: implement retry logic with backoff.

### 64. What is optimistic vs pessimistic concurrency?
**Answer:** Pessimistic: lock resource before modification (`SELECT FOR UPDATE`). Safe but limits concurrency. Optimistic: read, modify, check for conflicts on write (version number/timestamp). Higher concurrency, occasional retries. MongoDB: `findOneAndUpdate` with condition. Redis: `WATCH/MULTI/EXEC`. Choose based on conflict frequency.

### 65. How does isolation level affect performance?
**Answer:** READ COMMITTED (PostgreSQL default): snapshot per statement, less overhead. REPEATABLE READ (MySQL default): snapshot per transaction, more undo log retention. SERIALIZABLE: highest isolation, SSI in PostgreSQL (aborts on conflict), locks in MySQL. Lower isolation = better performance, more anomalies. Choose minimum sufficient level.

## Replication & Scaling Performance

### 66. How to reduce replication lag?
**Answer:** SQL: parallel replication (MySQL `replica_parallel_workers`, PostgreSQL parallel apply for logical replication). Reduce long transactions. Adequate hardware on replica. Network optimization. MongoDB: ensure secondaries have sufficient resources, use `w: "majority"` to slow primary if needed. Monitor lag metrics continuously.

### 67. How to optimize read replica performance?
**Answer:** Ensure replica hardware matches workload. Dedicated replicas for heavy analytics (don't impact OLTP replicas). Index differently on replicas if needed (MySQL). Use connection pooling. Direct long-running queries to replicas. Monitor: `Seconds_Behind_Master` (MySQL), `rs.status()` (MongoDB), `pg_stat_replication` (PostgreSQL).

### 68. How to shard effectively for performance?
**Answer:** Choose shard key matching primary query pattern. MongoDB: high cardinality, even distribution, query isolation. Cassandra: partition key = primary access pattern. DynamoDB: partition key with high cardinality. Avoid cross-shard queries. Monitor shard balance. Use zones/tags for data locality.

### 69. What is read scaling vs write scaling?
**Answer:** Read scaling: add replicas (easy, all databases support). Write scaling: sharding/partitioning (complex). SQL: read replicas for reads, sharding for writes (Vitess, Citus). MongoDB: sharding for both. Cassandra/DynamoDB: designed for both via partitioning. Most apps are read-heavy — start with read replicas.

### 70. How to optimize cross-region database performance?
**Answer:** Reduce cross-region round-trips: local read replicas, caching. Write locality: route writes to nearest primary. MongoDB: zone sharding by region. DynamoDB: global tables (multi-region writes). Cassandra: `LOCAL_QUORUM` consistency. PostgreSQL: logical replication for multi-region. Accept eventual consistency for non-critical reads.

## Storage & Compression

### 71. How does compression affect database performance?
**Answer:** Reduces storage and I/O (fewer pages to read). Trade-off: CPU for compress/decompress. PostgreSQL: TOAST compression (LZ4 in PG14+). MySQL: `ROW_FORMAT=COMPRESSED`, page compression. MongoDB: WiredTiger snappy (default), zstd (better ratio), zlib. Choose: snappy/LZ4 for speed, zstd/zlib for ratio.

### 72. How to manage table/collection bloat?
**Answer:** PostgreSQL: dead tuples from MVCC, fix with `VACUUM` (or `pg_repack` for zero-downtime). MySQL: `OPTIMIZE TABLE` or `ALTER TABLE FORCE`. MongoDB: compact command or initial sync. Cassandra: compaction strategies (STCS, LCS, TWCS). Bloat wastes space, slows sequential scans, increases I/O.

### 73. What is data archival for performance?
**Answer:** Move old/inactive data to archive storage. Keeps working set small, improves cache hit ratio. Strategies: partitioning with partition drop, separate archive tables/collections, cold storage (S3, Glacier). PostgreSQL: partition by date, detach old partitions. MongoDB: TTL indexes or scheduled archival jobs.

### 74. How does disk type affect database performance?
**Answer:** HDD: cheap, slow random I/O (~200 IOPS). SSD: 100-1000x faster random I/O. NVMe: lowest latency, highest IOPS. Impact: index lookups, random reads, checkpoint writes. PostgreSQL `random_page_cost`: 4.0 (HDD) → 1.1 (SSD). MongoDB/MySQL: significant improvement on SSD. Use NVMe for WAL/journal files.

### 75. What is tiered storage?
**Answer:** Different storage classes for hot/warm/cold data. Elasticsearch ILM: hot (NVMe) → warm (SSD) → cold (HDD) → delete. Cassandra TWCS: compaction by time window. DynamoDB: standard → IA table class. MongoDB Atlas: auto-tiering. Reduces cost while maintaining performance for recent data.

## Monitoring & Diagnostics

### 76. What are the key database metrics to monitor?
**Answer:** Query performance: p50/p95/p99 latency, slow query count. Throughput: QPS, TPS. Resources: CPU, memory, disk I/O, connections. Cache: hit ratio, eviction rate. Replication: lag. Locks: wait time, deadlocks. Storage: size growth, bloat. Alerts on: sudden latency increase, connection saturation, replication lag.

### 77. How to use pg_stat_statements for PostgreSQL performance?
**Answer:** Extension tracking query statistics. Top queries by: `total_exec_time`, `calls`, `mean_exec_time`, `rows`. Identifies: slow queries, frequently called queries, queries with high row counts. Reset with `pg_stat_statements_reset()`. Essential for production. Enable in `shared_preload_libraries`.

### 78. How to use Performance Schema for MySQL performance?
**Answer:** Instrumentation framework. Key views: `events_statements_summary_by_digest` (aggregated queries), `data_locks` (current locks), `file_summary_by_instance` (I/O per file). sys schema simplifies: `sys.statements_with_full_table_scans`, `sys.innodb_lock_waits`. Low overhead when focused. Enable specific instruments.

### 79. How to monitor MongoDB performance?
**Answer:** `db.serverStatus()`: connections, operations, cache stats. `db.currentOp()`: running operations. Profiler: `system.profile` for slow ops. `mongostat`/`mongotop` for real-time stats. Atlas: Performance Advisor (index suggestions), Real-Time Performance Panel. `explain()` for individual queries.

### 80. How to identify and fix slow queries?
**Answer:** 1) Enable slow query logging (all databases have this). 2) Aggregate by frequency × duration (highest total time). 3) Run `EXPLAIN ANALYZE` / `explain()`. 4) Check: missing indexes, full scans, large sorts, excessive rows examined. 5) Fix: add index, rewrite query, denormalize, cache. 6) Verify improvement. Iterate.

## Advanced Performance Patterns

### 81. What is connection multiplexing?
**Answer:** PgBouncer transaction-mode pooling: many clients share few database connections. Client gets connection only during transaction, returned after. Reduces connection count from thousands to hundreds. MySQL: ProxySQL connection pooling. MongoDB: driver-level pooling. Critical for serverless/microservice architectures.

### 82. What is query parallelism?
**Answer:** Splitting query work across multiple CPUs. PostgreSQL: parallel seq scan, parallel hash join, parallel aggregate (`max_parallel_workers_per_gather`). MySQL 8.0: limited parallel query. MongoDB: sharded queries parallel across shards. Cassandra: parallel across partitions. Benefits large analytical queries, not small OLTP.

### 83. What is prepared statement performance benefit?
**Answer:** Parse once, execute many — saves parsing/planning overhead. PostgreSQL: `PREPARE stmt AS SELECT...`. MongoDB: driver caches query shapes. MySQL: server-side prepared statements. Parameterized queries also prevent SQL injection. Performance gain: 5-30% for repeated queries. Most ORMs/drivers handle automatically.

### 84. How to optimize time-series data performance?
**Answer:** Use time-based partitioning (PostgreSQL, MySQL) or purpose-built features (MongoDB time-series collections, TimescaleDB). Index on timestamp. Data retention via partition drop (instant) vs DELETE (slow). Compression (columnar for analytics). Downsampling for historical data. Write buffering for high ingestion.

### 85. What is connection warming?
**Answer:** Pre-establishing connections before traffic arrives. Buffer pool warming: PostgreSQL `pg_prewarm`, MySQL `innodb_buffer_pool_dump/load`. Redis: pre-populate cache on startup. MongoDB: initial connection pool establishment. Prevents cold-start latency spikes after restart/deployment.

### 86. How to optimize JSON/JSONB query performance?
**Answer:** PostgreSQL JSONB: GIN index for containment (`@>`), expression index for specific keys (`CREATE INDEX ON t((data->>'email'))`). MongoDB: index specific document paths, wildcard indexes for dynamic schemas. MySQL: multi-valued indexes on JSON arrays (8.0.17+), generated columns + index. Avoid deeply nested JSON queries.

### 87. What is the impact of VACUUM/compaction on performance?
**Answer:** PostgreSQL VACUUM: reclaims dead tuples, updates visibility map — essential but uses I/O. Autovacuum tuning: `autovacuum_vacuum_cost_delay`, `autovacuum_vacuum_cost_limit`. MongoDB compaction: blocks collection. Cassandra compaction: CPU/I/O intensive — choose strategy (LCS for read-heavy, STCS for write-heavy). Schedule during off-peak.

### 88. How to optimize geospatial query performance?
**Answer:** PostgreSQL: PostGIS with GiST/SP-GiST indexes. MongoDB: 2dsphere index for GeoJSON. Elasticsearch: `geo_point`/`geo_shape` with geohash precision. Use bounding box pre-filter + precise calculation. Limit search radius. Store coordinates in proper format (GeoJSON). Index type critical for performance.

### 89. What is query result streaming vs buffering?
**Answer:** Buffering: entire result loaded to memory before returning — OOM risk for large results. Streaming: rows/documents sent as available — lower memory, higher latency per row. PostgreSQL: cursor-based streaming. MongoDB: cursor iteration. MySQL: `useServerPrepStmts=true` + streaming. Use streaming for large result sets.

### 90. How to optimize aggregation/analytics queries?
**Answer:** Pre-aggregate data (materialized views, summary tables). Use columnar storage (PostgreSQL columnar extensions, BigQuery). Partition by time for range queries. Parallel query execution. Approximate algorithms: `HyperLogLog` for distinct count, sampling for estimates. Separate OLTP and OLAP workloads (read replica for analytics).

## Production Best Practices

### 91. What is database capacity planning?
**Answer:** Estimate: data growth rate, query volume growth, peak vs average load. Size: storage (data × replication × growth × headroom), memory (working set + connections), CPU (QPS × complexity), IOPS (read/write pattern). Plan for 2-3x current load. Monitor trends. Auto-scaling where possible (DynamoDB, Atlas).

### 92. How to perform zero-downtime schema migrations?
**Answer:** PostgreSQL: `ALTER TABLE ADD COLUMN` instant (no default pre-11, with volatile default post-11). MySQL: `ALGORITHM=INSTANT` (8.0), `pt-online-schema-change`, `gh-ost`. MongoDB: schema-less — migrate at application level with compatible reads. Always: test on staging, have rollback plan, use online DDL tools.

### 93. What is database connection limits tuning?
**Answer:** PostgreSQL: `max_connections` (each uses ~5-10MB). MySQL: `max_connections`. MongoDB: `maxIncomingConnections`. Set based on: available memory / per-connection cost. Use connection pooling to reduce actual connections. Monitor: active vs idle connections. Kill idle connections: `idle_in_transaction_session_timeout` (PostgreSQL).

### 94. How to handle large DELETE operations efficiently?
**Answer:** Don't DELETE millions of rows in one transaction (locks, WAL bloat, replication lag). Batch: `DELETE FROM t WHERE id IN (SELECT id FROM t WHERE condition LIMIT 1000)`. Loop until 0 affected. PostgreSQL: partition + DROP partition (instant). MongoDB: `deleteMany()` in batches. Add sleep between batches to reduce impact.

### 95. What is query timeout best practice?
**Answer:** Set per-query timeouts to prevent runaway queries. PostgreSQL: `statement_timeout`. MySQL: `max_execution_time` hint. MongoDB: `maxTimeMS()`. Redis: `timeout` config. Default: 30s for web requests, longer for batch. Short timeouts for user-facing queries, longer for analytics. Always have a timeout.

### 96. How to benchmark database performance?
**Answer:** Tools: pgbench (PostgreSQL), sysbench (MySQL), YCSB (NoSQL), redis-benchmark (Redis). Steps: define workload (read/write ratio, query patterns), baseline, change one variable, measure, compare. Metrics: throughput (TPS), latency (p50/p95/p99), resource utilization. Test with production-like data volume.

### 97. What is the impact of network latency on database performance?
**Answer:** Each query = at least one round-trip. 1ms LAN vs 20-50ms cross-region. Chatty applications (many small queries) suffer most. Solutions: connection pooling, batch queries, query coalescing, local read replicas, caching. Place application close to database. Use pipelining (Redis) or multi-statement queries.

### 98. How to optimize backup performance without impacting production?
**Answer:** Use non-blocking backup methods: PostgreSQL `pg_basebackup` with replication slots, MySQL `xtrabackup` (hot backup). MongoDB: filesystem snapshots, `mongodump` from secondary. Backup from read replica. Schedule during low-traffic windows. Compress backups. Incremental backups (pg_basebackup incremental PG17+, xtrabackup incremental).

### 99. What is database observability stack?
**Answer:** Metrics: Prometheus + Grafana (pg_exporter, mysqld_exporter, mongodb_exporter). Logging: slow query logs → ELK/Loki. Tracing: OpenTelemetry for query-level traces across microservices. Dashboards: per-query latency, throughput, errors, saturation. Alerts: latency spikes, replication lag, disk usage. Commercial: Datadog, New Relic, Percona PMM.

### 100. What is a database performance checklist?
**Answer:** 1) Right indexes for query patterns. 2) Connection pooling enabled. 3) Buffer/cache properly sized (25-80% RAM). 4) Slow query logging enabled. 5) Query timeouts set. 6) Statistics up to date (`ANALYZE`). 7) VACUUM/compaction running. 8) Monitoring and alerting active. 9) Replication lag monitored. 10) Read replicas for read scaling. 11) Appropriate isolation level. 12) Regular `EXPLAIN` analysis of top queries.

---
**Total: 100 Database Performance Q&As (SQL & NoSQL)**
