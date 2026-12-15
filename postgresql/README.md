# PostgreSQL interview preparation

[Repository](../README.md) · [Database design](../system-design/04-database-fundamentals/README.md) · [Question index](#question-index)

Start with the question bank for a short answer, then use the principal architect edition to explain the operational trade-offs. The two editions follow the same 100 questions.

| Study goal | Reading |
| --- | --- |
| Rehearse the essentials | [100 core questions and answers](01_PostgreSQL_QA.md) |
| Prepare for an architecture round | [100 principal architect answers using PostgreSQL 18](01_PostgreSQL_QA_Principal_Architect.md) |
| Explore additional topics | [200 additional questions and answers](01_PostgreSQL_QA_200.md) |
| Look up a concept | [Extended study notes](PostgresAllinOne.md) |

## Guided PostgreSQL internals series

Follow a write from the backend process to durable storage, then explain what happens to old row versions.

| Step | Standalone guide | Interview question |
| --- | --- | --- |
| 01 | [Process architecture](000-process-architecture.md) | Which memory is shared across connections? |
| 02 | [Shared buffers](003-shared-buffers.md) | Where does a modified database page live before it reaches disk? |
| 03 | [Write-ahead logging](002-wal.md) | How can a transaction survive a crash before its data page is written? |
| 04 | [MVCC](001-mvcc.md) | Which row version can a concurrent reader see? |
| 05 | [VACUUM](006-vacuum.md) | When can PostgreSQL reclaim an old version? |
| 06 | [Tablespaces](004-tablespaces.md) | When would you place an index on separate storage? |
| 07 | [TOAST](005-toast.md) | How does a large value affect row storage? |

## Question index

Each question opens its architect answer. Six of the first 100 questions also have a standalone guide. The process architecture introduction is a separate prerequisite.

| No. | Question | Standalone guide |
| ---: | --- | --- |
| 001 | [What is MVCC in PostgreSQL?](01_PostgreSQL_QA_Principal_Architect.md#1-what-is-mvcc-in-postgresql) | [Read guide](001-mvcc.md) |
| 002 | [Explain WAL in PostgreSQL.](01_PostgreSQL_QA_Principal_Architect.md#2-explain-wal-in-postgresql) | [Read guide](002-wal.md) |
| 003 | [What is shared_buffers?](01_PostgreSQL_QA_Principal_Architect.md#3-what-is-shared_buffers) | [Read guide](003-shared-buffers.md) |
| 004 | [What are tablespaces?](01_PostgreSQL_QA_Principal_Architect.md#4-what-are-tablespaces) | [Read guide](004-tablespaces.md) |
| 005 | [Explain TOAST.](01_PostgreSQL_QA_Principal_Architect.md#5-explain-toast) | [Read guide](005-toast.md) |
| 006 | [VACUUM vs VACUUM FULL?](01_PostgreSQL_QA_Principal_Architect.md#6-vacuum-vs-vacuum-full) | [Read guide](006-vacuum.md) |
| 007 | [What is transaction ID wraparound?](01_PostgreSQL_QA_Principal_Architect.md#7-what-is-transaction-id-wraparound) | — |
| 008 | [What is table bloat?](01_PostgreSQL_QA_Principal_Architect.md#8-what-is-table-bloat) | — |
| 009 | [How does autovacuum work?](01_PostgreSQL_QA_Principal_Architect.md#9-how-does-autovacuum-work) | — |
| 010 | [What is EXPLAIN ANALYZE?](01_PostgreSQL_QA_Principal_Architect.md#10-what-is-explain-analyze) | — |
| 011 | [Types of joins in PostgreSQL?](01_PostgreSQL_QA_Principal_Architect.md#11-types-of-joins-in-postgresql) | — |
| 012 | [What is a sequential scan?](01_PostgreSQL_QA_Principal_Architect.md#12-what-is-a-sequential-scan) | — |
| 013 | [What are CTEs?](01_PostgreSQL_QA_Principal_Architect.md#13-what-are-ctes) | — |
| 014 | [What is LATERAL?](01_PostgreSQL_QA_Principal_Architect.md#14-what-is-lateral) | — |
| 015 | [What is parallel query execution?](01_PostgreSQL_QA_Principal_Architect.md#15-what-is-parallel-query-execution) | — |
| 016 | [What is pg_stat_statements?](01_PostgreSQL_QA_Principal_Architect.md#16-what-is-pg_stat_statements) | — |
| 017 | [What is a bitmap index scan?](01_PostgreSQL_QA_Principal_Architect.md#17-what-is-a-bitmap-index-scan) | — |
| 018 | [B-tree vs GIN index?](01_PostgreSQL_QA_Principal_Architect.md#18-b-tree-vs-gin-index) | — |
| 019 | [What is a partial index?](01_PostgreSQL_QA_Principal_Architect.md#19-what-is-a-partial-index) | — |
| 020 | [What is a covering index?](01_PostgreSQL_QA_Principal_Architect.md#20-what-is-a-covering-index) | — |
| 021 | [When to use composite index?](01_PostgreSQL_QA_Principal_Architect.md#21-when-to-use-composite-index) | — |
| 022 | [What is index bloat?](01_PostgreSQL_QA_Principal_Architect.md#22-what-is-index-bloat) | — |
| 023 | [What is a GiST index?](01_PostgreSQL_QA_Principal_Architect.md#23-what-is-a-gist-index) | — |
| 024 | [What is a BRIN index?](01_PostgreSQL_QA_Principal_Architect.md#24-what-is-a-brin-index) | — |
| 025 | [What is fill factor?](01_PostgreSQL_QA_Principal_Architect.md#25-what-is-fill-factor) | — |
| 026 | [How to identify unused indexes?](01_PostgreSQL_QA_Principal_Architect.md#26-how-to-identify-unused-indexes) | — |
| 027 | [What is streaming replication?](01_PostgreSQL_QA_Principal_Architect.md#27-what-is-streaming-replication) | — |
| 028 | [What is logical replication?](01_PostgreSQL_QA_Principal_Architect.md#28-what-is-logical-replication) | — |
| 029 | [Synchronous vs asynchronous replication?](01_PostgreSQL_QA_Principal_Architect.md#29-synchronous-vs-asynchronous-replication) | — |
| 030 | [What are replication slots?](01_PostgreSQL_QA_Principal_Architect.md#30-what-are-replication-slots) | — |
| 031 | [What is hot standby?](01_PostgreSQL_QA_Principal_Architect.md#31-what-is-hot-standby) | — |
| 032 | [How to promote standby?](01_PostgreSQL_QA_Principal_Architect.md#32-how-to-promote-standby) | — |
| 033 | [What is cascading replication?](01_PostgreSQL_QA_Principal_Architect.md#33-what-is-cascading-replication) | — |
| 034 | [What is pg_basebackup?](01_PostgreSQL_QA_Principal_Architect.md#34-what-is-pg_basebackup) | — |
| 035 | [What is wal_level?](01_PostgreSQL_QA_Principal_Architect.md#35-what-is-wal_level) | — |
| 036 | [What is delayed replication?](01_PostgreSQL_QA_Principal_Architect.md#36-what-is-delayed-replication) | — |
| 037 | [What is RBAC in PostgreSQL?](01_PostgreSQL_QA_Principal_Architect.md#37-what-is-rbac-in-postgresql) | — |
| 038 | [What is row-level security?](01_PostgreSQL_QA_Principal_Architect.md#38-what-is-row-level-security) | — |
| 039 | [What is pg_hba.conf?](01_PostgreSQL_QA_Principal_Architect.md#39-what-is-pg_hbaconf) | — |
| 040 | [What is SCRAM-SHA-256?](01_PostgreSQL_QA_Principal_Architect.md#40-what-is-scram-sha-256) | — |
| 041 | [What is SSL/TLS in PostgreSQL?](01_PostgreSQL_QA_Principal_Architect.md#41-what-is-ssltls-in-postgresql) | — |
| 042 | [What is pgcrypto?](01_PostgreSQL_QA_Principal_Architect.md#42-what-is-pgcrypto) | — |
| 043 | [What is a security barrier view?](01_PostgreSQL_QA_Principal_Architect.md#43-what-is-a-security-barrier-view) | — |
| 044 | [What is SUPERUSER role?](01_PostgreSQL_QA_Principal_Architect.md#44-what-is-superuser-role) | — |
| 045 | [What is pg_audit?](01_PostgreSQL_QA_Principal_Architect.md#45-what-is-pg_audit) | — |
| 046 | [What is work_mem?](01_PostgreSQL_QA_Principal_Architect.md#46-what-is-work_mem) | — |
| 047 | [What is maintenance_work_mem?](01_PostgreSQL_QA_Principal_Architect.md#47-what-is-maintenance_work_mem) | — |
| 048 | [What is effective_cache_size?](01_PostgreSQL_QA_Principal_Architect.md#48-what-is-effective_cache_size) | — |
| 049 | [What is shared_buffers optimal size?](01_PostgreSQL_QA_Principal_Architect.md#49-what-is-shared_buffers-optimal-size) | — |
| 050 | [What is connection pooling?](01_PostgreSQL_QA_Principal_Architect.md#50-what-is-connection-pooling) | — |
| 051 | [What is PgBouncer?](01_PostgreSQL_QA_Principal_Architect.md#51-what-is-pgbouncer) | — |
| 052 | [How to identify slow queries?](01_PostgreSQL_QA_Principal_Architect.md#52-how-to-identify-slow-queries) | — |
| 053 | [What is max_connections?](01_PostgreSQL_QA_Principal_Architect.md#53-what-is-max_connections) | — |
| 054 | [What is checkpoint tuning?](01_PostgreSQL_QA_Principal_Architect.md#54-what-is-checkpoint-tuning) | — |
| 055 | [What is random_page_cost?](01_PostgreSQL_QA_Principal_Architect.md#55-what-is-random_page_cost) | — |
| 056 | [What is table partitioning?](01_PostgreSQL_QA_Principal_Architect.md#56-what-is-table-partitioning) | — |
| 057 | [Types of partitioning?](01_PostgreSQL_QA_Principal_Architect.md#57-types-of-partitioning) | — |
| 058 | [What is partition pruning?](01_PostgreSQL_QA_Principal_Architect.md#58-what-is-partition-pruning) | — |
| 059 | [What is JSON vs JSONB?](01_PostgreSQL_QA_Principal_Architect.md#59-what-is-json-vs-jsonb) | — |
| 060 | [How to index JSONB?](01_PostgreSQL_QA_Principal_Architect.md#60-how-to-index-jsonb) | — |
| 061 | [JSONB operators?](01_PostgreSQL_QA_Principal_Architect.md#61-jsonb-operators) | — |
| 062 | [What is jsonb_path_query?](01_PostgreSQL_QA_Principal_Architect.md#62-what-is-jsonb_path_query) | — |
| 063 | [What are foreign data wrappers?](01_PostgreSQL_QA_Principal_Architect.md#63-what-are-foreign-data-wrappers) | — |
| 064 | [What are materialized views?](01_PostgreSQL_QA_Principal_Architect.md#64-what-are-materialized-views) | — |
| 065 | [What is full-text search?](01_PostgreSQL_QA_Principal_Architect.md#65-what-is-full-text-search) | — |
| 066 | [What is tsvector?](01_PostgreSQL_QA_Principal_Architect.md#66-what-is-tsvector) | — |
| 067 | [What is tsquery?](01_PostgreSQL_QA_Principal_Architect.md#67-what-is-tsquery) | — |
| 068 | [What are window functions?](01_PostgreSQL_QA_Principal_Architect.md#68-what-are-window-functions) | — |
| 069 | [What is ROW_NUMBER()?](01_PostgreSQL_QA_Principal_Architect.md#69-what-is-row_number) | — |
| 070 | [What is RANK() vs DENSE_RANK()?](01_PostgreSQL_QA_Principal_Architect.md#70-what-is-rank-vs-dense_rank) | — |
| 071 | [What is LAG() and LEAD()?](01_PostgreSQL_QA_Principal_Architect.md#71-what-is-lag-and-lead) | — |
| 072 | [What are advisory locks?](01_PostgreSQL_QA_Principal_Architect.md#72-what-are-advisory-locks) | — |
| 073 | [What is LISTEN/NOTIFY?](01_PostgreSQL_QA_Principal_Architect.md#73-what-is-listennotify) | — |
| 074 | [What is COPY command?](01_PostgreSQL_QA_Principal_Architect.md#74-what-is-copy-command) | — |
| 075 | [What is VACUUM ANALYZE?](01_PostgreSQL_QA_Principal_Architect.md#75-what-is-vacuum-analyze) | — |
| 076 | [What is ANALYZE?](01_PostgreSQL_QA_Principal_Architect.md#76-what-is-analyze) | — |
| 077 | [What is autovacuum_naptime?](01_PostgreSQL_QA_Principal_Architect.md#77-what-is-autovacuum_naptime) | — |
| 078 | [What is lock monitoring?](01_PostgreSQL_QA_Principal_Architect.md#78-what-is-lock-monitoring) | — |
| 079 | [Types of locks?](01_PostgreSQL_QA_Principal_Architect.md#79-types-of-locks) | — |
| 080 | [What is deadlock?](01_PostgreSQL_QA_Principal_Architect.md#80-what-is-deadlock) | — |
| 081 | [What is connection limit?](01_PostgreSQL_QA_Principal_Architect.md#81-what-is-connection-limit) | — |
| 082 | [What is transaction isolation levels?](01_PostgreSQL_QA_Principal_Architect.md#82-what-is-transaction-isolation-levels) | — |
| 083 | [What is SERIALIZABLE isolation?](01_PostgreSQL_QA_Principal_Architect.md#83-what-is-serializable-isolation) | — |
| 084 | [What is pg_stat_activity?](01_PostgreSQL_QA_Principal_Architect.md#84-what-is-pg_stat_activity) | — |
| 085 | [What is pg_stat_user_tables?](01_PostgreSQL_QA_Principal_Architect.md#85-what-is-pg_stat_user_tables) | — |
| 086 | [What is CLUSTER command?](01_PostgreSQL_QA_Principal_Architect.md#86-what-is-cluster-command) | — |
| 087 | [What is REINDEX?](01_PostgreSQL_QA_Principal_Architect.md#87-what-is-reindex) | — |
| 088 | [What is pg_dump?](01_PostgreSQL_QA_Principal_Architect.md#88-what-is-pg_dump) | — |
| 089 | [What is pg_dumpall?](01_PostgreSQL_QA_Principal_Architect.md#89-what-is-pg_dumpall) | — |
| 090 | [What is PITR?](01_PostgreSQL_QA_Principal_Architect.md#90-what-is-pitr) | — |
| 091 | [What is archive_mode?](01_PostgreSQL_QA_Principal_Architect.md#91-what-is-archive_mode) | — |
| 092 | [What is pg_stat_bgwriter?](01_PostgreSQL_QA_Principal_Architect.md#92-what-is-pg_stat_bgwriter) | — |
| 093 | [What is temp_buffers?](01_PostgreSQL_QA_Principal_Architect.md#93-what-is-temp_buffers) | — |
| 094 | [What is log_min_duration_statement?](01_PostgreSQL_QA_Principal_Architect.md#94-what-is-log_min_duration_statement) | — |
| 095 | [What is auto_explain?](01_PostgreSQL_QA_Principal_Architect.md#95-what-is-auto_explain) | — |
| 096 | [What is pg_stat_reset()?](01_PostgreSQL_QA_Principal_Architect.md#96-what-is-pg_stat_reset) | — |
| 097 | [What is VACUUM VERBOSE?](01_PostgreSQL_QA_Principal_Architect.md#97-what-is-vacuum-verbose) | — |
| 098 | [What is heap-only tuple (HOT)?](01_PostgreSQL_QA_Principal_Architect.md#98-what-is-heap-only-tuple-hot) | — |
| 099 | [What is visibility map?](01_PostgreSQL_QA_Principal_Architect.md#99-what-is-visibility-map) | — |
| 100 | [What is pg_upgrade?](01_PostgreSQL_QA_Principal_Architect.md#100-what-is-pg_upgrade) | — |

[Back to the question index](#question-index) · [Repository](../README.md)
