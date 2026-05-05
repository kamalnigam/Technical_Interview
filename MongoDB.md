# MongoDB Expert Q&A (100 Questions)

## Architecture & Core Concepts

### 1. What is MongoDB?
**Answer:** Document-oriented NoSQL database storing BSON (Binary JSON) documents. Flexible schema, rich query language, horizontal scaling via sharding, replica sets for HA. Most popular NoSQL database. Editions: Community, Enterprise, Atlas (cloud-managed).

### 2. What is BSON?
**Answer:** Binary JSON — MongoDB's wire and storage format. Extends JSON with types: Date, ObjectId, BinData, Decimal128, Int32/Int64, RegExp, Timestamp. Efficient to traverse and encode/decode. Documents limited to 16MB. Ordered key-value pairs.

### 3. What is a MongoDB document?
**Answer:** BSON object (key-value pairs). Values can be scalars, arrays, or nested documents. `_id` field is mandatory primary key (auto-generated ObjectId if absent). Max 16MB. Nesting depth max 100 levels. No enforced schema by default (schema-on-read).

### 4. What is ObjectId?
**Answer:** Default 12-byte `_id` value. Layout: 4-byte Unix epoch timestamp + 5-byte random value + 3-byte incrementing counter. Roughly time-sorted. `ObjectId().getTimestamp()` extracts creation time. Globally unique without coordination. Indexable, comparable.

### 5. What is a collection?
**Answer:** Group of documents analogous to an RDBMS table. Created implicitly on first insert. No enforced schema — documents can differ in structure. Namespace: `database.collection`. Special types: capped collections, time-series collections, views.

### 6. What is a database in MongoDB?
**Answer:** Logical container of collections. Created on first write. Special databases: `admin` (authentication, authorization), `local` (replication data, oplog), `config` (sharding metadata). `use dbName` switches context. Each database has separate files on disk.

### 7. What is the WiredTiger storage engine?
**Answer:** Default engine since MongoDB 3.2. Features: document-level concurrency control (optimistic locking), compression (snappy default, zlib, zstd), B-tree indexes, checkpointing (60s default), journaling, in-memory cache. Replaced MMAPv1.

### 8. What is the WiredTiger cache?
**Answer:** Internal data cache holding decompressed working set. Default: 50% of (RAM − 1GB) or 256MB minimum. Configured via `--wiredTigerCacheSizeGB`. Separate from filesystem cache. Monitor with `db.serverStatus().wiredTiger.cache`. Eviction threads clean dirty pages.

### 9. What is journaling in MongoDB?
**Answer:** Write-ahead logging for crash recovery. WiredTiger journals operations before applying to data files. Journal synced every 100ms (or 100MB). `{j: true}` write concern ensures journal flush before ack. Data recoverable between checkpoints via journal replay.

### 10. What is the oplog?
**Answer:** Operations log — capped collection `local.oplog.rs` on each replica set member. Records idempotent write operations. Secondaries tail the oplog to replicate data. Size configurable (`--oplogSize`). Insufficient oplog size forces full resync. Change streams built on oplog.

## Data Modeling

### 11. What is embedding vs referencing?
**Answer:** Embedding: nest related data in single document (denormalized). Fast reads, atomic writes. Referencing: store `_id` link to another collection (normalized). Use embedding for: 1:1, 1:few, data read together. Use referencing for: 1:many, many:many, independently accessed data.

### 12. When to embed documents?
**Answer:** When: data is accessed together, child data doesn't exist independently, 1:1 or 1:few relationships, bounded growth, atomic updates needed. Advantages: single read, no joins, atomic writes. Limits: 16MB document size, unbounded arrays are dangerous.

### 13. When to use references?
**Answer:** When: many:many relationships, unbounded 1:many, data accessed independently, document would exceed 16MB, data updated frequently from multiple contexts. Trade-off: requires `$lookup` or application-level joins, multiple queries.

### 14. What is the 16MB document limit?
**Answer:** Maximum BSON document size. Prevents excessive memory use during queries. Workarounds: reference instead of embed, GridFS for large files, bucketing for time-series. Arrays that grow unboundedly risk hitting this limit. Design around bounded subdocuments.

### 15. What is the Extended Reference pattern?
**Answer:** Store frequently-accessed fields from referenced document alongside the reference. Example: `orderedBy: {userId: ObjectId("..."), name: "John"}`. Avoids join for common reads. Trade-off: data duplication, eventual consistency for copied fields.

### 16. What is the Subset pattern?
**Answer:** Store most recent/relevant subset of related data in parent document, full set in separate collection. Example: product with top 10 reviews embedded, all reviews in reviews collection. Keeps working set small while maintaining completeness.

### 17. What is the Bucket pattern?
**Answer:** Group related data into fixed-size documents (buckets). Common for time-series: `{sensorId, date, measurements: [{ts, val}, ...]}`. Reduces document count, improves write efficiency, optimizes range queries. Used internally by time-series collections.

### 18. What is the Outlier pattern?
**Answer:** Handle edge cases (documents that would be too large) with overflow flag. Main document: `{title, reviews: [...first 100...], hasOverflow: true}`. Overflow document stores remaining data. Optimizes for common case, handles outliers gracefully.

### 19. What is the Computed pattern?
**Answer:** Pre-compute and store derived values to avoid expensive runtime calculations. Example: store `totalPrice`, `avgRating`, `itemCount` alongside source data. Update on writes. Trade-off: write complexity for read performance. Roll-up computations.

### 20. What is the Polymorphic pattern?
**Answer:** Store objects of different types in same collection with a `type` discriminator field. Example: `vehicles` collection with cars, trucks, motorcycles — each with different fields. Enables single-collection queries across types. Application handles type-specific logic.

## Indexes

### 21. What are MongoDB index types?
**Answer:** Single field, compound, multikey (arrays), text (full-text search), 2dsphere/2d (geospatial), hashed (sharding), wildcard (dynamic fields), partial (conditional), sparse (skip nulls), TTL (auto-delete), unique, hidden indexes.

### 22. How does a B-tree index work in MongoDB?
**Answer:** Default index structure. Balanced tree with sorted keys. O(log n) lookups, range queries, sorts. Leaf nodes contain pointers to documents. Each index entry: key values + `_id` reference. Index walks for equality, range, and sort operations.

### 23. What is a compound index?
**Answer:** Index on multiple fields. `createIndex({country: 1, city: 1, zip: 1})`. Supports queries using any leftmost prefix. ESR rule for optimal field ordering: **E**quality fields first, **S**ort fields next, **R**ange fields last. Order matters significantly.

### 24. What is the ESR rule?
**Answer:** Equality–Sort–Range ordering for compound indexes. Place equality-match fields first (exact match narrows quickly), then sort fields (avoids in-memory sort), then range fields last (scanned within narrowed set). Example: `{status: 1, createdAt: 1, price: 1}` for `status = 'active' AND price > 100 ORDER BY createdAt`.

### 25. What is a multikey index?
**Answer:** Automatically created when indexing an array field. Each array element gets a separate index entry. Only one array field per compound index. Enables efficient queries on array elements: `find({"tags": "mongodb"})`. Multikey bounds computed for array queries.

### 26. What is a text index?
**Answer:** Full-text search index. `createIndex({title: "text", body: "text"})`. Supports `$text` query with `$search`. Features: stemming, stop words, language-specific, field weights. One text index per collection. Limited compared to Atlas Search (Lucene-based).

### 27. What is a wildcard index?
**Answer:** Indexes all fields (or a subset) in a document. `createIndex({"$**": 1})` or `createIndex({"attributes.$**": 1})`. Useful for: dynamic schemas, arbitrary query patterns. Higher storage cost. Cannot support compound operations across fields. MongoDB 4.2+.

### 28. What is a partial index?
**Answer:** Index with a filter expression — only indexes documents matching the condition. `createIndex({email: 1}, {partialFilterExpression: {email: {$exists: true}}})`. Smaller, faster. Queries must match the filter to use the index. Space-efficient.

### 29. What is a TTL index?
**Answer:** Time-To-Live index auto-deletes documents after specified seconds. Single-field index on a date field. `createIndex({createdAt: 1}, {expireAfterSeconds: 86400})`. Background thread checks every 60s. Use for: sessions, logs, temporary data. Only on date fields.

### 30. What is a hidden index?
**Answer:** MongoDB 4.4+: index exists and maintained but invisible to query planner. `db.col.hideIndex("idx_name")`. Test impact of dropping index without actually dropping it. Unhide if needed. Safe index management for production.

### 31. What is a hashed index?
**Answer:** Index on hash of field value. `createIndex({userId: "hashed"})`. Used for hashed shard key (even distribution). Only supports equality queries (no range). Cannot be compound (pre-4.4) or unique. Ensures uniform distribution across shards.

### 32. What is a 2dsphere index?
**Answer:** Geospatial index for GeoJSON objects (points, lines, polygons). Supports: `$near`, `$geoWithin`, `$geoIntersects`. Spherical geometry (Earth-like). `createIndex({location: "2dsphere"})`. Common for location-based queries. Requires GeoJSON format.

### 33. What is an index intersection?
**Answer:** MongoDB can combine multiple single-field indexes to satisfy a query. Planner may intersect results from `{a: 1}` and `{b: 1}` for query on both a and b. Less efficient than compound index. Planner chooses best plan via competition. Compound index usually preferred.

### 34. What is a covered query?
**Answer:** Query satisfied entirely from the index — no document fetch needed. All queried and projected fields must be in the index. `explain()` shows `totalDocsExamined: 0` and `IXSCAN` stage. Very fast. Requires `{_id: 0}` in projection if `_id` not in index.

### 35. How to analyze query performance?
**Answer:** `db.col.find({}).explain("executionStats")`. Key metrics: `nReturned` vs `totalDocsExamined` (ratio close to 1 is ideal), `executionTimeMillis`, `stage` (IXSCAN good, COLLSCAN bad), `indexName`. `"allPlansExecution"` shows all candidate plans. Essential for optimization.

## CRUD & Query Language

### 36. What are the CRUD operations?
**Answer:** Create: `insertOne()`, `insertMany()`. Read: `find()`, `findOne()`. Update: `updateOne()`, `updateMany()`, `replaceOne()`, `findOneAndUpdate()`. Delete: `deleteOne()`, `deleteMany()`, `findOneAndDelete()`. Bulk: `bulkWrite()` for mixed operations.

### 37. What are comparison query operators?
**Answer:** `$eq` (equals), `$ne` (not equal), `$gt` (greater), `$gte` (greater or equal), `$lt` (less), `$lte` (less or equal), `$in` (matches any in array), `$nin` (matches none in array). Implicit `$eq`: `{status: "active"}` equals `{status: {$eq: "active"}}`.

### 38. What are logical query operators?
**Answer:** `$and` (all conditions), `$or` (any condition), `$not` (negation), `$nor` (none of conditions). Implicit `$and` for multiple fields: `{a: 1, b: 2}`. Explicit `$and` for same field: `{$and: [{price: {$gt: 10}}, {price: {$lt: 100}}]}`.

### 39. What are array query operators?
**Answer:** `$elemMatch` (match element satisfying all conditions), `$all` (array contains all values), `$size` (array length equals). Dot notation for nested: `"addresses.0.city"`. `$elemMatch` critical for compound conditions on single array element.

### 40. What are update operators?
**Answer:** Field: `$set`, `$unset`, `$inc`, `$mul`, `$rename`, `$min`, `$max`, `$currentDate`. Array: `$push`, `$pull`, `$addToSet`, `$pop`, `$each`, `$slice`, `$sort`, `$position`. Bitwise: `$bit`. Positional: `$` (first match), `$[]` (all), `$[<identifier>]` (filtered).

### 41. What is the $set operator?
**Answer:** Sets field value. Creates field if absent. `{$set: {status: "active", "addr.city": "NYC"}}`. Nested updates via dot notation. Array element: `{$set: {"items.0.qty": 5}}`. Most common update operator. Atomic within single document.

### 42. What is the $push operator?
**Answer:** Appends value to array. `{$push: {tags: "new"}}`. Modifiers: `$each` (multiple values), `$sort` (sort array), `$slice` (limit size), `$position` (insert at index). Example: `{$push: {scores: {$each: [90, 85], $sort: -1, $slice: 10}}}` — add scores, sort descending, keep top 10.

### 43. What is the positional $ operator?
**Answer:** Updates first matching array element. `updateOne({"items.status": "pending"}, {$set: {"items.$.status": "shipped"}})`. Requires array field in query. `$[]` updates all elements. `$[elem]` with `arrayFilters` for conditional: `{$set: {"items.$[elem].qty": 0}}, {arrayFilters: [{"elem.status": "cancelled"}]}`.

### 44. What is findOneAndUpdate()?
**Answer:** Atomically finds and modifies a document. Returns original or modified document (`returnDocument: "after"`). Useful for: queue processing, counters, conditional updates. Options: `upsert`, `sort`, `projection`. Atomic find-and-modify prevents race conditions.

### 45. What is upsert?
**Answer:** Insert if no match, update if match. `updateOne({email: "x@y.com"}, {$set: {name: "X"}}, {upsert: true})`. Creates new document from query fields + update if no match. `$setOnInsert` sets fields only on insert. Atomic operation. Useful for "create or update" patterns.

## Aggregation Framework

### 46. What is the aggregation pipeline?
**Answer:** Data processing framework with sequential stages. Documents flow through stages: `$match` → `$group` → `$sort` → `$project`. Each stage transforms the document stream. More powerful than simple find queries. Supports: joins (`$lookup`), grouping, windowing, unions.

### 47. What is $match?
**Answer:** Filters documents (like `find()`). Uses standard query operators. Place early in pipeline to reduce documents for subsequent stages. Can use indexes when first stage. `{$match: {status: "active", age: {$gte: 18}}}`.

### 48. What is $group?
**Answer:** Groups documents by `_id` expression and applies accumulators. `{$group: {_id: "$department", count: {$sum: 1}, avgSalary: {$avg: "$salary"}}}`. Accumulators: `$sum`, `$avg`, `$min`, `$max`, `$first`, `$last`, `$push`, `$addToSet`, `$stdDevPop`.

### 49. What is $project?
**Answer:** Reshapes documents — include, exclude, rename, compute fields. `{$project: {fullName: {$concat: ["$first", " ", "$last"]}, _id: 0, total: {$multiply: ["$price", "$qty"]}}}`. `1` to include, `0` to exclude. Can't mix include/exclude (except `_id: 0`).

### 50. What is $lookup?
**Answer:** Left outer join with another collection. Equality: `{$lookup: {from: "orders", localField: "_id", foreignField: "userId", as: "orders"}}`. Pipeline: `{$lookup: {from: "orders", let: {uid: "$_id"}, pipeline: [{$match: {$expr: {$eq: ["$userId", "$$uid"]}}}], as: "orders"}}`. Pipeline form supports complex joins.

### 51. What is $unwind?
**Answer:** Deconstructs array field — one document per element. `{$unwind: "$items"}` — document with 3 items becomes 3 documents. Options: `{path: "$items", preserveNullAndEmptyArrays: true, includeArrayIndex: "idx"}`. Common before `$group` on array elements.

### 52. What is $facet?
**Answer:** Runs multiple sub-pipelines on same input in parallel. `{$facet: {priceStats: [{$group: {_id: null, avg: {$avg: "$price"}}}], byCategory: [{$group: {_id: "$category", count: {$sum: 1}}}], total: [{$count: "count"}]}}`. Single pass, multiple results. Dashboards, search metadata.

### 53. What is $graphLookup?
**Answer:** Recursive lookup for graph/tree traversal. `{$graphLookup: {from: "employees", startWith: "$reportsTo", connectFromField: "reportsTo", connectToField: "_id", as: "chain", maxDepth: 5, depthField: "level"}}`. Org charts, category hierarchies, social graphs.

### 54. What is $merge?
**Answer:** Writes pipeline output to another collection (MongoDB 4.2+). `{$merge: {into: "monthly_summary", on: "_id", whenMatched: "merge", whenNotMatched: "insert"}}`. Incremental materialized views. Options: replace, merge, keepExisting, fail. Replaces `$out` for most use cases.

### 55. What is $out?
**Answer:** Writes pipeline output to collection, atomically replacing it. `{$out: "results"}`. Simpler than `$merge` but destructive (overwrites). Creates collection if absent. Must be last stage. Use `$merge` for incremental updates.

### 56. What is $unionWith?
**Answer:** MongoDB 4.4+: combines pipeline results from multiple collections. `{$unionWith: {coll: "archive_orders", pipeline: [{$match: {year: 2024}}]}}`. Like SQL UNION ALL. Enables queries across collections without ETL.

### 57. What is $setWindowFields?
**Answer:** MongoDB 5.0+: window functions in aggregation. `{$setWindowFields: {partitionBy: "$dept", sortBy: {salary: -1}, output: {rank: {$rank: {}}, runningTotal: {$sum: "$salary", window: {documents: ["unbounded", "current"]}}}}}`. Ranking, running totals, moving averages. Like SQL window functions.

### 58. What is the $expr operator?
**Answer:** Allows aggregation expressions in query context. Compare fields within a document: `find({$expr: {$gt: ["$spent", "$budget"]}})`. Used in `$match` for field-to-field comparisons. Enables aggregation operators in `find()` and `$match`.

## Replication

### 59. What is a replica set?
**Answer:** Group of mongod processes maintaining identical data. One primary (accepts writes), multiple secondaries (replicate via oplog). Automatic failover. Minimum: 3 members (or 2 data + 1 arbiter). Provides: HA, data redundancy, read scaling. Foundation of MongoDB HA.

### 60. How does replica set election work?
**Answer:** When primary unreachable, eligible secondaries call election. Raft-like consensus protocol. Majority vote required. Factors: priority (higher preferred), most recent oplog entry, network connectivity. Election typically completes in <12 seconds. Max 7 voting members, up to 50 total members.

### 61. What is replica set priority?
**Answer:** Numeric value (0–1000) influencing election. Higher priority = more likely to become primary. Priority 0: can never be primary (hidden, delayed members). Default: 1. `rs.reconfig()` to change. Useful for preferring certain hardware or data centers.

### 62. What is a hidden member?
**Answer:** Secondary invisible to client drivers (`hidden: true, priority: 0`). Not used for reads via read preferences. Use cases: dedicated reporting, backup, analytics. Participates in replication and voting but not client reads.

### 63. What is a delayed member?
**Answer:** Secondary applying oplog entries with configured delay. `{secondaryDelaySecs: 3600, priority: 0, hidden: true}`. Rolling backup — recover from accidental operations (drops, deletes) within delay window. Not for serving reads.

### 64. What is an arbiter?
**Answer:** Replica set member that votes but stores no data. Provides quorum in even-member sets. `rs.addArb("host:27017")`. Lightweight. Avoid in production when possible — prefer odd number of data-bearing nodes. Cannot become primary.

### 65. What is write concern?
**Answer:** Acknowledgment level for writes. `{w: 1}`: primary only. `{w: "majority"}`: majority of data-bearing members. `{w: 0}`: fire-and-forget. `{j: true}`: journaled. `{wtimeout: 5000}`: timeout. Higher w = more durable, higher latency. `"majority"` recommended for production.

### 66. What is read concern?
**Answer:** Isolation/consistency level for reads. `"local"`: latest data on queried member (may be rolled back). `"majority"`: data acknowledged by majority (durable). `"snapshot"`: consistent point-in-time (transactions). `"linearizable"`: real-time, reflects all majority-committed writes (high latency).

### 67. What is read preference?
**Answer:** Which member handles reads. `primary` (default, consistent), `primaryPreferred`, `secondary` (read scaling), `secondaryPreferred`, `nearest` (lowest latency). Tag sets for targeting specific members (e.g., analytics node). Trade-off: consistency vs latency/scaling.

### 68. What is the rollback in a replica set?
**Answer:** Occurs when old primary had writes not replicated to new primary. After reconnection, old primary rolls back those writes to `rollback/` directory. Rolled-back data can be manually recovered. `{w: "majority"}` prevents rollback scenarios. Monitor for rollback events.

## Sharding

### 69. What is sharding?
**Answer:** Horizontal partitioning across multiple servers (shards). Enables datasets larger than single server. Components: shards (data), config servers (metadata, 3-member CSRS), mongos routers (query routing). Scales reads and writes. Choose shard key carefully — impacts entire system.

### 70. What is a shard key?
**Answer:** Field(s) determining document placement across shards. Immutable once set (pre-5.0). Requirements: exists in every document, indexed. Characteristics of good shard key: high cardinality, even distribution, query isolation (targeted queries). Bad key = hotspots and scatter-gather queries.

### 71. What is ranged sharding?
**Answer:** Divides data into contiguous ranges of shard key values. Good for range queries on shard key. Risk: hotspots if writes are sequential (monotonically increasing keys like timestamps). Chunks split when oversized. Balancer redistributes chunks.

### 72. What is hashed sharding?
**Answer:** Hash of shard key determines placement. Even distribution (no hotspots from sequential writes). Trade-off: range queries become scatter-gather (hit all shards). `sh.shardCollection("db.col", {userId: "hashed"})`. Good for write-heavy workloads with point queries.

### 73. What is a zone (tag-based sharding)?
**Answer:** Associate shard key ranges with specific shards. Use cases: data locality (EU data on EU shards), tiered storage (hot/cold), multi-tenant isolation. `sh.addShardToZone("shard01", "EU")`, `sh.updateZoneKeyRange("db.col", {region: "EU"}, {region: "EV"}, "EU")`.

### 74. What is a chunk?
**Answer:** Contiguous range of shard key values. Default max size: 128MB. Auto-split when exceeded. Balancer moves chunks between shards for even distribution. Jumbo chunks (can't be split) are problematic — avoid low-cardinality shard keys. `sh.status()` shows chunk distribution.

### 75. What is the balancer?
**Answer:** Background process on config servers moving chunks between shards. Triggers when chunk count imbalance exceeds threshold. Configurable windows: `sh.setBalancerWindow()`. Chunk migration impacts performance — schedule during off-peak. `sh.isBalancerRunning()`.

### 76. What is a targeted vs scatter-gather query?
**Answer:** Targeted: query includes shard key — routed to single shard. Fast. Scatter-gather: no shard key in query — sent to all shards, results merged by mongos. Slow for large clusters. Design queries to include shard key. `explain()` shows shards hit.

### 77. What is mongos?
**Answer:** Query router for sharded clusters. Stateless process — run multiple for HA. Caches config server metadata. Routes operations to correct shard(s). Merges results from multiple shards. Application connects to mongos, not individual shards.

### 78. What are config servers?
**Answer:** Store sharding metadata: chunk ranges, shard locations, collection config. 3-member replica set (CSRS). Critical — cluster is read-only if unavailable. Backed up separately. Lightweight resource usage. `config` database stores metadata.

## Transactions

### 79. What are multi-document transactions?
**Answer:** ACID transactions across multiple documents/collections (4.0+ replica sets, 4.2+ sharded). `session.startTransaction()` → operations → `session.commitTransaction()` / `session.abortTransaction()`. Default 60-second timeout. Read/write concern per transaction. Use sparingly — design for single-document atomicity first.

### 80. What is single-document atomicity?
**Answer:** All writes to a single document are atomic — embedded updates, array modifications, multi-field changes. MongoDB's design philosophy: model for single-document atomicity. `updateOne({_id: 1}, {$set: {a: 1}, $push: {items: x}, $inc: {count: 1}})` — all or nothing. Prefer embedding over transactions.

### 81. What are transaction best practices?
**Answer:** Keep transactions short (< 60s default timeout). Minimize operations per transaction. Use retryable writes. Handle `TransientTransactionError` and `UnknownTransactionCommitResult` with retry logic. Don't use for single-document operations. Consider read/write concern trade-offs.

### 82. What is a retryable write?
**Answer:** Driver automatically retries certain write operations once on network errors. `retryWrites=true` in connection string (default true in 4.2+). Operations must be idempotent. Supports: `insertOne`, `updateOne`, `deleteOne`, `findOneAndUpdate`, etc. Transparent to application.

## Change Streams

### 83. What are change streams?
**Answer:** Real-time notification of data changes. `db.col.watch([{$match: {"fullDocument.status": "urgent"}}])`. Events: insert, update, replace, delete, invalidate. Resume token for fault-tolerant processing. Built on oplog. Available on collections, databases, or entire deployments. MongoDB 3.6+.

### 84. What is a resume token?
**Answer:** Opaque token in each change stream event enabling resumption from exact position. `{resumeAfter: token}` or `{startAfter: token}`. Survives application restarts. Persist token after processing each event. Guarantees at-least-once delivery with proper token management.

### 85. What are change stream use cases?
**Answer:** Event-driven architectures, real-time sync to caches/search engines, CDC (Change Data Capture), audit logging, notifications, reactive UIs, cross-service communication, materialized view updates. Alternative to polling or message queues for MongoDB-driven events.

## Security

### 86. What is MongoDB authentication?
**Answer:** Mechanisms: SCRAM-SHA-256 (default, password-based), SCRAM-SHA-1 (legacy), x.509 certificates, LDAP proxy (Enterprise), Kerberos (Enterprise). Enable with `--auth`. `db.createUser({user: "admin", pwd: "...", roles: ["root"]})`. Keyfile or x.509 for replica set member authentication.

### 87. What is MongoDB authorization (RBAC)?
**Answer:** Built-in roles: `read`, `readWrite`, `dbAdmin`, `userAdmin`, `clusterAdmin`, `root`. Per-database roles. Custom roles with specific privileges (actions on resources). `db.createRole()`. Principle of least privilege. Privilege = action (find, insert, update) + resource (db, collection).

### 88. What is field-level encryption?
**Answer:** Client-Side Field Level Encryption (CSFLE, 4.2+): encrypt specific fields before sending to server. Server never sees plaintext. Deterministic (queryable equality) or random (non-queryable, more secure) encryption. Key management via KMS (AWS, Azure, GCP, local). Schema maps define encrypted fields.

### 89. What is Queryable Encryption?
**Answer:** MongoDB 7.0+: query encrypted fields without server decryption. Supports equality and range queries on encrypted data. Uses structured encryption. Server processes queries on ciphertext. Strongest data protection — server compromise doesn't expose data. Successor to CSFLE for queryable use cases.

### 90. What is TLS/SSL in MongoDB?
**Answer:** Encrypts data in transit. Configure `--tlsMode requireTLS`, `--tlsCertificateKeyFile`, `--tlsCAFile`. Client connection: `mongodb://host/?tls=true&tlsCAFile=ca.pem`. Mutual TLS for client authentication. Required for production. Encrypts client↔server and intra-cluster communication.

## Performance & Operations

### 91. What is the MongoDB profiler?
**Answer:** Logs slow operations to `system.profile` capped collection. Levels: 0 (off), 1 (slow operations > `slowms`), 2 (all operations). `db.setProfilingLevel(1, {slowms: 100})`. Analyze with aggregation on `system.profile`. Overhead at level 2 — use temporarily for debugging.

### 92. What is currentOp()?
**Answer:** Shows currently executing operations. `db.currentOp({secs_running: {$gt: 5}})`. Identifies: long-running queries, lock waits, index builds. `db.killOp(opId)` terminates operations. Filter by namespace, operation type, duration. Essential for real-time monitoring.

### 93. What is the connection pool?
**Answer:** Drivers maintain connection pools to mongod/mongos. `maxPoolSize` (default 100), `minPoolSize`, `maxIdleTimeMS`. One pool per server per MongoClient. Connections reused. Monitor: `db.serverStatus().connections`. Properly size: don't create MongoClient per request.

### 94. What is read/write splitting?
**Answer:** Send reads to secondaries (read preference: `secondary` or `secondaryPreferred`), writes to primary. Scales read throughput. Trade-off: secondary reads may return stale data. Use for: analytics, reporting, geographically distributed reads. Not a substitute for sharding.

### 95. What is GridFS?
**Answer:** Specification for storing files larger than 16MB BSON limit. Splits file into 255KB chunks stored in `fs.chunks` collection, metadata in `fs.files`. Supports streaming, range reads. Use for: large files, video/audio. Consider object storage (S3) as alternative for pure file storage.

### 96. What is the maxTimeMS option?
**Answer:** Server-side query timeout. `db.col.find({}).maxTimeMS(5000)`. Kills operation exceeding timeout. Prevents runaway queries. Returns error on timeout. Set per-operation. Essential for production: protect against unexpected collection scans.

### 97. What is MongoDB Compass?
**Answer:** Official GUI for MongoDB. Features: visual query builder, schema analysis, aggregation pipeline builder, explain plan visualization, index management, real-time performance monitoring, CRUD operations. Free. Essential for development and exploration.

### 98. What are capped collections?
**Answer:** Fixed-size collections maintaining insertion order. Oldest documents auto-deleted when full. `db.createCollection("logs", {capped: true, size: 1048576, max: 1000})`. No delete/update (that increases doc size). High-throughput inserts. Use for: logs, circular buffers, caching.

### 99. What is a time-series collection?
**Answer:** MongoDB 5.0+: optimized for time-stamped data. `db.createCollection("metrics", {timeseries: {timeField: "ts", metaField: "sensor", granularity: "minutes"}})`. Internal bucketing for storage efficiency. Automatic indexing. Built-in window functions. Expiry via `expireAfterSeconds`. Purpose-built for IoT, monitoring, analytics.

### 100. What is MongoDB Atlas?
**Answer:** Fully managed cloud database service. Multi-cloud (AWS, Azure, GCP). Features: auto-scaling, automated backups, monitoring, Atlas Search (Lucene-based full-text), Atlas Vector Search (AI/ML embeddings), Data Federation, Charts, App Services, Triggers. Free tier (M0). Production-standard managed MongoDB.

---
**Total: 100 MongoDB Q&As**
