# Java Backend & System Design Interviews

Prepare for senior engineering and principal architect interviews with worked answers, architecture diagrams and hands-on exercises. Practice sizing a system, explaining a trade-off and defending your design when a dependency fails.

**[System design handbook](system-design/README.md)** · **[Interview problems](system-design/11-interview-problems/README.md)** · **[PostgreSQL](postgresql/README.md)** · **[Microservices](microservices/README.md)** · **[Roadmap](system-design/ROADMAP.md)**

## Choose your interview round

| Round | Start with a question | Follow the discussion |
| --- | --- | --- |
| Java backend | When would more threads make a growing queue worse? | [Concurrency](Java-Concurrency.md) → [JVM memory](Java-Memory.md) |
| Database internals | Why can a long read delay cleanup without blocking writes? | [MVCC](postgresql/001-mvcc.md) → [VACUUM](postgresql/006-vacuum.md) |
| Distributed systems | A payment succeeds and the caller times out. What can it retry? | [Idempotency](system-design/03-api-fundamentals/idempotency.md) → [UPI-style transfers](system-design/11-interview-problems/upi-transfers.md) |
| Architecture | A paused worker returns after another takes over. Who can publish? | [Distributed locking](system-design/07-distributed-systems-and-microservices/locking.md) → [Job scheduler](system-design/11-interview-problems/job-scheduler.md) |
| Cloud infrastructure | How can a private workload read S3 without embedded access keys? | [VPC networking](AWSNetworking.md) → [IAM](AWS%20IAM.md) |

## Principal architect handbook

The [system design roadmap](system-design/ROADMAP.md) has **95 of 133 entries published**. All 68 technical topics and the interview framework are available, along with 26 of 45 worked design problems.

| Practice mode | What to open |
| --- | --- |
| Study a concept | [Nine technical sections](system-design/README.md#technical-sections) covering capacity, protocols, data, reliability and architecture |
| Run a 45-minute mock | [Candidate brief](system-design/10-interview-framework/practice.md) → [Worked answer](system-design/10-interview-framework/README.md) → [Scorecard](system-design/10-interview-framework/scorecard.md) |
| Rehearse a failure | [All design problems](system-design/11-interview-problems/README.md) · [Chat synchronization](system-design/11-interview-problems/whatsapp-chat.md) · [Notification retries](system-design/11-interview-problems/notifications.md) · [Concurrent matching](system-design/11-interview-problems/tinder-matching.md) |
| Test a decision | [Python capacity model](system-design/01-core-concepts/capacity.py) · [SQL reservation lab](system-design/04-database-fundamentals/reservation.sql) · [Scheduler recovery](system-design/11-interview-problems/scheduler_lab.py) |

### Try a failure scenario

From the repository root, run these exercises with Python 3.9 or later. Both use the standard library.

```bash
python3 system-design/11-interview-problems/scheduler_lab.py
python3 system-design/11-interview-problems/matching_lab.py
```

Before running them, predict whether the first worker to finish can publish and whether two simultaneous likes always create a match. Compare your reasoning with the [scheduler](system-design/11-interview-problems/job-scheduler.md) and [matching](system-design/11-interview-problems/tinder-matching.md) walkthroughs.

## Backend reference

[Java](#core-java) · [Databases](#databases-and-persistence) · [PostgreSQL](#postgresql) · [Messaging](#messaging-and-event-driven-systems) · [Architecture](#system-design-and-architecture) · [Microservices](#microservices-design-patterns) · [AWS](#aws)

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

The [PostgreSQL index](postgresql/README.md) links each of the first 100 questions to its principal architect answer and organizes seven standalone guides on database internals.

- [100 core questions](postgresql/01_PostgreSQL_QA.md) · [Architect answers for PostgreSQL 18](postgresql/01_PostgreSQL_QA_Principal_Architect.md)
- [200 additional questions](postgresql/01_PostgreSQL_QA_200.md) · [Extended study notes](postgresql/PostgresAllinOne.md)
- [Process architecture](postgresql/000-process-architecture.md) → [Shared buffers](postgresql/003-shared-buffers.md) → [Write-ahead logging](postgresql/002-wal.md)

## Messaging and event-driven systems

- [Apache Kafka](Kafka.md) covers brokers, partitions, offsets, and consumer groups.
- [RabbitMQ](RabbitMQ.md) explains exchanges, queues, routing, and message acknowledgments.
- [Messaging in Java](Java_Kafka.md) connects Spring Kafka, RabbitMQ, and JMS to event-driven application design.

## System design and architecture

- [Java system design](Java_System_desing.md) walks through interview strategy, common design problems, and production considerations.
- [Software architecture](Software_Architecture.md) explores architectural trade-offs, design patterns, and antipatterns.

### Microservices design patterns

Explore [19 pattern guides](microservices/README.md) or read the [complete handbook](microservices/Complete-Handbook.md). Start with [sagas](microservices/07-Saga.md) for cross-service transactions, [blue-green deployment](microservices/15-Blue-Green-Deployment.md) for safe releases or [service mesh](microservices/19-Service-Mesh.md) for traffic management.

## AWS

- [AWS services](AWSServices.md) covers compute, storage, serverless functions, databases, containers, and messaging.
- [AWS networking](AWSNetworking.md) focuses on VPCs, subnets, routing, and network security.
- [Identity and Access Management (IAM)](AWS%20IAM.md) explains users, roles, policies, and permissions.

[Back to interview rounds](#choose-your-interview-round) · [System design roadmap](system-design/ROADMAP.md)
