# MySQL Expert Q&A — 200 Additional Questions

> **Scope:** These 200 questions cover topics **not** included in `04_MySQL_QA.md` (the original 100).

---

## InnoDB Internals — Deep Dive

### 1. What is the InnoDB change buffer?
**Answer:** Caches changes to secondary index pages when those pages aren't in the buffer pool. Merges later when pages are read. Reduces random I/O for INSERT/UPDATE/DELETE. `innodb_change_buffer_max_size` (default 25% of buffer pool). Disable for SSDs with `innodb_change_buffering=none`.

### 2. What is the adaptive hash index (AHI)?
**Answer:** InnoDB auto-builds hash index on frequently accessed B-tree pages. In-memory only, not persisted. Automatic, transparent. Monitor with `SHOW ENGINE INNODB STATUS`. Disable with `innodb_adaptive_hash_index=OFF` if contention (AHI latch waits).

### 3. What is the doublewrite buffer?
**Answer:** InnoDB writes pages to doublewrite buffer before data file. Prevents partial page writes (torn pages) on crash. Sequential write, minimal overhead. `innodb_doublewrite=ON` (default). Disable on ZFS/battery-backed RAID (hardware protects).

### 4. What is the InnoDB page structure?
**Answer:** 16KB pages (default, configurable: 4K/8K/32K/64K). Contains: page header, infimum/supremum records, user records, page directory, FIL trailer. `innodb_page_size` set at initialization. Smaller pages = less wasted space, more I/O operations.

### 5. What is the InnoDB file format?
**Answer:** Barracuda format (default since 5.7): supports COMPRESSED and DYNAMIC row formats. Antelope: legacy COMPACT/REDUNDANT. DYNAMIC: large columns stored off-page fully. COMPRESSED: page-level zlib compression.

### 6. What are InnoDB row formats?
**Answer:** REDUNDANT (legacy, wastes space), COMPACT (efficient, default pre-5.7), DYNAMIC (default 5.7+, off-page for long columns), COMPRESSED (page compression + DYNAMIC). `ROW_FORMAT=DYNAMIC` recommended.

### 7. What is the InnoDB flush list?
**Answer:** List of dirty pages ordered by oldest modification LSN. Flushing prioritizes oldest dirty pages. Checkpoint advances as oldest dirty page is written. `innodb_max_dirty_pages_pct` controls target. Monitor with `SHOW ENGINE INNODB STATUS`.

### 8. What is the InnoDB LRU list?
**Answer:** Buffer pool page replacement. Young and old sublists. New pages enter old sublist (3/8 from tail). Accessed again → move to young sublist head. `innodb_old_blocks_pct` (default 37). `innodb_old_blocks_time` prevents scan flooding.

### 9. What is InnoDB page compression?
**Answer:** Transparent page compression using hole punching. `COMPRESSION='zlib'|'lz4'|'none'`. Requires sparse file support. Different from ROW_FORMAT=COMPRESSED. Less CPU overhead with lz4. MySQL 5.7+.

### 10. What is the InnoDB purge thread?
**Answer:** Background thread cleaning committed undo log entries. Enables MVCC version cleanup. `innodb_purge_threads` (default 4). Slow purge → undo space growth. Monitor `History list length` in INNODB STATUS.

### 11. What is InnoDB persistent statistics?
**Answer:** `innodb_stats_persistent=ON` (default). Statistics stored in `mysql.innodb_table_stats` and `mysql.innodb_index_stats`. Survive restart. Updated by `ANALYZE TABLE`. `innodb_stats_persistent_sample_pages` controls accuracy.

### 12. What is the redo log architecture in MySQL 8.0.30+?
**Answer:** Dynamic redo log sizing. `innodb_redo_log_capacity` replaces `innodb_log_file_size` × `innodb_log_files_in_group`. Files in `#innodb_redo` directory. Auto-sized. Simplifies configuration.

### 13. What is InnoDB tablespace encryption?
**Answer:** Encrypt tablespace files at rest. `ALTER TABLE t ENCRYPTION='Y'`. Keyring plugin manages keys. Two-tier architecture: master key encrypts tablespace keys. Redo/undo log encryption available. Minimal performance impact.

### 14. What is the InnoDB data dictionary cache?
**Answer:** MySQL 8.0 transactional data dictionary cached in memory. `table_definition_cache` and `schema_definition_cache`. Eliminates .frm file I/O. Atomic DDL. `information_schema` queries dictionary cache.

### 15. What is InnoDB FULLTEXT search?
**Answer:** InnoDB supports FULLTEXT indexes (5.6+). Inverted index with auxiliary tables. `FTS_DOC_ID` hidden column. `MATCH...AGAINST` syntax. Natural language, boolean, query expansion modes. Stopwords configurable.

---

## MySQL 8.0+ Features — Deep Dive

### 16. What is INSTANT DDL?
**Answer:** `ALGORITHM=INSTANT` for certain ALTER TABLE operations. Only modifies metadata, no data copy. Adding columns at end (8.0.12+), adding/dropping columns anywhere (8.0.29+). Sub-second DDL. Not all operations supported.

### 17. What is atomic DDL?
**Answer:** MySQL 8.0: DDL operations are atomic (all or nothing). Uses data dictionary transaction + redo log. Crash during DDL → clean rollback. No orphaned .frm files. `DROP TABLE t1, t2` — both drop or neither.

### 18. What is the WITH clause (CTE) recursion limit?
**Answer:** `cte_max_recursion_depth` (default 1000). Prevents infinite recursion. Increase for deep hierarchies. Error 3636 if exceeded. Set per session: `SET cte_max_recursion_depth = 10000`.

### 19. What are lateral derived tables?
**Answer:** MySQL 8.0.14+: `SELECT * FROM t1, LATERAL (SELECT * FROM t2 WHERE t2.a = t1.a) dt`. Derived table references preceding FROM items. Like PostgreSQL LATERAL. Useful for top-N per group.

### 20. What are multi-valued indexes?
**Answer:** MySQL 8.0.17+: index on JSON array values. `CREATE INDEX idx ON t ((CAST(data->'$.tags' AS UNSIGNED ARRAY)))`. Supports `MEMBER OF()`, `JSON_CONTAINS()`, `JSON_OVERLAPS()`. GC-based functional index on arrays.

### 21. What is functional index?
**Answer:** MySQL 8.0.13+: index on expression. `CREATE INDEX idx ON t ((LOWER(name)))`. Uses hidden generated column internally. Supports any deterministic expression. Replaces need for generated columns + index.

### 22. What is the GROUPING() function?
**Answer:** MySQL 8.0+: identifies super-aggregate rows in ROLLUP/CUBE. `GROUPING(col)` returns 1 for aggregated row, 0 for regular. Distinguishes NULL from aggregation. Used with GROUP BY...WITH ROLLUP.

### 23. What is the TABLE statement?
**Answer:** MySQL 8.0.19+: `TABLE t` equivalent to `SELECT * FROM t`. Supports `ORDER BY`, `LIMIT`. Simpler syntax for simple queries. Used in UNION, subqueries: `TABLE t1 UNION TABLE t2`.

### 24. What is VALUES statement?
**Answer:** MySQL 8.0.19+: `VALUES ROW(1,'a'), ROW(2,'b')`. Creates table value constructor. Used in INSERT, UNION, subqueries. `VALUES ROW(1) UNION SELECT col FROM t`.

### 25. What is EXPLAIN ANALYZE?
**Answer:** MySQL 8.0.18+: shows actual execution statistics. Time per iterator, rows examined vs returned, loops. Tree-format output. More detailed than traditional EXPLAIN. Identifies actual bottlenecks vs estimates.

### 26. What is the new query optimizer in MySQL 8.0?
**Answer:** Hypergraph optimizer (8.0.31+ with `SET optimizer_switch='hypergraph_optimizer=on'`). Better join ordering for complex queries. Cost-based subquery handling. Improved derived table and CTE optimization.

### 27. What is CREATE TABLE...SELECT atomicity?
**Answer:** MySQL 8.0: `CREATE TABLE t AS SELECT...` is atomic with binary logging. Previously non-atomic (crash could leave partial table). Uses temporary table + rename internally.

### 28. What is the INTERSECT and EXCEPT operators?
**Answer:** MySQL 8.0.31+: `SELECT ... INTERSECT SELECT ...` and `SELECT ... EXCEPT SELECT ...`. Set operations alongside UNION. INTERSECT higher precedence than UNION/EXCEPT. Standard SQL compliance.

### 29. What are invisible columns?
**Answer:** MySQL 8.0.23+: `ALTER TABLE t ADD col INT INVISIBLE`. Column exists but excluded from `SELECT *`. Requires explicit reference. Useful for soft schema changes, backward compatibility.

### 30. What is the new GRANT syntax in 8.0?
**Answer:** Separation of user creation and privilege grant. `CREATE USER` first, then `GRANT`. No implicit user creation with GRANT. `CREATE USER IF NOT EXISTS`. Cleaner security model.

---

## Character Sets & Collations

### 31. What is utf8mb4?
**Answer:** True UTF-8 encoding (1-4 bytes per char). Default charset since MySQL 8.0. Supports all Unicode including emojis (4-byte chars). `utf8mb3` (alias `utf8`) is legacy 3-byte subset. Always use `utf8mb4`.

### 32. What is the default collation in MySQL 8.0?
**Answer:** `utf8mb4_0900_ai_ci` — Unicode 9.0, accent-insensitive, case-insensitive. Faster than `utf8mb4_general_ci`. Proper Unicode sorting. Previous default: `utf8mb4_general_ci` (simplified, less accurate sorting).

### 33. What are collation suffixes?
**Answer:** `_ci` (case-insensitive), `_cs` (case-sensitive), `_bin` (binary). `_ai` (accent-insensitive), `_as` (accent-sensitive). `_ks` (kana-sensitive for Japanese). Example: `utf8mb4_0900_as_cs` — accent/case sensitive.

### 34. What is collation impact on indexes?
**Answer:** Collation determines index sort order and comparisons. Changing collation requires index rebuild. Mixed collations in joins prevent index usage. Ensure consistent collation across joined columns.

### 35. What is the BINARY attribute?
**Answer:** `BINARY` for columns uses `_bin` collation. Byte-by-byte comparison. Case-sensitive, accent-sensitive. `BINARY 'abc'` casts to binary string. Different from `BINARY` data type (fixed-length bytes).

### 36. How does charset conversion affect performance?
**Answer:** Implicit charset conversion in WHERE/JOIN prevents index usage. `CONVERT(col USING utf8mb4)` causes full scan. Ensure matching charsets. Check with EXPLAIN for "Using where" without index.

---

## Stored Programs — Deep Dive

### 37. What are stored procedures vs functions in MySQL?
**Answer:** Procedures: CALL, multiple result sets, IN/OUT/INOUT parameters, can modify data. Functions: return single value, usable in SQL expressions, deterministic/non-deterministic. Functions can't return result sets.

### 38. What is SIGNAL/RESIGNAL?
**Answer:** Custom error/warning raising. `SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Custom error'`. RESIGNAL re-raises in handler. Named conditions: `DECLARE custom_error CONDITION FOR SQLSTATE '45000'`.

### 39. What are MySQL handlers?
**Answer:** Exception handling: `DECLARE CONTINUE HANDLER FOR SQLEXCEPTION SET @err = 1`. `CONTINUE` or `EXIT` action. Specific conditions: `NOT FOUND`, `SQLWARNING`, SQLSTATE codes. Used in cursors, error handling.

### 40. What are MySQL cursors?
**Answer:** Row-by-row processing: `DECLARE cur CURSOR FOR SELECT ...`, `OPEN`, `FETCH cur INTO var`, `CLOSE`. Read-only, forward-only. Use `NOT FOUND` handler for end detection. Performance: prefer set-based operations.

### 41. What are stored procedure limitations?
**Answer:** No direct DDL in prepared statements within procedures (some workaround via dynamic SQL). Can't be used in SQL expressions. No autonomous transactions. Debugging is difficult. `max_sp_recursion_depth` limits recursion.

### 42. What is dynamic SQL in MySQL?
**Answer:** `PREPARE stmt FROM 'SELECT * FROM t WHERE id = ?'`. `SET @id = 5; EXECUTE stmt USING @id`. `DEALLOCATE PREPARE stmt`. Used in stored procedures for dynamic table names, flexible queries.

### 43. What are MySQL events (scheduled tasks)?
**Answer:** `CREATE EVENT ev ON SCHEDULE EVERY 1 HOUR DO DELETE FROM logs WHERE ts < NOW() - INTERVAL 30 DAY`. Requires `event_scheduler=ON`. `AT` for one-time, `EVERY` for recurring. `ON COMPLETION PRESERVE`.

### 44. What are triggers in MySQL?
**Answer:** `CREATE TRIGGER trg BEFORE INSERT ON t FOR EACH ROW SET NEW.created = NOW()`. BEFORE/AFTER, INSERT/UPDATE/DELETE. Access NEW/OLD. One trigger per timing/event combo (pre-5.7), multiple (5.7+) with `FOLLOWS/PRECEDES`.

### 45. What are trigger limitations in MySQL?
**Answer:** Can't call stored procedures that return result sets. Can't use PREPARE. No INSTEAD OF triggers (unlike PostgreSQL). Can't modify the table being triggered. Foreign key cascades don't fire triggers.

---

## Information Schema & Performance Schema — Deep Dive

### 46. What is INFORMATION_SCHEMA.INNODB_METRICS?
**Answer:** 300+ InnoDB internal counters. Categories: buffer, buffer_pool_pages, os, trx, lock, log, compress, index. Enable/disable: `SET GLOBAL innodb_monitor_enable = 'all'`. Reset with `innodb_monitor_reset`.

### 47. What is INFORMATION_SCHEMA.PROCESSLIST vs performance_schema.threads?
**Answer:** PROCESSLIST: simple, mutexed (contention). `performance_schema.threads`: no mutex, more columns (RESOURCE_GROUP, TYPE). Prefer performance_schema. `SHOW PROCESSLIST` uses INFORMATION_SCHEMA.

### 48. What are performance_schema event tables?
**Answer:** Three levels: `events_*_current` (happening now), `events_*_history` (recent per thread), `events_*_history_long` (global history). Categories: waits, stages, statements, transactions. Enable consumers and instruments selectively.

### 49. What is performance_schema.memory_summary_global_by_event_name?
**Answer:** Memory allocation tracking per component. Shows current bytes, max bytes, allocation count. Identify memory-hungry components. Track memory leaks. `SUM_NUMBER_OF_BYTES_ALLOC - SUM_NUMBER_OF_BYTES_FREE`.

### 50. What is performance_schema.data_locks?
**Answer:** MySQL 8.0: shows current InnoDB locks. Replaces `INFORMATION_SCHEMA.INNODB_LOCKS`. Columns: LOCK_TYPE, LOCK_MODE, LOCK_DATA, OBJECT_NAME. Join with `data_lock_waits` for blocked queries.

### 51. What is performance_schema.error_log?
**Answer:** MySQL 8.0.22+: query error log via SQL. Filter by timestamp, severity, subsystem. `SELECT * FROM performance_schema.error_log WHERE prio='Error'`. No need to read log files.

### 52. What is performance_schema.replication_group_members?
**Answer:** Group Replication member info: HOST, PORT, STATE (ONLINE/RECOVERING/ERROR), ROLE (PRIMARY/SECONDARY), VERSION. Monitor cluster health. One row per member.

### 53. What is INFORMATION_SCHEMA.INNODB_BUFFER_POOL_STATS?
**Answer:** Buffer pool statistics per instance. Pages: total, free, data, dirty. Hit rate, read/write stats. Young/not-young page makes. Monitor buffer pool efficiency.

### 54. What is sys.schema_redundant_indexes?
**Answer:** sys schema view finding redundant indexes. Index A is redundant if index B is a superset. Example: `(a)` redundant if `(a,b)` exists. Safe to drop redundant indexes. Saves write overhead.

### 55. What is sys.statements_with_full_table_scans?
**Answer:** sys view showing queries doing full table scans. Ordered by impact. Shows execution count, latency, rows examined. Priority list for index creation. Part of sys schema diagnostics.

---

## Memory Management — Deep Dive

### 56. What is thread cache?
**Answer:** `thread_cache_size`: caches disconnected threads for reuse. Avoids thread creation overhead. Monitor `Threads_created` status. Set to expected concurrent connections. Less important with connection pooling.

### 57. What is table cache?
**Answer:** `table_open_cache`: cache for open table file descriptors. Each table use opens file descriptors. High cache = fewer file opens. `table_open_cache_instances` for sharding (reduce contention). Monitor `Opened_tables`.

### 58. What is table_definition_cache?
**Answer:** Caches table definitions (schema metadata). Default auto-sized. One entry per table. Avoids re-reading .frm/data dictionary. Increase for schemas with many tables. Monitor `Opened_table_definitions`.

### 59. What is key_buffer_size?
**Answer:** MyISAM index cache. Not used by InnoDB. Default 8MB. Only configure if using MyISAM tables. Monitor `Key_read_requests` vs `Key_reads` for hit ratio. Set to 25% of RAM for MyISAM-only servers.

### 60. What is innodb_buffer_pool_instances?
**Answer:** Splits buffer pool into multiple instances (default 8 if pool > 1GB). Reduces contention on LRU/free list mutexes. Each instance independently managed. MySQL 8.0.30+ may auto-configure.

### 61. What is the read buffer?
**Answer:** `read_buffer_size`: per-session buffer for sequential table scans. Default 128KB. Allocated on demand. Increase for large sequential scans. Also affects `CREATE INDEX`, `ALTER TABLE`.

### 62. What is the sort buffer internal algorithm?
**Answer:** Two algorithms: "two-pass" (sort key + pointer, re-read rows) and "single-pass" (sort key + all columns). `max_length_for_sort_data` controls choice. Single-pass uses more memory but fewer disk reads.

### 63. What is global_connection_memory_tracking?
**Answer:** MySQL 8.0.28+: tracks total memory used by all connections. `global_connection_memory_limit` caps total. Prevents OOM. `connection_memory_limit` per-connection. Memory monitoring via performance_schema.

---

## InnoDB Cluster & High Availability — Deep Dive

### 64. What is InnoDB ClusterSet?
**Answer:** MySQL 8.0.27+: disaster recovery across data centers. Primary InnoDB Cluster + replica clusters. Async replication between clusters. Controlled failover between clusters. Geographic redundancy.

### 65. What is InnoDB ReplicaSet?
**Answer:** Managed async replication (simpler than Cluster). MySQL Shell + Router. Single primary with replicas. Automated failover via Router. No group communication protocol. For simpler HA needs.

### 66. What is the Group Replication flow control?
**Answer:** Throttles fast members to prevent lag. `group_replication_flow_control_mode = QUOTA`. Certification lag triggers throttling. `group_replication_flow_control_applier_threshold`. Balance throughput vs consistency.

### 67. What is Group Replication certification?
**Answer:** Transaction validation on all members. Certifier checks for conflicts (write-write on same row). Conflicting transaction rolled back on originator. Based on writeset (rows modified + PK).

### 68. What is the Group Replication member weight?
**Answer:** `group_replication_member_weight`: influences primary election. Higher weight = preferred primary. Default 50. Prefer more powerful servers as primary. Doesn't guarantee election.

### 69. What is Group Replication auto-rejoin?
**Answer:** `group_replication_autorejoin_tries`: auto-rejoin after expulsion. Default 3. Between retries: read-only super mode. Prevents manual intervention for transient network issues.

### 70. What is Group Replication communication protocol?
**Answer:** Group Communication System (GCS) layer using Paxos variant. `group_replication_communication_stack`: XCOM (default) or MYSQL (8.0.27+). MYSQL stack uses MySQL protocol (simpler networking).

### 71. What is the clone plugin for Group Replication?
**Answer:** Automatic provisioning of new members. When replica too far behind, clone replaces full data. `group_replication_clone_threshold` controls trigger. Much faster than recovery from binary log.

---

## MySQL on Kubernetes

### 72. What is MySQL Operator for Kubernetes?
**Answer:** Oracle's operator managing MySQL InnoDB Cluster on K8s. Custom resources: InnoDBCluster, MySQLBackup. Automated deployment, scaling, backup, upgrade. Uses Group Replication internally.

### 73. What is Percona Operator for MySQL?
**Answer:** Percona Kubernetes operator. Manages Percona XtraDB Cluster (Galera) or Percona Server + Group Replication. Automated backup (S3/GCS), monitoring, proxy (HAProxy/ProxySQL). Production-grade.

### 74. What is Vitess on Kubernetes?
**Answer:** Vitess is Kubernetes-native by design. VTGate (proxy), VTTablet (sidecar), Topology Server (etcd). Horizontal sharding, connection pooling. Used by YouTube, Slack, GitHub. Helm charts available.

### 75. What are MySQL StatefulSets?
**Answer:** Kubernetes StatefulSet for MySQL: stable network identity (pod-0, pod-1), ordered deployment, persistent volumes per pod. Required for replication setup. Init containers for configuration.

---

## NDB Cluster (MySQL Cluster)

### 76. What is NDB Cluster?
**Answer:** In-memory distributed database engine. Shared-nothing architecture. Data nodes, SQL nodes, management nodes. Auto-sharding by primary key. Synchronous replication. 99.999% availability target. Suited for telecom, real-time.

### 77. What is NDB data partitioning?
**Answer:** Auto-partitions by primary key hash across data nodes. Node groups for redundancy. Each partition has primary and backup replicas. `ndb_distribution` setting. Transparent to application.

### 78. What is NDB vs InnoDB?
**Answer:** NDB: in-memory, distributed, auto-sharding, complex joins slow, telecom focus. InnoDB: disk-based, single-server, full SQL, general purpose. NDB for ultra-high availability + simple queries. InnoDB for most applications.

---

## Galera Cluster / Percona XtraDB Cluster

### 79. What is Galera Cluster?
**Answer:** Synchronous multi-master replication. All nodes writable. Certification-based conflict detection. Uses wsrep API. Virtually synchronous. Auto-provisioning (SST/IST). Flow control. Used in Percona XtraDB Cluster, MariaDB Galera.

### 80. What is SST vs IST in Galera?
**Answer:** SST (State Snapshot Transfer): full data copy for new/far-behind nodes. Methods: mysqldump, rsync, xtrabackup. IST (Incremental State Transfer): only missing writesets. IST much faster. gcache stores writesets.

### 81. What is wsrep certification?
**Answer:** Each transaction's writeset certified on all nodes. Conflicts (same row modified concurrently) → one transaction rolls back. Deterministic: same result on all nodes. `wsrep_retry_autocommit` for auto-retry.

### 82. What is Galera flow control?
**Answer:** Slows fast nodes when others lag. `gcs.fc_limit`: max writesets in queue before pausing. `gcs.fc_factor`: resume threshold. Prevents apply queue growth. Monitor `wsrep_flow_control_paused`.

---

## Advanced Replication Patterns

### 83. What is delayed replication?
**Answer:** `CHANGE REPLICATION SOURCE TO SOURCE_DELAY=3600` — apply events 1 hour late. Protection against accidental operations. Point-in-time recovery window. `Seconds_Behind_Master` reflects intentional delay.

### 84. What is filtered replication?
**Answer:** Server-side: `replicate_do_db`, `replicate_ignore_db`, `replicate_do_table`, `replicate_wild_do_table`. Source-side: `binlog_do_db`, `binlog_ignore_db`. Caution: statement-based affected by current database context.

### 85. What are replication filters per channel?
**Answer:** MySQL 5.7+: different filters per replication channel. `CHANGE REPLICATION FILTER filter FOR CHANNEL 'ch1'`. Multi-source replication with per-source table filtering.

### 86. What is relay log?
**Answer:** Local copy of binary log events on replica. I/O thread writes received events. SQL thread reads and applies. `relay_log_recovery=ON` for crash safety. Auto-purged after apply.

### 87. What is replication applier statistics?
**Answer:** `performance_schema.replication_applier_status_by_worker`: per-worker apply stats. Last applied transaction GTID, applying transaction, delay. Monitor parallel replication efficiency.

### 88. What is the binlog transaction dependency tracking?
**Answer:** `binlog_transaction_dependency_tracking`: COMMIT_ORDER (default), WRITESET, WRITESET_SESSION. WRITESET enables more parallelism on replica. Tracks row-level dependencies for parallel apply.

### 89. What is replica_preserve_commit_order?
**Answer:** MySQL 8.0: `replica_preserve_commit_order=ON`. Parallel workers commit in same order as source. Prevents read inconsistency on replica. Required for consistent reads during parallel apply.

### 90. What is the replication heartbeat?
**Answer:** Source sends heartbeat events when idle (no binlog events). `CHANGE REPLICATION SOURCE TO SOURCE_HEARTBEAT_PERIOD=30`. Replica detects source failure faster. Default: `replica_net_timeout / 2`.

---

## Data Migration & Operations

### 91. What is MySQL Shell dump/load?
**Answer:** `util.dumpInstance()`, `util.dumpSchemas()`, `util.loadDump()`. Parallel, compressed, resumable. Faster than mysqldump. Chunk-based table export. Progress tracking. DDL + data separation. MySQL 8.0+.

### 92. What is mysql_migrate_keyring?
**Answer:** Migrates encryption keys between keyring plugins. `mysql_migrate_keyring --source-keyring=... --destination-keyring=...`. Required when changing keyring backend (file → vault).

### 93. What is mysqlbinlog for data recovery?
**Answer:** Extract SQL from binary logs: `mysqlbinlog --start-datetime='...' --stop-datetime='...' binlog.000001 | mysql`. Filter by database: `--database=db`. GTID-based: `--include-gtids`. Selective recovery.

### 94. What is mysqladmin?
**Answer:** Administrative utility. `mysqladmin status`, `processlist`, `kill`, `flush-logs`, `variables`, `extended-status`, `create/drop database`, `password`, `shutdown`, `ping`. Scripting-friendly.

### 95. What is mysqlcheck?
**Answer:** Table maintenance: `mysqlcheck --check`, `--repair`, `--optimize`, `--analyze`. Works on all databases or specific tables. Equivalent to CHECK/REPAIR/OPTIMIZE TABLE SQL. Scheduled maintenance.

### 96. What is mysql_config_editor?
**Answer:** Securely store login credentials. `mysql_config_editor set --login-path=prod --host=... --user=... --password`. Creates `.mylogin.cnf` (encrypted). `mysql --login-path=prod`. Avoids plaintext passwords in scripts.

### 97. What is online buffer pool resize?
**Answer:** `SET GLOBAL innodb_buffer_pool_size = X`. Dynamic resize without restart (5.7+). Resize in chunks (`innodb_buffer_pool_chunk_size`). Monitor `Innodb_buffer_pool_resize_status`. Adjust chunk size for granularity.

---

## MySQL vs PostgreSQL

### 98. MySQL vs PostgreSQL: replication?
**Answer:** MySQL: built-in async/semi-sync/group replication, GTID, binlog-based. PostgreSQL: streaming (physical) + logical replication, WAL-based. MySQL: more replication topologies built-in. PostgreSQL: logical replication more flexible.

### 99. MySQL vs PostgreSQL: JSON support?
**Answer:** Both have native JSON. MySQL: JSON type, functions, multi-valued indexes (8.0.17+). PostgreSQL: JSONB (binary, indexable), more operators (@>, ?, #>), path queries, broader index support. PostgreSQL JSONB generally more powerful.

### 100. MySQL vs PostgreSQL: partitioning?
**Answer:** MySQL: RANGE, LIST, HASH, KEY, COLUMNS variants. PostgreSQL: RANGE, LIST, HASH with declarative syntax (10+). PostgreSQL: sub-partitioning, partition-wise join/aggregate, default partitions. PostgreSQL partitioning more mature.

### 101. MySQL vs PostgreSQL: extensibility?
**Answer:** PostgreSQL: extension system (PostGIS, pgvector, custom types, operators, index methods). MySQL: plugin API (storage engines, audit, authentication). PostgreSQL far more extensible for custom data types and operations.

### 102. MySQL vs PostgreSQL: full-text search?
**Answer:** MySQL: FULLTEXT indexes, MATCH AGAINST, boolean mode. PostgreSQL: tsvector/tsquery, GIN/GiST indexes, ranking, multiple languages, custom dictionaries. PostgreSQL FTS more powerful and flexible.

---

## Cloud MySQL

### 103. What is Amazon RDS for MySQL?
**Answer:** Managed MySQL service. Automated backups (35-day retention), Multi-AZ for HA, read replicas. Parameter groups for configuration. Performance Insights for monitoring. Major versions 5.7, 8.0.

### 104. What is Amazon Aurora MySQL?
**Answer:** MySQL-compatible, distributed storage (6 copies, 3 AZs). 5x throughput vs standard MySQL. Fast failover (<30s). Up to 15 read replicas sharing storage. Serverless v2 for auto-scaling. Backtrack for rewind.

### 105. What is Aurora Serverless?
**Answer:** Auto-scaling compute based on demand. Aurora Capacity Units (ACUs). V2: instant scaling, mixed with provisioned. No server management. Pay per ACU-second. Ideal for variable workloads.

### 106. What is Aurora Backtrack?
**Answer:** Rewind database to specific point without restore. `backtrack-window` up to 72 hours. Sub-second operation. Different from PITR (creates new cluster). Useful for accidental changes.

### 107. What is Google Cloud SQL for MySQL?
**Answer:** Google's managed MySQL. HA with regional instances. Automated backups, PITR, read replicas. Integration with GKE, App Engine. IAM database authentication. Up to 624GB RAM.

### 108. What is Azure Database for MySQL?
**Answer:** Microsoft's managed MySQL. Flexible Server deployment. Zone-redundant HA. Same-zone HA with auto failover. Read replicas. Intelligent Performance (recommendations). Cost optimization tier.

### 109. What is RDS Proxy?
**Answer:** AWS connection pooling proxy for RDS/Aurora. Reduces connection overhead. IAM authentication. Failover-aware (pins connections to correct endpoint). Useful for Lambda, serverless architectures.

---

## Advanced JSON Features

### 110. What is JSON schema validation?
**Answer:** MySQL 8.0.17+: `JSON_SCHEMA_VALID(schema, document)`. Validate JSON against JSON Schema draft. CHECK constraint: `CHECK (JSON_SCHEMA_VALID('{"type":"object","required":["name"]}', data))`. Data integrity for semi-structured data.

### 111. What is JSON_TABLE?
**Answer:** MySQL 8.0: converts JSON to relational rows. `SELECT * FROM JSON_TABLE(json_col, '$.items[*]' COLUMNS (id INT PATH '$.id', name VARCHAR(100) PATH '$.name')) AS jt`. Powerful for JSON → relational transformation.

### 112. What is JSON partial update?
**Answer:** MySQL 8.0: `JSON_SET`, `JSON_REPLACE`, `JSON_REMOVE` can update JSON in-place. Optimized binlog: only logs change, not full document. Reduces replication overhead for large JSON documents.

### 113. What is JSON_ARRAYAGG and JSON_OBJECTAGG?
**Answer:** `JSON_ARRAYAGG(col)`: aggregate values into JSON array. `JSON_OBJECTAGG(key_col, value_col)`: aggregate into JSON object. Useful for creating nested JSON from relational data.

### 114. What is the -> vs ->> operator?
**Answer:** `->` (`JSON_EXTRACT`): returns JSON value (quoted strings). `->>` (`JSON_UNQUOTE(JSON_EXTRACT())`): returns unquoted string. Use `->>` for comparisons and WHERE clauses.

### 115. What is JSON_VALUE?
**Answer:** MySQL 8.0.21+: extracts scalar from JSON with type casting. `JSON_VALUE(data, '$.age' RETURNING SIGNED)`. `ON ERROR`/`ON EMPTY` clauses. More SQL-standard than `->>`

---

## Regular Expressions & String Functions

### 116. What is REGEXP_REPLACE?
**Answer:** MySQL 8.0: `REGEXP_REPLACE(str, pattern, replacement)`. ICU regex library. Supports backreferences `\\1`. `REGEXP_LIKE()` for matching. `REGEXP_INSTR()` for position. `REGEXP_SUBSTR()` for extraction.

### 117. What is the ICU regex engine?
**Answer:** MySQL 8.0 uses ICU (International Components for Unicode) for regex. Full Unicode support. Named capture groups. Lookahead/lookbehind. `regexp_stack_limit`, `regexp_time_limit` for safety.

### 118. What are useful string functions?
**Answer:** `CONCAT_WS(',', a, b, c)` (with separator), `GROUP_CONCAT(col ORDER BY col SEPARATOR ';')`, `SUBSTRING_INDEX(str, delim, count)`, `FIND_IN_SET(str, strlist)`, `FORMAT(num, decimal)`.

---

## Operational Best Practices

### 119. What is a schema migration strategy?
**Answer:** Tools: Flyway, Liquibase, mysql-migrate, gh-ost, pt-osc. Version control migrations. Test on staging. Forward-only preferred. Rollback scripts for safety. Automated CI/CD pipeline.

### 120. What is MySQL upgrade path?
**Answer:** In-place: `mysql_upgrade` (pre-8.0), automatic dictionary upgrade (8.0+). Logical: mysqldump/reload. Replication-based: upgrade replica first, switch. Test: `mysqlcheck --check-upgrade`. Read release notes.

### 121. What is MySQL downgrade?
**Answer:** MySQL 8.0: downgrade not supported (transactional data dictionary is forward-only). Must use logical backup/restore to lower version. Version 5.7: limited in-place downgrade. Always test upgrade before production.

### 122. What are global read lock alternatives?
**Answer:** `FLUSH TABLES WITH READ LOCK`: blocks all writes. Better: `LOCK INSTANCE FOR BACKUP` (8.0+) — blocks DDL, not DML. Or `START TRANSACTION WITH CONSISTENT SNAPSHOT`. Or XtraBackup's backup lock.

### 123. What is the mysql.slow_log table?
**Answer:** MySQL can log slow queries to table. `SET GLOBAL log_output='TABLE'`. Query `mysql.slow_log` with SQL. `SET GLOBAL log_output='FILE,TABLE'` for both. TABLE format easier to query than file.

### 124. What is group_concat_max_len?
**Answer:** Maximum length of `GROUP_CONCAT()` result. Default 1024 (bytes). Silently truncates. Increase: `SET SESSION group_concat_max_len = 1000000`. Check for truncation in results.

### 125. What is max_allowed_packet?
**Answer:** Maximum size of single packet/statement. Default 64MB (8.0). Affects BLOB/TEXT inserts, large queries, replication. Source and replica must match. `SET GLOBAL max_allowed_packet = 256*1024*1024`.

---

## InnoDB Storage Optimization

### 126. What is InnoDB page flushing?
**Answer:** Writes dirty pages from buffer pool to disk. Adaptive flushing based on redo log fill rate. `innodb_adaptive_flushing=ON`. `innodb_flushing_avg_loops` controls responsiveness. `innodb_flush_neighbors` (disable for SSD).

### 127. What is innodb_flush_method?
**Answer:** Controls file I/O: `O_DIRECT` (bypass OS cache, recommended for InnoDB), `fsync` (default on Linux), `O_DIRECT_NO_FSYNC`. `O_DIRECT` prevents double buffering. Choose based on OS and storage.

### 128. What is InnoDB compression?
**Answer:** `ROW_FORMAT=COMPRESSED KEY_BLOCK_SIZE=8`. Compresses data and indexes. Pages stored as compressed (8K) + uncompressed (16K) in buffer pool. CPU trade-off. `INFORMATION_SCHEMA.INNODB_CMP` monitors compression ratio.

### 129. What is innodb_file_per_table?
**Answer:** Default ON: each table in separate .ibd file. Benefits: space reclaimed on table drop, independent tablespace management, easier backup. OFF: shared system tablespace (legacy). Always use ON.

### 130. What is OPTIMIZE TABLE for InnoDB?
**Answer:** Recreates table + indexes. Reclaims fragmented space. Uses `ALTER TABLE...FORCE` internally. Requires rebuild time + disk space. Alternative: `ALTER TABLE t ENGINE=InnoDB`. Online with ALGORITHM=INPLACE.

### 131. What is InnoDB auto-increment handling?
**Answer:** `innodb_autoinc_lock_mode`: 0 (traditional, table lock), 1 (consecutive, lightweight lock), 2 (interleaved, no lock, fastest). Mode 2 default in 8.0. Safe with ROW-based replication. Gaps possible.

### 132. What is the .ibd file structure?
**Answer:** InnoDB tablespace file. Contains: FSP header, extent descriptor pages, index pages (B-tree), undo pages (if per-table undo), BLOB pages. Grows in 1MB extents (64 pages × 16KB). `innodb_data_file_path` for system tablespace.

---

## Monitoring & Diagnostics — Advanced

### 133. What is SHOW ENGINE INNODB STATUS?
**Answer:** Comprehensive InnoDB diagnostics. Sections: SEMAPHORES, LATEST FOREIGN KEY ERROR, LATEST DETECTED DEADLOCK, TRANSACTIONS, FILE I/O, INSERT BUFFER, BUFFER POOL, ROW OPERATIONS. Parse for monitoring.

### 134. What is Performance Schema instrumentation?
**Answer:** Instruments: points of interest (function calls, waits, stages). Enable: `UPDATE setup_instruments SET ENABLED='YES' WHERE NAME LIKE '%lock%'`. Consumers: destinations for event data. Tune for minimal overhead.

### 135. What is MySQL Enterprise Monitor?
**Answer:** Oracle's commercial monitoring. Agent-based, real-time. Advisors for performance, security, replication. Query Analyzer for slow queries. Dashboard, alerts, reporting. Enterprise feature.

### 136. What is Percona Monitoring and Management (PMM)?
**Answer:** Free open-source monitoring. Agents collect metrics. Dashboard (Grafana-based). Query Analytics (similar to pg_stat_statements). MySQL, PostgreSQL, MongoDB. Integrates with Prometheus/VictoriaMetrics.

### 137. What is pt-query-digest?
**Answer:** Percona Toolkit query analysis. Parses slow query log, processlist, tcpdump. Groups similar queries. Shows: query time distribution, rows examined, lock time. Standard tool for MySQL performance analysis.

### 138. What is pt-stalk?
**Answer:** Percona tool for collecting diagnostics when problem occurs. Triggers on: CPU, threads, disk I/O. Collects: processlist, InnoDB status, OS stats, stack traces. Post-mortem analysis.

### 139. What is innodb_print_all_deadlocks?
**Answer:** Logs all deadlocks to error log (not just latest). Default OFF. Enable for production debugging. Complement `SHOW ENGINE INNODB STATUS` (shows only last deadlock). Essential for deadlock analysis.

---

## Advanced Locking Topics

### 140. What is INSERT...SELECT locking?
**Answer:** In REPEATABLE READ: `INSERT...SELECT` places shared next-key locks on source table. Can cause contention. Workaround: use READ COMMITTED or `INSERT INTO t1 SELECT...FROM t2` with explicit `FOR SHARE SKIP LOCKED`.

### 141. What is SKIP LOCKED?
**Answer:** MySQL 8.0: `SELECT ... FOR UPDATE SKIP LOCKED`. Skips rows locked by other transactions. Queue processing: multiple consumers pick unlocked rows. Non-blocking. `NOWAIT` alternative (error instead of skip).

### 142. What is NOWAIT?
**Answer:** MySQL 8.0: `SELECT ... FOR UPDATE NOWAIT`. Returns error immediately if rows locked. No waiting. Application handles retry. Used for responsive applications that can't afford lock waits.

### 143. What is a record lock?
**Answer:** InnoDB lock on single index record. Lock on PK record by value. `SELECT ... WHERE id = 5 FOR UPDATE` locks id=5 record. Visible in `performance_schema.data_locks` as `LOCK_TYPE=RECORD, LOCK_MODE=X`.

### 144. What is an auto-increment lock?
**Answer:** Special table-level lock for auto-increment generation. Duration depends on `innodb_autoinc_lock_mode`. Mode 2: released immediately. Mode 0/1: held during statement. Contention point for high-insert workloads.

### 145. What is the lock escalation in MySQL?
**Answer:** InnoDB does NOT escalate row locks to table locks (unlike SQL Server). Always row-level locks. However, table-level intention locks (IS/IX) taken automatically. No escalation concerns.

---

## Miscellaneous Advanced MySQL

### 146. What is the general query log?
**Answer:** Logs ALL queries received. `SET GLOBAL general_log = ON`. Useful for debugging, not production (huge volume). Log to file or table (`mysql.general_log`). Use pt-query-digest for analysis.

### 147. What is mysql_tzinfo_to_sql?
**Answer:** Loads OS timezone data into MySQL. `mysql_tzinfo_to_sql /usr/share/zoneinfo | mysql mysql`. Required for `CONVERT_TZ()`, named timezones. Re-run after OS timezone updates.

### 148. What is the GROUP BY implicit sorting removal?
**Answer:** MySQL 8.0: `GROUP BY` no longer implies `ORDER BY`. Previous versions: `GROUP BY col` auto-sorted. Add explicit `ORDER BY` or `ORDER BY NULL` (no sort). Performance improvement when sorting unnecessary.

### 149. What is the optimizer_trace?
**Answer:** Detailed optimizer decision log. `SET optimizer_trace='enabled=on'`. Run query. `SELECT * FROM INFORMATION_SCHEMA.OPTIMIZER_TRACE`. Shows: cost calculations, index evaluation, join ordering. Diagnostic for suboptimal plans.

### 150. What is the temptable storage engine?
**Answer:** MySQL 8.0: `internal_tmp_mem_storage_engine=TempTable` (default). In-memory engine for internal temp tables. Variable-length types supported (unlike MEMORY engine). Falls back to InnoDB on disk. `temptable_max_ram`.

### 151. What is the MEMORY storage engine?
**Answer:** In-memory tables (non-persistent). Hash indexes (default), B-tree indexes. Fixed-length rows only. Table-level locking. Lost on restart. Use cases: temporary lookup tables, caching (better: Redis).

### 152. What is the CSV storage engine?
**Answer:** Stores data as CSV files. No indexing (full scans only). Editable with text editors. Import/export friendly. `CREATE TABLE t (...) ENGINE=CSV`. Simple data exchange use case.

### 153. What is the ARCHIVE storage engine?
**Answer:** Compressed, insert-only storage. Excellent compression ratio. Supports INSERT, SELECT only (no UPDATE/DELETE). Auto-compressed. Use for log/audit data archival. Small footprint.

### 154. What is the BLACKHOLE storage engine?
**Answer:** Accepts data, stores nothing. `INSERT` succeeds, `SELECT` returns empty. Use cases: binary log relay (replicate without storing), benchmarking write throughput, testing replication topology.

### 155. What are MySQL user-defined functions (UDFs)?
**Answer:** Native C/C++ functions loaded into MySQL. `CREATE FUNCTION func RETURNS type SONAME 'lib.so'`. Higher performance than stored functions. Risk: crash server if buggy. Compile against MySQL headers.

### 156. What is component architecture?
**Answer:** MySQL 8.0: new plugin replacement. Components use services framework. `INSTALL COMPONENT 'file://component_name'`. Better isolation, dependency management. Keyring, audit log, query attributes.

### 157. What are query attributes?
**Answer:** MySQL 8.0.23+: client attaches key-value metadata to queries. `mysql_query_attribute_string()`. Route queries, tag for monitoring, pass context. ProxySQL/middleware can use for routing.

### 158. What is dual passwords?
**Answer:** MySQL 8.0.14+: `ALTER USER 'u' IDENTIFIED BY 'new' RETAIN CURRENT PASSWORD`. Both old and new passwords work during transition. `DISCARD OLD PASSWORD` finalizes. Zero-downtime password rotation.

---

## Security — Advanced

### 159. What is password validation component?
**Answer:** `INSTALL COMPONENT 'file://component_validate_password'`. Enforces password policy: length, complexity, dictionary check. `validate_password.policy`: LOW, MEDIUM, STRONG. Prevents weak passwords.

### 160. What are dynamic privileges?
**Answer:** MySQL 8.0: fine-grained privileges beyond static set. `BACKUP_ADMIN`, `CLONE_ADMIN`, `CONNECTION_ADMIN`, `GROUP_REPLICATION_ADMIN`, `REPLICATION_APPLIER`, `SYSTEM_VARIABLES_ADMIN`. Reduce SUPER usage.

### 161. What is partial revokes?
**Answer:** MySQL 8.0.16+: `partial_revokes=ON`. Revoke privileges on specific schemas from global grant. `REVOKE INSERT ON mysql.* FROM user` — user has global INSERT but not on mysql schema.

### 162. What is FIPS mode?
**Answer:** `ssl_fips_mode=ON`. Uses FIPS-validated OpenSSL module. Required for government compliance. Restricts to FIPS-approved algorithms. Affects SSL/TLS, password hashing, encryption functions.

### 163. What is MySQL Enterprise Data Masking?
**Answer:** Functions for data masking: `gen_rnd_email()`, `gen_rnd_us_phone()`, `mask_inner()`, `mask_outer()`. Generate realistic fake data. Protect PII in development/testing environments. Enterprise feature.

### 164. What is the keyring plugin architecture?
**Answer:** Key management for TDE. Plugins: `keyring_file` (simple), `keyring_encrypted_file`, `keyring_vault` (HashiCorp), `keyring_aws_kms`, `keyring_oci`. Master key stored externally. Rotate with `ALTER INSTANCE ROTATE INNODB MASTER KEY`.

---

## Schema Design Patterns

### 165. What is the EAV (Entity-Attribute-Value) pattern?
**Answer:** Dynamic attributes: `(entity_id, attribute_name, attribute_value)`. Flexible schema. Drawbacks: no type safety, complex queries, poor performance, no constraints. Better: JSON columns in MySQL 5.7+.

### 166. What is a polymorphic association?
**Answer:** `(entity_type, entity_id)` referencing multiple tables. `comments(commentable_type, commentable_id)`. No foreign key possible. Alternative: separate FK columns or inheritance table per type.

### 167. What is temporal data modeling?
**Answer:** Track entity state over time. System-versioned tables (not MySQL yet). Manual: valid_from/valid_to columns. Application-managed. Bitemporal: transaction time + valid time. Consider partitioning by time.

### 168. What is denormalization strategy?
**Answer:** Redundant data for read performance. Materialized counters, cached aggregates, flattened joins. Maintain via triggers, application logic, or events. Trade: write complexity for read speed. Common in read-heavy systems.

### 169. What is the adjacency list pattern?
**Answer:** Hierarchical data: `(id, parent_id)`. Simple, flexible. Expensive for deep tree queries. Solutions: recursive CTE (8.0+), closure table, nested sets, materialized path. CTE simplifies tree queries significantly.

### 170. What is a closure table?
**Answer:** All ancestor-descendant relationships: `tree_paths(ancestor_id, descendant_id, depth)`. All tree operations efficient: subtree, path, depth. Insert: add paths for all ancestors. More rows but very fast reads.

### 171. What is the nested set model?
**Answer:** `(left_val, right_val)` encoding. Subtree: `WHERE left BETWEEN parent.left AND parent.right`. Very fast reads. Expensive inserts (renumber all). Read-heavy, static hierarchies only.

---

## Query Patterns & Tricks

### 172. What is the sliding window pattern?
**Answer:** `SELECT *, AVG(price) OVER (ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS moving_avg`. Window functions for rolling calculations. Common in time-series analytics.

### 173. What is the running total pattern?
**Answer:** `SELECT *, SUM(amount) OVER (ORDER BY date) AS running_total FROM transactions`. Window function accumulates. Replaces self-join or subquery approach. MySQL 8.0+.

### 174. What is the top-N per group pattern?
**Answer:** `SELECT * FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY sales DESC) AS rn FROM products) t WHERE rn <= 3`. MySQL 8.0+ with window functions. Pre-8.0: self-join or user variables.

### 175. What is the pivot/unpivot pattern?
**Answer:** Pivot: `SELECT year, SUM(IF(month='Jan', amount, 0)) AS jan, SUM(IF(month='Feb', amount, 0)) AS feb FROM t GROUP BY year`. Unpivot: UNION ALL. MySQL lacks native PIVOT syntax.

### 176. What is the gap detection pattern?
**Answer:** `SELECT a.id + 1 AS gap_start, (SELECT MIN(b.id) FROM t b WHERE b.id > a.id) - 1 AS gap_end FROM t a WHERE NOT EXISTS (SELECT 1 FROM t b WHERE b.id = a.id + 1)`. Or: `LEAD(id) OVER() - id > 1`.

### 177. What is the upsert pattern?
**Answer:** `INSERT INTO t (id, count) VALUES (1, 1) ON DUPLICATE KEY UPDATE count = count + 1`. Atomic insert-or-update. Uses PK/unique index for conflict detection. `VALUES(col)` references INSERT value. `AS new_row` alias (8.0.19+).

### 178. What is batch processing pattern?
**Answer:** Process large datasets in chunks: `DELETE FROM t WHERE id BETWEEN @start AND @start + 999 AND condition`. Iterate with increasing @start. Prevents long locks, transaction size. `LIMIT` with `ORDER BY` for UPDATE/DELETE.

### 179. What is the materialized counter pattern?
**Answer:** Dedicated counter table instead of `COUNT(*)`. `UPDATE counters SET count = count + 1 WHERE name = 'users'`. Reduces full table scans. Maintain via triggers or application. Race condition: use `FOR UPDATE`.

### 180. What is conditional INSERT?
**Answer:** `INSERT INTO t SELECT ... WHERE NOT EXISTS (SELECT 1 FROM t WHERE key = ...)`. Alternative: `INSERT IGNORE` (suppresses duplicate key error), `REPLACE INTO` (delete + insert). Each has different behavior for duplicates.

---

## Networking & Protocol

### 181. What is the X Protocol?
**Answer:** New protocol on port 33060. Supports CRUD operations, async, pipelining. X DevAPI for document store. Protobuf-based. MySQL Shell, MySQL Connectors support. Coexists with classic protocol (3306).

### 182. What is connection compression?
**Answer:** `--compress` flag or `compression=...` in connection string. Algorithms: zlib, zstd, uncompressed. `protocol_compression_algorithms` server setting. Reduces network bandwidth at CPU cost. Useful for WAN replication.

### 183. What is MySQL protocol authentication handshake?
**Answer:** Client connects → server sends: protocol version, capabilities, auth plugin. Client responds: capabilities, username, auth response. Server: OK/ERR/auth switch. Supports plugin negotiation.

### 184. What is named pipe / shared memory connection?
**Answer:** Windows-only: `--protocol=PIPE` or `--protocol=MEMORY`. Faster than TCP for local connections. `named_pipe=ON`, `shared_memory=ON`. Unix: domain sockets default for localhost.

### 185. What is unix socket vs TCP connection?
**Answer:** Unix socket (default for localhost): no TCP overhead, faster, no network. TCP: required for remote, configurable port. Socket file: `/tmp/mysql.sock` or `--socket=/path`. Use socket for local connections.

---

## Miscellaneous Advanced Topics

### 186. What is MySQL maximal testing?
**Answer:** `mysqld --defaults-file=my.cnf` with intensive options. MTR (MySQL Test Run) for regression testing. `mysqltest` for test scripts. PB2 (Percona build) for automated testing. Test before production upgrades.

### 187. What is binary log compression?
**Answer:** MySQL 8.0.20+: `binlog_transaction_compression=ON`. Compresses transaction events using zstd. Reduces binlog size (~60%), network bandwidth for replication. Decompressed on replica.

### 188. What is the binlog transaction payload event?
**Answer:** 8.0.20+: compressed wrapper around transaction events. `Transaction_payload_event`. Contains compressed ROWS_EVENT, TABLE_MAP_EVENT. Transparent to replication applier.

### 189. What is source auto-positioning?
**Answer:** GTID-based: `CHANGE REPLICATION SOURCE TO SOURCE_AUTO_POSITION=1`. Replica calculates missing GTIDs automatically. No manual binlog position. Simplifies failover, replica setup. Requires GTID mode.

### 190. What is privilege_checks_user for replication?
**Answer:** MySQL 8.0.18+: `CHANGE REPLICATION SOURCE ... PRIVILEGE_CHECKS_USER='repl_applier'`. Events checked against user's privileges. Prevents replication from escalating privileges. Security hardening for multi-tenant.

### 191. What is REQUIRE_ROW_FORMAT for replication?
**Answer:** MySQL 8.0.19+: `CHANGE REPLICATION SOURCE ... REQUIRE_ROW_FORMAT=1`. Rejects STATEMENT events on channel. Prevents unsafe statement-based replication events. Security enhancement.

### 192. What is the event_scheduler?
**Answer:** `SET GLOBAL event_scheduler=ON`. Enables MySQL event scheduler thread. Executes scheduled events (CREATE EVENT). Events run as definer. Monitor in `SHOW EVENTS`, `information_schema.events`.

### 193. What is binlog_expire_logs_seconds?
**Answer:** MySQL 8.0: replaces `expire_logs_days`. Fine-grained: seconds vs days. `binlog_expire_logs_seconds = 604800` (7 days). Auto-purge expired binary logs. Monitor disk usage.

### 194. What is replica_type_conversions?
**Answer:** Controls type conversion during replication. `ALL_LOSSY`, `ALL_NON_LOSSY`, `ALL_SIGNED`, `ALL_UNSIGNED`. Empty (default): no conversions. Needed for cross-version replication with column type changes.

### 195. What is caching_sha2_password auto-generate RSA keys?
**Answer:** MySQL 8.0 auto-generates RSA key pair if not provided. Used for password exchange over non-TLS connections. `sha256_password_auto_generate_rsa_keys=ON`. Client uses server's public key. Secure without SSL.

### 196. What is innodb_dedicated_server?
**Answer:** MySQL 8.0: auto-tune InnoDB settings based on detected RAM. `innodb_dedicated_server=ON`. Auto-configures: `innodb_buffer_pool_size`, `innodb_redo_log_capacity`, `innodb_flush_method`. For dedicated MySQL servers only.

### 197. What is RESET PERSIST?
**Answer:** MySQL 8.0: removes persisted variable. `RESET PERSIST innodb_buffer_pool_size`. Removes from `mysqld-auto.cnf`. `RESET PERSIST IF EXISTS`. Without variable name: clears all persisted variables.

### 198. What is SET PERSIST?
**Answer:** MySQL 8.0: set variable and persist across restart. `SET PERSIST innodb_buffer_pool_size = 2G`. Writes to `mysqld-auto.cnf`. `SET PERSIST_ONLY` for variables requiring restart. Replaces manual config file editing.

### 199. What is the upgrade checker utility?
**Answer:** `util.checkForServerUpgrade()` in MySQL Shell. Checks compatibility before major version upgrade. Identifies: deprecated features, reserved words, syntax changes, configuration issues. Run before any upgrade.

### 200. What is EXPLAIN FORMAT=TREE?
**Answer:** MySQL 8.0.16+: tree-format EXPLAIN. Shows iterator-based execution. More intuitive than tabular format. Shows data flow, estimated costs, rows. `EXPLAIN FORMAT=TREE SELECT ...`. Consistent with EXPLAIN ANALYZE output.

---

**Total: 200 Additional MySQL Q&As**
