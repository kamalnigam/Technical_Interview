# NoSQL Expert Q&A — 200 Questions

> **Covers:** MongoDB, Redis, Cassandra, Elasticsearch, DynamoDB, and General NoSQL Concepts.

---

## General NoSQL Concepts (Questions 1–25)

### 1. What is NoSQL?
**Answer:** "Not Only SQL" — databases that don't follow the relational model. Categories: Document (MongoDB), Key-Value (Redis, DynamoDB), Wide-Column (Cassandra, HBase), Graph (Neo4j), Search (Elasticsearch). Designed for scalability, flexibility, specific access patterns.

### 2. What is the CAP theorem?
**Answer:** Distributed system can guarantee at most 2 of 3: **Consistency** (all nodes see same data), **Availability** (every request gets response), **Partition tolerance** (system works despite network splits). Network partitions are inevitable → choose CP or AP.

### 3. What is BASE?
**Answer:** NoSQL alternative to ACID. **B**asically **A**vailable (system always responds), **S**oft state (state may change without input), **E**ventually consistent (data converges over time). Prioritizes availability over immediate consistency.

### 4. What is eventual consistency?
**Answer:** After a write, all replicas will converge to the same value eventually (no guarantee when). Trade-off for availability and performance. Conflict resolution needed. Examples: DynamoDB, Cassandra (tunable), DNS.

### 5. What is strong consistency?
**Answer:** Read always returns the most recent write. All nodes agree before acknowledging. Higher latency, lower availability during partitions. Examples: HBase, MongoDB (with majority write concern), DynamoDB (strongly consistent reads).

### 6. What is tunable consistency?
**Answer:** Application chooses consistency level per operation. Cassandra: `ONE`, `QUORUM`, `ALL`. MongoDB: write concern + read concern/preference. DynamoDB: eventual vs strongly consistent reads. Flexibility per use case.

### 7. What is sharding?
**Answer:** Horizontal partitioning across multiple servers. Each shard holds subset of data. Types: range-based, hash-based, directory-based. Enables horizontal scaling. Challenges: cross-shard queries, rebalancing, hotspots.

### 8. What is a consistent hash ring?
**Answer:** Distributes data across nodes on a virtual ring. Adding/removing nodes only moves adjacent data. Minimizes data migration. Used by DynamoDB, Cassandra, Redis Cluster. Virtual nodes (vnodes) improve balance.

### 9. What is horizontal vs vertical scaling?
**Answer:** Vertical (scale up): bigger machine, more RAM/CPU. Limited, expensive. Horizontal (scale out): add more machines. NoSQL designed for horizontal. Challenges: distributed state, network partitions, consistency.

### 10. What is polyglot persistence?
**Answer:** Using different database types for different use cases within one application. Example: PostgreSQL for transactions, Redis for caching, Elasticsearch for search, MongoDB for flexible documents. Right tool for each job.

### 11. What is denormalization in NoSQL?
**Answer:** Embedding related data together to avoid joins (which NoSQL doesn't support well). Duplicate data for read performance. Trade-off: write complexity, storage space. Design around query patterns, not data relationships.

### 12. What is schema-on-read vs schema-on-write?
**Answer:** Schema-on-write (RDBMS): enforce schema during writes. Schema-on-read (NoSQL): interpret data during reads, no enforced structure. Flexibility for evolving data. Risk: inconsistent data without application validation.

### 13. What is document model vs relational model?
**Answer:** Document: hierarchical, self-contained, denormalized, flexible schema. Relational: normalized, joined, rigid schema, foreign keys. Documents map well to application objects. Relational excels at ad-hoc queries and data integrity.

### 14. When to choose NoSQL over SQL?
**Answer:** Choose NoSQL for: flexible/evolving schema, massive scale, high throughput, simple access patterns, denormalized reads. Choose SQL for: complex queries/joins, ACID transactions, data integrity, reporting, well-defined schema.

### 15. What is a vector database?
**Answer:** Specialized for storing and querying high-dimensional vectors (embeddings). Used in AI/ML: semantic search, recommendation, RAG. Examples: Pinecone, Weaviate, Milvus, Qdrant, pgvector (PostgreSQL extension). ANN (Approximate Nearest Neighbor) search.

### 16. What is a time-series database?
**Answer:** Optimized for time-stamped data. High-write throughput, time-based queries, automatic downsampling, retention policies. Examples: InfluxDB, TimescaleDB (PostgreSQL), QuestDB, Prometheus. IoT, monitoring, financial data.

### 17. What is a graph database?
**Answer:** Data as nodes and edges (relationships). Traversal queries (friends-of-friends, shortest path). Examples: Neo4j, Amazon Neptune, JanusGraph. Cypher query language (Neo4j). Ideal for highly connected data.

### 18. What is ACID in NoSQL?
**Answer:** Some NoSQL databases now support ACID: MongoDB (4.0+ multi-document transactions), DynamoDB (TransactWriteItems), Cassandra (lightweight transactions). Limited compared to RDBMS but improving.

### 19. What is data modeling in NoSQL?
**Answer:** Design around query patterns (not entity relationships). Embed vs reference decision. Denormalize for reads. Accept data duplication. One query per access pattern. Model the query, not the data.

### 20. What is a write-ahead log in NoSQL?
**Answer:** Append-only log for durability. MongoDB: oplog (operations log). Cassandra: commit log. Redis: AOF (Append Only File). Ensures data recovery after crash. Used for replication.

### 21. What is the N+1 query problem in NoSQL?
**Answer:** Fetching list then individual lookups for each item. Worse in NoSQL without joins. Solution: embed related data (denormalize), batch reads, or application-level joins. Design to fetch data in single query.

### 22. What is a multi-model database?
**Answer:** Supports multiple data models in one system. ArangoDB (document + graph + key-value), Cosmos DB (document + graph + table + column-family), FaunaDB. Reduces technology sprawl.

### 23. What is conflict resolution in distributed databases?
**Answer:** Strategies: Last Write Wins (LWW, Cassandra default), vector clocks (Dynamo), CRDTs (Conflict-free Replicated Data Types), application-level resolution. Needed when concurrent writes to replicas conflict.

### 24. What are CRDTs?
**Answer:** Conflict-free Replicated Data Types — data structures that can be replicated and merged without conflicts. Types: G-Counter, PN-Counter, G-Set, OR-Set, LWW-Register. Used in Riak, Redis (CRDTs in Redis Enterprise).

### 25. What is the data lake vs NoSQL difference?
**Answer:** Data lake: raw storage (S3, HDFS) for analytics, schema-on-read, batch processing. NoSQL: operational database for real-time serving, structured access patterns, low-latency queries. Different purposes: analytics vs operational.

---

## MongoDB (Questions 26–90)

### 26. What is MongoDB?
**Answer:** Document database storing BSON (Binary JSON) documents. Flexible schema, rich query language, horizontal scaling via sharding, replica sets for HA. Most popular NoSQL database. Atlas (cloud), Community, Enterprise editions.

### 27. What is BSON?
**Answer:** Binary JSON — MongoDB's storage format. Supports additional types beyond JSON: Date, ObjectId, BinData, Decimal128, Int32/Int64, RegExp. Efficient to parse, ordered, typed. Documents limited to 16MB.

### 28. What is a MongoDB document?
**Answer:** BSON object (like JSON). Key-value pairs. Values can be: scalars, arrays, nested documents. `_id` field is primary key (auto-generated ObjectId if not provided). Maximum 16MB. No schema enforcement by default.

### 29. What is ObjectId?
**Answer:** 12-byte unique identifier. Components: 4-byte timestamp, 5-byte random, 3-byte counter. Time-sortable. Auto-generated for `_id` if not specified. `ObjectId.getTimestamp()` extracts creation time.

### 30. What is a MongoDB collection?
**Answer:** Group of documents (analogous to a table). No enforced schema. Dynamic schema allows documents with different structures. Created implicitly on first insert. Capped collections have fixed size.

### 31. What is a capped collection?
**Answer:** Fixed-size collection. Oldest documents automatically removed when full. Insertion order preserved. No `_id` index required if not using `_id` queries. Use cases: logs, caching, circular buffers.

### 32. What is MongoDB schema validation?
**Answer:** `db.createCollection("users", {validator: {$jsonSchema: {...}}})`. JSON Schema validation on insert/update. `validationLevel`: strict/moderate. `validationAction`: error/warn. Optional but recommended for data integrity.

### 33. What are MongoDB CRUD operations?
**Answer:** Create: `insertOne()`, `insertMany()`. Read: `find()`, `findOne()`. Update: `updateOne()`, `updateMany()`, `replaceOne()`. Delete: `deleteOne()`, `deleteMany()`. `bulkWrite()` for batch operations.

### 34. What is the MongoDB query language?
**Answer:** JSON-based query syntax. Operators: `$eq`, `$gt`, `$lt`, `$in`, `$regex`, `$exists`, `$type`. Logical: `$and`, `$or`, `$not`, `$nor`. Array: `$elemMatch`, `$all`, `$size`. Nested field: `"address.city"`.

### 35. What is the aggregation pipeline?
**Answer:** Data processing framework. Stages: `$match` (filter), `$group` (aggregate), `$sort`, `$project` (reshape), `$lookup` (join), `$unwind` (flatten arrays), `$addFields`, `$limit`, `$skip`. Sequential processing.

### 36. What is $lookup?
**Answer:** Left outer join in aggregation pipeline. `{$lookup: {from: "orders", localField: "_id", foreignField: "userId", as: "orders"}}`. Also supports pipeline-based lookup with `let` and `pipeline`. Not as efficient as embedded data.

### 37. What is $unwind?
**Answer:** Deconstructs array field into separate documents. `{$unwind: "$tags"}` — document with 3 tags becomes 3 documents. `preserveNullAndEmptyArrays: true` keeps documents with missing/empty arrays.

### 38. What is $facet?
**Answer:** Run multiple aggregation pipelines on same input. `{$facet: {priceRange: [...], categoryCount: [...], total: [...]}}`. Single scan, multiple results. Useful for dashboards, search result metadata.

### 39. What is $graphLookup?
**Answer:** Recursive lookup for graph/tree traversal. `{$graphLookup: {from: "employees", startWith: "$managerId", connectFromField: "managerId", connectToField: "_id", as: "hierarchy"}}`. Depth-limited traversal.

### 40. What are MongoDB indexes?
**Answer:** B-tree indexes (default). Types: single field, compound, multikey (arrays), text, 2dsphere (geospatial), hashed, wildcard. `db.col.createIndex({field: 1})`. ESR rule: Equality, Sort, Range for compound index order.

### 41. What is a compound index?
**Answer:** Index on multiple fields. `createIndex({country: 1, city: 1, name: 1})`. Leftmost prefix principle. Field order matters. ESR (Equality-Sort-Range) rule for optimal ordering. Supports queries using any prefix.

### 42. What is a multikey index?
**Answer:** Index on array field. Each array element gets index entry. `createIndex({tags: 1})`. One array field per compound index. Useful for querying array elements. Automatic for array fields.

### 43. What is a text index?
**Answer:** Full-text search index. `createIndex({content: "text"})`. Supports `$text` operator with `$search`. Stemming, stop words, language support. Weights for field importance. One text index per collection.

### 44. What is a wildcard index?
**Answer:** MongoDB 4.2+: indexes all fields or subset. `createIndex({"$**": 1})`. Useful for unpredictable query patterns, dynamic schemas. Filtered: `{wildcardProjection: {specificField: 1}}`. Higher storage cost.

### 45. What is a 2dsphere index?
**Answer:** Geospatial index for GeoJSON data. Supports `$near`, `$geoWithin`, `$geoIntersects`. `createIndex({location: "2dsphere"})`. Earth-like spherical geometry. Points, lines, polygons.

### 46. What is the explain() method?
**Answer:** Query plan analysis. `db.col.find({}).explain("executionStats")`. Shows: winning plan, index used, documents examined vs returned, execution time. `"allPlansExecution"` for all candidate plans.

### 47. What is a covered query?
**Answer:** Query satisfied entirely from index (no document fetch). All queried and projected fields in index. `explain()` shows `totalDocsExamined: 0`. Very fast. Equivalent to PostgreSQL index-only scan.

### 48. What is MongoDB replica set?
**Answer:** Group of mongod instances maintaining same data. One primary (writes), secondaries (replicate). Automatic failover via election. Minimum 3 members (or 2 + arbiter). `rs.initiate()` to configure.

### 49. What is replica set election?
**Answer:** When primary fails, eligible secondaries vote. Majority needed. Priority-based (higher = preferred). Raft-like consensus protocol. Typically <12 seconds for new primary. Max 7 voting members.

### 50. What is a MongoDB arbiter?
**Answer:** Replica set member that votes but holds no data. Used when even number of members. Provides quorum without data overhead. `rs.addArb("host:port")`. Avoid in production when possible.

### 51. What is read preference?
**Answer:** Controls which replica handles reads. Options: `primary` (default), `primaryPreferred`, `secondary`, `secondaryPreferred`, `nearest` (lowest latency). Tag sets for data locality. Trade-off: consistency vs latency.

### 52. What is write concern?
**Answer:** Acknowledgment level for writes. `{w: 1}` (primary only), `{w: "majority"}` (majority of members), `{w: 0}` (fire-and-forget). `{j: true}` (journaled). `{wtimeout: 5000}` (timeout). Higher = safer, slower.

### 53. What is read concern?
**Answer:** Isolation level for reads. `local` (latest on queried member), `majority` (majority-committed data), `snapshot` (consistent snapshot), `linearizable` (real-time). Affects data freshness guarantee.

### 54. What is the oplog?
**Answer:** Operations log — capped collection (`local.oplog.rs`) on each replica member. Records all write operations. Secondaries replicate by tailing oplog. Size configurable. Sufficient size prevents full resync.

### 55. What is MongoDB sharding?
**Answer:** Horizontal partitioning across shards. Components: shards (data), config servers (metadata), mongos (routers). Shard key determines distribution. Range or hashed sharding. Enables datasets larger than single server.

### 56. What is a shard key?
**Answer:** Field(s) determining document's shard. Immutable after creation (pre-5.0). High cardinality, uniform distribution, query isolation important. Bad shard key → hotspots. Hashed shard key for even distribution.

### 57. What is a mongos router?
**Answer:** Query router for sharded clusters. Directs operations to correct shard(s). Stateless — run multiple. Caches config server metadata. Merge sort for cross-shard queries. Application connects to mongos, not shards.

### 58. What are config servers?
**Answer:** Store sharding metadata: chunk ranges, shard locations, collection configuration. 3-member replica set (CSRS). Metadata critical — if unavailable, cluster read-only. Backed up separately.

### 59. What is a chunk in MongoDB sharding?
**Answer:** Contiguous range of shard key values. Default 128MB (previously 64MB). Auto-split when oversized. Balancer moves chunks between shards. Jumbo chunks (unsplittable) are problematic.

### 60. What is the MongoDB balancer?
**Answer:** Background process on config servers. Moves chunks between shards for even distribution. Runs during configurable windows. Monitor: `sh.isBalancerRunning()`. Can impact performance during migrations.

### 61. What is a scatter-gather query?
**Answer:** Query must be sent to all shards (no shard key in query). Mongos gathers results. Slow for large clusters. Targeted query (includes shard key) goes to single shard — always preferred.

### 62. What are MongoDB transactions?
**Answer:** Multi-document ACID transactions (4.0+ replica sets, 4.2+ sharded). `session.startTransaction()`, `commitTransaction()`, `abortTransaction()`. Read/write concern per transaction. 60-second default timeout. Use sparingly.

### 63. What is MongoDB change streams?
**Answer:** Real-time data change notifications. `db.col.watch()`. Returns change events (insert, update, delete, replace). Resume token for reliability. Used for: event-driven architecture, syncing, CDC.

### 64. What is MongoDB Atlas?
**Answer:** Fully managed cloud service. AWS/Azure/GCP deployment. Auto-scaling, backup, monitoring, Atlas Search (Lucene), Atlas Vector Search, Data Lake, Charts. Free tier available. Production standard.

### 65. What is Atlas Search?
**Answer:** Built-in Lucene-based search in Atlas. `$search` aggregation stage. Full-text search, fuzzy matching, facets, autocomplete, compound queries. Replaces need for separate Elasticsearch for many use cases.

### 66. What is Atlas Vector Search?
**Answer:** Vector similarity search in MongoDB Atlas. Store embeddings alongside documents. kNN and ANN search. Used for: semantic search, RAG, recommendations. Native integration — no separate vector DB needed.

### 67. What is the WiredTiger storage engine?
**Answer:** Default storage engine (3.2+). Features: document-level locking, compression (snappy/zlib/zstd), checkpointing, in-memory caching. B-tree indexes. Configurable cache size. Replaced MMAPv1.

### 68. What is WiredTiger cache?
**Answer:** Internal cache for working set. Default: 50% of (RAM - 1GB) or 256MB minimum. `cacheSizeGB` setting. Different from filesystem cache. Monitor with `serverStatus().wiredTiger.cache`.

### 69. What is journaling in MongoDB?
**Answer:** Write-ahead logging for crash recovery. WiredTiger journals every 100ms or 100MB. `{j: true}` in write concern ensures journal flush. Enabled by default. Essential for durability.

### 70. What is MongoDB Compass?
**Answer:** GUI for MongoDB. Visual query builder, schema analysis, index management, aggregation pipeline builder, performance monitoring. Free tool. Useful for development and exploration.

### 71. What is mongodump/mongorestore?
**Answer:** Backup/restore tools. BSON format. `mongodump --uri="..."` for backup. `mongorestore` for restore. `--gzip` for compression. `--oplog` for point-in-time consistency. Not recommended for large production (use Atlas backup or file-system snapshot).

### 72. What is a MongoDB view?
**Answer:** Read-only aggregation pipeline result. `db.createView("activeUsers", "users", [{$match: {active: true}}])`. Materialized on read (not stored). Use for: security (expose subset), convenience, abstraction.

### 73. What is a time series collection?
**Answer:** MongoDB 5.0+: optimized for time-stamped data. `timeseries: {timeField: "ts", metaField: "sensor"}`. Efficient storage, automatic bucketing, time-based queries. Built-in alternative to specialized time-series DB.

### 74. What is MongoDB encryption?
**Answer:** In-transit: TLS/SSL. At-rest: encrypted storage engine (Enterprise) or KMIP integration. Client-side field-level encryption (CSFLE, 4.2+): encrypt specific fields before sending to server. Queryable encryption (7.0+).

### 75. What is Queryable Encryption?
**Answer:** MongoDB 7.0+: query encrypted fields without server decryption. Client encrypts, server processes encrypted queries. Equality and range queries on encrypted data. Strongest data protection.

### 76. What is MongoDB RBAC?
**Answer:** Built-in roles: `read`, `readWrite`, `dbAdmin`, `userAdmin`, `clusterAdmin`, `root`. Custom roles with specific privileges. `db.createUser()`. Action-based: find, insert, update, remove per collection.

### 77. What is MongoDB profiler?
**Answer:** Database profiler logs slow operations. Levels: 0 (off), 1 (slow ops), 2 (all ops). `db.setProfilingLevel(1, {slowms: 100})`. Results in `system.profile` collection. Analyze with aggregation.

### 78. What is currentOp?
**Answer:** `db.currentOp()` shows running operations. Filter by: type, duration, namespace. `db.killOp(opId)` to terminate. Monitor long-running queries, locks, index builds.

### 79. What are retryable writes?
**Answer:** MongoDB 3.6+: automatic retry for transient network errors. `retryWrites=true` in connection string. Idempotent operations retried once. Requires replica set. Transparent to application.

### 80. What is the $merge stage?
**Answer:** Aggregation output to another collection. `{$merge: {into: "summary", whenMatched: "merge", whenNotMatched: "insert"}}`. Incremental materialized views. Replaces `$out` (which overwrites). MongoDB 4.2+.

### 81. What is $out stage?
**Answer:** Writes aggregation output to collection. `{$out: "results"}`. Atomically replaces existing collection. Good for materialized views. `$merge` preferred for incremental updates.

### 82. What is server selection in MongoDB drivers?
**Answer:** Driver chooses appropriate server based on read preference, server type, latency. `localThresholdMS` (default 15ms) selects from servers within latency window. Automatic retry on failure.

### 83. What is connection pooling in MongoDB?
**Answer:** Drivers maintain connection pool per mongos/mongod. `maxPoolSize` (default 100), `minPoolSize`, `maxIdleTimeMS`. Connections reused. Monitor: `serverStatus().connections`. Pool per application instance.

### 84. What is the $expr operator?
**Answer:** Compare fields within a document in queries. `find({$expr: {$gt: ["$spent", "$budget"]}})`. Used in `$match` for field-to-field comparison. Aggregation expressions in find queries.

### 85. What is the $set update operator?
**Answer:** Set field value: `{$set: {status: "active"}}`. Creates field if doesn't exist. Nested: `{$set: {"address.city": "NYC"}}`. Array element: `{$set: {"items.0.qty": 5}}`. Most common update operator.

### 86. What are array update operators?
**Answer:** `$push` (add element), `$pull` (remove matching), `$addToSet` (add if unique), `$pop` (remove first/last), `$each` (multiple elements), `$slice` (limit array size), `$position` (insert position).

### 87. What is the $ positional operator?
**Answer:** Updates first matching array element. `updateOne({"items.status": "A"}, {$set: {"items.$.qty": 10}})`. `$[]` updates all elements. `$[elem]` with `arrayFilters` for conditional updates.

### 88. What is MongoDB connection string?
**Answer:** `mongodb://user:pass@host1:27017,host2:27017/db?replicaSet=rs0&readPreference=secondary`. SRV format: `mongodb+srv://cluster.mongodb.net/db`. Options: authSource, retryWrites, w, readConcernLevel.

### 89. What is the MongoDB memory model?
**Answer:** WiredTiger cache (working set) + filesystem cache (remaining RAM). Total memory = WT cache + FS cache + connections + aggregation. `cacheSizeGB` controls WT cache. OS manages FS cache. Avoid swap.

### 90. What is the maxTimeMS option?
**Answer:** Query timeout: `db.col.find({}).maxTimeMS(5000)`. Server-side timeout. Prevents runaway queries. Configurable per operation. Throws error on timeout. Essential for production queries.

---

## Redis (Questions 91–130)

### 91. What is Redis?
**Answer:** In-memory data structure store. Used as: cache, database, message broker, streaming platform. Data structures: strings, hashes, lists, sets, sorted sets, streams, bitmaps, HyperLogLog. Single-threaded (command execution). Sub-millisecond latency.

### 92. What are Redis data structures?
**Answer:** **Strings** (text, numbers, binary up to 512MB), **Hashes** (field-value maps), **Lists** (linked lists), **Sets** (unique unordered), **Sorted Sets** (scored, ordered), **Streams** (append-only log), **Bitmaps**, **HyperLogLog** (cardinality estimation).

### 93. What is Redis Strings?
**Answer:** Simplest type. `SET key value`, `GET key`. Atomic ops: `INCR`, `DECR`, `INCRBY`, `APPEND`. Expiration: `SET key value EX 60`. `MSET`/`MGET` for multiple. Binary-safe. Caching, counters, sessions.

### 94. What is Redis Hashes?
**Answer:** Map of field-value pairs. `HSET user:1 name "John" age 30`. `HGET user:1 name`. `HGETALL`, `HMSET`, `HINCRBY`. Efficient for objects. Fewer keys than separate strings. Memory-efficient encoding for small hashes.

### 95. What is Redis Lists?
**Answer:** Ordered collection (linked list). `LPUSH`/`RPUSH` (add), `LPOP`/`RPOP` (remove), `LRANGE` (range read). Blocking: `BLPOP` (wait for element). Use cases: queues, recent items, timelines.

### 96. What is Redis Sets?
**Answer:** Unordered unique collection. `SADD`, `SMEMBERS`, `SISMEMBER`. Set operations: `SUNION`, `SINTER`, `SDIFF`. Use cases: tags, unique visitors, mutual friends. O(1) membership check.

### 97. What is Redis Sorted Sets?
**Answer:** Ordered by score (float). `ZADD leaderboard 100 "player1"`. `ZRANGE` (by rank), `ZRANGEBYSCORE` (by score), `ZRANK` (position). O(log N) operations. Leaderboards, rate limiting, priority queues.

### 98. What is Redis Streams?
**Answer:** Append-only log data structure (5.0+). `XADD`, `XREAD`, `XRANGE`. Consumer groups: `XGROUP`, `XREADGROUP`, `XACK`. Persistent messaging. Like Kafka within Redis. Event sourcing, messaging.

### 99. What is Redis consumer groups?
**Answer:** Distribute stream messages across consumers. `XGROUP CREATE stream group $`. Multiple consumers read different messages. `XACK` confirms processing. Pending entries list (PEL) tracks unacknowledged. At-least-once delivery.

### 100. What is Redis Pub/Sub?
**Answer:** Publish/subscribe messaging. `PUBLISH channel message`, `SUBSCRIBE channel`. Pattern matching: `PSUBSCRIBE news.*`. Fire-and-forget (no persistence). Disconnected subscriber misses messages. Use Streams for durability.

### 101. What is Redis persistence?
**Answer:** Two mechanisms: **RDB** (point-in-time snapshots) and **AOF** (append-only file, every write). Both can be used together. RDB: fast restore, data loss between snapshots. AOF: durable, larger files, slower restart.

### 102. What is RDB persistence?
**Answer:** `SAVE` (blocking) or `BGSAVE` (background fork). Configured: `save 60 1000` (save if 1000 changes in 60s). Binary snapshot. Compact. Fast restart. Data loss between snapshots.

### 103. What is AOF persistence?
**Answer:** Every write command appended to file. Fsync policies: `always` (every write, safest), `everysec` (default, 1s data loss), `no` (OS decides). AOF rewrite compacts file. Slower restart than RDB.

### 104. What is AOF rewrite?
**Answer:** `BGREWRITEAOF`: creates new compact AOF. Reconstructs minimal commands to reproduce current state. Removes redundant operations. Automatic trigger based on file growth. Essential for AOF maintenance.

### 105. What is Redis replication?
**Answer:** Asynchronous primary-replica. `REPLICAOF host port`. Full resync (RDB transfer) then streaming replication. Replicas serve reads. `min-replicas-to-write` for safety. Replica is exact copy.

### 106. What is Redis Sentinel?
**Answer:** HA monitoring system. Monitors primary/replicas. Automatic failover on primary failure. Service discovery (clients query Sentinel for current primary). Requires 3+ Sentinels for quorum. Notification on state changes.

### 107. What is Redis Cluster?
**Answer:** Distributed Redis with automatic sharding. 16384 hash slots distributed across nodes. Multi-master. Automatic failover per shard. No proxy needed. `MOVED`/`ASK` redirections. Minimum 3 masters + 3 replicas.

### 108. What are Redis hash slots?
**Answer:** 16384 slots, each assigned to a node. Key → `CRC16(key) % 16384` → slot → node. Hash tags `{user}:profile` and `{user}:orders` go to same slot. Enables multi-key operations within slot.

### 109. What is Redis eviction policy?
**Answer:** When `maxmemory` reached: `noeviction` (error), `allkeys-lru` (LRU any key), `volatile-lru` (LRU with TTL), `allkeys-random`, `volatile-random`, `volatile-ttl` (shortest TTL first), `allkeys-lfu`, `volatile-lfu`.

### 110. What is Redis LRU vs LFU?
**Answer:** LRU (Least Recently Used): evict least recently accessed. LFU (Least Frequently Used, Redis 4.0+): evict least frequently accessed. LFU better for hot-key workloads. `lfu-log-factor` controls frequency counter.

### 111. What is Redis pipelining?
**Answer:** Send multiple commands without waiting for each response. Reduces network round-trips. `pipe = redis.pipeline()`, add commands, `pipe.execute()`. 5-10x throughput improvement. Commands still executed sequentially on server.

### 112. What is Redis Lua scripting?
**Answer:** Execute Lua scripts atomically. `EVAL "return redis.call('GET',KEYS[1])" 1 mykey`. Atomic execution (no other commands between). KEYS and ARGV parameters. `EVALSHA` for cached scripts. Complex atomic operations.

### 113. What are Redis Functions?
**Answer:** Redis 7.0+: server-side Lua functions. `FUNCTION LOAD`. Named, versioned, stored. Replace `EVAL`/`EVALSHA`. Libraries of related functions. Persistent across restarts. Better management than raw scripts.

### 114. What is Redis Transactions?
**Answer:** `MULTI` → commands → `EXEC`. All commands execute atomically. No rollback (not like SQL transactions). `WATCH` for optimistic locking: `WATCH key`, `MULTI`, ... `EXEC` fails if key changed. CAS pattern.

### 115. What is the WATCH command?
**Answer:** Optimistic locking. `WATCH key` → read key → `MULTI` → write based on read → `EXEC`. If key modified between WATCH and EXEC, transaction aborted (returns nil). Retry in application. No blocking.

### 116. What is Redis memory optimization?
**Answer:** Use appropriate data structures. Hash encoding for small objects (`hash-max-ziplist-entries`). Compress values. Use TTL aggressively. Short key names in high-volume scenarios. `MEMORY USAGE key`. `MEMORY DOCTOR`.

### 117. What is Redis keyspace notifications?
**Answer:** Subscribe to key events. `CONFIG SET notify-keyspace-events KEA`. Events: key expired, deleted, set. Channels: `__keyevent@0__:expired`. Use for: cache invalidation, workflow triggers. Not guaranteed delivery.

### 118. What is Redis ACL?
**Answer:** Redis 6.0+: Access Control Lists. Per-user permissions. `ACL SETUSER user on >password ~key:* +get +set`. Control: commands, keys, channels. Default user. `ACL LOG` for denied commands. Replaces single `requirepass`.

### 119. What is Redis Modules?
**Answer:** Extend Redis with C modules. Popular: **RedisJSON** (native JSON), **RediSearch** (full-text search), **RedisGraph** (graph), **RedisTimeSeries** (time-series), **RedisBloom** (probabilistic). Loaded at startup.

### 120. What is RediSearch?
**Answer:** Full-text search module. `FT.CREATE idx ON HASH PREFIX 1 doc: SCHEMA title TEXT body TEXT`. `FT.SEARCH idx "query"`. Indexing, scoring, highlighting, aggregations, auto-complete. Alternative to Elasticsearch for Redis data.

### 121. What is RedisJSON?
**Answer:** Native JSON support module. `JSON.SET user $ '{"name":"John"}'`. `JSON.GET user $.name`. Path-based operations. Indexed with RediSearch. Efficient partial updates. Better than storing JSON as string.

### 122. What is Redis as a message broker?
**Answer:** Multiple patterns: Pub/Sub (fire-and-forget), Lists (simple queue), Streams (persistent, consumer groups). Streams best for reliable messaging. Not a full Kafka replacement but adequate for many use cases.

### 123. What is Redis rate limiting?
**Answer:** Fixed window: `INCR` + `EXPIRE`. Sliding window: Sorted Set with timestamps. Token bucket: Lua script. `SET key 1 EX 60 NX` for simple rate limit. Redis ideal for rate limiting due to atomic operations and speed.

### 124. What is Redis as session store?
**Answer:** Store sessions with TTL. `SET session:abc123 '{"user":"john"}' EX 3600`. Fast read/write. Auto-expiry. Shared across application instances. Spring Session Redis, Express session-redis. Common use case.

### 125. What is Redis cache-aside pattern?
**Answer:** Application checks cache → miss → read DB → write cache. `GET` → if nil → query DB → `SET with EX`. Cache invalidation on write. TTL for staleness control. Most common caching pattern.

### 126. What is Redis write-through vs write-behind?
**Answer:** Write-through: write to cache and DB simultaneously. Consistent but slower writes. Write-behind (write-back): write to cache, async write to DB. Faster writes, risk of data loss. Implement via application or Redis Gears.

### 127. What is cache stampede (thundering herd)?
**Answer:** Many requests for same expired cache key hit DB simultaneously. Solutions: lock (single writer), probabilistic early recompute, stale-while-revalidate. Redis: `SET NX` as lock, `SETNX` + compute + `SET`.

### 128. What is Redis SCAN?
**Answer:** Iterative cursor-based key scanning. `SCAN 0 MATCH user:* COUNT 100`. Non-blocking (unlike `KEYS` which blocks). Returns cursor + results. `HSCAN`, `SSCAN`, `ZSCAN` for collections. Production-safe iteration.

### 129. What is Redis memory analysis?
**Answer:** `INFO memory`: total, peak, fragmentation ratio. `MEMORY USAGE key`: per-key memory. `redis-cli --bigkeys`: find large keys. `MEMORY DOCTOR`: recommendations. `DEBUG OBJECT key`: encoding details.

### 130. What is Redis 7.0 key features?
**Answer:** Functions (replace EVAL), Sharded Pub/Sub, ACL v2 (selector-based), command metadata, client eviction, multi-part AOF, listpack encoding, performance improvements. Major evolution of Redis.

---

## Apache Cassandra (Questions 131–165)

### 131. What is Apache Cassandra?
**Answer:** Distributed wide-column store. Masterless (peer-to-peer), linearly scalable, high write throughput, tunable consistency. CQL (Cassandra Query Language). Used by: Apple, Netflix, Discord. Designed for always-on, globally distributed systems.

### 132. What is Cassandra architecture?
**Answer:** Ring topology, peer-to-peer (no master). Gossip protocol for node communication. Consistent hashing for data distribution. Virtual nodes (vnodes) for balance. Snitch determines data center/rack topology.

### 133. What is a partition key?
**Answer:** Primary key's first element determines data placement. Hash of partition key → token → node assignment. All rows with same partition key stored together. Choose high-cardinality key. Critical design decision.

### 134. What is a clustering key?
**Answer:** Remaining primary key columns after partition key. Determines sort order within partition. `PRIMARY KEY ((user_id), timestamp)` — sorted by timestamp within each user_id partition. Enables range queries within partition.

### 135. What is CQL?
**Answer:** Cassandra Query Language. SQL-like syntax. `CREATE TABLE`, `INSERT`, `SELECT`, `UPDATE`, `DELETE`. Key differences from SQL: no JOINs, limited WHERE clause (partition key required), no subqueries. Schema required.

### 136. What is a keyspace?
**Answer:** Top-level namespace (like a database). Defines replication strategy and factor. `CREATE KEYSPACE ks WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3}`. One per application typically.

### 137. What is the replication factor?
**Answer:** Number of copies per partition. RF=3 means 3 replicas on 3 different nodes. Higher RF = more availability, more storage, slower writes. `NetworkTopologyStrategy` allows per-datacenter RF.

### 138. What are consistency levels in Cassandra?
**Answer:** Per-operation tunable: `ONE` (fastest), `QUORUM` (majority: RF/2+1), `LOCAL_QUORUM` (DC-local majority), `ALL` (all replicas), `ANY` (including hinted handoff). `QUORUM` read + `QUORUM` write = strong consistency.

### 139. What is a gossip protocol?
**Answer:** Peer-to-peer state exchange. Each node periodically shares state with random nodes. Propagates: node status (up/down), schema changes, load information. Eventually consistent cluster state. No single point of failure.

### 140. What is a snitch?
**Answer:** Determines network topology (which node is in which DC/rack). Types: SimpleSnitch, GossipingPropertyFileSnitch (production), EC2Snitch, GoogleCloudSnitch. Affects replica placement and query routing.

### 141. What are virtual nodes (vnodes)?
**Answer:** Each physical node owns multiple token ranges (default 256 vnodes). Better data distribution, faster rebalancing when adding/removing nodes. `num_tokens` in cassandra.yaml. More even data distribution.

### 142. What is a SSTable?
**Answer:** Sorted String Table — immutable on-disk file. Data written via memtable flush. Multiple SSTables per table. Contains: data, index, bloom filter, compression info, statistics. Merged during compaction.

### 143. What is the memtable?
**Answer:** In-memory write buffer. Writes go to commit log + memtable. Flushed to SSTable when full or on timer. One per table. Sorted by partition key + clustering key. Configurable size.

### 144. What is the commit log?
**Answer:** Write-ahead log for durability. Every write appended before memtable. Crash recovery: replay unflushed commit log segments. Stored on separate disk recommended. Segment recycling after memtable flush.

### 145. What is compaction?
**Answer:** Merges SSTables, removes tombstones, reclaims space. Strategies: **SizeTieredCompactionStrategy** (STCS, write-heavy), **LeveledCompactionStrategy** (LCS, read-heavy), **TimeWindowCompactionStrategy** (TWCS, time-series).

### 146. What is STCS?
**Answer:** Size-Tiered Compaction: merges similarly-sized SSTables. Good for write-heavy workloads. Drawback: requires 50% free disk space for compaction. Higher read amplification (more SSTables to check).

### 147. What is LCS?
**Answer:** Leveled Compaction: organizes SSTables into levels. L0 → L1 → L2 (10x size increase). Each level has non-overlapping SSTables. Better read performance (fewer files). Higher write amplification. Read-heavy workloads.

### 148. What is TWCS?
**Answer:** Time Window Compaction: groups SSTables by time window. Ideal for time-series data with TTL. Whole windows dropped when expired. Most efficient for time-series with TTL. Don't mix time-series with updates.

### 149. What are tombstones?
**Answer:** Markers for deleted data. `DELETE` creates tombstone (doesn't immediately remove). Propagated via compaction. `gc_grace_seconds` (default 10 days) before removal. Excessive tombstones hurt read performance. Avoid delete-heavy patterns.

### 150. What is hinted handoff?
**Answer:** When target node is down, coordinator stores hint. When node recovers, hints replayed. Time-limited: `max_hint_window_in_ms` (default 3 hours). Doesn't guarantee delivery. Repair fills remaining gaps.

### 151. What is read repair?
**Answer:** During read, coordinator detects inconsistency between replicas. Sends repair to out-of-date replicas. Blocking (before response) at `ALL` consistency, async at `QUORUM`. Passive consistency mechanism.

### 152. What is anti-entropy repair?
**Answer:** `nodetool repair`: full or incremental. Compares data across replicas using Merkle trees. Synchronizes differences. Run regularly (weekly or less). Essential for consistency maintenance.

### 153. What is a Bloom filter in Cassandra?
**Answer:** Probabilistic structure per SSTable. Quickly determines if partition key might exist (false positives, no false negatives). Avoids unnecessary disk reads. `bloom_filter_fp_chance` configurable (default 0.01).

### 154. What is lightweight transaction (LWT)?
**Answer:** Compare-and-set: `INSERT IF NOT EXISTS`, `UPDATE IF col = value`. Uses Paxos consensus (4 round-trips). Much slower than normal writes. Use sparingly. Linearizable consistency for single partition.

### 155. What is materialized view in Cassandra?
**Answer:** Server-maintained denormalized view. `CREATE MATERIALIZED VIEW mv AS SELECT ... FROM t WHERE ...`. Automatic sync with base table. Performance concerns: additional write overhead, consistency lag. Use cautiously.

### 156. What is secondary index in Cassandra?
**Answer:** Index on non-primary-key column. `CREATE INDEX ON t(col)`. Local index per node. Scatter-gather query (all nodes queried). Poor for high-cardinality. Better: SASI index or materialized view. Generally avoid.

### 157. What is SASI index?
**Answer:** SSTable Attached Secondary Index. Better than built-in secondary index. Supports: prefix search, LIKE, inequality, tokenization. Attached to SSTable lifecycle. Not recommended for production (deprecated in favor of SAI).

### 158. What is SAI (Storage-Attached Index)?
**Answer:** Cassandra 4.0+: improved secondary indexing. Per-SSTable index structures. Better performance than legacy secondary indexes. Supports numeric ranges, string equality. Recommended over SASI.

### 159. What is Cassandra data modeling principles?
**Answer:** 1) Know your queries first. 2) One table per query pattern. 3) Denormalize aggressively. 4) Avoid large partitions (100MB guideline). 5) No JOINs — embed or duplicate. 6) Partition key = access pattern.

### 160. What is a wide partition?
**Answer:** Partition with many clustering rows. Example: all messages in a chat room. Risk: performance degradation when too large (>100MB). Solution: bucket partitions (add time bucket to partition key).

### 161. What is Cassandra batch?
**Answer:** `BEGIN BATCH ... APPLY BATCH`. Atomic for single partition (logged batch). Unlogged batch: no atomicity guarantee. NOT for performance (anti-pattern). Use for: maintaining denormalized copies atomically.

### 162. What is the coordinator node?
**Answer:** Node receiving client request. Routes to replica nodes based on partition key and consistency level. Any node can be coordinator. Token-aware drivers send to correct node directly (optimal).

### 163. What is nodetool?
**Answer:** CLI for Cassandra operations. `nodetool status` (cluster state), `nodetool repair`, `nodetool compact`, `nodetool flush`, `nodetool info`, `nodetool describecluster`, `nodetool tpstats` (thread pools).

### 164. What is Cassandra vs MongoDB?
**Answer:** Cassandra: write-optimized, masterless, linear scaling, tunable consistency, no ad-hoc queries. MongoDB: flexible queries, aggregation framework, primary-secondary, document model. Cassandra for massive write scale, MongoDB for flexible querying.

### 165. What is DataStax Astra DB?
**Answer:** Managed Cassandra-as-a-Service. Built on Apache Cassandra. Serverless option. APIs: CQL, REST, GraphQL, Document. Vector search capability. Free tier. Multi-cloud.

---

## Elasticsearch (Questions 166–190)

### 166. What is Elasticsearch?
**Answer:** Distributed search and analytics engine built on Apache Lucene. Full-text search, structured search, analytics, logging. REST API. JSON documents. Near real-time search. Part of Elastic Stack (ELK: Elasticsearch, Logstash, Kibana).

### 167. What is an Elasticsearch index?
**Answer:** Collection of documents with similar characteristics (like a database table). Has mapping (schema), settings (shards, replicas, analyzers). Documents stored as JSON. Indexed for fast search.

### 168. What is a mapping?
**Answer:** Schema definition for an index. Field types: `text` (analyzed for search), `keyword` (exact match), `integer`, `date`, `boolean`, `nested`, `geo_point`. Dynamic mapping auto-detects. Explicit mapping recommended.

### 169. What is text vs keyword type?
**Answer:** `text`: analyzed (tokenized, lowercased, stemmed). Full-text search. Not for sorting/aggregation. `keyword`: exact value, not analyzed. Sorting, filtering, aggregation. Often both: `title` as text + `title.keyword` as keyword.

### 170. What is an analyzer?
**Answer:** Text processing pipeline: character filters → tokenizer → token filters. Standard analyzer: lowercase + standard tokenizer. Custom: `{tokenizer: "standard", filter: ["lowercase", "stemmer"]}`. Language-specific analyzers.

### 171. What is an inverted index?
**Answer:** Core search structure. Maps terms → document IDs. "quick" → [doc1, doc3], "brown" → [doc1, doc2]. Enables fast full-text search. Each analyzed field has inverted index. Foundation of Lucene/Elasticsearch.

### 172. What is a shard?
**Answer:** Elasticsearch index divided into shards. Each shard is a Lucene index. Primary shards (data) + replica shards (copies). Number of primary shards fixed at creation (default 1 in 7.x+). Distributed across nodes.

### 173. What is a replica shard?
**Answer:** Copy of primary shard on different node. Provides: HA (failover) and read scaling. `number_of_replicas` configurable (default 1). Search can hit primary or replica. More replicas = better read throughput.

### 174. What is the Elasticsearch query DSL?
**Answer:** JSON-based query language. Match queries (full-text), term queries (exact), bool queries (must/should/must_not/filter), range, nested, geo queries. `query` context (relevance scoring) vs `filter` context (yes/no, cacheable).

### 175. What is a bool query?
**Answer:** Combines clauses: `must` (AND, scored), `should` (OR, scored), `must_not` (NOT, filter), `filter` (AND, not scored, cached). Example: `{bool: {must: [{match: {title: "search"}}], filter: [{range: {date: {gte: "2024-01-01"}}}]}}`.

### 176. What is relevance scoring?
**Answer:** TF-IDF (pre-7.x) or BM25 (default). Term frequency, inverse document frequency, field length normalization. `_score` per hit. Boost fields, function_score for custom scoring. `explain: true` to understand scoring.

### 177. What is Elasticsearch aggregations?
**Answer:** Analytics framework. Types: **Metric** (avg, sum, min, max, cardinality), **Bucket** (terms, date_histogram, range, filter), **Pipeline** (moving_avg, derivative, cumulative_sum). Nested aggregations for complex analytics.

### 178. What is a terms aggregation?
**Answer:** Group by field values (like GROUP BY). `{aggs: {by_status: {terms: {field: "status.keyword"}}}}`. Returns buckets with doc_count. Size controls top-N buckets. Approximate for high-cardinality fields.

### 179. What is the date_histogram aggregation?
**Answer:** Time-based bucketing. `{date_histogram: {field: "timestamp", calendar_interval: "month"}}`. Fixed intervals or calendar-aware. Essential for time-series dashboards. Nest metric aggregations inside.

### 180. What is Elasticsearch cluster management?
**Answer:** Node roles: master (cluster state), data (store/search), ingest (preprocessing), coordinating (routing). Dedicated master nodes (3+) for stability. `_cluster/health` API for status: green/yellow/red.

### 181. What is the Elasticsearch refresh interval?
**Answer:** How often data becomes searchable. Default 1 second (near real-time). `index.refresh_interval: "30s"` for write-heavy indexes. `-1` to disable (manual refresh). Trade-off: search freshness vs indexing performance.

### 182. What is index lifecycle management (ILM)?
**Answer:** Automate index phases: hot (active writes), warm (read-only, fewer replicas), cold (infrequent access, freeze), delete. Time or size-based transitions. Essential for log data. `_ilm/policy` API.

### 183. What is the ELK Stack?
**Answer:** Elasticsearch + Logstash + Kibana. Logstash: data ingestion/transformation. Elasticsearch: storage/search. Kibana: visualization/dashboards. Now called Elastic Stack (includes Beats for lightweight collection).

### 184. What is Kibana?
**Answer:** Visualization platform for Elasticsearch. Dashboards, charts, maps, tables. Discover (explore data), Lens (drag-and-drop viz), Canvas (presentations). KQL (Kibana Query Language). Dev Tools console.

### 185. What is Logstash?
**Answer:** Data ingestion pipeline. Inputs: files, syslog, Kafka, JDBC. Filters: grok (regex parsing), mutate, date, geoip. Outputs: Elasticsearch, S3, Kafka. Heavy (JVM). Alternative: Filebeat + Ingest Pipeline.

### 186. What is an ingest pipeline?
**Answer:** Server-side document processing before indexing. Processors: grok, date, rename, set, split, json, geoip. `PUT _ingest/pipeline/my_pipeline`. Attach to index: `index.default_pipeline`. Replaces simple Logstash use cases.

### 187. What is Elasticsearch security?
**Answer:** X-Pack security (built-in since 7.x). TLS encryption, RBAC (roles, users), API keys, field/document-level security, audit logging. `elasticsearch-setup-passwords`. LDAP/AD/SAML/OIDC authentication.

### 188. What is cross-cluster replication?
**Answer:** Replicate indexes across Elasticsearch clusters. Leader-follower model. Use cases: geo-proximity, disaster recovery, centralized reporting. `PUT /follower_index/_ccr/follow`. Async replication.

### 189. What is Elasticsearch vector search?
**Answer:** 8.0+: native vector search with `dense_vector` field type. kNN search: `{knn: {field: "embedding", query_vector: [...], k: 10}}`. ANN with HNSW algorithm. Hybrid search: combine vector + text relevance.

### 190. What is Elastic Agent?
**Answer:** Unified data shipper replacing individual Beats. Fleet-managed (centralized control). Collects logs, metrics, security events. Elastic integrations for 100+ data sources. Simpler deployment than managing multiple Beats.

---

## Amazon DynamoDB (Questions 191–210)

### 191. What is DynamoDB?
**Answer:** AWS fully managed NoSQL. Key-value + document model. Single-digit millisecond latency. Serverless (on-demand) or provisioned capacity. Auto-scaling. Built-in replication (3 AZs). SLA: 99.999% (global tables). Used by Amazon.com.

### 192. What is DynamoDB table design?
**Answer:** Table has: partition key (hash key) and optional sort key (range key). Together form primary key. Items (rows) up to 400KB. No schema enforcement beyond keys. Design for access patterns.

### 193. What is a partition key?
**Answer:** Hash key determining partition placement. Must be in every query. High cardinality for even distribution. Bad: status (few values). Good: userId, orderId. `GetItem` requires full primary key.

### 194. What is a sort key?
**Answer:** Range key within partition. Enables range queries: `begins_with`, `between`, `>`, `<`. Composite sort keys: `STATUS#TIMESTAMP`. Hierarchical: `COUNTRY#STATE#CITY`. Flexible querying within partition.

### 195. What is a Global Secondary Index (GSI)?
**Answer:** Alternate access pattern with different partition key + optional sort key. Separate throughput. Eventually consistent (async replication from base table). Up to 20 GSIs per table. Projected attributes.

### 196. What is a Local Secondary Index (LSI)?
**Answer:** Same partition key, different sort key. Shares base table capacity. Strongly consistent reads available. Must be created at table creation. Up to 5 per table. 10GB partition limit.

### 197. What is DynamoDB capacity modes?
**Answer:** **On-demand**: pay per request, auto-scales instantly. **Provisioned**: specify RCU/WCU, auto-scaling optional. On-demand: unpredictable workloads. Provisioned: predictable, cost-optimized. Switch between modes.

### 198. What are RCU and WCU?
**Answer:** Read Capacity Unit: 1 strongly consistent read/sec (4KB item) or 2 eventually consistent reads/sec. Write Capacity Unit: 1 write/sec (1KB item). Calculate based on item size and throughput. Transactional: 2x cost.

### 199. What is DynamoDB single-table design?
**Answer:** Store multiple entity types in one table. Generic keys: PK=`USER#123`, SK=`ORDER#456`. GSI for alternative access. Reduces table count, enables transactions across entities. Requires careful planning.

### 200. What is DynamoDB Streams?
**Answer:** Ordered, time-ordered stream of item changes. Trigger Lambda functions on change. Use cases: replication, analytics, event-driven architecture. Stream records: KEYS_ONLY, NEW_IMAGE, OLD_IMAGE, NEW_AND_OLD_IMAGES.

### 201. What is DynamoDB Global Tables?
**Answer:** Multi-region, multi-active replication. Write to any region. Conflict resolution: last writer wins. Sub-second replication. 99.999% SLA. `CreateGlobalTable`. Active-active architecture.

### 202. What is DAX (DynamoDB Accelerator)?
**Answer:** In-memory cache for DynamoDB. Microsecond read latency (vs milliseconds). Write-through cache. Fully managed. Compatible with DynamoDB API (drop-in). Item cache + query cache. Ideal for read-heavy.

### 203. What is PartiQL in DynamoDB?
**Answer:** SQL-compatible query language for DynamoDB. `SELECT * FROM "Users" WHERE pk = 'USER#123'`. `INSERT`, `UPDATE`, `DELETE`. Easier for SQL-familiar developers. Available in console, SDK, CLI. Same underlying API.

### 204. What are DynamoDB transactions?
**Answer:** `TransactWriteItems`: atomic write across up to 100 items/tables. `TransactGetItems`: consistent read across items. ACID within transaction. 2x WCU/RCU cost. Idempotent with client token.

### 205. What is DynamoDB TTL?
**Answer:** Auto-delete expired items. Set TTL attribute (Unix epoch seconds). DynamoDB deletes within 48 hours of expiration. No additional cost. Use for: sessions, logs, temporary data. Appears in Streams.

### 206. What is DynamoDB backup?
**Answer:** On-demand backup: `CreateBackup`. Full table backup, no performance impact. Point-in-time recovery (PITR): continuous backup, restore to any second in last 35 days. Both restore to new table.

### 207. What is DynamoDB filter expression?
**Answer:** `FilterExpression`: applied after read, before return. Does NOT reduce consumed capacity (full scan/query still happens). Use key conditions for efficiency. Filters only reduce returned items, not scanned.

### 208. What is adaptive capacity?
**Answer:** DynamoDB automatically handles uneven partition access. Hot partitions get more throughput from unused capacity. Instant adaptive capacity (no delay). Reduces throttling for skewed workloads.

### 209. What is DynamoDB export to S3?
**Answer:** Export full table to S3 in DynamoDB JSON or Amazon Ion format. No read capacity consumed. Point-in-time export. Use for analytics (Athena, Redshift). Incremental export (2023+).

### 210. What is DynamoDB vs MongoDB?
**Answer:** DynamoDB: serverless, auto-scaling, AWS-native, limited query flexibility, single-table design pattern. MongoDB: rich queries, aggregation, flexible deployment, more operational control. DynamoDB for AWS-native serverless, MongoDB for query flexibility.

---

**Total: 200 NoSQL Q&As** (General: 25, MongoDB: 65, Redis: 40, Cassandra: 35, Elasticsearch: 25, DynamoDB: 20)
