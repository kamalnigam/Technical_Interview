# MySQL Expert Q&A (100 Questions)

## Architecture & Core Concepts

### 1. What is MySQL architecture?
**Answer:** Client-server architecture with pluggable storage engines. Layers: Connection handling → Query parsing → Optimizer → Storage engine API. Key components: mysqld server process, buffer pool, redo/undo logs, binary log. InnoDB is default engine since MySQL 5.5.

### 2. What is InnoDB?
**Answer:** Default transactional storage engine. ACID compliant, row-level locking, MVCC, crash recovery via redo logs, foreign key support, clustered index on primary key. Buffer pool for caching data and indexes. Recommended for most workloads.

### 3. What is MyISAM?
**Answer:** Legacy non-transactional storage engine. Table-level locking, no crash recovery, no foreign keys. Fast for read-heavy workloads. Full-text search (pre-5.6). .MYD (data) + .MYI (index) files. Avoid for new applications.

### 4. What is the InnoDB buffer pool?
**Answer:** Main memory area caching data pages and index pages. Typically 70-80% of RAM on dedicated servers. LRU-based eviction. innodb_buffer_pool_size configuration. Monitor with SHOW ENGINE INNODB STATUS. Most critical performance setting.

### 5. What is the redo log (ib_logfile)?
**Answer:** Write-ahead log for crash recovery. Records changes before data pages written to disk. Circular file set (ib_logfile0, ib_logfile1). innodb_log_file_size affects performance and recovery time. Larger = less I/O, longer recovery.

### 6. What is the undo log?
**Answer:** Records previous versions of data for MVCC and rollback. Stored in system tablespace or separate undo tablespaces. Undo log segments grow during long transactions. Purge thread cleans committed entries.

### 7. What is the binary log (binlog)?
**Answer:** Records all data-modifying statements/events. Used for replication and PITR. Formats: STATEMENT (SQL), ROW (changes), MIXED (auto-selects). binlog_format configuration. Essential for replication.

### 8. What is MVCC in MySQL?
**Answer:** Multi-Version Concurrency Control in InnoDB. Each row has hidden transaction ID and rollback pointer. Reads see consistent snapshot without locking. Undo log stores previous versions. Enables concurrent reads/writes.

### 9. What is the data dictionary?
**Answer:** MySQL 8.0+ transactional data dictionary replaces .frm files. Stored in InnoDB tables. Atomic DDL operations. Metadata cached in shared dictionary cache. information_schema views dictionary data.

### 10. What is a tablespace?
**Answer:** Storage container for InnoDB data. System tablespace (ibdata1): shared. File-per-table (default): .ibd per table. General tablespace: shared, user-created. innodb_file_per_table recommended.

## Indexing

### 11. What is a clustered index?
**Answer:** InnoDB stores data rows in primary key order. One per table (PK or first unique NOT NULL index, or hidden GEN_CLUST_INDEX). Leaf nodes contain actual data. Range queries on PK very efficient. Choosing good PK is critical.

### 12. What is a secondary index?
**Answer:** Non-clustered index storing index columns + primary key value. Lookup requires two steps: secondary index → PK → clustered index (bookmark lookup). Keep PK small (affects all secondary indexes).

### 13. What is a covering index?
**Answer:** Index containing all columns needed by query. Avoids table lookup (Using index in EXPLAIN). Created by including all SELECT/WHERE columns. Significantly faster for read queries.

### 14. What is a composite index?
**Answer:** Multi-column index. Leftmost prefix rule: (a,b,c) supports queries on (a), (a,b), (a,b,c) but NOT (b) or (c) alone. Column order matters. Most selective column first (for equality conditions).

### 15. What is index selectivity?
**Answer:** Ratio of distinct values to total rows. High selectivity (close to 1.0) = good for indexing. Low selectivity (gender M/F) = poor index candidate. Check with: SELECT COUNT(DISTINCT col)/COUNT(*).

### 16. What is a prefix index?
**Answer:** Index on first N characters of string column. CREATE INDEX idx ON t(col(10)). Reduces index size. Can't be used for covering index or ORDER BY. Choose length that maintains good selectivity.

### 17. What is a full-text index?
**Answer:** Special index for text search. FULLTEXT index type. Supports MATCH...AGAINST queries. Modes: natural language, boolean, query expansion. Stopwords, minimum word length configurable. InnoDB supports since 5.6.

### 18. What is a spatial index?
**Answer:** R-tree index for geometric data. SPATIAL index on GEOMETRY columns. Supports spatial queries (ST_Contains, ST_Within). InnoDB and MyISAM. Used for GIS applications.

### 19. What is an invisible index?
**Answer:** MySQL 8.0+ feature. Index maintained but ignored by optimizer. ALTER TABLE t ALTER INDEX idx INVISIBLE. Test impact of dropping index without actually dropping. Safe index management.

### 20. What is a descending index?
**Answer:** MySQL 8.0+ supports DESC in index definition. Useful for ORDER BY a ASC, b DESC queries. Previously DESC was parsed but ignored (all indexes ascending).

## Query Optimization

### 21. How does EXPLAIN work?
**Answer:** Shows query execution plan. Key columns: type (access method), possible_keys, key (chosen index), rows (estimated), filtered (%), Extra. EXPLAIN ANALYZE (8.0.18+) shows actual execution stats.

### 22. What are EXPLAIN access types?
**Answer:** From best to worst: system, const, eq_ref, ref, range, index, ALL. const: PK/unique lookup. ref: non-unique index. range: index range scan. ALL: full table scan (usually bad).

### 23. What is query optimizer?
**Answer:** Cost-based optimizer choosing execution plan. Considers indexes, join order, subquery strategies. Statistics from index cardinality. optimizer_switch controls features. Sometimes needs hints.

### 24. What is a derived table?
**Answer:** Subquery in FROM clause. MySQL may materialize (create temp table) or merge with outer query. derived_merge optimization (8.0). Performance depends on materialization vs merge decision.

### 25. What is index condition pushdown (ICP)?
**Answer:** MySQL 5.6+ optimization. Pushes WHERE conditions to storage engine for index evaluation. Reduces table row reads. "Using index condition" in EXPLAIN Extra. Automatic for applicable queries.

### 26. What is multi-range read (MRR)?
**Answer:** Optimization converting random disk access to sequential. Reads index, sorts by PK, then accesses table. mrr=on in optimizer_switch. Beneficial for range scans on secondary indexes with large datasets.

### 27. What is batched key access (BKA)?
**Answer:** Join optimization using MRR for inner table. Batches keys from outer table, uses MRR for inner lookup. Reduces random I/O for joins. Requires mrr and batched_key_access optimizer flags.

### 28. What is a semi-join?
**Answer:** Optimization for IN/EXISTS subqueries. Strategies: DuplicateWeedout, FirstMatch, LooseScan, MaterializeLookup. Converts subquery to join internally. Significant performance improvement over naive execution.

### 29. What is hash join?
**Answer:** MySQL 8.0.18+ hash join for equi-joins without indexes. Build hash table from smaller table, probe with larger. Replaces Block Nested Loop. Automatic when applicable. Major improvement for analytics.

### 30. What are optimizer hints?
**Answer:** Per-query optimizer directives. /*+ INDEX(t idx) */ , /*+ NO_INDEX(t idx) */, /*+ JOIN_ORDER(t1,t2) */. More granular than optimizer_switch. Don't override index hints (USE/FORCE INDEX).

## Transactions & Locking

### 31. What are ACID properties?
**Answer:** Atomicity (all or nothing via undo log), Consistency (constraints enforced), Isolation (MVCC + locks), Durability (redo log + doublewrite buffer). InnoDB provides full ACID. innodb_flush_log_at_trx_commit controls durability.

### 32. What are isolation levels?
**Answer:** READ UNCOMMITTED (dirty reads), READ COMMITTED (no dirty reads), REPEATABLE READ (default, snapshot), SERIALIZABLE (locks all reads). REPEATABLE READ uses consistent snapshot from first read. RC uses snapshot per statement.

### 33. What is a gap lock?
**Answer:** InnoDB lock on gap between index records. Prevents phantom reads in REPEATABLE READ. Locks range where values could be inserted. Can cause deadlocks. Not used in READ COMMITTED.

### 34. What is a next-key lock?
**Answer:** Combination of record lock + gap lock on gap before the record. Default locking in REPEATABLE READ for index scans. Prevents phantoms. Format: (gap_before, record].

### 35. What is a deadlock?
**Answer:** Circular lock dependency between transactions. InnoDB detects and rolls back one transaction (smaller undo log). innodb_deadlock_detect=ON (default). SHOW ENGINE INNODB STATUS shows last deadlock. Design to minimize.

### 36. What is innodb_lock_wait_timeout?
**Answer:** Max seconds a transaction waits for row lock. Default 50. Long waits indicate contention. Consider shorter timeout with retry logic. Different from lock_wait_timeout (metadata locks).

### 37. What is auto-commit?
**Answer:** Each statement is implicit transaction if autocommit=1 (default). Explicit transactions: START TRANSACTION...COMMIT. Disable autocommit for batch operations to reduce I/O. Connection-level setting.

### 38. What is a metadata lock (MDL)?
**Answer:** Locks for DDL operations on table structure. Prevents DDL during active transactions. Long-running queries block ALTER TABLE. lock_wait_timeout controls wait time. Monitor via performance_schema.

### 39. What is intention lock?
**Answer:** Table-level lock indicating transaction intent. IS (intention shared) before row shared lock. IX (intention exclusive) before row exclusive lock. Allows table-level and row-level locks to coexist.

### 40. What is consistent snapshot?
**Answer:** START TRANSACTION WITH CONSISTENT SNAPSHOT. Creates MVCC snapshot at transaction start (not first read). Useful for backup tools (mysqldump --single-transaction). REPEATABLE READ isolation.

## Replication

### 41. What is MySQL replication?
**Answer:** Asynchronous copying of data from source to replica. Binary log events replicated. Topologies: source-replica, chain, multi-source. I/O thread receives events, SQL thread applies. Supports statement and row-based.

### 42. What is GTID replication?
**Answer:** Global Transaction Identifier provides unique ID per transaction (source_id:transaction_id). Simplifies failover (auto-positioning). gtid_mode=ON. No manual binary log position tracking. Recommended for production.

### 43. What is semi-synchronous replication?
**Answer:** Source waits for at least one replica to acknowledge receipt (not apply). Better durability than async. rpl_semi_sync_source_wait_for_slave_count. Falls back to async on timeout. Balance of safety and performance.

### 44. What is Group Replication?
**Answer:** Multi-source replication with consensus (Paxos-based). Single-primary or multi-primary mode. Automatic conflict detection. Built-in failover. Certifier checks transaction compatibility. Foundation for InnoDB Cluster.

### 45. What is InnoDB Cluster?
**Answer:** Integrated HA solution: Group Replication + MySQL Shell + MySQL Router. Automatic failover, routing, provisioning. mysqlsh manages cluster operations. Production-ready HA without third-party tools.

### 46. What is MySQL Router?
**Answer:** Lightweight middleware for transparent routing. Routes connections to correct cluster member. Read/write splitting. Automatic failover handling. Deployed alongside application. Part of InnoDB Cluster.

### 47. What is replica lag?
**Answer:** Delay between source and replica. Seconds_Behind_Master in SHOW REPLICA STATUS. Causes: slow replica hardware, heavy writes, long transactions, insufficient parallel applier. Monitor and alert.

### 48. What is parallel replication?
**Answer:** Multiple threads applying relay log events. replica_parallel_workers sets thread count. Modes: DATABASE (per-schema), LOGICAL_CLOCK (commit order). Reduces replica lag for concurrent workloads.

### 49. What is multi-source replication?
**Answer:** Replica receives from multiple sources. Each source has named channel (CHANGE REPLICATION SOURCE...FOR CHANNEL). Use cases: consolidation, aggregation. MySQL 5.7+.

### 50. What is binlog_format?
**Answer:** STATEMENT: logs SQL (compact, non-deterministic risk). ROW: logs changed rows (safe, larger). MIXED: auto-selects. ROW recommended for safety. ROW required for some features (GTID failover).

## Performance Tuning

### 51. What is innodb_flush_log_at_trx_commit?
**Answer:** Controls redo log flushing. 1 (default): flush+fsync every commit (safest, ACID). 2: flush every commit, fsync every second (faster, 1s data risk). 0: flush+fsync every second (fastest, data risk). Set based on durability needs.

### 52. What is innodb_io_capacity?
**Answer:** Tells InnoDB about disk I/O capacity. Default 200 (HDD). SSD: 2000-20000. Affects background operations: flushing, merging. innodb_io_capacity_max for burst. Tune based on actual disk IOPS.

### 53. What is innodb_log_buffer_size?
**Answer:** Buffer for redo log before disk write. Default 16MB. Increase for large transactions. Large enough to hold transaction's redo entries. 64-128MB for write-heavy workloads.

### 54. What is query cache?
**Answer:** REMOVED in MySQL 8.0. Previously cached SELECT results. Invalidated on any table write. Caused contention in write-heavy workloads. Use application-level caching (Redis, Memcached) instead.

### 55. What is performance_schema?
**Answer:** Instrumentation framework for monitoring MySQL. Tracks waits, stages, statements, transactions, memory, locks. Low overhead when focused. Events collected into summary tables. Essential for diagnosis.

### 56. What is sys schema?
**Answer:** Views and procedures simplifying performance_schema. Human-readable output. Key views: host_summary, schema_table_statistics, statements_with_errors_or_warnings, innodb_lock_waits. Installed by default in 8.0.

### 57. What is slow query log?
**Answer:** Logs queries exceeding long_query_time (default 10s). Enable: slow_query_log=ON. log_queries_not_using_indexes for unindexed queries. Analyze with mysqldumpslow or pt-query-digest.

### 58. What is sort_buffer_size?
**Answer:** Per-session buffer for sorting. Allocated per sort operation. Default 256KB. Increase for large sorts (but per-connection). Too large wastes memory. Monitor Sort_merge_passes status variable.

### 59. What is join_buffer_size?
**Answer:** Buffer for joins without indexes. Per-join allocation. Default 256KB. Increase for hash joins (8.0+). Better to add proper indexes. Monitor by checking EXPLAIN for "Using join buffer."

### 60. What is tmp_table_size/max_heap_table_size?
**Answer:** Limits for in-memory temporary tables. Smaller value applies. Default 16MB. Exceeded = temp table goes to disk (slow). Monitor Created_tmp_disk_tables. Increase for complex queries with temp tables.

## Security

### 61. What is MySQL authentication?
**Answer:** Plugin-based: caching_sha2_password (default in 8.0), mysql_native_password (legacy), auth_socket, LDAP, PAM. CREATE USER...IDENTIFIED WITH plugin. Caching SHA2 requires secure connection or RSA.

### 62. What is mysql_native_password vs caching_sha2_password?
**Answer:** native: SHA1 hash, no secure connection needed, weaker. caching_sha2: SHA256, requires TLS or RSA key exchange, stronger. caching_sha2 default in 8.0. Legacy apps may need native for compatibility.

### 63. What are MySQL privileges?
**Answer:** Granular: GLOBAL, DATABASE, TABLE, COLUMN, ROUTINE. GRANT SELECT ON db.* TO user. Key privileges: SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, EXECUTE, GRANT OPTION. Principle of least privilege.

### 64. What are roles in MySQL?
**Answer:** MySQL 8.0+ named collections of privileges. CREATE ROLE 'app_reader'. GRANT SELECT ON db.* TO 'app_reader'. GRANT 'app_reader' TO user. SET DEFAULT ROLE. Simplifies privilege management.

### 65. What is SSL/TLS in MySQL?
**Answer:** Encrypts client-server connections. REQUIRE SSL/X509 in CREATE USER. Configure ssl-cert, ssl-key, ssl-ca. require_secure_transport=ON forces encryption. mysql --ssl-mode=REQUIRED for clients.

### 66. What is data masking?
**Answer:** Enterprise feature or via views/functions. mask_inner(), mask_outer() functions. Protect sensitive data in non-production. Column-level masking via views. Application-level masking alternative.

### 67. What is MySQL Enterprise Audit?
**Answer:** Audit plugin logging connections, queries, table access. JSON or XML format. Filter by user, schema, event. audit_log_policy controls scope. Required for compliance (PCI, HIPAA).

### 68. What is MySQL Enterprise Firewall?
**Answer:** Whitelist-based SQL firewall. Learning mode captures approved statements. Blocks deviations. Prevents SQL injection at server level. Per-account firewall rules. Enterprise feature.

### 69. What is transparent data encryption (TDE)?
**Answer:** InnoDB tablespace encryption at rest. ALTER TABLE t ENCRYPTION='Y'. Uses keyring plugin for key management. Encrypts .ibd files. Redo/undo logs encryptable. Two-tier key architecture (master + tablespace keys).

### 70. What is connection control plugin?
**Answer:** Prevents brute-force attacks. connection_control_failed_connections_threshold, connection_control_min_connection_delay. Adds delay after failed login attempts. Progressive delay increase. Protection without external firewall.

## Backup & Recovery

### 71. What is mysqldump?
**Answer:** Logical backup tool. Outputs SQL statements. --single-transaction for consistent InnoDB backup. --routines, --triggers, --events for complete backup. Slow for large databases. Simple, portable.

### 72. What is mysqlpump?
**Answer:** Parallel logical backup (MySQL 5.7+). Multi-threaded dumping. Compression support. Progress reporting. Default parallelism per database. Faster than mysqldump for multiple databases.

### 73. What is MySQL Enterprise Backup?
**Answer:** Hot physical backup (InnoDB). Minimal locking. Incremental, differential, compressed backups. Backup to cloud storage. Point-in-time recovery. Fastest backup/restore for large databases. Enterprise feature.

### 74. What is Percona XtraBackup?
**Answer:** Free open-source hot physical backup. Non-blocking InnoDB backup. Incremental, compressed, encrypted. Streaming backup. prepare step for consistent state. Production standard for community MySQL.

### 75. What is point-in-time recovery?
**Answer:** Restore backup + replay binary logs to specific time. mysqlbinlog --stop-datetime. Requires continuous binary logging. Steps: restore full backup → apply binlog events → stop at desired point.

### 76. What is clone plugin?
**Answer:** MySQL 8.0.17+ native cloning. CLONE LOCAL/REMOTE. Full data copy including InnoDB. Used for provisioning replicas, Group Replication. Faster than backup/restore for fresh copies.

### 77. What is binlog-based recovery?
**Answer:** Replay binary log events for recovery. mysqlbinlog utility. Filter by database, time, position. GTID-based or position-based. Useful for selective recovery.

### 78. What is SELECT...INTO OUTFILE?
**Answer:** Exports query results to file on server. Fast for specific table/data export. Complemented by LOAD DATA INFILE for import. Requires FILE privilege. Tab-separated by default.

### 79. What is LOAD DATA INFILE?
**Answer:** Fastest bulk import method. Reads file from server or client (LOCAL). Configurable delimiters, enclosure, escaping. Much faster than INSERT. Disable indexes for even faster loading.

### 80. What is backup strategy?
**Answer:** Full + incremental combination. Daily full + hourly incremental with binary logs. Test restores regularly. Store off-site. Automate with cron. Monitor backup completion. Define RPO/RTO.

## Partitioning & Scaling

### 81. What is table partitioning?
**Answer:** Split table data by partition function. Types: RANGE, LIST, HASH, KEY. Partition pruning skips irrelevant partitions. Useful for time-series data, archival. Independent maintenance per partition.

### 82. What is RANGE partitioning?
**Answer:** Partition by continuous ranges. Common: date ranges. PARTITION BY RANGE (YEAR(created_at)). New partitions for new periods. ALTER TABLE ADD/DROP PARTITION for data lifecycle. Most common type.

### 83. What is partition pruning?
**Answer:** Optimizer eliminates non-matching partitions. WHERE clause on partition key triggers pruning. EXPLAIN PARTITIONS shows which partitions accessed. Essential for partition performance benefit.

### 84. What is horizontal scaling?
**Answer:** Add more servers (sharding). Application-level routing. ProxySQL, Vitess for transparent sharding. Each shard holds subset of data. Complex: cross-shard queries, distributed transactions.

### 85. What is read scaling?
**Answer:** Add read replicas for read-heavy workloads. ProxySQL for read/write splitting. Application-level routing. Replica lag considerations. Cache layer (Redis) for hot data.

### 86. What is ProxySQL?
**Answer:** High-performance MySQL proxy. Connection pooling, query routing, read/write splitting, query caching, query rewriting, failover. Query rules based on regex. Production-grade traffic management.

### 87. What is Vitess?
**Answer:** Database clustering system for horizontal MySQL scaling. Sharding, connection pooling, failover. Used by YouTube, Slack. Kubernetes-native. VTGate routes queries. VTTablet manages MySQL instances.

### 88. What is online DDL?
**Answer:** ALTER TABLE without blocking DML. ALGORITHM=INPLACE/INSTANT (8.0). INSTANT for adding columns (8.0.12+). LOCK=NONE for concurrent DML. pt-online-schema-change or gh-ost for complex changes.

### 89. What is pt-online-schema-change?
**Answer:** Percona tool for non-blocking schema changes. Creates shadow table, triggers copy data, swaps. Minimal locking. Supports all ALTER operations. Standard for large table DDL in production.

### 90. What is gh-ost?
**Answer:** GitHub's online schema migration tool. Triggerless (uses binary log). Creates ghost table, copies data via binlog streaming. More controllable than pt-osc. Pausable, testable. No triggers overhead.

## Advanced Features

### 91. What are window functions in MySQL?
**Answer:** MySQL 8.0+ analytics functions. ROW_NUMBER(), RANK(), DENSE_RANK(), LAG(), LEAD(), NTILE(), FIRST_VALUE(), LAST_VALUE(). OVER (PARTITION BY...ORDER BY...). Powerful analytics without self-joins.

### 92. What are CTEs in MySQL?
**Answer:** Common Table Expressions (WITH clause). MySQL 8.0+. Recursive CTEs for hierarchical data. Improves readability. Can be referenced multiple times. WITH RECURSIVE for tree/graph traversal.

### 93. What is JSON support?
**Answer:** Native JSON data type (MySQL 5.7+). JSON functions: JSON_EXTRACT, JSON_SET, JSON_REPLACE, JSON_REMOVE. ->/->> operators. Multi-valued indexes on JSON arrays (8.0.17+). Validation on insert.

### 94. What are generated columns?
**Answer:** Columns computed from expressions. VIRTUAL (computed on read) or STORED (persisted). Indexable. Example: full_name VARCHAR(100) AS (CONCAT(first, ' ', last)) STORED. Useful for JSON extraction + indexing.

### 95. What is CHECK constraint?
**Answer:** MySQL 8.0.16+ enforced CHECK constraints. CREATE TABLE t (age INT CHECK (age >= 0)). Previously parsed but ignored. Validates data on INSERT/UPDATE. Important for data integrity.

### 96. What is MySQL Shell?
**Answer:** Advanced MySQL client supporting SQL, Python, JavaScript. AdminAPI for InnoDB Cluster management. Utilities: dump/load, import/export. X Protocol support. Modern replacement for mysql client.

### 97. What is X Protocol?
**Answer:** New client protocol (port 33060). Document-oriented API. Async operations. Session management. CRUD operations. Used by MySQL Shell, connectors. mysqlx:// connection string.

### 98. What is document store?
**Answer:** MySQL as NoSQL document database via X DevAPI. JSON documents in collections. Schema-less design. CRUD operations. Can combine with relational queries. Alternative to MongoDB for existing MySQL users.

### 99. What is histogram statistics?
**Answer:** MySQL 8.0+ column value distribution statistics. ANALYZE TABLE t UPDATE HISTOGRAM ON col. Helps optimizer estimate cardinality. Useful for skewed data distributions. Not auto-updated (manual refresh).

### 100. What is resource groups?
**Answer:** MySQL 8.0+ CPU affinity control. CREATE RESOURCE GROUP rg TYPE=USER VCPU=0-3. Assign threads to groups. SET RESOURCE GROUP rg. Isolate workloads (OLTP vs reporting). Prevents resource contention.

---
**Total: 100 MySQL Q&As**
