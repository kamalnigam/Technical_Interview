# Java Backend Interview Preparation

Practice explaining how Java applications behave under load, how databases handle concurrent updates, and how distributed systems recover from failures. The guides pair interview questions with worked answers, diagrams, and design examples.

[Core Java](#core-java) · [Databases](#databases-and-persistence) · [PostgreSQL](#postgresql) · [Messaging](#messaging-and-event-driven-systems) · [System design](#system-design-and-architecture) · [Microservices](#microservices-design-patterns) · [AWS](#aws)

## [Principal architect system design handbook](system-design/README.md)

A flash sale puts 180 reservation attempts per second on a stock record that can handle 125. Would you approve the launch? Work through [the capacity model](system-design/01-core-concepts/README.md), then [defend the database choice](system-design/04-database-fundamentals/README.md) when two buyers compete for the last unit.

Next, the checkout writer fails for 45 seconds. [Calculate the availability impact](system-design/01-core-concepts/availability.md) and [recover an uncertain commit](system-design/04-database-fundamentals/acid.md) without reserving stock twice.

After recovery, [reconcile missing and duplicate allocations](system-design/01-core-concepts/reliability.md) and [find shared dependencies across three zones](system-design/01-core-concepts/spof.md).

A larger product card slows down browsing. [Find the bottleneck](system-design/01-core-concepts/latency.md), then [review a cache expansion](system-design/01-core-concepts/consistent-hashing.md) before it overloads the database.

Two regions lose contact with one unit left. [Decide which sales can proceed](system-design/01-core-concepts/cap-pacelc.md) and [choose a safe replacement writer](system-design/01-core-concepts/failover.md).

A slow recommendation widget blocks checkout. [Protect the reservation path](system-design/01-core-concepts/fault-tolerance.md) and [trace the missing 480 ms](system-design/02-networking-fundamentals/README.md) across the client and gateway.

A zone fails during deployment. [Size the surviving subnets and NAT gateways](system-design/02-networking-fundamentals/ip-addressing.md), then [trace traffic that stays in the old region after a DNS change](system-design/02-networking-fundamentals/dns.md).

[Explore the 17-section roadmap](system-design/ROADMAP.md) · [Run the SQL exercise](system-design/04-database-fundamentals/reservation.sql)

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
