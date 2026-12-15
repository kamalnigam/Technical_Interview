# Java Backend Interview Preparation

Practice explaining how Java applications behave under load, how databases handle concurrent updates, and how distributed systems recover from failures. The guides pair interview questions with worked answers, diagrams, and design examples.

[Core Java](#core-java) · [Databases](#databases-and-persistence) · [PostgreSQL](#postgresql) · [Messaging](#messaging-and-event-driven-systems) · [System design](#system-design-and-architecture) · [Microservices](#microservices-design-patterns) · [AWS](#aws)

## [Principal architect system design handbook](system-design/README.md)

Follow one retailer through a flash sale. Each interview lab pairs an architecture decision with a failure scenario and runnable exercises.

| Interview scenario | First discussion | Follow-up |
| --- | --- | --- |
| Two buyers compete for the last unit | [Scalability](system-design/01-core-concepts/README.md) | [Database selection](system-design/04-database-fundamentals/README.md) |
| The writer fails for 45 seconds | [Availability](system-design/01-core-concepts/availability.md) | [ACID transactions](system-design/04-database-fundamentals/acid.md) |
| Confirmed orders go missing | [Reliability](system-design/01-core-concepts/reliability.md) | [Single points of failure](system-design/01-core-concepts/spof.md) |
| A richer product card slows browsing | [Latency and throughput](system-design/01-core-concepts/latency.md) | [Consistent hashing](system-design/01-core-concepts/consistent-hashing.md) |
| Two regions lose contact | [CAP and PACELC](system-design/01-core-concepts/cap-pacelc.md) | [Failover](system-design/01-core-concepts/failover.md) |
| A slow widget blocks checkout | [Fault tolerance](system-design/01-core-concepts/fault-tolerance.md) | [OSI model](system-design/02-networking-fundamentals/README.md) |
| A zone fails during deployment | [IP addressing and NAT](system-design/02-networking-fundamentals/ip-addressing.md) | [DNS cutover](system-design/02-networking-fundamentals/dns.md) |
| A buyer gets a 504 after checkout | [Forward and reverse proxies](system-design/02-networking-fundamentals/proxies.md) | [HTTP and TLS](system-design/02-networking-fundamentals/http-tls.md) |
| A courier map freezes and backend queues diverge | [TCP versus UDP](system-design/02-networking-fundamentals/tcp-udp.md) | [Load balancing](system-design/02-networking-fundamentals/load-balancing.md) |
| A courier retries proof of delivery after losing the reply | [Checksums and integrity](system-design/02-networking-fundamentals/checksums.md) | [API fundamentals](system-design/03-api-fundamentals/README.md) |
| Status polling surges and delivery dashboards slow down | [API gateway](system-design/03-api-fundamentals/api-gateway.md) | [REST vs GraphQL](system-design/03-api-fundamentals/rest-graphql.md) |
| A dashboard disconnects and the warehouse receives a duplicate event | [WebSockets](system-design/03-api-fundamentals/websockets.md) | [Webhooks](system-design/03-api-fundamentals/webhooks.md) |
| A payment reply disappears and retries consume the partner quota | [Idempotency](system-design/03-api-fundamentals/idempotency.md) | [Rate limiting](system-design/03-api-fundamentals/rate-limiting.md) |
| A buyer and an agent submit conflicting returns | [API design](system-design/03-api-fundamentals/api-design.md) | [SQL vs NoSQL](system-design/04-database-fundamentals/sql-vs-nosql.md) |
| A slow support dashboard competes with checkout | [Database scaling](system-design/04-database-fundamentals/scaling.md) | [Database indexes](system-design/04-database-fundamentals/indexes.md) |
| Retire old history and move a busy merchant safely | [Database partitioning](system-design/04-database-fundamentals/partitioning.md) | [Database sharding](system-design/04-database-fundamentals/sharding.md) |
| A confirmed return disappears after a retry | [Database replication](system-design/04-database-fundamentals/replication.md) | [Bloom filters](system-design/04-database-fundamentals/bloom-filters.md) |
| A cached draft reappears after approval | [Caching 101](system-design/05-caching-fundamentals/README.md) | [Caching strategies](system-design/05-caching-fundamentals/strategies.md) |
| A report displaces hot orders before a cache node fails | [Cache eviction policies](system-design/05-caching-fundamentals/eviction.md) | [Distributed caching](system-design/05-caching-fundamentals/distributed.md) |
| A policy changes worldwide while a subscriber restarts | [CDN design](system-design/05-caching-fundamentals/cdn.md) | [Pub/Sub](system-design/06-asynchronous-communication/README.md) |
| Refunds back up and publisher confirmations exceed settlements | [Message queues](system-design/06-asynchronous-communication/queues.md) | [Message brokers](system-design/06-asynchronous-communication/brokers.md) |
| A dashboard rebuild stalls and the old worker returns | [Change data capture](system-design/06-asynchronous-communication/cdc.md) | [Heartbeats](system-design/07-distributed-systems-and-microservices/README.md) |
| Retired workers still receive traffic during a network split | [Service discovery](system-design/07-distributed-systems-and-microservices/discovery.md) | [Consensus algorithms](system-design/07-distributed-systems-and-microservices/consensus.md) |
| A refund lease expires while half the fleet loses connectivity | [Distributed locking](system-design/07-distributed-systems-and-microservices/locking.md) | [Gossip protocol](system-design/07-distributed-systems-and-microservices/gossip.md) |
| Refund calls stall and a region fails during settlement | [Circuit breaker](system-design/07-distributed-systems-and-microservices/circuit-breaker.md) | [Disaster recovery](system-design/07-distributed-systems-and-microservices/disaster-recovery.md) |
| A client retries after a successful commit and a lost response | [Distributed tracing](system-design/07-distributed-systems-and-microservices/tracing.md) | [Client-server architecture](system-design/08-architectural-patterns/README.md) |
| Refund dispatch needs independent releases and bounded scaling | [Microservices architecture](system-design/08-architectural-patterns/microservices.md) | [Serverless architecture](system-design/08-architectural-patterns/serverless.md) |
| Prove a replay or file distribution is complete | [Event-driven architecture](system-design/08-architectural-patterns/event-driven.md) | [Peer-to-peer architecture](system-design/08-architectural-patterns/peer-to-peer.md) |
| Defend a fleet purchase after a zone failure | [Fifteen architecture decisions](system-design/09-system-design-trade-offs/README.md) | [Vertical vs horizontal scaling](system-design/09-system-design-trade-offs/scaling.md) |
| Workers wait on I/O while buyers wait for status updates | [Concurrency vs parallelism](system-design/09-system-design-trade-offs/concurrency.md) | [Long polling vs WebSockets](system-design/09-system-design-trade-offs/transports.md) |
| Yesterday’s refund changes after a late correction and a restart | [Batch vs stream processing](system-design/09-system-design-trade-offs/processing.md) | [Stateful vs stateless design](system-design/09-system-design-trade-offs/state.md) |
| A settled refund appears to move backward | [Strong vs eventual consistency](system-design/09-system-design-trade-offs/consistency.md) | [Read-through vs write-through cache](system-design/09-system-design-trade-offs/cache-policies.md) |
| A merchant falls behind and retries through a second interface | [Push vs pull architecture](system-design/09-system-design-trade-offs/push-pull.md) | [REST vs RPC](system-design/09-system-design-trade-offs/rest-rpc.md) |
| A fast refund acknowledgment hides a slow ledger | [Synchronous vs asynchronous communication](system-design/09-system-design-trade-offs/communication.md) | [Latency vs throughput](system-design/09-system-design-trade-offs/throughput.md) |

[Practice system design problems](system-design/11-interview-problems/README.md) · [URL shortener](system-design/11-interview-problems/short-links.md) · [Search autocomplete](system-design/11-interview-problems/autocomplete.md) · [Load balancer](system-design/11-interview-problems/load-balancer.md) · [CDN](system-design/11-interview-problems/cdn.md) · [Parking garage](system-design/11-interview-problems/parking-garage.md) · [Vending machine](system-design/11-interview-problems/vending-machine.md) · [Key-value store](system-design/11-interview-problems/key-value-store.md) · [Distributed cache](system-design/11-interview-problems/distributed-cache.md) · [Authentication](system-design/11-interview-problems/authentication.md) · [UPI-style transfers](system-design/11-interview-problems/upi-transfers.md) · [WhatsApp-style chat](system-design/11-interview-problems/whatsapp-chat.md) · [Spotify-style audio](system-design/11-interview-problems/spotify-audio.md) · [Instagram-style photos](system-design/11-interview-problems/instagram-photos.md) · [Notifications](system-design/11-interview-problems/notifications.md) · [Job scheduler](system-design/11-interview-problems/job-scheduler.md) · [Tinder-style matching](system-design/11-interview-problems/tinder-matching.md)

[Try the 45-minute mock interview](system-design/10-interview-framework/practice.md) · [Review the worked answer](system-design/10-interview-framework/README.md) · [Score your answer](system-design/10-interview-framework/scorecard.md)

[Explore the 15-section roadmap](system-design/ROADMAP.md) · [Run the SQL exercise](system-design/04-database-fundamentals/reservation.sql)

## Choose a practice question

Try answering aloud before opening the guides. State your assumptions, explain one trade-off, and name a metric you would check in production.

| Interview round | Practice question | Suggested reading |
| --- | --- | --- |
| Java | A request queue keeps growing. When would adding threads make things worse? | [Concurrency](Java-Concurrency.md) → [JVM memory](Java-Memory.md) |
| Databases | How can a long-running read slow down a PostgreSQL database even when it doesn’t block writes? | [MVCC](postgresql/001-mvcc.md) → [Database performance](DatabasePerformance.md) |
| System design | A payment succeeds, but the order service times out. How would you prevent a second charge on retry? | [Sagas](microservices/07-Saga.md) → [Kafka](Kafka.md) |
| Cloud architecture | How can an application in a private subnet read from S3 without storing access keys? | [AWS networking](AWSNetworking.md) → [IAM](AWS%20IAM.md) |

## Core Java

| Guide | Topics |
| --- | --- |
| [Java 8 features](Java8Features.md) | Lambda expressions, functional interfaces, streams, and Optional |
| [Streams and lambdas](Java_Streams_Lambda.md) | Stream pipelines, filtering, mapping, and reduction |
| [Generics](Java-Generics.md) | Type parameters, bounds, wildcards, and type erasure |
| [Collections](JavaCollections.md) | Lists, sets, maps, and how to choose a collection |
| [Concurrency and threading](Java-Concurrency.md) | Thread lifecycles, synchronization, locks, and executors |
| [JVM memory and garbage collection](Java-Memory.md) | Heap and stack memory, the Java Memory Model, and garbage collectors |
| [Java I/O and NIO](Java_IO_NIO.md) | File operations, streams, buffers, and channels |

## Databases and persistence

| Guide | Topics |
| --- | --- |
| [SQL and JPA for Java developers](JavaSQL.md) | SQL joins, JDBC, entity mapping, and transactions |
| [MySQL](MySQL%20.md) | Server architecture, indexes, and transactions |
| [Advanced MySQL](MySQLExpert%20.md) | InnoDB internals, replication, high availability, and data migration |
| [PostgreSQL](PostgreSQL.md) | Multiversion concurrency control (MVCC) and write-ahead logging (WAL) |
| [Advanced PostgreSQL](PostgreSQLExpert.md) | Stored procedures, change data capture, query optimization, and partitioning |
| [NoSQL](NoSQL.md) | MongoDB, Redis, Cassandra, Elasticsearch, and DynamoDB |
| [MongoDB](MongoDB.md) | Document modeling, aggregation, replication, and sharding |
| [Database performance](DatabasePerformance.md) | Latency, throughput, and query optimization across SQL and NoSQL databases |

### PostgreSQL

| Study guide | Coverage |
| --- | --- |
| [Expert Q&A](postgresql/01_PostgreSQL_QA.md) | Original set of 100 questions |
| [Additional expert Q&A](postgresql/01_PostgreSQL_QA_200.md) | 200 additional questions |
| [Principal architect Q&A](postgresql/01_PostgreSQL_QA_Principal_Architect.md) | Architecture-focused answers to the original 100 questions, using PostgreSQL 18 |
| [PostgreSQL study notes](postgresql/PostgresAllinOne.md) | Extended explanations, including MVCC |

#### Expanded answers

- [How does PostgreSQL implement MVCC?](postgresql/001-mvcc.md)
- [How does write-ahead logging support recovery?](postgresql/002-wal.md)
- [What does `shared_buffers` control?](postgresql/003-shared-buffers.md)

[Browse the PostgreSQL question index](postgresql/README.md)

## Messaging and event-driven systems

- [Apache Kafka](Kafka.md) covers brokers, partitions, offsets, and consumer groups.
- [RabbitMQ](RabbitMQ.md) explains exchanges, queues, routing, and message acknowledgments.
- [Messaging in Java](Java_Kafka.md) connects Spring Kafka, RabbitMQ, and JMS to event-driven application design.

## System design and architecture

- [Java system design](Java_System_desing.md) walks through interview strategy, common design problems, and production considerations.
- [Software architecture](Software_Architecture.md) explores architectural trade-offs, design patterns, and antipatterns.

### Microservices design patterns

Browse the [19 chapters](microservices/README.md) individually or read the [complete handbook](microservices/Complete-Handbook.md). Each link below opens the first chapter in that group.

| Study guide | Coverage |
| --- | --- |
| [Core patterns (01–10)](microservices/01-API-Gateway.md) | API gateways, data ownership, resilience, discovery, event sourcing, CQRS, sagas, migration and sidecars |
| [Deployment (11–15)](microservices/11-Multiple-Service-Instances-per-Host.md) | Shared and dedicated hosts, containers, serverless deployment and blue-green releases |
| [Scaling (16–18)](microservices/16-Horizontal-Scaling.md) | Horizontal, vertical and automatic scaling |
| [Service mesh (19)](microservices/19-Service-Mesh.md) | Traffic routing, mutual TLS, observability and operational trade-offs |

## AWS

- [AWS services](AWSServices.md) covers compute, storage, serverless functions, databases, containers, and messaging.
- [AWS networking](AWSNetworking.md) focuses on VPCs, subnets, routing, and network security.
- [Identity and Access Management (IAM)](AWS%20IAM.md) explains users, roles, policies, and permissions.

[Back to top](#java-backend-interview-preparation)
