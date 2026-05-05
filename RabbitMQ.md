# RabbitMQ Expert Q&A (100 Questions)

## Core Concepts

### 1. What is RabbitMQ?
**Answer:** Open-source message broker implementing AMQP 0-9-1 protocol. Routes messages between producers and consumers via exchanges and queues. Written in Erlang. Supports multiple protocols (AMQP, MQTT, STOMP). Ideal for task distribution, pub/sub, and request/reply patterns.

### 2. What is AMQP?
**Answer:** Advanced Message Queuing Protocol - open standard for message-oriented middleware. Defines message format, routing, queuing, reliability, and security. AMQP 0-9-1 used by RabbitMQ. Entities: exchanges, queues, bindings. Programmable routing.

### 3. What is a message broker?
**Answer:** Intermediary that translates messages between sender and receiver protocols. Decouples producers from consumers. Handles routing, buffering, delivery guarantees. RabbitMQ acts as smart broker (vs Kafka's dumb broker/smart consumer model).

### 4. What is a producer in RabbitMQ?
**Answer:** Application that publishes messages to an exchange. Specifies routing key and message properties (headers, content-type, delivery-mode, priority). Doesn't send directly to queues. Can use publisher confirms for reliability.

### 5. What is a consumer in RabbitMQ?
**Answer:** Application that subscribes to queues and processes messages. Uses basic.consume (push) or basic.get (pull). Must acknowledge messages. Can set prefetch count for flow control. Cancellation via basic.cancel.

### 6. What is a queue in RabbitMQ?
**Answer:** Buffer that stores messages until consumed. FIFO ordering (mostly). Properties: durable, exclusive, auto-delete, arguments (TTL, max-length, dead-letter). Messages persist if queue and message are durable.

### 7. What is an exchange in RabbitMQ?
**Answer:** Routing component that receives messages from producers and routes to queues based on bindings and routing keys. Types: direct, topic, fanout, headers. Default exchange routes by queue name.

### 8. What is a binding?
**Answer:** Rule linking an exchange to a queue with optional routing key/arguments. Tells exchange which queues receive messages. Multiple bindings possible. Created with queue.bind. Binding key used for matching.

### 9. What is a routing key?
**Answer:** String attribute on messages used by exchanges for routing decisions. Direct exchange: exact match. Topic exchange: pattern match with * (one word) and # (zero or more words). Fanout ignores it.

### 10. What is a virtual host (vhost)?
**Answer:** Logical grouping providing isolation. Separate exchanges, queues, bindings, users, permissions. Like namespaces. Default vhost: /. Multi-tenant deployments. Created via management API or CLI.

## Exchange Types

### 11. What is a direct exchange?
**Answer:** Routes messages where routing key exactly matches binding key. One-to-one routing. Default exchange ("") is a special direct exchange auto-binding every queue by name. Used for task distribution.

### 12. What is a fanout exchange?
**Answer:** Broadcasts messages to ALL bound queues, ignoring routing key. Pub/sub pattern. Fast (no routing logic). Use cases: notifications, broadcasting, logging to multiple consumers.

### 13. What is a topic exchange?
**Answer:** Routes based on routing key patterns. Binding key uses dot-separated words with wildcards: * (exactly one word), # (zero or more words). Example: "order.*.created" matches "order.us.created". Flexible pub/sub.

### 14. What is a headers exchange?
**Answer:** Routes based on message header attributes instead of routing key. x-match: all (AND) or any (OR). More flexible than topic but slower. Used when routing key patterns insufficient.

### 15. What is the default exchange?
**Answer:** Nameless direct exchange (""). Every queue auto-bound with queue name as routing key. Publishing to "" with routing_key="queue-name" delivers to that queue. Simplifies point-to-point messaging.

### 16. What is a dead letter exchange (DLX)?
**Answer:** Exchange receiving messages that are rejected (basic.reject/nack with requeue=false), expired (TTL), or dropped (max-length exceeded). Configure per-queue: x-dead-letter-exchange argument. Essential for error handling.

### 17. What is exchange-to-exchange binding?
**Answer:** Bindings between exchanges (not just exchange-to-queue). Creates routing topologies. Source exchange routes to destination exchange. Useful for complex routing hierarchies. RabbitMQ extension to AMQP.

### 18. What is an alternate exchange?
**Answer:** Fallback exchange for unroutable messages. Set via alternate-exchange argument on exchange declaration. Catches messages that match no bindings. Better than mandatory flag for unroutable message handling.

### 19. What is exchange durability?
**Answer:** Durable exchanges survive broker restart. Transient (non-durable) are deleted on restart. Best practice: durable for production. Durability doesn't affect message persistence (separate property).

### 20. When to use which exchange type?
**Answer:** Direct: task queues, RPC. Fanout: broadcast, pub/sub to all. Topic: selective pub/sub, routing hierarchies. Headers: complex attribute-based routing. Default: simple point-to-point. Choose based on routing complexity.

## Reliability & Delivery Guarantees

### 21. What is message acknowledgment?
**Answer:** Consumer confirms successful processing. Manual ack (basic.ack) preferred over auto-ack. Unacked messages redelivered if consumer disconnects. Multiple flag for batch acks. Ensures at-least-once delivery.

### 22. What is publisher confirm?
**Answer:** Broker acknowledges message received/persisted. Channel set to confirm mode (confirm.select). Async ack/nack callbacks. Ensures producer knows message is safe. Alternative to transactions (faster).

### 23. What are RabbitMQ transactions?
**Answer:** tx.select, tx.commit, tx.rollback. Atomic publish guarantees. Very slow (synchronous). Publisher confirms preferred for performance. Use only when atomicity required across multiple publishes.

### 24. What is message persistence?
**Answer:** Messages survive broker restart. Requires: durable queue + persistent delivery mode (delivery_mode=2). Not 100% guaranteed (fsync timing). Use publisher confirms for certainty.

### 25. What is message TTL?
**Answer:** Time-To-Live for messages. Per-queue (x-message-ttl argument) or per-message (expiration property). Expired messages dead-lettered or dropped. Use for time-sensitive data.

### 26. What is queue TTL?
**Answer:** x-expires argument. Queue auto-deleted if unused (no consumers, not redeclared) for specified milliseconds. Cleans up temporary queues. Different from message TTL.

### 27. What is mandatory flag?
**Answer:** If set, broker returns message (basic.return) when no matching queue found. Without it, unroutable messages silently dropped. Alternative: alternate exchange. Adds complexity.

### 28. What is immediate flag?
**Answer:** Removed in RabbitMQ 3.0. Previously required consumer ready to receive. Alternative: TTL=0 with dead letter exchange. Was rarely used and caused implementation issues.

### 29. What is message deduplication?
**Answer:** RabbitMQ doesn't natively deduplicate. Strategies: idempotent consumers (dedup by message-id), deduplication plugin, application-level tracking (Redis/DB). Design consumers to be idempotent.

### 30. What is at-least-once vs at-most-once delivery?
**Answer:** At-least-once: manual ack after processing (may redeliver). At-most-once: auto-ack before processing (may lose). Exactly-once: not natively supported, requires idempotent consumers + manual ack.

## Clustering & High Availability

### 31. What is RabbitMQ clustering?
**Answer:** Multiple nodes sharing users, vhosts, exchanges, bindings, runtime state. NOT automatic queue mirroring. Metadata replicated, queue data on owner node (unless mirrored/quorum). Erlang distribution protocol.

### 32. What are quorum queues?
**Answer:** Replicated queues using Raft consensus (RabbitMQ 3.8+). Replace classic mirrored queues. Automatic leader election, data safety. x-queue-type: quorum. Recommended for data safety. Trade-off: higher memory usage.

### 33. What are classic mirrored queues?
**Answer:** Legacy HA mechanism (deprecated in 3.13+). Master + mirrors via ha-policy. Synchronous/async mirroring. Issues: split-brain, slow sync, inconsistencies. Replaced by quorum queues. Avoid for new deployments.

### 34. What is a quorum queue leader?
**Answer:** Node handling all reads/writes for quorum queue. Elected via Raft consensus. Followers replicate. Automatic failover if leader dies. Majority of nodes must be available for operations.

### 35. What is cluster partition handling?
**Answer:** Network partition strategies: ignore (risky), pause-minority (safe, stops minority), autoheal (automatic resolution, may lose data). cluster_partition_handling configuration. Critical for production.

### 36. What is node discovery?
**Answer:** Mechanisms to find cluster peers: peer discovery plugins (DNS, Consul, etcd, Kubernetes, AWS). Classic mode: manual rabbitmqctl join_cluster. Automated discovery preferred for cloud.

### 37. What is cluster node types?
**Answer:** Disc nodes: persist metadata to disk (at least one required). RAM nodes: metadata in memory only (faster, less resilient). RAM nodes depend on disc nodes for recovery. Most clusters use all disc.

### 38. What is federation?
**Answer:** Loose coupling between brokers/clusters across WAN. Federation exchange/queue links. Messages replicated on demand (not pre-replicated). Handles network unreliability. Doesn't require Erlang clustering.

### 39. What is the shovel plugin?
**Answer:** Reliably moves messages between brokers. Point-to-point. Handles reconnection. Dynamic or static configuration. Simpler than federation for specific routing. Useful for migration, bridging.

### 40. What is cluster sizing?
**Answer:** Odd number of nodes for quorum (3, 5, 7). 3 nodes = tolerate 1 failure. 5 = tolerate 2. Consider: message rate, queue count, consumer count, memory, disk I/O. Monitor and scale.

## Performance & Tuning

### 41. What is prefetch count?
**Answer:** basic.qos(prefetch_count=N). Limits unacked messages per consumer. Prevents fast producer overwhelming slow consumer. Too low = idle consumer. Too high = unfair distribution. Tune based on processing time.

### 42. What is flow control?
**Answer:** Broker throttles publishers when resources constrained. Connection/channel blocked state. Triggers: memory alarm, disk alarm. Publisher receives connection.blocked notification. Prevents OOM.

### 43. What is memory alarm?
**Answer:** Triggered when memory exceeds vm_memory_high_watermark (default 40% RAM). Blocks all publishing connections. Releases when memory drops. Monitor with management UI/API. Configure alarm thresholds.

### 44. What is disk alarm?
**Answer:** Triggered when free disk below disk_free_limit (default 50MB). Blocks ALL connections (not just publishers). Prevents data loss from disk full. Set to at least 2x RAM for paging.

### 45. What is lazy queue?
**Answer:** Moves messages to disk ASAP (not in memory). x-queue-mode: lazy. Reduces memory usage for large backlogs. Slower consumers but predictable memory. Useful for millions of queued messages.

### 46. What is message batching?
**Answer:** Not native in RabbitMQ (unlike Kafka). Achieved via: multi-message publish in transaction, batch consumer processing, or application-level batching. Publisher confirms batch effectively.

### 47. What is channel vs connection?
**Answer:** Connection: TCP connection to broker (expensive). Channel: virtual connection within connection (lightweight). Multiple channels per connection. One channel per thread. Don't share channels across threads.

### 48. What is connection pooling?
**Answer:** Reuse connections across application instances. Spring AMQP CachingConnectionFactory. Pool channels within connection. Reduces TCP overhead. Configure cache size based on concurrent operations.

### 49. What is queue max-length?
**Answer:** x-max-length (messages) or x-max-length-bytes (size). Overflow behavior: drop-head (oldest first), reject-publish, reject-publish-dlx. Prevents unbounded growth. Combine with DLX for safety.

### 50. What is RabbitMQ performance benchmarking?
**Answer:** PerfTest tool (rabbitmq-perf-test). Measure throughput/latency. Vary: message size, publisher count, consumer count, prefetch, persistence. Establish baselines. Compare configurations.

## Management & Monitoring

### 51. What is the management plugin?
**Answer:** Web UI and REST API for RabbitMQ administration. Monitor connections, channels, queues, exchanges. Manage users, policies, parameters. Port 15672. Enable: rabbitmq-plugins enable rabbitmq_management.

### 52. What are RabbitMQ policies?
**Answer:** Dynamic configuration applied to queues/exchanges matching pattern. Set HA, TTL, max-length, dead-letter without redeclaring. Applied via management API/CLI. Pattern matching with regex. Precedence by priority.

### 53. What is rabbitmqctl?
**Answer:** Command-line tool for managing RabbitMQ. Cluster management (join, forget, rename). User management (add, set_permissions). Queue operations (list, purge, delete). Status checks.

### 54. What is rabbitmq-diagnostics?
**Answer:** Health check and diagnostic tool. Commands: check_running, check_port_connectivity, check_virtual_hosts, memory_breakdown. Used for monitoring and troubleshooting.

### 55. What are RabbitMQ metrics?
**Answer:** Key metrics: message rates (publish, deliver, ack), queue depth, consumer count, connection/channel count, memory/disk usage, Erlang process count. Export via Prometheus plugin. Monitor with Grafana.

### 56. What is the Prometheus plugin?
**Answer:** Exposes metrics in Prometheus format on port 15692. rabbitmq_prometheus plugin. Scrape with Prometheus, visualize with Grafana. Detailed per-queue, per-connection metrics. Production monitoring standard.

### 57. What is tracing?
**Answer:** rabbitmq_tracing plugin. Logs all messages flowing through a vhost. Creates trace exchange (amq.rabbitmq.trace). Performance impact - use for debugging only. Firehose for all messages.

### 58. What is event exchange?
**Answer:** amq.rabbitmq.event (rabbitmq_event_exchange plugin). Publishes internal events: connection created/closed, queue created/deleted, consumer added. Useful for monitoring and automation.

### 59. What is shovel status monitoring?
**Answer:** Management API: GET /api/shovels. Shows running/stopped/starting status. rabbitmqctl list_shovels. Monitor for failures, reconnections. Alert on stopped shovels.

### 60. What is log rotation?
**Answer:** RabbitMQ logs rotate automatically or via configuration. log.file.rotation.size, log.file.rotation.count. Syslog integration possible. Monitor log size. Critical for troubleshooting.

## Security

### 61. What is RabbitMQ authentication?
**Answer:** Default: username/password (internal database). Plugins: LDAP, HTTP backend, OAuth 2.0. Default user: guest (localhost only). SASL mechanisms: PLAIN, AMQPLAIN, EXTERNAL (x509 certificates).

### 62. What is RabbitMQ authorization?
**Answer:** Per-vhost permissions: configure (create/delete), write (publish), read (consume). Regex patterns for resource names. Set via rabbitmqctl set_permissions. Topic authorization for topic exchanges.

### 63. What is TLS/SSL in RabbitMQ?
**Answer:** Encrypts AMQP connections. Configure ssl_options in rabbitmq.conf. Requires certificates (server cert, key, CA cert). Client verification optional (verify_peer). Port 5671 for AMQPS.

### 64. What is mutual TLS (mTLS)?
**Answer:** Both client and server present certificates. ssl_options.verify = verify_peer, ssl_options.fail_if_no_peer_cert = true. Strongest authentication. EXTERNAL SASL mechanism extracts identity from certificate.

### 65. What is the LDAP plugin?
**Answer:** Authenticate/authorize against LDAP/Active Directory. rabbitmq_auth_backend_ldap. Configure LDAP server, DN pattern, queries. Can combine with internal backend (chain).

### 66. What is OAuth 2.0 authentication?
**Answer:** rabbitmq_auth_backend_oauth2 plugin. JWT tokens for authentication. Scopes map to RabbitMQ permissions. Integrates with identity providers (Keycloak, Auth0). Modern approach for microservices.

### 67. What is topic authorization?
**Answer:** Fine-grained control over topic exchange routing keys. Per-user regex patterns for publish/subscribe routing keys. Beyond queue-level permissions. Useful for multi-tenant topic routing.

### 68. What is inter-node TLS?
**Answer:** Encrypts Erlang distribution traffic between cluster nodes. Configure in rabbitmq.conf (cluster_formation.ssl.*). Prevents eavesdropping on cluster communication. Required for secure deployments.

### 69. What is credential rotation?
**Answer:** Periodically change passwords/certificates. Update via management API (PUT /api/users/{user}). Certificate rotation: update and reload. Automate with vault integration.

### 70. What is user tagging?
**Answer:** Tags control management plugin access: administrator, monitoring, policymaker, management, none. Set via rabbitmqctl set_user_tags. Separate from AMQP permissions.

## Patterns & Use Cases

### 71. What is the work queue pattern?
**Answer:** Multiple consumers on single queue for task distribution. Round-robin dispatch. Use prefetch for fair dispatch. Manual ack for reliability. Scales horizontally. Classic competing consumers.

### 72. What is the publish/subscribe pattern?
**Answer:** Fanout exchange broadcasts to multiple queues. Each consumer gets all messages. Decoupled producers/consumers. Use for logging, notifications, event distribution.

### 73. What is the routing pattern?
**Answer:** Direct exchange with multiple bindings. Consumers receive only matching messages. Example: log levels (error, warning, info) to different queues. Selective subscription.

### 74. What is the topic pattern?
**Answer:** Topic exchange with dot-separated routing keys. Wildcards for flexible subscriptions. Example: "stock.us.*" for all US stocks. Combines routing with pub/sub.

### 75. What is RPC over RabbitMQ?
**Answer:** Request-reply pattern. Client publishes with reply_to queue and correlation_id. Server processes, responds to reply_to. Client correlates response. Decoupled synchronous communication.

### 76. What is the priority queue pattern?
**Answer:** x-max-priority argument (1-255, recommended ≤10). Higher priority messages delivered first. Only works with available consumers. Memory impact with many priority levels.

### 77. What is the delayed message pattern?
**Answer:** rabbitmq_delayed_message_exchange plugin. x-delay header specifies delay in ms. Messages held by exchange, delivered after delay. Use for scheduled tasks, retry with backoff.

### 78. What is the retry pattern?
**Answer:** Failed messages republished with delay. DLX → wait queue (TTL) → original queue. Exponential backoff via multiple wait queues. Or use delayed message exchange plugin. Track retry count in headers.

### 79. What is the saga pattern with RabbitMQ?
**Answer:** Distributed transactions as sequence of local transactions + compensating actions. Each step publishes event on completion. Failure triggers compensating messages. Choreography via exchanges.

### 80. What is message deduplication pattern?
**Answer:** Set message-id property. Consumer tracks processed IDs (Redis, DB). Skip duplicates. TTL on tracking entries. Idempotent operations preferred. Combine with at-least-once delivery.

## Protocols & Plugins

### 81. What is MQTT plugin?
**Answer:** rabbitmq_mqtt plugin. IoT messaging protocol support. Publish/subscribe with QoS 0/1. Maps to AMQP internally. Port 1883. Bridges MQTT devices with AMQP consumers.

### 82. What is STOMP plugin?
**Answer:** rabbitmq_stomp plugin. Simple Text Oriented Messaging Protocol. WebSocket support (rabbitmq_web_stomp). Text-based, easy debugging. Maps to AMQP. Used for web applications.

### 83. What is Web STOMP?
**Answer:** rabbitmq_web_stomp plugin. STOMP over WebSocket. Browser-based messaging. Port 15674. Used for real-time web dashboards, chat applications. SockJS fallback for older browsers.

### 84. What is Web MQTT?
**Answer:** rabbitmq_web_mqtt plugin. MQTT over WebSocket. Browser-based IoT messaging. Port 15675. Useful for web-based IoT dashboards. Combines with standard MQTT clients.

### 85. What is the consistent hash exchange?
**Answer:** rabbitmq_consistent_hash_exchange plugin. Distributes messages across queues by hashing routing key. Ensures same key → same queue. Useful for ordered processing by key.

### 86. What is the sharding plugin?
**Answer:** rabbitmq_sharding plugin. Automatically shards queues across cluster. One "master" queue → per-node queues. Improves throughput by distributing load. Transparent to consumers.

### 87. What is the message timestamp plugin?
**Answer:** rabbitmq_message_timestamp plugin. Automatically adds timestamp header to messages on publish. Useful when producers can't set timestamps. Broker-side timestamping.

### 88. What is the recent history exchange?
**Answer:** rabbitmq_recent_history_exchange plugin. Caches last N messages. New bindings receive cached messages. Like "replay" feature. x-recent-history-length argument.

### 89. What is stream queues?
**Answer:** RabbitMQ 3.9+ feature. Append-only log (similar to Kafka). Non-destructive consumer reads. Replay from offset. High throughput. x-queue-type: stream. Use for event sourcing, replay.

### 90. What is super streams?
**Answer:** RabbitMQ 3.11+ feature. Partitioned streams for scalability. Like Kafka topics with partitions. Routing strategies: hash, key. Ordered processing within partition.

## Advanced Topics

### 91. What is Erlang distribution?
**Answer:** Inter-node communication protocol. Uses Erlang cookies for authentication. TCP connections between nodes. epmd (port 4369) for node discovery. Configurable port range.

### 92. What is memory management?
**Answer:** Binary references, queue data, mnesia (metadata), message store, connection/channel state. vm_memory_high_watermark (default 0.4). Paging to disk when exceeded. Monitor with rabbitmqctl report.

### 93. What is message store?
**Answer:** Persistent messages stored in msg_store_persistent directory. Index + data files. Garbage collection removes consumed messages. Embed small messages in queue index. Performance critical.

### 94. What is queue index?
**Answer:** Tracks message position, delivery status in queue. Journal + segments. Embeds small messages (queue_index_embed_msgs_below). Important for performance of persistent messaging.

### 95. What is consumer cancellation notification?
**Answer:** Broker notifies consumer when queue deleted, or HA failover. basic.cancel sent by broker. Client library handles callback. Important for resilient consumer design.

### 96. What is single active consumer?
**Answer:** x-single-active-consumer: true. Only one consumer receives messages at a time. Failover to next consumer if active disconnects. Ensures ordered processing. Alternative to exclusive queues.

### 97. What is operator policy?
**Answer:** Policies set by operators (not application developers). Merged with regular policies. Operator policies take precedence. Used for enforcing organizational standards (max-length, DLX).

### 98. What is definition export/import?
**Answer:** Export: rabbitmqctl export_definitions or GET /api/definitions. JSON format: users, vhosts, queues, exchanges, bindings, policies. Import for disaster recovery, migration, environment setup.

### 99. What is feature flags?
**Answer:** Mechanism for rolling upgrades. Features enabled per-cluster. rabbitmqctl list_feature_flags. Some features require all nodes upgraded before enabling. Ensures compatibility during upgrade.

### 100. What is RabbitMQ vs Kafka?
**Answer:** RabbitMQ: smart broker, rich routing, message acknowledgment, per-message routing, lower throughput (~50k/s), flexible patterns. Kafka: dumb broker, log-based, consumer pulls, higher throughput (~1M+/s), replay, partitioning. Choose RabbitMQ for complex routing/task distribution; Kafka for event streaming/high throughput.

---
**Total: 100 RabbitMQ Q&As**
