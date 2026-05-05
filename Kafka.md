# Apache Kafka Expert Q&A (100 Questions)

## Architecture & Core Concepts

### 1. What is Apache Kafka?
**Answer:** Distributed event streaming platform for high-throughput, fault-tolerant message processing. Used for real-time data pipelines, stream processing. Core components: Topics, Partitions, Brokers, Producers, Consumers.

### 2. What is a Kafka topic?
**Answer:** Logical channel/category for messages. Topics split into partitions for parallelism. Messages appended to partitions in ordered, immutable sequence. Retention configurable.

### 3. What are Kafka partitions?
**Answer:** Sub-divisions of topics for parallel processing and scalability. Each partition is ordered, immutable log. Messages have offsets. Number of partitions determines max consumer parallelism.

### 4. What is a Kafka broker?
**Answer:** Kafka server that stores and serves messages. Multiple brokers form a cluster. Each broker handles reads/writes for partition replicas. Coordinated via ZooKeeper/KRaft.

### 5. What is partition replication?
**Answer:** Copies of partitions across brokers for fault tolerance. Replication factor (e.g., 3) determines copies. One leader handles I/O, followers replicate. ISR (In-Sync Replicas) tracks synchronized replicas.

### 6. What is the leader-follower model?
**Answer:** Each partition has one leader (handles reads/writes) and N-1 followers (replicate data). If leader fails, follower promoted. Ensures high availability and consistency.

### 7. What is an offset in Kafka?
**Answer:** Unique sequential ID for each message in partition. Consumers track position via offsets. Can be committed to Kafka (__consumer_offsets topic) or external store. Enables replay.

### 8. What is a consumer group?
**Answer:** Group of consumers sharing topic consumption. Each partition assigned to one consumer in group. Enables load balancing and fault tolerance. Rebalancing on member changes.

### 9. What is partition assignment?
**Answer:** Mapping partitions to consumers in group. Strategies: Range, Round Robin, Sticky, Cooperative Sticky. Controlled by partition.assignment.strategy. Rebalance triggers reassignment.

### 10. What is ZooKeeper's role in Kafka?
**Answer:** (Legacy) Manages cluster metadata, broker coordination, leader election. Tracks brokers, topics, partitions. Being replaced by KRaft (Kafka Raft metadata mode). Critical for cluster health.

## Producers

### 11. What is a Kafka producer?
**Answer:** Client that publishes messages to topics. Handles partitioning, batching, compression, retries. Supports sync/async sends. Configurable with acks, batch size, linger.ms.

### 12. What are producer acks?
**Answer:** Acknowledgment levels for durability: acks=0 (no ack), acks=1 (leader ack), acks=all/-1 (all ISR ack). Higher acks = more durability, less throughput.

### 13. What is idempotent producer?
**Answer:** Ensures exactly-once delivery for single partition. enable.idempotence=true. Kafka deduplicates based on producer ID and sequence number. Prevents duplicates on retries.

### 14. What is producer batching?
**Answer:** Groups multiple messages before sending to reduce network calls. Configured via batch.size and linger.ms. Trade-off: latency vs throughput. Compression applies to batches.

### 15. What is linger.ms?
**Answer:** Time producer waits before sending batch. Higher value = larger batches (better throughput), more latency. Default 0 (send immediately). Tune based on use case.

### 16. What is producer compression?
**Answer:** Compresses message batches to save bandwidth/storage. Types: gzip, snappy, lz4, zstd. compression.type parameter. Trade-off: CPU vs I/O. Decompression by consumers.

### 17. What is max.in.flight.requests.per.connection?
**Answer:** Maximum unacknowledged requests per connection. Default 5. Set to 1 with idempotence=false for strict ordering. Higher values = better throughput but ordering risk on retries.

### 18. What is producer partitioner?
**Answer:** Determines which partition receives message. Default: hash(key) % partitions, or round-robin if no key. Custom partitioners possible via Partitioner interface.

### 19. What is producer retry?
**Answer:** Automatic resend on transient failures. retries parameter (default Integer.MAX). retry.backoff.ms controls delay. Idempotent producers handle duplicates. delivery.timeout.ms limits total time.

### 20. What is producer buffer memory?
**Answer:** Memory buffer for batching messages. buffer.memory parameter (default 32MB). Blocks send() when full (or throws exception based on max.block.ms). Monitor for backpressure.

## Consumers

### 21. What is a Kafka consumer?
**Answer:** Client that reads messages from topics. Subscribe to topics, poll for records, process, commit offsets. Part of consumer group for load balancing.

### 22. What is consumer offset commit?
**Answer:** Persisting consumer position to __consumer_offsets topic. Auto-commit (enable.auto.commit=true) or manual. Controls reprocessing on failure/restart.

### 23. What is auto.commit.interval.ms?
**Answer:** Frequency of automatic offset commits (default 5s). Trade-off: at-least-once (lower interval) vs exactly-once. Manual commit gives more control over semantics.

### 24. What is consumer rebalance?
**Answer:** Redistribution of partitions among consumers when group membership changes (join/leave/fail). Triggers: consumer add/remove, partition change. Causes brief unavailability.

### 25. What is session.timeout.ms?
**Answer:** Max time before consumer considered dead if no heartbeat. Default 10s. Triggers rebalance if exceeded. Higher = slower failure detection, fewer false positives.

### 26. What is max.poll.interval.ms?
**Answer:** Max time between poll() calls. Default 5min. Consumer removed from group if exceeded (processing too slow). Increase for long processing. Prevents zombie consumers.

### 27. What is fetch.min.bytes?
**Answer:** Minimum bytes for fetch request. Broker waits until this much data available (or fetch.max.wait.ms timeout). Higher = fewer requests, more latency. Improves throughput.

### 28. What is max.poll.records?
**Answer:** Maximum records per poll() call. Default 500. Lower value = more frequent commits/processing cycles. Tune based on message size and processing time.

### 29. What is consumer lag?
**Answer:** Difference between latest offset and consumer's committed offset. Indicates processing delay. Monitor via kafka-consumer-groups or JMX. High lag = scaling needed.

### 30. What is consumer group rebalancing strategy?
**Answer:** Eager (stop-the-world) or Cooperative (incremental). Cooperative minimizes downtime by moving minimal partitions. partition.assignment.strategy: CooperativeStickyAssignor recommended.

## Kafka Streams

### 31. What is Kafka Streams?
**Answer:** Client library for building stream processing applications. No external dependencies (just Kafka). Stateful/stateless operations, windowing, joins. Scales via Kafka partitions.

### 32. What is a KStream?
**Answer:** Unbounded, continuously updating stream of records. Represents inserts. Each record is independent. Operations: map, filter, flatMap, groupBy, join. Analogous to event stream.

### 33. What is a KTable?
**Answer:** Changelog stream representing table state. Latest value per key (upserts/deletes). Maintains state store. Operations: map, filter, join. Analogous to database table.

### 34. What is a GlobalKTable?
**Answer:** Fully replicated KTable. All application instances have complete data. Used for lookup/enrichment. No partition alignment needed for joins. Higher memory usage.

### 35. What is windowing in Kafka Streams?
**Answer:** Grouping records into time-based windows. Types: Tumbling (fixed, non-overlapping), Hopping (fixed, overlapping), Sliding (dynamic), Session (activity-based). Essential for aggregations.

### 36. What are state stores?
**Answer:** Local storage for stateful operations (aggregations, joins). Backed by changelog topic for fault tolerance. Types: in-memory, RocksDB. Restored on rebalance from changelog.

### 37. What is stream-stream join?
**Answer:** Joining two KStreams on key within time window. Both sides must be co-partitioned. Produces output for matching keys in window. Used for correlating events.

### 38. What is stream-table join?
**Answer:** Enriching stream with table lookups. Stream (KStream) joined with table (KTable/GlobalKTable). Table provides latest value. Used for data enrichment.

### 39. What is exactly-once semantics in Streams?
**Answer:** processing.guarantee=exactly_once_v2. Transactional writes to Kafka. Idempotent processing. Prevents duplicates/data loss. Uses transactional producer and consumer group coordination.

### 40. What is a processor topology?
**Answer:** DAG of processing nodes. Source (consume), Processor (transform), Sink (produce). Defined via Streams DSL or Processor API. Executes as tasks across threads/instances.

## Kafka Connect

### 41. What is Kafka Connect?
**Answer:** Framework for streaming data between Kafka and external systems. Connectors for databases, files, cloud storage. Source connectors (import), Sink connectors (export). Scalable, fault-tolerant.

### 42. What is a source connector?
**Answer:** Imports data from external system to Kafka topics. Examples: JDBC, Debezium (CDC), File. Tracks offset/position. Runs tasks across workers. Configuration-driven.

### 43. What is a sink connector?
**Answer:** Exports data from Kafka topics to external systems. Examples: JDBC, Elasticsearch, S3. Handles offset management, batching. Supports transformations via SMTs.

### 44. What are Single Message Transforms (SMTs)?
**Answer:** Lightweight transformations in Connect pipelines. Extract fields, rename, mask, route. Applied per-message. Examples: Cast, ExtractField, TimestampConverter. Chain multiple SMTs.

### 45. What is Connect distributed mode?
**Answer:** Scalable, fault-tolerant deployment. Multiple workers form cluster. Config stored in Kafka topics. Auto-rebalances tasks. REST API for management. Production deployment model.

### 46. What is Connect standalone mode?
**Answer:** Single worker process. Config from property files. No fault tolerance. Simpler for dev/testing. Not recommended for production. Useful for quick prototyping.

### 47. What is connector tasks?
**Answer:** Units of work within connector. Configured via tasks.max. Each task handles subset of partitions/tables. Parallelizes data ingestion/export. Rebalanced across workers.

### 48. What is Debezium?
**Answer:** Change Data Capture (CDC) connectors for Kafka Connect. Captures database changes (inserts/updates/deletes) as events. Supports MySQL, PostgreSQL, MongoDB, Oracle, SQL Server. Real-time data synchronization.

### 49. What is Connect offset management?
**Answer:** Tracks position in source system or Kafka. Source: offset.storage.topic. Sink: consumer offsets. Enables resumption after failures. Exactly-once for compatible connectors.

### 50. What is schema registry integration?
**Answer:** Connect integrates with Schema Registry for Avro/JSON/Protobuf schemas. Ensures compatibility. Converters: AvroConverter, JsonConverter. Automatic schema evolution. Reduces payload size.

## Performance & Tuning

### 51. What is Kafka throughput tuning?
**Answer:** Producer: larger batches (batch.size, linger.ms), compression, acks=1. Consumer: larger fetch sizes (fetch.min.bytes), parallel consumers. Broker: more partitions, disk I/O optimization.

### 52. What is partition count tuning?
**Answer:** More partitions = higher parallelism. Guidelines: partitions >= consumers. Too many = overhead (file handles, replication). Consider throughput per partition (~50MB/s). Start conservative, scale up.

### 53. What is replication factor selection?
**Answer:** Typical: 3 for production. Higher = more durability, more disk/network. min.insync.replicas often set to 2 (with replication.factor=3). Balance availability vs cost.

### 54. What is min.insync.replicas?
**Answer:** Minimum ISR replicas for acks=all writes to succeed. With replication.factor=3, typically set to 2. Ensures at least 2 copies before ack. Prevents data loss.

### 55. What is log compaction?
**Answer:** Cleanup policy retaining latest value per key. Deletes old versions, keeps newest. Used for changelog topics, state stores. cleanup.policy=compact. Enables complete state rebuild.

### 56. What is retention configuration?
**Answer:** log.retention.hours/ms: time-based retention. log.retention.bytes: size-based. cleanup.policy=delete removes old segments. Compaction alternative for keyed topics.

### 57. What is segment in Kafka?
**Answer:** Log files split into segments. segment.bytes, segment.ms control size/time. Only active segment writable. Closed segments eligible for compaction/deletion. Affects retention performance.

### 58. What is page cache usage?
**Answer:** Kafka relies on OS page cache for performance. Sequential I/O optimized. Avoids double-buffering. Monitor free memory. Larger page cache = better performance.

### 59. What is zero-copy optimization?
**Answer:** sendfile() syscall for efficient data transfer. Data moves from disk to network without copying to user space. Reduces CPU and memory bandwidth. Enabled by default.

### 60. What is Kafka batching optimization?
**Answer:** Producer batching (batch.size, linger.ms). Consumer batching (fetch.min.bytes, max.poll.records). Compression works on batches. Broker batching for replication. Key for throughput.

## Security

### 61. What is SSL/TLS in Kafka?
**Answer:** Encrypts data in transit between clients and brokers. Configure listeners with SSL protocol. Requires keystores/truststores. Performance overhead. security.protocol=SSL or SASL_SSL.

### 62. What is SASL authentication?
**Answer:** Simple Authentication and Security Layer. Mechanisms: PLAIN, SCRAM-SHA-256, SCRAM-SHA-512, GSSAPI (Kerberos), OAUTHBEARER. Configured via JAAS. security.protocol=SASL_SSL/SASL_PLAINTEXT.

### 63. What are Kafka ACLs?
**Answer:** Access Control Lists for authorization. Operations: READ, WRITE, CREATE, DELETE, ALTER, DESCRIBE. Resources: Topic, ConsumerGroup, Cluster. Managed via kafka-acls.sh. Requires authorizer.class.name.

### 64. What is principal in Kafka security?
**Answer:** Identity for authentication. Format: User:username. Used in ACLs. Derived from client certificate (SSL) or SASL username. super.users bypass ACLs.

### 65. What is encryption at rest?
**Answer:** Not native in Kafka. Implemented via: encrypted filesystems (LUKS, dm-crypt), disk encryption, or application-level encryption. Consider key management.

### 66. What is Kerberos with Kafka?
**Answer:** GSSAPI SASL mechanism. Centralized authentication via KDC. Requires keytab files, krb5.conf. Common in enterprise Hadoop ecosystems. Strong security but complex setup.

### 67. What is inter-broker encryption?
**Answer:** SSL/TLS between brokers. security.inter.broker.protocol=SSL. Encrypts replication traffic. Performance impact. Required in security-critical environments.

### 68. What is delegation tokens?
**Answer:** Lightweight alternative to Kerberos. Temporary credentials (token) instead of keytab. Renewable. Reduces KDC load. Stored in Kafka. Useful for long-running apps.

### 69. What is audit logging?
**Answer:** Not native, implemented via interceptors or log aggregation. Track client connections, operations, ACL changes. Kafka Connect, Confluent Audit Logs, custom solutions.

### 70. What is quota management?
**Answer:** Throttles clients to prevent resource exhaustion. Producer/consumer quotas by client-id or user. Network bandwidth and request rate limits. quota.producer.default, quota.consumer.default.

## Reliability & Fault Tolerance

### 71. What is Kafka high availability?
**Answer:** Replication across brokers, ISR mechanism, automatic leader election, client retries. No single point of failure. ZooKeeper/KRaft quorum. Rack-aware replica placement.

### 72. What is unclean leader election?
**Answer:** Allowing out-of-sync replica to become leader. unclean.leader.election.enable=true risks data loss but improves availability. false (default) prefers consistency. Trade-off decision.

### 73. What is broker failure handling?
**Answer:** ISR replicas elect new leader. Clients reconnect automatically. Under-replicated partitions until recovery. Monitor broker.state, UnderReplicatedPartitions metric.

### 74. What is rack awareness?
**Answer:** replica.rack configuration. Places replicas across racks/availability zones. Survives rack failure. broker.rack property. replica.selector.class for consumer locality.

### 75. What is preferred leader election?
**Answer:** Balances leadership back to preferred broker (first ISR). auto.leader.rebalance.enable=true. Prevents leader concentration. Run manually via kafka-leader-election.sh.

### 76. What is controller in Kafka?
**Answer:** One broker acts as cluster controller. Manages partition leadership, broker failures. Elected via ZooKeeper/KRaft. Single threaded. Bottleneck in large clusters.

### 77. What is transaction in Kafka?
**Answer:** Atomic writes across partitions. transactional.id enables. All-or-nothing guarantees. Used for exactly-once semantics. Isolation levels: read_uncommitted, read_committed.

### 78. What is idempotent vs transactional?
**Answer:** Idempotent: exactly-once per partition, single session. Transactional: exactly-once across partitions, multiple sessions. Transactional includes idempotence. Different use cases.

### 79. What is Kafka data loss prevention?
**Answer:** acks=all, min.insync.replicas >= 2, replication.factor >= 3, unclean.leader.election=false, disable auto partition creation. Monitor URP (Under-Replicated Partitions).

### 80. What is disaster recovery?
**Answer:** MirrorMaker 2 for cross-cluster replication. Backup to S3/HDFS. Test failover procedures. RPO/RTO planning. Active-active or active-passive topologies.

## Operations & Monitoring

### 81. What is Kafka Manager/UI tools?
**Answer:** Kafdrop, Kafka UI, CMAK (Cluster Manager for Apache Kafka), Confluent Control Center, Burrow. Manage topics, monitor lag, view configs. Simplify operations.

### 82. What is MirrorMaker 2?
**Answer:** Cross-cluster replication tool based on Connect. Replicates topics, offsets, ACLs. Active-active or DR setups. Replaces legacy MirrorMaker. Supports exactly-once.

### 83. What is consumer group offset reset?
**Answer:** kafka-consumer-groups --reset-offsets. Strategies: --to-earliest, --to-latest, --to-offset, --to-datetime. Useful for reprocessing or skipping. Use --dry-run first.

### 84. What is Kafka metrics monitoring?
**Answer:** JMX metrics: UnderReplicatedPartitions, ActiveControllerCount, OfflinePartitionsCount, consumer lag. Tools: Prometheus, Grafana, Datadog. Critical for operations.

### 85. What is message size limits?
**Answer:** message.max.bytes (broker), max.request.size (producer), fetch.max.bytes (consumer). Default ~1MB. Large messages hurt performance. Consider chunking or external storage.

### 86. What is Kafka disk usage calculation?
**Answer:** Size = (messages/sec) × (message size) × (retention seconds) × (replication factor) ÷ (compression ratio). Add 20% buffer. Monitor disk usage metrics.

### 87. What is Kafka performance testing?
**Answer:** kafka-producer-perf-test, kafka-consumer-perf-test. Measure throughput/latency. Vary message size, batching, compression. Establish baselines. Identify bottlenecks.

### 88. What is graceful shutdown?
**Answer:** controlled.shutdown.enable=true. Broker migrates leadership before stopping. Minimizes unavailability. Allow time (controlled.shutdown.max.retries).

### 89. What is partition reassignment?
**Answer:** kafka-reassign-partitions.sh. Move partitions across brokers. Balance disk usage, handle broker addition/removal. Throttle to avoid impact (throttle parameter).

### 90. What is Kafka upgrade strategy?
**Answer:** Rolling upgrade: one broker at a time. Test in staging. Check inter.broker.protocol.version, log.message.format.version. Follow backward compatibility matrix.

## Schema Management

### 91. What is Confluent Schema Registry?
**Answer:** Centralized schema management for Kafka. Stores Avro/JSON/Protobuf schemas. Enforces compatibility. REST API. Reduces message size. Version control for schemas.

### 92. What is Avro with Kafka?
**Answer:** Binary serialization format. Compact, fast, schema-required. Schema evolution support. Integrates with Schema Registry. AvroSerializer/AvroDeserializer. Common for data pipelines.

### 93. What is schema compatibility?
**Answer:** BACKWARD (consumers new, producers old), FORWARD (opposite), FULL (both), NONE. Controls evolution. Schema Registry enforces. Prevents breaking changes.

### 94. What is schema evolution?
**Answer:** Modifying schemas over time. Add fields with defaults, remove optional fields. Compatible changes don't break consumers/producers. Managed via Schema Registry compatibility levels.

### 95. What is Protobuf with Kafka?
**Answer:** Google's serialization format. Similar to Avro but different syntax. Supports schema evolution. ProtobufSerializer/ProtobufDeserializer. Good language support. Alternative to Avro.

## Advanced Topics

### 96. What is KRaft (Kafka Raft)?
**Answer:** Kafka's built-in consensus protocol replacing ZooKeeper. Metadata stored in Kafka topics. Faster failover, easier operations. GA in Kafka 3.3+. Quorum-based controller.

### 97. What is Tiered Storage?
**Answer:** Offload older segments to object storage (S3, GCS, Azure Blob). Reduces local disk needs. Transparent to clients. remote.log.storage.enable=true. Cost-effective retention.

### 98. What is exactly-once delivery guarantee?
**Answer:** Combination of idempotent producer, transactions, transactional consumer. Requires enable.idempotence=true, transactional.id, isolation.level=read_committed. Complex but powerful.

### 99. What is Kafka message compression trade-offs?
**Answer:** CPU vs I/O. gzip: high compression, slow. snappy/lz4: balanced. zstd: best of both. Measure in your environment. Consider network/disk costs vs CPU availability.

### 100. What is Kafka vs message queues?
**Answer:** Kafka: log-based, persistent, replay, multi-consumer, horizontal scaling. MQ: ephemeral, single-consumer (usually), vertical scaling. Kafka better for event streaming, analytics. MQ better for task distribution.

---
**Total: 100 Apache Kafka Q&As**
