# 100 Java System Design Interview Questions & Answers

> Covers: System Design Fundamentals, Scalability, Caching, Load Balancing,
> Database Design, Distributed Systems, Design Patterns, Real-world System Design

---

## SECTION 1: System Design Fundamentals (Q1–Q25)

### Q1. What is the system design interview approach?
**Answer:**
```
FRAMEWORK (4 Steps):
1. CLARIFY requirements (5 min)
   - Functional requirements: what does system do?
   - Non-functional: scale, latency, availability, consistency
   - Constraints: users, requests/sec, data size

2. ESTIMATE scale (3 min)
   - Daily Active Users (DAU): 10M users
   - Reads/Writes per second: 10M * 10 reads/day / 86400 = ~1200 RPS reads
   - Storage: 1200 RPS * 1KB per record * 86400 = ~100GB/day
   - Bandwidth: 1200 RPS * 10KB response = 12MB/s

3. HIGH-LEVEL design (10 min)
   - Major components: clients, CDN, load balancer, app servers, DB, cache, queue
   - Data flow: draw component diagram + request flow

4. DEEP DIVE (20 min)
   - Pick 2-3 complex components
   - Discuss trade-offs
   - Handle bottlenecks

Key trade-offs:
- Consistency vs Availability (CAP theorem)
- Latency vs Throughput
- SQL vs NoSQL
- Monolith vs Microservices
- Cache vs Freshness
```

### Q2. What are key scalability patterns?
**Answer:**
```
Vertical Scaling: more powerful single machine
  + Simple (no code changes)
  - Has a limit, single point of failure, expensive

Horizontal Scaling: more machines (scale-out)
  + Linear scaling, fault tolerant
  - Requires stateless services, needs load balancer

Stateless services: session state stored externally (Redis, DB)
  Enables: horizontal scaling, rolling deployments

Database scaling:
  Read replicas: route reads to replicas
  Sharding: split data across multiple DBs
  Caching: reduce DB load
  CQRS: separate read/write models

Caching:
  CDN: static assets, API responses near users
  Application cache: Redis/Memcached (100μs vs 10ms DB)
  Database query cache: materialized views

Async processing:
  Message queues: decouple producers from consumers
  Background workers: process long-running tasks
  Event streaming: Kafka for high-throughput events
```

### Q3. What is the CAP theorem?
**Answer:**
```
CAP Theorem: distributed system can only guarantee 2 of 3:
C - Consistency: all nodes see same data at same time
A - Availability: every request receives a response (not error)
P - Partition Tolerance: system works despite network partitions

Network partitions ALWAYS happen → must choose C or A:

CP Systems (Consistency + Partition Tolerance):
  - Return error if can't guarantee consistency
  - Examples: HBase, Zookeeper, Consul (leader election)
  - Use when: banking, inventory (wrong data = business problem)

AP Systems (Availability + Partition Tolerance):
  - Return possibly stale data (eventually consistent)
  - Examples: Cassandra, DynamoDB, CouchDB, Eureka
  - Use when: user profiles, social feeds (stale data acceptable)

CA Systems (Consistency + Availability):
  - Only possible without partitions (single-node or same LAN)
  - Examples: Traditional RDBMS (MySQL, PostgreSQL) — single node
  - Not realistic for distributed systems

PACELC extension:
  When Partitioned: Availability vs Consistency
  Else (no partition): Latency vs Consistency
```

### Q4. How to estimate system capacity?
**Answer:**
```
POWERS OF 2 (memorize):
2^10 = 1 thousand (KB)
2^20 = 1 million  (MB)
2^30 = 1 billion  (GB)

LATENCY NUMBERS:
L1 cache:        0.5 ns
L2 cache:        7 ns
RAM:             100 ns
SSD random read: 150 μs
Network (same DC):1 ms
Network (cross DC):150 ms
HDD seek:        10 ms

THROUGHPUT BASELINES:
Single server:   1,000 - 10,000 RPS (Java/Spring)
Redis:           100,000 ops/sec
Kafka:           1,000,000 msg/sec per broker
PostgreSQL:      10,000 - 50,000 QPS (simple queries)

STORAGE:
1 char = 1 byte
1 billion records * 1KB = 1TB
Twitter: 500M tweets/day * 300 bytes = 150GB/day text

EXAMPLE: Design system for 10M DAU
Reads: 10M * 100 req/day / 86400 ≈ 12,000 RPS
Writes: 10M * 10 writes/day / 86400 ≈ 1,200 WPS
Storage: 1200 WPS * 1KB * 86400 ≈ 100GB/day
```

### Q5. What is consistent hashing?
**Answer:**
```
Consistent Hashing: distribute data across nodes with minimal redistribution on change

Problem with naive modulo hashing:
  node = hash(key) % N_servers
  When N changes: almost ALL keys remap → massive cache invalidation!

Consistent hashing:
1. Map server IDs onto a ring (0 to 2^32)
2. Map keys onto same ring
3. Key → assigned to NEXT clockwise server

Adding a server: only keys between new server and previous server remap
Removing a server: only keys from that server move to next server

Virtual nodes: each server has K virtual positions on ring
  Ensures even distribution even with heterogeneous servers

Used in:
  Amazon DynamoDB: partition key → server
  Apache Cassandra: consistent hashing with virtual nodes
  CDN: route requests to nearest edge server
  Redis Cluster: hash slots (16384 slots)
  Load balancers: session affinity

// Java example concept:
TreeMap<Long, String> ring = new TreeMap<>();
// Add server: ring.put(hash("server1"), "server1")
// Get server for key:
long hash = hash(key);
Map.Entry<Long, String> entry = ring.ceilingEntry(hash);
if (entry == null) entry = ring.firstEntry(); // wrap around
```

### Q6. What are caching strategies?
**Answer:**
```
CACHE-ASIDE (Lazy loading):
  Read: app checks cache → miss → load from DB → populate cache → return
  Write: app updates DB → invalidate/update cache
  Pros: cache only what's needed, resilient to cache failure
  Cons: cache miss = slow first read, potential staleness

READ-THROUGH:
  Cache sits in front of DB; cache fetches from DB on miss
  App only talks to cache
  Pros: transparent to app
  Cons: new data cold (first access slow)

WRITE-THROUGH:
  Write to cache AND DB synchronously
  Pros: cache always fresh
  Cons: write latency higher, cache pollution (write rarely-read data)

WRITE-BEHIND (Write-back):
  Write to cache immediately, async write to DB
  Pros: very fast writes, batch DB updates
  Cons: data loss risk if cache crashes before DB write

REFRESH-AHEAD:
  Proactively refresh cache before expiry
  Pros: no cache miss for hot data
  Cons: wasted cycles for cold data

Cache eviction policies:
  LRU (Least Recently Used): evict least recently accessed
  LFU (Least Frequently Used): evict least frequently accessed
  TTL (Time To Live): expire after fixed duration
  MRU (Most Recently Used): evict most recently used (sliding window buffers)
```

### Q7. Design a URL shortener (like bit.ly)?
**Answer:**
```
Functional requirements:
  1. Given long URL → generate short URL (7-char)
  2. Given short URL → redirect to original
  3. Analytics (optional): click count, geo

Estimation:
  100M URLs/day, 10:1 read:write ratio
  Writes: 100M/86400 ≈ 1200 /sec
  Reads: 12,000 /sec
  Storage: 100M * 365 * 100 bytes = 3.65TB/year

Short URL generation:
  Option 1: MD5 hash → take first 7 chars (collision risk)
  Option 2: Base62 encoding of auto-incremented ID
    7 chars × Base62 = 62^7 = 3.5 trillion URLs
  Option 3: Snowflake ID → Base62 encode

Database schema:
  urls: id (BIGINT), short_url (VARCHAR 7), long_url (TEXT),
        user_id, created_at, expiry, click_count

API:
  POST /shorten {"url": "https://..."}  → {"short": "bit.ly/abc1234"}
  GET /{shortCode}  → 301/302 redirect to long URL

Architecture:
  Client → CDN → Load Balancer → API Servers → Redis Cache
                                             ↓
                                         PostgreSQL (URL store)
                                         
Cache: short_url → long_url (Redis)
  Cache hit: 1ms; cache miss: query DB + cache result
  TTL: 24 hours (hot URLs stay in cache)
  
301 vs 302 redirect:
  301: Permanent (browser caches → no analytics but less server load)
  302: Temporary (every request hits server → analytics possible)
```

### Q8. Design a rate limiter?
**Answer:**
```
Algorithms:
1. Token Bucket: tokens added at rate R; consume 1 per request; burst allowed
   Pros: allows burst; Cons: state per user needed

2. Leaky Bucket: requests enter queue, processed at fixed rate
   Pros: smooth output; Cons: old requests drop during burst

3. Fixed Window Counter: count per window (e.g., 100/min)
   Pros: simple; Cons: boundary issue (100 at end + 100 at start = 200 in 1 window)

4. Sliding Window Log: log each request timestamp; count in window
   Pros: accurate; Cons: lots of memory per user

5. Sliding Window Counter: hybrid (fixed counter + percentage of previous window)
   Pros: accurate, memory efficient; Production choice

Redis implementation (Token Bucket):
```
```java
// Redis Lua script (atomic):
String script = """
    local key = KEYS[1]
    local limit = tonumber(ARGV[1])
    local current = tonumber(redis.call('GET', key) or '0')
    if current >= limit then
        return 0  -- rate limited
    else
        redis.call('INCR', key)
        redis.call('EXPIRE', key, 60)  -- 1 minute window
        return 1  -- allowed
    end
""";
Boolean allowed = redisTemplate.execute(
    new DefaultRedisScript<>(script, Boolean.class),
    List.of("rate:" + userId),
    String.valueOf(limit)
);
```

### Q9. Design a distributed cache?
**Answer:**
```
Requirements:
  Low latency (<5ms), high availability, millions of keys, distributed

Components:
  Cache nodes: Redis/Memcached instances
  Consistent hash ring: map keys to nodes
  Replication: primary + replicas per shard

Redis Cluster architecture:
  16384 hash slots → distributed across masters
  Each master has replicas for HA
  Clients connect to any node → redirected to correct shard (MOVED)

Hot key problem:
  One key gets massive traffic → single node overloaded
  Solution: replicate hot keys across multiple nodes with prefix
  OR: local in-memory cache for ultra-hot keys (LRU, small)

Cache stampede (Thundering herd):
  Many requests hit DB on cache expiry simultaneously
  Solutions:
  1. Probabilistic early expiration: refresh before TTL
  2. Locking: only one thread fetches from DB, others wait
  3. Mutex: set short TTL lock key; others wait and retry
  4. Read from stale while one thread refreshes

Cache consistency with DB:
  Write-through: always consistent, write latency
  Cache invalidation: delete on DB write, lazy reload on next read
  TTL-based: eventual consistency, simplest
```

### Q10-Q25: System Design Quick Reference

**Q10: Load balancing algorithms?**
```
Round Robin: requests distributed sequentially (equal load distribution)
Weighted Round Robin: some servers get more requests (heterogeneous servers)
Least Connections: route to server with fewest active connections
IP Hash: client IP → always same server (session affinity)
Resource Based: route based on server CPU/memory (sophisticated)

L4 Load Balancer: network layer (TCP/UDP) — faster, less features
L7 Load Balancer: application layer (HTTP) — URL routing, SSL termination
```

**Q11: Database sharding strategies?**
```
Range sharding: shard by ID range (1-1M → shard1, 1M-2M → shard2)
  Pros: simple range queries
  Cons: hotspots (new IDs all go to last shard)

Hash sharding: hash(key) % num_shards
  Pros: even distribution
  Cons: no range queries, resharding = all data moves

Directory sharding: lookup table maps key → shard
  Pros: flexible
  Cons: lookup table is bottleneck

Geo sharding: US data → US shards, EU data → EU shards
  Pros: latency, compliance
  Cons: cross-region queries
```

**Q12: SQL vs NoSQL for system design?**
```
Choose SQL when:
- Complex relationships + JOINs needed
- ACID transactions required
- Schema is well-defined and stable
- Complex queries and reporting

Choose NoSQL when:
- Massive scale (TB-PB)
- Flexible/evolving schema
- Simple key-based access patterns
- High write throughput needed
- Horizontal scaling priority

Common combinations:
  User profiles: PostgreSQL (relational) OR MongoDB (flexible)
  Session storage: Redis (K-V, TTL)
  Activity feed: Cassandra (time-series, high write)
  Search: Elasticsearch (full-text)
  Relationships: Neo4j (graph)
```

**Q13: What is database replication?**
```
Primary-Replica (Master-Slave):
  All writes → primary
  Reads → primary or replicas
  Replica lag: ~100ms typically
  Failover: promote replica to primary

Multi-Primary:
  Multiple nodes accept writes
  Conflict resolution required (last-write-wins, vector clocks)
  Use: geo-distributed active-active

Synchronous replication: write confirmed only when replica acknowledges
  Pros: no data loss
  Cons: higher write latency

Asynchronous replication: write confirmed on primary, async to replica
  Pros: lower latency
  Cons: possible data loss on failover
```

**Q14: Message queue in system design?**
```
When to use message queues:
- Decouple producers from consumers (different scale)
- Buffer traffic spikes
- Async processing (emails, notifications, reports)
- Fan-out to multiple consumers
- Guaranteed delivery

In designs: always draw queue between:
  Order service → [order.created queue] → {email-service, inventory-service, analytics-service}
```

**Q15: CDN in system design?**
```
CDN (Content Delivery Network): cache content at edge locations worldwide
  Static assets: JS, CSS, images, videos
  Dynamic API responses (with cache headers)
  
Benefits:
  Lower latency (content near users)
  Reduce origin server load
  DDoS protection (absorb traffic)

Cache control headers:
  Cache-Control: max-age=31536000 (1 year for versioned assets)
  Cache-Control: no-cache (always validate with server)
  ETag: fingerprint-based caching
```

**Q16-Q25: More System Design Concepts**
```
Q16: Service discovery: Eureka, Consul, K8s DNS — dynamic service registry
Q17: Circuit breaker: Resilience4j — prevent cascade failures in distributed systems
Q18: Saga vs 2PC: use Saga for distributed transactions; avoid 2PC in microservices
Q19: Event sourcing: store state changes as events; replay to reconstruct state
Q20: CQRS: separate command (write) and query (read) models for scalability
Q21: Back pressure: producer slows down when consumer can't keep up (reactive streams)
Q22: Fan-out: one event triggers multiple downstream processes (notifications, analytics)
Q23: Data partitioning: split large dataset for parallelism (Spark, Hadoop, Kafka partitions)
Q24: Idempotency: duplicate requests have same effect as single request (safe retries)
Q25: Eventual consistency: system guarantees data converges to consistent state over time
```

---

## SECTION 2: Classic System Designs (Q26–Q60)

### Q26. Design Twitter/Social Feed?
**Answer:**
```
Requirements:
  Post tweets (280 chars), follow users, see news feed
  10M DAU, 100M tweets/day, 1B follower relationships

Core challenge: Fan-out — when user with 10M followers tweets

Approach 1: Pull model (fan-out on read)
  - Store tweets in DB indexed by author
  - Feed = query tweets from all people I follow
  - Problem: N followers to query (N+1 problem at scale)
  - Ok for: small follow counts

Approach 2: Push model (fan-out on write)
  - When tweet created → push to all followers' feed tables
  - Feed read = simple O(1) lookup by userId
  - Problem: celebrity with 10M followers = 10M writes per tweet
  - Ok for: most users (<10K followers)

Approach 3: Hybrid (Twitter's actual approach)
  - Regular users: fan-out on write (push to followers' timelines)
  - Celebrities (>10K followers): fan-out on read
  - Feed = precomputed timeline + celebrity tweets merged at read time

Data stores:
  Tweets: Cassandra (write heavy, time-series)
  Social graph (follows): Neo4j or Redis sets
  Timeline cache: Redis lists (last 800 tweets per user)
  Media: S3 + CDN
  Search: Elasticsearch
```

### Q27. Design a distributed messaging system (like WhatsApp)?
**Answer:**
```
Requirements:
  1:1 messaging, group messaging (256 members), online status
  1B users, 100B messages/day

Architecture:
  Client ↔ WebSocket Connection Server (stateful) ↔ Message Router
                                                   ↔ Message Store (Cassandra)
                                                   ↔ Notification Service
                                                   ↔ Group Service

WebSocket: persistent bidirectional connection
  Server receives message → stores in DB → forwards to recipient's connection server
  If recipient offline: store message → push notification → deliver when online

Message schema (Cassandra):
  Table: messages (partition by conversation_id)
  conversation_id | message_id (TimeUUID) | sender_id | content | type | status

End-to-end encryption (E2EE):
  Client generates key pair; public key stored in key server
  Sender encrypts with recipient's public key
  Only recipient's private key can decrypt (server can't read)

Online status:
  Connection server tracks online users in Redis
  Heartbeat every 30s; expire after 60s = offline
  Redis pub/sub: notify contacts when user comes online
```

### Q28. Design YouTube/Netflix (video streaming)?
**Answer:**
```
Requirements:
  Upload videos, stream videos, search, recommendations
  2B users, 500 hours uploaded/minute, 1B hours watched/day

Video upload + processing:
  1. User uploads raw video → Object Storage (S3)
  2. Upload service sends message to queue
  3. Video Processing Service:
     - Transcode to multiple resolutions (240p, 480p, 720p, 1080p, 4K)
     - Generate thumbnails
     - Extract audio track
  4. Store processed segments in CDN-backed storage

Adaptive Bitrate Streaming (ABR):
  DASH or HLS protocol: video split into 2-10 second segments
  Client player selects quality based on bandwidth
  Segment manifest: M3U8 (HLS) or MPD (DASH) file

Data stores:
  Video metadata: MySQL/PostgreSQL (title, description, tags, likes)
  User data: MySQL
  Video segments: S3 + CloudFront CDN
  Comments: Cassandra (write heavy)
  Search: Elasticsearch
  Recommendations: ML model + Feature Store

CDN strategy:
  Popular videos: cached at CDN edge (99% hits)
  Long-tail: fetch from origin on demand
  Pre-warming: push new viral content to CDN proactively
```

### Q29. Design Uber/Lyft (ride sharing)?
**Answer:**
```
Requirements:
  Driver location updates, ride matching, pricing, trip tracking
  1M drivers, 10M rides/day

Driver location service (WRITE HEAVY):
  Drivers send GPS updates every 5 seconds
  1M drivers = 200K location updates/sec!
  Store: Redis (current location, expires after 30s if inactive)
  Persistent log: Kafka → Cassandra (location history)

Ride matching:
  User requests ride → geospatial search for nearby drivers
  QuadTree or Geohash for spatial indexing:
    - Encode lat/lng to short string (precision = area size)
    - Nearby search: same or adjacent geohash cells
  Match algorithms: closest driver, estimated arrival time, etc.

Surge pricing:
  Calculate supply/demand ratio per geohash cell
  Price multiplier based on ratio
  Update every minute using Spark Streaming on location data

Services:
  Location Service: driver GPS ingestion (Kafka consumers)
  Matching Service: find available drivers near pickup
  Trip Service: manage trip lifecycle (states: REQUESTED → ACCEPTED → ACTIVE → COMPLETED)
  Pricing Service: calculate fare + surge multiplier
  Payment Service: charge card on completion
  Notification Service: push notifications to driver + rider
```

### Q30. Design an e-commerce system?
**Answer:**
```
Core services:
  User Service: auth, profiles
  Product Service: catalog, search, inventory
  Order Service: order lifecycle
  Cart Service: shopping cart (Redis, fast read/write)
  Payment Service: payment processing
  Notification Service: email, SMS
  Recommendation Service: personalized suggestions

Inventory management (critical):
  Problem: overselling (10 users buy last item simultaneously)
  Solution 1: Pessimistic lock (SELECT FOR UPDATE) — high contention
  Solution 2: Optimistic lock (@Version) — retry on conflict
  Solution 3: Reserve inventory (decrement on add to cart, release on cancel)
  Solution 4: Queue + serialization (all inventory updates through queue)

Cart service:
  Store in Redis (fast, TTL for abandoned carts)
  Merge guest cart with user cart on login
  Sync to DB on checkout

Flash sale design (1M orders in 1 minute):
  Pre-load inventory in Redis (limited stock counter)
  Rate limit (allow only N requests/second)
  Queue requests → async processing
  Redis DECR for atomic inventory decrement
  Only succeed if decrement result >= 0
  Return immediately with "queued" status → poll for result
```

### Q31-Q50: System Design Q&A

**Q31: Design a notification system?**
```
Notification types: email, SMS, push notification, in-app
Components:
  Notification API → Message Queue → Workers per channel
  Email Worker: SendGrid/SES
  SMS Worker: Twilio
  Push Worker: FCM (Android), APNs (iOS)
  
User preferences: store notification preferences per user/channel
Rate limiting: don't spam users (max N emails/hour)
Retry: DLQ for failed notifications
Template service: personalized messages from templates
```

**Q32: Design a search autocomplete?**
```
Requirements: type prefix → suggest top completions in <100ms

Trie data structure:
  Each node = one character; leaf nodes = complete terms
  Query: follow trie from root matching prefix → collect all children
  Problem: trie too large for memory

Better: Top-K suggestions per prefix stored in cache
  Offline job: compute top-K completions per prefix
  Store in Redis: prefix → [suggestion1, suggestion2, ...]
  Update daily/hourly with trending searches

At scale:
  Sharded trie (partition by first letter)
  Cache top prefixes (first 2-3 chars cover 90% of queries)
  Elasticsearch: prefix queries with aggregation
```

**Q33: Design a logging system?**
```
Scale: 1000 services × 1000 log lines/sec = 1M lines/sec

Architecture:
  Services → Logstash/Fluentd (collect) → Kafka (buffer) 
  → Elasticsearch (index/store) → Kibana (visualize/search)
  
Structured logging: JSON format (machine parseable)
Correlation ID: same ID across all services for one request
Sampling: log 100% errors, 1% normal requests (reduce volume)
Retention: hot (7 days Elasticsearch), warm (30 days), cold (1 year S3)
```

**Q34: Design a real-time analytics system?**
```
Lambda Architecture:
  Batch layer: process all historical data (Spark/Hadoop)
  Speed layer: process recent data in real-time (Kafka Streams/Flink)
  Serving layer: merge batch + stream results (Redis/Cassandra)

Kappa Architecture (simpler):
  Only streaming layer (Kafka Streams)
  Reprocess by replaying Kafka from beginning
  
Use case: dashboard showing orders/minute, revenue, active users
  Kafka → Flink (windowed aggregations) → Redis (serving layer)
  Dashboard → Redis (1s refresh)
```

**Q35: Design a distributed lock?**
```java
// Redis-based distributed lock:
String lockKey = "lock:order:" + orderId;
String lockValue = UUID.randomUUID().toString();
// SET NX EX = atomic set-if-not-exists with expiry
Boolean acquired = redisTemplate.opsForValue()
    .setIfAbsent(lockKey, lockValue, Duration.ofSeconds(10));

if (acquired) {
    try {
        processOrder(orderId); // critical section
    } finally {
        // Release only if we own the lock (Lua script for atomicity)
        releaseLock(lockKey, lockValue);
    }
}
// Redlock: multi-master Redis for stronger guarantees
```

**Q36-Q50: More Designs Q&A**
```
Q36: Design news feed (Facebook): pull vs push vs hybrid; EdgeRank for relevance
Q37: Design a payments system: idempotency, exactly-once, double-entry bookkeeping
Q38: Design a proximity service: Google S2, QuadTree, PostGIS for geospatial queries
Q39: Design a ticket booking system: seat reservation, payment timeout, idempotency
Q40: Design a collaborative editor (Google Docs): OT (Operational Transformation) or CRDT
Q41: Design a file storage (Dropbox/GDrive): chunking, deduplication, sync protocol
Q42: Design Google Maps: tile rendering, routing (Dijkstra/A*), ETA prediction
Q43: Design a recommendation system: collaborative filtering, content-based, hybrid ML
Q44: Design an ad serving system: targeting, bidding (auction), click fraud detection
Q45: Design Tinder: geospatial, swipe algorithm, matching, anti-spam
Q46: Design a web crawler: BFS, politeness, robots.txt, deduplication (Bloom filter)
Q47: Design an online game leaderboard: sorted sets (Redis ZADD/ZREVRANK), sharding
Q48: Design a distributed job scheduler: time-based triggers, idempotency, leader election
Q49: Design a chat app (Slack): channels, threads, WebSocket, message history
Q50: Design an auction system: bidding (optimistic lock), winner determination, payment
```

---

## SECTION 3: Design Patterns & Architecture (Q51–Q80)

### Q51. What are creational design patterns?
**Answer:**
```java
// SINGLETON: one instance per JVM
public class DatabaseConnection {
    private static volatile DatabaseConnection instance;
    private DatabaseConnection() {}
    public static DatabaseConnection getInstance() {
        if (instance == null) {
            synchronized (DatabaseConnection.class) {
                if (instance == null) instance = new DatabaseConnection();
            }
        }
        return instance;
    }
}
// Better in Spring: @Bean (Spring manages singleton lifecycle)

// FACTORY: create objects without specifying exact class
interface PaymentGateway { void processPayment(BigDecimal amount); }
class PaymentGatewayFactory {
    static PaymentGateway create(String type) {
        return switch (type) {
            case "STRIPE" -> new StripeGateway();
            case "PAYPAL" -> new PayPalGateway();
            default -> throw new IllegalArgumentException("Unknown: " + type);
        };
    }
}

// BUILDER: construct complex objects step by step
Order order = Order.builder()
    .customerId(123L)
    .items(items)
    .shippingAddress(address)
    .paymentMethod(payment)
    .build();

// PROTOTYPE: clone existing objects
class User implements Cloneable {
    public User clone() { return (User) super.clone(); }
}
User admin = User.builder().role("ADMIN").build();
User newAdmin = admin.clone(); // copy + modify
```

### Q52. What are structural design patterns?
**Answer:**
```java
// ADAPTER: make incompatible interfaces work together
interface ModernPaymentAPI { void pay(PaymentRequest req); }
class LegacyPaymentSystem { void makePayment(String cardNo, double amount) {} }

class LegacyPaymentAdapter implements ModernPaymentAPI {
    private final LegacyPaymentSystem legacy;
    public void pay(PaymentRequest req) {
        legacy.makePayment(req.getCardNumber(), req.getAmount().doubleValue());
    }
}

// DECORATOR: add behavior without changing original class
interface OrderProcessor { Order process(Order order); }

class ValidationDecorator implements OrderProcessor {
    private final OrderProcessor wrapped;
    public Order process(Order order) {
        validate(order);
        return wrapped.process(order); // delegate
    }
}
class LoggingDecorator implements OrderProcessor {
    public Order process(Order order) {
        log.info("Processing order: {}", order.getId());
        Order result = wrapped.process(order);
        log.info("Order processed: {}", result.getStatus());
        return result;
    }
}
// Chain: validation → logging → actual processing

// PROXY: control access to object
// Spring AOP = proxy pattern (@Transactional, @Cacheable, @Async)
// The proxy intercepts method calls and adds cross-cutting concerns

// FACADE: simplified interface to complex subsystem
class OrderFacade {
    // Hides complexity of: inventory check, payment, shipping, notification
    public OrderResult placeOrder(OrderRequest req) {
        inventoryService.reserve(req.getItems());
        paymentService.charge(req.getPayment());
        shippingService.schedule(req.getAddress());
        notificationService.sendConfirmation(req.getUserId());
        return new OrderResult(order.getId(), "CONFIRMED");
    }
}
```

### Q53. What are behavioral design patterns?
**Answer:**
```java
// OBSERVER: notify subscribers of state changes
// Spring Events:
@Component
class OrderService {
    @Autowired ApplicationEventPublisher eventPublisher;
    public Order createOrder(OrderRequest req) {
        Order order = orderRepo.save(new Order(req));
        eventPublisher.publishEvent(new OrderCreatedEvent(order));
        return order;
    }
}
@Component
class EmailNotificationListener {
    @EventListener
    void onOrderCreated(OrderCreatedEvent event) {
        emailService.sendOrderConfirmation(event.getOrder());
    }
}
// Multiple listeners, no coupling between Order and Email services

// STRATEGY: swap algorithms at runtime
interface PricingStrategy { BigDecimal calculate(Order order); }
class RegularPricing implements PricingStrategy { ... }
class PremiumPricing implements PricingStrategy { ... }
class SalePricing implements PricingStrategy { ... }

class PricingService {
    BigDecimal getPrice(Order order, PricingStrategy strategy) {
        return strategy.calculate(order);
    }
}

// COMMAND: encapsulate request as object
interface Command { void execute(); void undo(); }
class PlaceOrderCommand implements Command {
    void execute() { orderService.place(order); }
    void undo() { orderService.cancel(order.getId()); }
}
// Supports: undo/redo, queuing, logging, transactional batching

// TEMPLATE METHOD: algorithm skeleton in base class, steps in subclasses
abstract class ReportGenerator {
    final Report generate() {       // template method
        Data data = fetchData();    // varies per report type
        Data processed = process(data); // common processing
        return format(processed);   // varies per format
    }
    abstract Data fetchData();
    abstract Report format(Data data);
    Data process(Data data) { return data; } // default, can override
}
```

### Q54. What is Domain-Driven Design (DDD)?
**Answer:**
```
DDD: align software design with business domain

Core concepts:
DOMAIN: sphere of knowledge (e-commerce, banking, healthcare)
BOUNDED CONTEXT: explicit boundary within domain (OrderContext, PaymentContext)
ENTITY: has identity (Order with id, persists over time)
VALUE OBJECT: defined by attributes, no identity (Money, Address)
AGGREGATE: cluster of entities/value objects with one Aggregate Root
AGGREGATE ROOT: entry point to aggregate (Order is root of Order+Items)
REPOSITORY: abstraction over data persistence (OrderRepository)
DOMAIN SERVICE: business logic not belonging to any entity
APPLICATION SERVICE: orchestrates use cases (creates order, notifies, etc.)
DOMAIN EVENT: something that happened (OrderCreated, PaymentFailed)

Example Order Aggregate:
Order (Aggregate Root)
  + OrderItems (Entities)
  + ShippingAddress (Value Object)
  + Money (Value Object)
  + OrderStatus (Enum/Value Object)
  + publishDomainEvent(OrderCreatedEvent)
  
Rule: only modify Order aggregate through Order (never directly modify OrderItem)

Bounded contexts:
  OrderContext: Order, OrderItem, ShippingAddress
  PaymentContext: Payment, PaymentMethod, Transaction
  InventoryContext: Product, Stock, Warehouse
  → Each context has own database, models, APIs
```

### Q55-Q70: Architecture Q&A

**Q55: Microservices vs Monolith trade-offs?**
```
Monolith pros: simple, low latency, easy transactions, easy debugging
Monolith cons: scaling limit, tech lock-in, deployment coupling, team coupling

Microservices pros: independent scaling, tech freedom, fault isolation, team autonomy
Microservices cons: distributed complexity, network latency, data consistency, ops overhead

When to choose:
  Start monolith: small team, early product, unknown domain
  Migrate to microservices: team grows >8 people per service, scaling bottleneck
  Rule of thumb: 2-pizza team owns one microservice
```

**Q56: API design evolution patterns?**
```
Expand-contract: add new API, migrate consumers, remove old (avoid breaking changes)
Feature flags: deploy code, enable features gradually via config
Strangler Fig: proxy routes to monolith or new service; gradually route more to new
Blue-Green: two identical prod environments; switch traffic atomically
```

**Q57: Service dependency management?**
```
Problem: Service A depends on B, B on C — cascade failures
Solutions:
1. Circuit Breaker: fail fast when service unavailable
2. Timeout: don't wait forever (client timeout)
3. Retry with backoff: retry transient failures
4. Bulkhead: isolate thread pools per dependency
5. Fallback: cached/default response when service unavailable
6. Async: decouple with message queue (no direct dependency)
```

**Q58: Database per service vs shared database?**
```
Shared DB (anti-pattern for microservices):
  ❌ Coupling: schema changes affect all services
  ❌ Team conflict: different teams own same DB
  ❌ Can't scale services independently

Database per service (microservices standard):
  ✅ Independent deployment
  ✅ Best DB for each service (SQL/NoSQL)
  ✅ Scale independently
  ❌ No cross-service transactions (use Saga)
  ❌ Cross-service queries need API composition or CQRS
```

**Q59: Event-driven vs request-driven architecture?**
```
Request-driven: A calls B synchronously (REST, gRPC)
  + Simple, predictable, immediate feedback
  + Easy to debug and trace
  - Coupling (A and B must both be available)
  - Cascade failures

Event-driven: A publishes event → B consumes
  + Loose coupling
  + Natural fan-out (multiple consumers)
  + Temporal decoupling (B can be offline)
  - Harder to debug (async flows)
  - Eventually consistent
  - Event ordering challenges

Use request-driven for: queries, real-time responses needed
Use event-driven for: state changes, fan-out, async processing
```

**Q60-Q70: More Architecture Q&A**
```
Q60: Hexagonal architecture (Ports & Adapters): business logic isolated from infrastructure
Q61: SOLID principles: SRP, OCP, LSP, ISP, DIP — write maintainable OO code
Q62: Repository pattern: abstract data access behind interface (testable, swappable)
Q63: Service mesh: infrastructure layer for service-to-service communication (Istio, Linkerd)
Q64: API-first design: design OpenAPI spec before writing code (contract-first)
Q65: Twelve-factor app: cloud-native app methodology (config, processes, logs, etc.)
Q66: Sidecar pattern: deploy helper alongside main service (logging, proxy, config)
Q67: Anti-corruption layer: translate between different domain models at boundaries
Q68: Strangler Fig pattern: incrementally migrate monolith to microservices
Q69: OWASP Top 10: injection, broken auth, sensitive data exposure, XSS, IDOR, etc.
Q70: Zero-trust security: assume breach; verify every request regardless of network location
```

---

## SECTION 4: Production & Advanced Topics (Q71–Q100)

**Q71: How to achieve high availability (99.99%)?**
```
99.99% uptime = 52 minutes downtime/year
99.9%  = 8.7 hours downtime/year

Strategies:
1. Eliminate single points of failure (SPOF)
   - Multiple app server replicas (load balanced)
   - DB replication with automatic failover
   - Multi-AZ deployments (different availability zones)

2. Graceful degradation
   - Return cached/partial results when service unavailable
   - Disable non-essential features under high load

3. Health checks + auto-healing
   - Load balancer removes unhealthy nodes
   - K8s restarts failing pods

4. Chaos engineering (Netflix Chaos Monkey)
   - Randomly kill services in production to test resilience

5. Disaster recovery
   - Multi-region deployment
   - RTO (Recovery Time Objective) and RPO (Recovery Point Objective)
```

**Q72: Data consistency patterns?**
```
Strong consistency: all reads see latest write (single DB, synchronous replication)
  Cost: higher latency, lower availability

Eventual consistency: reads may return stale data temporarily
  Examples: DNS propagation, social media likes count, Cassandra
  Benefit: low latency, high availability

Read-your-own-writes: user always sees their own writes (even if others don't)
  Implementation: route user's reads to primary for 1 minute after write

Monotonic reads: once you see a value, never see older value
  Implementation: route same user to same replica

Causal consistency: writes that are causally related are seen in order
  "I posted a comment AFTER the post exists"
```

**Q73: Observability in production?**
```
Three pillars:
1. METRICS: time-series numerical data
   - RED: Rate, Errors, Duration (per service)
   - USE: Utilization, Saturation, Errors (per resource)
   - Business: orders/sec, revenue/sec, conversion rate
   Tool: Prometheus + Grafana

2. LOGS: discrete events with context
   - Structured (JSON), correlation ID, severity
   - Aggregate: Elasticsearch/Loki + Kibana/Grafana
   
3. TRACES: request flow across services
   - TraceID, SpanID, parent-child relationship
   - Tool: Jaeger, Zipkin, AWS X-Ray, Tempo

SLA/SLO/SLI:
  SLI: actual measurement (99.5% requests < 200ms)
  SLO: target (99.9% requests < 200ms)
  SLA: contract with consequences (99% uptime or refund)
  Error budget: 100% - SLO (0.1% can fail)
```

**Q74: How to handle distributed transactions?**
```
Two-Phase Commit (2PC): coordinator + participants
  Phase 1 (Prepare): all participants prepare
  Phase 2 (Commit): all commit if all prepared
  Problem: blocking, coordinator = SPOF, not suitable for microservices

Saga Pattern (preferred for microservices):
  Sequence of local transactions with compensating transactions
  Choreography: event-driven (no coordinator)
  Orchestration: central coordinator

TCC (Try-Confirm-Cancel):
  Try: reserve resources
  Confirm: commit if all services succeeded
  Cancel: release if any service failed
  More fine-grained than Saga

Outbox Pattern:
  Write DB + event in same transaction
  Poller publishes events reliably
  Guarantees: event published iff DB write committed
```

**Q75: Microservices security checklist?**
```
External (API Gateway):
✅ Authentication (JWT/OAuth2)
✅ Authorization (RBAC/ABAC)
✅ Rate limiting
✅ Input validation
✅ HTTPS only

Internal (Service-to-Service):
✅ mTLS (mutual TLS, service mesh)
✅ Service accounts (K8s ServiceAccount)
✅ Secrets in Vault/K8s Secrets
✅ Network policies (K8s NetworkPolicy)
✅ Zero-trust (verify every request)

Compliance:
✅ Audit logging (who did what when)
✅ Data encryption at rest
✅ PII handling (GDPR compliance)
✅ Vulnerability scanning (images, dependencies)
```

**Q76-Q100: Final Quick-fire Q&A**
```
Q76: Idempotency key: UUID sent by client to prevent duplicate processing on retry
Q77: Saga choreography vs orchestration: choreography=events, no coordinator; orchestration=central coordinator
Q78: Read-heavy vs write-heavy optimization: reads→caching, CDN, replicas; writes→sharding, async, queues
Q79: API gateway patterns: single entry point, auth, rate limit, routing, SSL termination, monitoring
Q80: Service mesh vs API gateway: API gateway = external-to-internal; service mesh = internal-to-internal
Q81: Dead letter queue: failed messages go here for investigation; prevents message loss
Q82: Exactly-once semantics: idempotent consumers + transactional producers + deduplication
Q83: Bloom filter: space-efficient probabilistic set membership test (false positives OK, no false negatives)
Q84: Consistent hashing: minimal key redistribution when adding/removing nodes in a distributed cache
Q85: Token bucket vs leaky bucket: token bucket allows burst; leaky bucket enforces constant rate
Q86: HyperLogLog: approximate cardinality counting using minimal memory (Redis PFADD/PFCOUNT)
Q87: Two-phase locking (2PL): acquire all locks before releasing any; prevents deadlocks with ordering
Q88: Write-ahead log (WAL): DB writes changes to log first; enables crash recovery and replication
Q89: LSM tree: Log-Structured Merge tree; write-optimized storage (Cassandra, RocksDB, HBase)
Q90: B+ tree: read-optimized storage; all data in leaves; index in internal nodes (PostgreSQL, MySQL)
Q91: Time-series DB: InfluxDB, TimescaleDB, Prometheus; optimized for time-ordered append-heavy data
Q92: Vector clocks: track causality in distributed systems; determine happens-before relationships
Q93: Gossip protocol: each node shares state with random neighbors; eventual propagation O(log N)
Q94: Raft consensus: leader election + log replication; simpler than Paxos (etcd, CockroachDB)
Q95: Two-generals problem: impossible to achieve guaranteed consensus over unreliable network
Q96: CRDT (Conflict-free Replicated Data Type): data structure with automatic conflict resolution
Q97: Snapshot isolation: transaction sees DB snapshot at start; avoids read-write conflicts
Q98: Connection pooling importance: DB connections are expensive; pool reuses connections (HikariCP)
Q99: Thundering herd: many clients wake simultaneously and overload server (cache stampede prevention)
Q100: System design interview tip: communicate trade-offs clearly; "it depends" is a valid answer with justification
```

---

*Master system design = architect solutions that serve millions! 🏗️*
