# 100 Java Kafka & Messaging Interview Questions & Answers

> Covers: Apache Kafka Architecture, Producers/Consumers, Spring Kafka,
> RabbitMQ, JMS, Message Patterns, Event-Driven Architecture, Stream Processing

---

## SECTION 1: Kafka Fundamentals (Q1–Q30)

### Q1. What is Apache Kafka and when to use it?
**Answer:**
```
Apache Kafka: distributed event streaming platform
Originally built by LinkedIn, open-sourced in 2011

Use cases:
✅ Event-driven microservices (decouple services)
✅ Real-time data pipelines (ETL, analytics)
✅ Activity tracking (user clicks, page views)
✅ Log aggregation (centralized logging)
✅ Stream processing (real-time analytics)
✅ Message queue (high throughput replacement for JMS/RabbitMQ)

NOT ideal for:
❌ Request-reply pattern (use REST/gRPC)
❌ Large messages (>1MB) (use S3 + message pointer)
❌ Traditional queuing with complex routing (use RabbitMQ)
❌ Very low latency (<1ms) requirements

Key characteristics:
- Durable: messages persisted on disk (configurable retention)
- Scalable: horizontal scaling via partitions
- High throughput: millions of messages/second
- Replay: consumers can re-read messages from any offset
- Fault-tolerant: replication across brokers
```

### Q2. What are the core Kafka components?
**Answer:**
```
BROKER: Kafka server — stores messages, serves producers/consumers
CLUSTER: multiple brokers working together
TOPIC: named stream of records (like a table in DB)
PARTITION: unit of parallelism within topic; ordered immutable log
OFFSET: unique sequential ID of a message within a partition
PRODUCER: client that writes messages to topics
CONSUMER: client that reads messages from topics
CONSUMER GROUP: group of consumers sharing work (each partition → one consumer)
ZOOKEEPER: manages cluster metadata (being replaced by KRaft mode)
REPLICA: copy of partition for fault tolerance
LEADER: primary partition replica (handles reads/writes)
FOLLOWER: replica that syncs from leader (ready to take over)

Example:
Topic: "orders" with 3 partitions, replication factor 2
Partition 0: [msg0, msg1, msg5, msg8...] (Leader on broker-1, Replica on broker-2)
Partition 1: [msg2, msg4, msg7...] (Leader on broker-2, Replica on broker-3)
Partition 2: [msg3, msg6, msg9...] (Leader on broker-3, Replica on broker-1)
```

### Q3. How does Kafka message partitioning work?
**Answer:**
```java
// Partition determines:
// - Which broker stores the message
// - Message ordering (guaranteed WITHIN partition, NOT across partitions)
// - Parallelism (more partitions = more consumers in parallel)

// Partitioning strategies:
// 1. Key-based: hash(key) % numPartitions
//    Same key → always same partition → ordered per key
ProducerRecord<String, String> record =
    new ProducerRecord<>("orders", "customer-123", orderJson);
// All orders for customer-123 → same partition → ordered processing

// 2. Round-robin: no key → distributed evenly across partitions
ProducerRecord<String, String> record =
    new ProducerRecord<>("events", null, eventJson); // null key = round-robin

// 3. Custom partitioner
class RegionPartitioner implements Partitioner {
    public int partition(String topic, Object key, byte[] keyBytes,
                        Object value, byte[] valueBytes, Cluster cluster) {
        String region = extractRegion((String)key);
        return "US".equals(region) ? 0 : "EU".equals(region) ? 1 : 2;
    }
}
// Configure: props.put(ProducerConfig.PARTITIONER_CLASS_CONFIG, RegionPartitioner.class)
```

### Q4. What are Kafka producer configurations?
**Answer:**
```java
// Spring Kafka producer configuration:
@Configuration
class KafkaProducerConfig {
    @Bean
    ProducerFactory<String, Object> producerFactory() {
        Map<String, Object> config = new HashMap<>();
        config.put(ProducerConfig.BOOTSTRAP_SERVERS_CONFIG, "localhost:9092");
        config.put(ProducerConfig.KEY_SERIALIZER_CLASS_CONFIG, StringSerializer.class);
        config.put(ProducerConfig.VALUE_SERIALIZER_CLASS_CONFIG, JsonSerializer.class);

        // Reliability settings:
        config.put(ProducerConfig.ACKS_CONFIG, "all");         // wait for all replicas
        config.put(ProducerConfig.RETRIES_CONFIG, 3);           // retry on failure
        config.put(ProducerConfig.ENABLE_IDEMPOTENCE_CONFIG, true); // exactly-once

        // Performance settings:
        config.put(ProducerConfig.BATCH_SIZE_CONFIG, 16384);   // 16KB batch
        config.put(ProducerConfig.LINGER_MS_CONFIG, 5);        // wait 5ms for more msgs
        config.put(ProducerConfig.COMPRESSION_TYPE_CONFIG, "snappy"); // compress batches
        config.put(ProducerConfig.BUFFER_MEMORY_CONFIG, 33554432); // 32MB buffer

        return new DefaultKafkaProducerFactory<>(config);
    }

    @Bean
    KafkaTemplate<String, Object> kafkaTemplate() {
        return new KafkaTemplate<>(producerFactory());
    }
}
```

### Q5. How to use KafkaTemplate to send messages?
**Answer:**
```java
@Service
@RequiredArgsConstructor
class OrderProducer {
    private final KafkaTemplate<String, Object> kafkaTemplate;

    // Simple send (fire and forget):
    public void sendOrder(Order order) {
        kafkaTemplate.send("orders", order.getId().toString(), order);
    }

    // Send with callback (async confirmation):
    public void sendOrderWithCallback(Order order) {
        kafkaTemplate.send("orders", order.getId().toString(), order)
            .whenComplete((result, ex) -> {
                if (ex != null) {
                    log.error("Failed to send order {}: {}", order.getId(), ex.getMessage());
                } else {
                    RecordMetadata meta = result.getRecordMetadata();
                    log.info("Order sent: topic={}, partition={}, offset={}",
                        meta.topic(), meta.partition(), meta.offset());
                }
            });
    }

    // Send synchronously (blocking):
    public void sendOrderSync(Order order) throws Exception {
        SendResult<String, Object> result =
            kafkaTemplate.send("orders", order.getId().toString(), order).get();
        log.info("Offset: {}", result.getRecordMetadata().offset());
    }

    // Send with headers:
    public void sendWithHeaders(Order order) {
        ProducerRecord<String, Object> record = new ProducerRecord<>(
            "orders", null, order.getId().toString(), order,
            new RecordHeaders()
                .add("correlationId", UUID.randomUUID().toString().getBytes())
                .add("source", "order-service".getBytes())
        );
        kafkaTemplate.send(new Message<>(order, buildHeaders()));
    }
}
```

### Q6. How to configure Kafka consumers with @KafkaListener?
**Answer:**
```java
@Configuration
@EnableKafka
class KafkaConsumerConfig {
    @Bean
    ConsumerFactory<String, Order> consumerFactory() {
        Map<String, Object> config = new HashMap<>();
        config.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, "localhost:9092");
        config.put(ConsumerConfig.GROUP_ID_CONFIG, "order-service");
        config.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class);
        config.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, JsonDeserializer.class);

        // Offset management:
        config.put(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "earliest"); // start from beginning
        config.put(ConsumerConfig.ENABLE_AUTO_COMMIT_CONFIG, false); // manual commit

        // Performance:
        config.put(ConsumerConfig.MAX_POLL_RECORDS_CONFIG, 500); // max records per poll
        config.put(ConsumerConfig.FETCH_MIN_BYTES_CONFIG, 1024); // min data to fetch

        return new DefaultKafkaConsumerFactory<>(config, new StringDeserializer(),
            new JsonDeserializer<>(Order.class, false));
    }

    @Bean
    KafkaListenerContainerFactory<?> kafkaListenerContainerFactory() {
        ConcurrentKafkaListenerContainerFactory<String, Order> factory =
            new ConcurrentKafkaListenerContainerFactory<>();
        factory.setConsumerFactory(consumerFactory());
        factory.setConcurrency(3); // 3 consumer threads
        factory.getContainerProperties().setAckMode(AckMode.MANUAL_IMMEDIATE);
        return factory;
    }
}

@Component
class OrderConsumer {
    // Basic listener:
    @KafkaListener(topics = "orders", groupId = "order-processor")
    public void processOrder(Order order) {
        orderService.process(order);
    }

    // With acknowledgment (manual commit):
    @KafkaListener(topics = "orders", groupId = "order-processor")
    public void processOrderManual(ConsumerRecord<String, Order> record,
                                    Acknowledgment ack) {
        try {
            orderService.process(record.value());
            ack.acknowledge(); // commit offset after successful processing
        } catch (Exception e) {
            log.error("Failed to process offset {}: {}", record.offset(), e.getMessage());
            // don't acknowledge → message will be redelivered
        }
    }

    // Listen to multiple topics:
    @KafkaListener(topics = {"orders", "orders-retry"}, groupId = "order-processor")
    public void processFromMultipleTopics(ConsumerRecord<String, Order> record) {}

    // Batch listener:
    @KafkaListener(topics = "orders", groupId = "batch-processor",
                   containerFactory = "batchFactory")
    public void processBatch(List<ConsumerRecord<String, Order>> records) {
        log.info("Processing batch of {} records", records.size());
        records.forEach(r -> orderService.process(r.value()));
    }
}
```

### Q7. What are Kafka delivery guarantees?
**Answer:**
```
At-most-once (fire and forget):
- Producer: acks=0 (no wait for acknowledgment)
- Consumer: auto-commit BEFORE processing
- Messages may be lost if failure occurs
- Use case: metrics, telemetry where some loss is acceptable

At-least-once (default):
- Producer: acks=all + retries
- Consumer: commit AFTER successful processing
- Messages may be DUPLICATED if consumer crashes after processing but before commit
- Consumer must be idempotent
- Most common choice

Exactly-once (EOS):
- Producer: enable.idempotence=true + transactional.id
- Consumer: isolation.level=read_committed
- No duplicates, no loss
- Performance overhead
- Use case: financial transactions, inventory

// Producer exactly-once:
config.put(ProducerConfig.ENABLE_IDEMPOTENCE_CONFIG, true);
config.put(ProducerConfig.TRANSACTIONAL_ID_CONFIG, "order-producer-1");
kafkaTemplate.executeInTransaction(ops -> {
    ops.send("orders", order);
    ops.send("audit", auditEvent);
    return true;
});
```

### Q8. What are Consumer Groups and how do they work?
**Answer:**
```
Consumer Group: multiple consumers sharing message processing load
- Each partition assigned to EXACTLY ONE consumer in the group
- If consumers < partitions: some consumers handle multiple partitions
- If consumers > partitions: some consumers are idle
- Different groups receive ALL messages independently (pub-sub)

Example: "orders" topic with 6 partitions
Group "order-processor" with 3 consumers:
  Consumer-1: partitions [0, 1]
  Consumer-2: partitions [2, 3]
  Consumer-3: partitions [4, 5]

Scale up to 6 consumers:
  Consumer-1: partition [0]
  Consumer-2: partition [1]
  ...
  Consumer-6: partition [5]

Scale up to 7 consumers: Consumer-7 is IDLE (no partition)

Rebalancing: triggered when consumer joins/leaves group
  - Eager rebalance: all consumers stop, reassign (older, causes pause)
  - Cooperative rebalance: incremental, minimal disruption (Kafka 2.4+)

Different consumer groups (pub-sub pattern):
  Group "order-processor" processes all orders
  Group "order-audit" also receives all orders (independently)
```

### Q9. How to handle errors in Kafka consumers?
**Answer:**
```java
// Error handling strategies:
// 1. Dead Letter Topic (DLT) — failed messages go to error topic
@Bean
KafkaListenerContainerFactory<?> kafkaListenerContainerFactory() {
    var factory = new ConcurrentKafkaListenerContainerFactory<String, Order>();
    factory.setConsumerFactory(consumerFactory());

    // Dead letter publisher:
    factory.setCommonErrorHandler(
        new DefaultErrorHandler(
            new DeadLetterPublishingRecoverer(kafkaTemplate,
                (record, ex) -> new TopicPartition("orders.DLT", record.partition())),
            new FixedBackOff(1000L, 3) // retry 3 times with 1s delay
        )
    );
    return factory;
}

// 2. Retry topic chain:
// orders → orders.RETRY-1 → orders.RETRY-2 → orders.DLT
@RetryableTopic(
    attempts = "4",
    backoff = @Backoff(delay = 1000, multiplier = 2),
    dltStrategy = DltStrategy.FAIL_ON_ERROR,
    topicSuffixingStrategy = TopicSuffixingStrategy.SUFFIX_WITH_INDEX_VALUE
)
@KafkaListener(topics = "orders")
void processOrder(Order order) {
    if (!validate(order)) throw new ValidationException("Invalid order");
    orderService.process(order);
}

// DLT listener:
@DltHandler
void handleDlt(Order order, @Header(KafkaHeaders.RECEIVED_TOPIC) String topic) {
    log.error("Order failed all retries, topic={}: {}", topic, order);
    alertService.notify(order); // alert ops team
}
```

### Q10-Q20: Kafka Quick Reference

**Q10: Kafka offsets?**
```
Offset: position of a message in a partition (starts at 0)
Current offset: next message to consume
Committed offset: last processed offset (stored in __consumer_offsets topic)

Reset strategies:
earliest: start from oldest available message
latest: start from newest (only new messages)
none: throw exception if no committed offset

Manual offset control:
consumer.seek(topicPartition, offset); // jump to specific offset
consumer.seekToBeginning(partitions); // rewind to start
consumer.seekToEnd(partitions);       // fast-forward to end
```

**Q11: Kafka replication factor?**
```
Replication factor: how many copies of each partition
replication.factor=1: no fault tolerance (dev only)
replication.factor=3: can lose 2 brokers and still work (production standard)

min.insync.replicas=2: minimum replicas that must ack (with acks=all)
acks=all + min.insync.replicas=2: both leader AND at least 1 follower must ack
```

**Q12: Kafka retention?**
```yaml
# Topic retention configuration:
# Time-based:
log.retention.hours=168  # 7 days (default)
log.retention.ms=86400000  # 1 day

# Size-based:
log.retention.bytes=1073741824  # 1GB per partition

# Compact (keep latest value per key):
log.cleanup.policy=compact  # useful for state snapshots/CDC
# Example: key=user-123, keeps only latest user state

# Both time and size:
log.cleanup.policy=delete,compact  # delete old + compact by key
```

**Q13: What is Kafka Streams?**
```java
// Kafka Streams: stream processing library on top of Kafka
// Processes data in real-time as it flows through Kafka

StreamsBuilder builder = new StreamsBuilder();
KStream<String, Order> orders = builder.stream("orders");

// Filter high-value orders:
orders.filter((key, order) -> order.getTotal() > 1000)
      .to("high-value-orders");

// Transform:
orders.mapValues(order -> new OrderSummary(order.getId(), order.getTotal()))
      .to("order-summaries");

// Aggregate per customer:
KTable<String, Long> orderCountByCustomer = orders
    .groupBy((key, order) -> order.getCustomerId())
    .count();

// Join orders with customers:
KStream<String, EnrichedOrder> enriched = orders.join(
    customersTable,
    (order, customer) -> new EnrichedOrder(order, customer)
);

KafkaStreams streams = new KafkaStreams(builder.build(), config);
streams.start();
```

**Q14: What is Kafka Connect?**
```
Kafka Connect: framework for connecting Kafka with external systems
Source Connector: external system → Kafka (import data)
Sink Connector:   Kafka → external system (export data)

Popular connectors:
- Debezium (source): CDC from MySQL/PostgreSQL → Kafka
- JDBC Source: poll DB table → Kafka
- JDBC Sink: Kafka → database
- Elasticsearch Sink: Kafka → Elasticsearch
- S3 Sink: Kafka → S3

No-code data pipelines:
PostgreSQL orders table → Debezium → Kafka → Elasticsearch sink
```

**Q15: What is Schema Registry?**
```
Confluent Schema Registry: centralized schema management
- Store Avro/Protobuf/JSON Schema
- Schema evolution with compatibility rules
- Producer registers schema, consumer validates

Compatibility modes:
BACKWARD: new schema can read old data (add optional fields)
FORWARD:  old schema can read new data (remove optional fields)
FULL:     both BACKWARD and FORWARD
NONE:     no compatibility check

Avro schema example:
{
  "type": "record",
  "name": "Order",
  "fields": [
    {"name": "id", "type": "long"},
    {"name": "customerId", "type": "string"},
    {"name": "total", "type": "double"},
    {"name": "region", "type": ["null","string"], "default": null} // new optional field
  ]
}
```

**Q16: What is __consumer_offsets?**
```
__consumer_offsets: special internal Kafka topic
Stores: consumer group committed offsets
Format: {group, topic, partition} → offset

When consumer commits:
consumer.commitSync(); // synchronous commit
consumer.commitAsync(); // asynchronous commit

AUTO commit (enable.auto.commit=true):
- Commits every auto.commit.interval.ms (5000ms default)
- Risk: message processed but crash before commit → reprocessed
- Risk: committed before processing → message lost
```

**Q17: Kafka vs RabbitMQ?**
```
Kafka:
- Event log (immutable, append-only)
- Messages retained (configurable duration)
- Consumer pulls at own pace
- Replay messages (rewind offset)
- Ordered within partition
- High throughput (millions/sec)
- Use for: event sourcing, audit, stream processing

RabbitMQ:
- Message queue (consumed, then deleted)
- Push-based (broker pushes to consumers)
- Complex routing (exchanges, bindings)
- TTL, dead-letter, priority queues
- Lower latency
- Use for: task queues, RPC, complex routing

Choose Kafka for: event streaming, high throughput, replay needed
Choose RabbitMQ for: task queues, complex routing, request-reply
```

**Q18: Kafka topic partitioning guidelines?**
```
How many partitions?
- More partitions = more parallelism
- More partitions = more memory/file handles per broker
- Target throughput / (throughput per consumer partition)
- Recommendation: start with 6, increase as needed

Partition count = max(desired_throughput_per_topic / throughput_per_partition,
                      max_consumers_you_plan_to_use)

Rule of thumb: 1 partition per 10MB/s throughput
Example: 100MB/s target → 10 partitions
```

**Q19: What is exactly-once semantics (EOS)?**
```java
// EOS requires:
// Producer side:
config.put(ENABLE_IDEMPOTENCE_CONFIG, true); // idempotent producer
config.put(TRANSACTIONAL_ID_CONFIG, "my-transactional-id"); // unique per producer

kafkaTemplate.executeInTransaction(ops -> {
    ops.send("output", key, value1);
    ops.send("audit", key, auditRecord);
    return true; // commit both atomically
});

// Consumer side:
config.put(ISOLATION_LEVEL_CONFIG, "read_committed"); // only see committed msgs

// Kafka Streams: exactly-once built-in
config.put(StreamsConfig.PROCESSING_GUARANTEE_CONFIG, StreamsConfig.EXACTLY_ONCE_V2);
```

**Q20: Kafka performance tuning?**
```
Producer:
- batch.size: larger batches = higher throughput
- linger.ms: wait for more messages before sending batch
- compression.type: snappy/lz4/zstd (CPU for bandwidth trade-off)
- acks=1: faster than acks=all (less durability)

Consumer:
- fetch.min.bytes: wait for more data before responding
- fetch.max.wait.ms: max wait for fetch.min.bytes
- max.poll.records: tune based on processing time
- Multiple partitions + concurrency=N consumers

Broker:
- num.io.threads: I/O threads for network requests
- log.flush.interval.messages: force flush after N messages
- replica.fetch.max.bytes: max data per replica fetch
```

---

## SECTION 2: Spring Kafka Advanced (Q21–Q50)

### Q21. How to configure Spring Kafka with application.yml?
**Answer:**
```yaml
spring:
  kafka:
    bootstrap-servers: localhost:9092,localhost:9093,localhost:9094
    producer:
      key-serializer: org.apache.kafka.common.serialization.StringSerializer
      value-serializer: org.springframework.kafka.support.serializer.JsonSerializer
      acks: all
      retries: 3
      properties:
        enable.idempotence: true
        spring.json.add.type.headers: false
    consumer:
      group-id: my-service
      key-deserializer: org.apache.kafka.common.serialization.StringDeserializer
      value-deserializer: org.springframework.kafka.support.serializer.JsonDeserializer
      auto-offset-reset: earliest
      enable-auto-commit: false
      properties:
        spring.json.trusted.packages: com.example.events
    listener:
      ack-mode: manual_immediate
      concurrency: 3
      type: batch   # or single (default)
```

### Q22. How to implement request-reply with Kafka?
**Answer:**
```java
// Request-Reply pattern with Kafka (less common, but possible)
@Service
class UserQueryService {
    private final ReplyingKafkaTemplate<String, UserQuery, UserResponse> replyingTemplate;

    public UserResponse queryUser(Long userId) throws Exception {
        UserQuery query = new UserQuery(userId);
        ProducerRecord<String, UserQuery> record =
            new ProducerRecord<>("user-queries", userId.toString(), query);

        // Synchronous request with timeout:
        RequestReplyFuture<String, UserQuery, UserResponse> future =
            replyingTemplate.sendAndReceive(record, Duration.ofSeconds(10));

        SendResult<String, UserQuery> sendResult = future.getSendFuture().get();
        ConsumerRecord<String, UserResponse> response = future.get();
        return response.value();
    }
}

// Response handler:
@KafkaListener(topics = "user-queries")
@SendTo("user-responses") // auto-reply to reply topic
public UserResponse handleQuery(UserQuery query) {
    return userService.findById(query.getUserId());
}
```

### Q23. What is Kafka transaction management?
**Answer:**
```java
// Kafka transactions: atomic publish to multiple topics

@Configuration
class KafkaTransactionConfig {
    @Bean
    ProducerFactory<String, Object> transactionalProducerFactory() {
        DefaultKafkaProducerFactory<String, Object> factory =
            new DefaultKafkaProducerFactory<>(producerConfig());
        factory.setTransactionIdPrefix("order-service-tx-"); // required for transactions
        return factory;
    }

    @Bean
    KafkaTransactionManager<String, Object> kafkaTransactionManager() {
        return new KafkaTransactionManager<>(transactionalProducerFactory());
    }
}

@Service
@Transactional("kafkaTransactionManager")
class OrderEventPublisher {
    public void publishOrderEvents(Order order) {
        // Both messages sent atomically:
        kafkaTemplate.send("orders", order.getId().toString(), order);
        kafkaTemplate.send("audit-log", new AuditEvent("ORDER_CREATED", order.getId()));
        // If exception: both messages rolled back
    }
}

// Combine with DB transaction (ChainedKafkaTransactionManager):
// DB commit + Kafka commit atomically (best effort, not XA)
```

### Q24. How to implement event-driven saga with Kafka?
**Answer:**
```java
// Choreography-based saga using Kafka

@Component
class OrderService {
    // Step 1: Create order and publish event
    @Transactional
    public Order createOrder(CreateOrderCommand cmd) {
        Order order = orderRepo.save(new Order(cmd, OrderStatus.PENDING));
        kafkaTemplate.send("order.created",
            new OrderCreatedEvent(order.getId(), cmd.getCustomerId(), cmd.getItems()));
        return order;
    }

    // Step 5: Handle payment confirmation
    @KafkaListener(topics = "payment.processed")
    @Transactional
    void onPaymentProcessed(PaymentProcessedEvent event) {
        Order order = orderRepo.findById(event.getOrderId()).orElseThrow();
        order.setStatus(OrderStatus.CONFIRMED);
        orderRepo.save(order);
        kafkaTemplate.send("order.confirmed", new OrderConfirmedEvent(order.getId()));
    }

    // Compensating transaction: handle payment failure
    @KafkaListener(topics = "payment.failed")
    @Transactional
    void onPaymentFailed(PaymentFailedEvent event) {
        Order order = orderRepo.findById(event.getOrderId()).orElseThrow();
        order.setStatus(OrderStatus.CANCELLED);
        order.setCancellationReason(event.getReason());
        orderRepo.save(order);
        kafkaTemplate.send("order.cancelled", new OrderCancelledEvent(order.getId()));
    }
}

@Component
class PaymentService {
    // Step 2: Listen to order created, process payment
    @KafkaListener(topics = "order.created")
    @Transactional
    void onOrderCreated(OrderCreatedEvent event) {
        try {
            Payment payment = paymentGateway.process(event.getCustomerId(), event.getTotal());
            kafkaTemplate.send("payment.processed",
                new PaymentProcessedEvent(event.getOrderId(), payment.getId()));
        } catch (PaymentException e) {
            kafkaTemplate.send("payment.failed",
                new PaymentFailedEvent(event.getOrderId(), e.getMessage()));
        }
    }
}
```

### Q25-Q40: Spring Kafka Quick Reference

**Q25: KafkaAdmin — programmatic topic creation?**
```java
@Bean
NewTopic ordersTopic() {
    return TopicBuilder.name("orders")
        .partitions(6)
        .replicas(3)
        .config(TopicConfig.RETENTION_MS_CONFIG, "604800000") // 7 days
        .build();
}

@Bean
NewTopic dlqTopic() {
    return TopicBuilder.name("orders.DLT").partitions(1).replicas(1).build();
}
// Spring Kafka auto-creates topics defined as NewTopic beans
```

**Q26: Filtering messages in @KafkaListener?**
```java
// Add record filter strategy to container factory:
factory.setRecordFilterStrategy(record ->
    record.value().getStatus().equals("CANCELLED")); // filter out cancelled orders
// Return true = skip record; false = process record
```

**Q27: Header-based routing?**
```java
@KafkaListener(topics = "events")
void processEvent(@Payload EventDto event,
                  @Header(KafkaHeaders.RECEIVED_TOPIC) String topic,
                  @Header("eventType") String eventType) {
    if ("ORDER_CREATED".equals(eventType)) handleOrderCreated(event);
    else if ("ORDER_CANCELLED".equals(eventType)) handleOrderCancelled(event);
}
```

**Q28: Kafka Streams with Spring Boot?**
```java
@Configuration
@EnableKafkaStreams
class KafkaStreamsConfig {
    @Bean(name = KafkaStreamsDefaultConfiguration.DEFAULT_STREAMS_CONFIG_BEAN_NAME)
    KafkaStreamsConfiguration kStreamsConfig() {
        Map<String, Object> props = new HashMap<>();
        props.put(APPLICATION_ID_CONFIG, "order-streams-app");
        props.put(BOOTSTRAP_SERVERS_CONFIG, "localhost:9092");
        props.put(DEFAULT_KEY_SERDE_CLASS_CONFIG, Serdes.String().getClass());
        props.put(DEFAULT_VALUE_SERDE_CLASS_CONFIG, Serdes.String().getClass());
        return new KafkaStreamsConfiguration(props);
    }

    @Bean
    KStream<String, String> orderStream(StreamsBuilder builder) {
        KStream<String, String> stream = builder.stream("orders");
        stream.filter((k, v) -> v.contains("PENDING"))
              .to("pending-orders");
        return stream;
    }
}
```

**Q29: Serialization options in Spring Kafka?**
```
StringSerializer/Deserializer: String keys/values
JsonSerializer/Deserializer: POJO → JSON (uses Jackson)
  - spring.json.trusted.packages: whitelist for deserialization
  - spring.json.add.type.headers=false: don't add type info headers

AvroSerializer/Deserializer: with Confluent Schema Registry
  - schema.registry.url config required

ByteArraySerializer: raw bytes (handle serialization yourself)
LongSerializer/IntegerSerializer: primitive types
```

**Q30: Testing Kafka with EmbeddedKafka?**
```java
@SpringBootTest
@EmbeddedKafka(partitions = 1, topics = {"orders", "orders.DLT"},
               bootstrapServersProperty = "spring.kafka.bootstrap-servers")
class OrderProducerTest {
    @Autowired KafkaTemplate<String, Order> kafkaTemplate;
    @Autowired EmbeddedKafkaBroker broker;

    @Test
    void shouldSendOrder() throws Exception {
        Order order = new Order(1L, "Alice", 100.0);
        kafkaTemplate.send("orders", "key-1", order);

        // Consumer to verify:
        Consumer<String, Order> consumer = createConsumer("test-group");
        consumer.subscribe(List.of("orders"));
        ConsumerRecords<String, Order> records = consumer.poll(Duration.ofSeconds(10));
        assertEquals(1, records.count());
        assertEquals(100.0, records.iterator().next().value().getTotal());
    }
}
```

**Q31-Q40: More Kafka Q&A**
```
Q31: Consumer lag: difference between latest offset and committed offset; monitor with Kafka JMX or Burrow
Q32: Log compaction: topic with cleanup.policy=compact; keeps latest value per key; useful for CDC
Q33: Kafka vs Redis pub/sub: Kafka persists, scales, replays; Redis pub/sub is ephemeral, in-memory
Q34: @EnableKafkaRetryTopic: enables @RetryableTopic annotation processing
Q35: Kafka mirror: MirrorMaker 2 copies topics between clusters (multi-datacenter)
Q36: Idempotent consumer: store processed event IDs, check before processing
Q37: Kafka SSL: ssl.keystore.location + ssl.truststore.location for encryption + auth
Q38: SASL authentication: PLAIN, SCRAM, GSSAPI (Kerberos) for Kafka auth
Q39: Kafka quotas: limit producer/consumer bandwidth per client or user
Q40: KRaft mode: Kafka without Zookeeper (Kafka 2.8+ preview, 3.3+ production ready)
```

---

## SECTION 3: RabbitMQ & JMS (Q41–Q70)

### Q41. What is RabbitMQ and how does it work?
**Answer:**
```
RabbitMQ: AMQP message broker
Key components:
- Producer: sends messages to Exchange
- Exchange: routes messages to queues based on routing rules
- Binding: link between Exchange and Queue (with routing key)
- Queue: stores messages until consumed
- Consumer: receives messages from queue

Exchange types:
Direct:  route by exact routing key match
Fanout:  broadcast to ALL bound queues (ignore routing key)
Topic:   route by routing key pattern (* = one word, # = zero or more words)
Headers: route by message headers

Example routing:
Exchange: order-exchange (topic)
Binding 1: queue "order-processing" → routing key "order.created.*"
Binding 2: queue "order-notifications" → routing key "order.*.us"
Binding 3: queue "order-all" → routing key "order.#"

Message with routing key "order.created.us":
→ matches "order.created.*" → queue "order-processing"
→ matches "order.*.us" → queue "order-notifications"
→ matches "order.#" → queue "order-all"
```

### Q42. How to use Spring AMQP (RabbitMQ)?
**Answer:**
```java
@Configuration
class RabbitMQConfig {
    @Bean Queue orderQueue() {
        return QueueBuilder.durable("order-queue")
            .deadLetterExchange("order-dlx")  // DLX on rejection/expiry
            .ttl(86400000)  // 24h message TTL
            .build();
    }

    @Bean DirectExchange orderExchange() {
        return new DirectExchange("order-exchange");
    }

    @Bean Binding orderBinding() {
        return BindingBuilder.bind(orderQueue())
            .to(orderExchange())
            .with("order.created");
    }
}

// Producer:
@Service
class OrderProducer {
    @Autowired RabbitTemplate rabbitTemplate;

    public void sendOrder(Order order) {
        rabbitTemplate.convertAndSend("order-exchange", "order.created", order);
    }

    // With message post-processor (set headers, priority):
    public void sendPriorityOrder(Order order) {
        rabbitTemplate.convertAndSend("order-exchange", "order.created", order,
            message -> {
                message.getMessageProperties().setPriority(10);
                message.getMessageProperties().setHeader("source", "mobile");
                return message;
            });
    }
}

// Consumer:
@Component
class OrderConsumer {
    @RabbitListener(queues = "order-queue")
    public void processOrder(Order order) {
        orderService.process(order);
    }

    @RabbitListener(queues = "order-queue")
    public void processWithAck(Order order, Channel channel,
            @Header(AmqpHeaders.DELIVERY_TAG) long deliveryTag) throws Exception {
        try {
            orderService.process(order);
            channel.basicAck(deliveryTag, false); // acknowledge
        } catch (Exception e) {
            channel.basicNack(deliveryTag, false, true); // nack, requeue=true
        }
    }
}
```

### Q43. What is the Dead Letter Exchange (DLX) in RabbitMQ?
**Answer:**
```java
// DLX: messages go here when:
// - Rejected (basicNack/basicReject with requeue=false)
// - TTL expired
// - Queue max length exceeded

@Bean Queue orderQueue() {
    return QueueBuilder.durable("order-queue")
        .deadLetterExchange("order-dlx")    // route failed messages here
        .deadLetterRoutingKey("order.failed") // optional DLX routing key
        .build();
}

@Bean DirectExchange dlxExchange() {
    return new DirectExchange("order-dlx");
}

@Bean Queue dlqQueue() {
    return QueueBuilder.durable("order-dlq").build();
}

@Bean Binding dlqBinding() {
    return BindingBuilder.bind(dlqQueue()).to(dlxExchange()).with("order.failed");
}

// Consumer: explicit reject to DLQ
@RabbitListener(queues = "order-queue")
void processOrder(Order order, Channel channel,
        @Header(AmqpHeaders.DELIVERY_TAG) long tag) throws Exception {
    try {
        orderService.process(order);
        channel.basicAck(tag, false);
    } catch (ValidationException e) {
        // Reject without requeue → goes to DLX
        channel.basicNack(tag, false, false);
    } catch (TransientException e) {
        // Nack with requeue → retried
        channel.basicNack(tag, false, true);
    }
}
```

### Q44. What is JMS?
**Answer:**
```java
// JMS (Java Message Service): Java standard API for messaging
// Implementations: ActiveMQ, IBM MQ, JBoss Messaging

// Message types:
// TextMessage: String payload
// ObjectMessage: serialized Java object
// BytesMessage: raw bytes
// MapMessage: key-value pairs

// Spring JMS:
@JmsListener(destination = "orders-queue")
public void receiveOrder(String message) {
    Order order = objectMapper.readValue(message, Order.class);
    processOrder(order);
}

// Send:
@Autowired JmsTemplate jmsTemplate;
jmsTemplate.convertAndSend("orders-queue", orderJson);

// Request-reply:
String response = (String) jmsTemplate.sendAndReceive("req-queue",
    session -> session.createTextMessage(request));

// JMS vs AMQP:
// JMS: Java-specific API (interface), multiple implementations
// AMQP: protocol-level specification (wire format), language-agnostic
```

### Q45-Q60: Messaging Patterns Q&A

**Q45: Competing Consumers Pattern?**
```
Multiple consumers reading from same queue
→ Load distributed across consumers
→ Only ONE consumer processes each message

Kafka: one partition → one consumer in group (partition = competing consumer unit)
RabbitMQ: multiple consumers on same queue (Round-robin delivery)

Use case: scale order processing — 3 consumers, each handles 1/3 of orders
```

**Q46: Publish-Subscribe Pattern?**
```
One message → multiple independent consumers receive it

Kafka: multiple consumer GROUPS all receive every message
       Group A: analytics processes all orders
       Group B: notifications processes all orders
       (both independent, both receive all messages)

RabbitMQ: Fanout exchange → multiple queues
           Each queue has its own consumer(s)
```

**Q47: Message routing with Spring?**
```java
// Spring Integration: sophisticated message routing
@Bean
IntegrationFlow orderRoutingFlow() {
    return IntegrationFlows.from("order-input")
        .<Order, String>route(order -> order.getRegion(),
            mapping -> mapping
                .subFlowMapping("US", sf -> sf.channel("us-orders"))
                .subFlowMapping("EU", sf -> sf.channel("eu-orders"))
                .defaultOutputChannel("other-orders"))
        .get();
}
```

**Q48: Message priority?**
```java
// RabbitMQ priority queue:
@Bean Queue priorityQueue() {
    return QueueBuilder.durable("orders")
        .withArgument("x-max-priority", 10) // 0-10 priority levels
        .build();
}
// Send with priority:
message.getMessageProperties().setPriority(9); // high priority
// Higher priority messages consumed first

// Kafka: no native priority (use separate topics for different priorities)
// high-priority-orders, normal-orders, low-priority-orders
```

**Q49: Message deduplication?**
```java
// Idempotent consumer pattern:
@KafkaListener(topics = "orders")
@Transactional
void processOrder(ConsumerRecord<String, Order> record) {
    String messageId = record.key() + "-" + record.offset();
    if (processedRepo.existsById(messageId)) {
        log.info("Duplicate message, skipping: {}", messageId);
        return; // already processed
    }
    orderService.process(record.value());
    processedRepo.save(new ProcessedMessage(messageId));
}
```

**Q50: Backpressure in messaging?**
```java
// Kafka: consumer controls fetch rate (pull model = natural backpressure)
// max.poll.records=100: process only 100 at a time
// max.poll.interval.ms=30000: must poll within 30s

// RabbitMQ: prefetch count limits unacked messages
@RabbitListener(queues = "orders")
void processOrder(Order order) { /* slow processing */ }
// In config: spring.rabbitmq.listener.simple.prefetch=10
// → consumer receives max 10 unacked messages (backpressure)
```

**Q51-Q60: More Messaging Q&A**
```
Q51: Message ordering guarantee: Kafka guarantees order within partition; RabbitMQ per queue (FIFO)
Q52: Durable vs transient messages: durable = persisted to disk; transient = memory only (faster, lost on crash)
Q53: Message TTL: time a message lives before expiring; expired → DLX or discarded
Q54: Virtual hosts in RabbitMQ: isolation namespaces (like schemas in DB)
Q55: Spring Cloud Stream: higher-level abstraction over Kafka/RabbitMQ; @EnableBinding, @StreamListener
Q56: Exactly-once in RabbitMQ: harder than Kafka; use idempotent consumers + deduplication DB
Q57: Topic exchange vs fanout: topic has routing patterns; fanout broadcasts to all queues
Q58: Consumer acknowledgment modes: auto-ack (fire and forget), manual-ack (explicit)
Q59: Message serialization: JSON (readable, flexible), Avro (schema, compact), Protobuf (binary, typed)
Q60: Kafka topic partitions count increase: can increase partitions (but rebalances keys); cannot decrease
```

---

## SECTION 4: Event-Driven Architecture (Q61–Q100)

### Q61. What is Event-Driven Architecture?
**Answer:**
```
EDA: services communicate through events, not direct calls
Events: facts that happened in the past (immutable)

Event types:
- Domain events: OrderCreated, UserRegistered, PaymentFailed
- Integration events: events shared across service boundaries
- Commands: OrderPlace (request to do something — debatable)

Benefits:
✅ Loose coupling (publisher doesn't know subscribers)
✅ Easy to add new consumers without changing publisher
✅ Natural audit trail (event log)
✅ Temporal decoupling (subscriber can be offline)
✅ Scalability (consumers scale independently)

Challenges:
❌ Eventual consistency (data not immediately consistent)
❌ Harder debugging (distributed traces needed)
❌ Event schema evolution
❌ Ordering of events
❌ Idempotency required
```

### Q62. How to implement event-driven order processing?
**Answer:**
```java
// Domain events:
record OrderCreatedEvent(String orderId, String customerId, List<Item> items, BigDecimal total) {}
record PaymentProcessedEvent(String orderId, String paymentId, PaymentStatus status) {}
record InventoryReservedEvent(String orderId, boolean success) {}
record OrderConfirmedEvent(String orderId) {}
record OrderCancelledEvent(String orderId, String reason) {}

// Event topics:
// order.created → [payment-service, inventory-service, notification-service]
// payment.processed → [order-service]
// inventory.reserved → [order-service]
// order.confirmed → [notification-service, shipping-service]

@Service
class OrderEventOrchestrator {
    @KafkaListener(topics = "payment.processed")
    @KafkaListener(topics = "inventory.reserved")
    @Transactional
    void updateOrderStatus(ConsumerRecord<String, ?> record) {
        String orderId = record.key();
        Order order = orderRepo.findById(orderId).orElseThrow();

        if (order.isPaymentConfirmed() && order.isInventoryReserved()) {
            order.confirm();
            orderRepo.save(order);
            kafkaTemplate.send("order.confirmed", new OrderConfirmedEvent(orderId));
        }
    }
}
```

### Q63. What are CloudEvents?
**Answer:**
```json
// CloudEvents: CNCF standard for event data format
// Ensures interoperability between different event systems
{
  "specversion": "1.0",
  "type": "com.example.order.created",
  "source": "/order-service",
  "id": "A234-1234-1234",
  "time": "2024-01-01T12:00:00Z",
  "datacontenttype": "application/json",
  "subject": "order-123",
  "data": {
    "orderId": "order-123",
    "customerId": "customer-456",
    "total": 150.00
  }
}

// Spring Cloud Stream + CloudEvents:
@Bean Consumer<CloudEvent> orderCreated() {
    return event -> {
        Order order = objectMapper.readValue(event.getData(), Order.class);
        processOrder(order);
    };
}
```

### Q64. How to handle event versioning?
**Answer:**
```java
// Strategy 1: Add version field to event
record OrderCreatedEvent(
    int version,          // add version field
    String orderId,
    String customerId,
    // v2 added fields with defaults:
    String region,        // new in v2
    String channel        // new in v2
) {
    // v1 compatibility constructor
    public OrderCreatedEvent(String orderId, String customerId) {
        this(1, orderId, customerId, "US", "WEB");
    }
}

// Consumer handles both versions:
@KafkaListener(topics = "order.created")
void handleOrderCreated(OrderCreatedEvent event) {
    if (event.version() == 1) handleV1(event);
    else handleV2(event);
}

// Strategy 2: Separate topics per version
// order.created.v1, order.created.v2
// Consumers subscribe to whichever version they support

// Strategy 3: Schema Registry with Avro + schema evolution
// BACKWARD compatible: consumers reading v2 schema can read v1 data
```

### Q65-Q80: Advanced Messaging Q&A

**Q65: Message ordering with multiple consumers?**
```
Challenge: 3 consumers, each gets different partition → parallel processing
Problem: order shipped BEFORE order confirmed (out of order)

Solutions:
1. Partition by entity ID (same customer/order → same partition → ordered)
2. Single consumer for sequential processes
3. Event correlation: wait for all prerequisite events before processing
4. Version/timestamp checks: discard out-of-order events
```

**Q66: Kafka consumer group rebalancing?**
```
Triggers: consumer joins, leaves, crashes, topic partition added
During rebalance:
- All consumers stop processing (EAGER rebalancing)
- Partitions reassigned
- Consumers resume

Cooperative rebalancing (Kafka 2.4+):
- Only affected partitions reassigned
- Other consumers continue processing

Minimize rebalancing:
- Use static group membership: group.instance.id (stable consumer identity)
- Tune session.timeout.ms and max.poll.interval.ms
```

**Q67: Spring Cloud Stream overview?**
```java
// Higher abstraction layer over Kafka/RabbitMQ
// Binder: abstracts underlying broker (Kafka binder, RabbitMQ binder)
@SpringBootApplication
@EnableBinding(Processor.class) // or custom channel interface
public class App {}

@Service
class OrderStreamProcessor {
    @StreamListener(Processor.INPUT)
    @SendTo(Processor.OUTPUT)
    public OrderSummary process(Order order) {
        return new OrderSummary(order.getId(), order.getTotal());
    }
}
// application.yml:
// spring.cloud.stream.bindings.input.destination=orders
// spring.cloud.stream.bindings.output.destination=order-summaries
```

**Q68: Transactional outbox implementation?**
```java
@Entity
class OutboxEvent {
    @Id UUID id;
    String aggregateType;  // "Order"
    String aggregateId;    // orderId
    String eventType;      // "OrderCreated"
    String payload;        // JSON
    Instant createdAt;
    boolean published;
    int retryCount;
}

// Poller (alternative: Debezium CDC):
@Scheduled(fixedDelay = 100)
@Transactional(readOnly = false)
void publishPendingEvents() {
    List<OutboxEvent> events = outboxRepo.findByPublishedFalseOrderByCreatedAt();
    for (OutboxEvent event : events) {
        try {
            kafkaTemplate.send(event.getEventType(), event.getAggregateId(), event.getPayload()).get();
            event.setPublished(true);
            outboxRepo.save(event);
        } catch (Exception e) {
            event.setRetryCount(event.getRetryCount() + 1);
            outboxRepo.save(event);
        }
    }
}
```

**Q69: Message correlation?**
```java
// Correlation ID: link related messages across services
@KafkaListener(topics = "orders")
void processOrder(ConsumerRecord<String, Order> record) {
    String correlationId = new String(
        record.headers().lastHeader("correlationId").value());

    // Pass correlation ID to all downstream operations
    MDC.put("correlationId", correlationId); // log correlation

    // Propagate to downstream events:
    Headers headers = new RecordHeaders()
        .add("correlationId", correlationId.getBytes());
    kafkaTemplate.send(new ProducerRecord<>("payment.request", null, orderId, payment, headers));
}
```

**Q70: What is message enrichment?**
```java
// Message enrichment: add additional data to messages in transit
// Useful in event-driven pipelines

@Component
class OrderEnricher {
    @KafkaListener(topics = "orders.raw")
    void enrichOrder(Order order) {
        // Enrich with customer data:
        Customer customer = customerService.findById(order.getCustomerId());
        EnrichedOrder enriched = new EnrichedOrder(order, customer);

        // Enrich with product data:
        enriched.getItems().forEach(item -> {
            Product product = productService.findById(item.getProductId());
            item.setProductName(product.getName());
            item.setCategory(product.getCategory());
        });

        kafkaTemplate.send("orders.enriched", enriched);
    }
}
```

**Q71-Q80: More EDA Q&A**
```
Q71: Event replay: Kafka allows rewind offset to reprocess all events — powerful for system recovery
Q72: CQRS + Event Sourcing: commands produce events; events update read models; replay builds any view
Q73: Spring Integration: EIP patterns implementation (router, splitter, aggregator, transformer)
Q74: Event envelope pattern: wrap domain event with metadata (correlation ID, timestamp, version)
Q75: Poison pill message: malformed message causing consumer to crash in loop → DLQ saves you
Q76: Consumer timeout tuning: max.poll.interval.ms must be > longest processing time
Q77: Kafka ACLs: authorize specific users to specific topics (produce/consume/admin)
Q78: Event-carried state transfer: events contain full state (not just ID) to reduce DB queries
Q79: Event notification: events contain only ID; consumers query service for full data (avoid large events)
Q80: Saga vs Process Manager: saga = stateless event reactions; process manager = stateful with memory
```

---

## SECTION 5: Best Practices (Q81–Q100)

**Q81: Kafka best practices checklist?**
```
✅ Use keys for ordered processing (partition by entity ID)
✅ Set replication factor ≥ 3 in production
✅ Use consumer groups for parallel processing
✅ Configure Dead Letter Topics for failed messages
✅ Monitor consumer lag (alert if lag grows)
✅ Use schema registry for message validation
✅ Enable idempotent producer for at-least-once
✅ Use exactly-once only when necessary (performance cost)
✅ Don't put large payloads in Kafka (>1MB) — use S3 + pointer
✅ Set appropriate retention period per topic
```

**Q82: Monitoring Kafka in production?**
```
Key metrics:
- consumer.lag: messages behind current offset (most important!)
- messages.in.per.second: producer throughput
- bytes.in.per.second: broker ingestion rate
- under.replicated.partitions: should be 0 (replication issues)
- request.handler.avg.idle.percent: broker health

Tools:
- Kafka JMX metrics → Prometheus → Grafana
- Confluent Control Center
- LinkedIn Burrow: Kafka consumer lag monitoring
- Kafdrop: simple web UI for Kafka
- AKHQ (formerly KafkaHQ): comprehensive Kafka management UI
```

**Q83: Kafka partitions and ordering trade-off?**
```
More partitions = more parallelism = higher throughput
Fewer partitions = better ordering

For order processing:
- Partition by customerId: all events for one customer are ordered
- But: events for different customers are unordered (processed in parallel)
- This is usually acceptable! Each customer's journey is consistent.
```

**Q84: RabbitMQ vs Kafka for microservices?**
```
Use Kafka when:
- Need event replay
- High throughput (100K+ msg/sec)
- Stream processing
- Multiple independent consumers (pub-sub)
- Long-term event retention

Use RabbitMQ when:
- Complex routing rules
- Priority queues
- Request-reply pattern
- Per-message TTL
- Small-to-medium throughput
- Simpler setup and management
```

**Q85-Q100: Final Quick-fire Q&A**
```
Q85: Kafka consumer.close() vs unsubscribe: close() commits offsets and leaves group; unsubscribe only stops
Q86: @KafkaListener concurrency: each concurrency thread = one consumer in the group
Q87: Spring Kafka auto-commit vs manual: manual is safer (commit after processing)
Q88: Kafka rebalance listener: implement ConsumerRebalanceListener for custom offset management
Q89: Message batching benefits: higher throughput, fewer network round trips
Q90: Kafka message key serializer: always use same key serializer — same key must go to same partition
Q91: RabbitMQ shovel plugin: move messages between queues or brokers
Q92: Message headers vs payload: headers for routing/metadata; payload for business data
Q93: Kafka compacted topic use cases: user preferences, product catalog, configuration snapshots
Q94: ActiveMQ Artemis: modern ActiveMQ replacement with Kafka-like persistence
Q95: Azure Service Bus / AWS SQS: cloud-managed message queues (alternative to self-hosted)
Q96: Consumer position tracking: Kafka tracks per consumer group; RabbitMQ per queue subscription
Q97: Message size limit: Kafka default 1MB; can increase message.max.bytes but impacts performance
Q98: Wire format: Kafka uses binary format; JSON adds readability overhead vs Avro/Protobuf
Q99: Poison pill handling: @RetryableTopic with DltStrategy handles message failures gracefully
Q100: Event streaming vs message queuing: streaming = retain + replay; queuing = process once then delete
```

---

*Master messaging = build truly decoupled, resilient event-driven systems! 📨*
