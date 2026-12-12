# Technical Interview Preparation

A collection of interview questions and answers for Java backend roles. Use the topic index to review a concept, practice explaining a trade-off, or prepare for a system design interview.

## Table of contents

- [Core Java](#core-java)
- [Databases and persistence](#databases-and-persistence)
  - [PostgreSQL](#postgresql)
- [Messaging and event-driven systems](#messaging-and-event-driven-systems)
- [System design and architecture](#system-design-and-architecture)
  - [Microservices design patterns](#microservices-design-patterns)
- [AWS](#aws)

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
| [Advanced MySQL](MySQLExpert%20.md) | InnoDB internals, including the change buffer |
| [PostgreSQL](PostgreSQL.md) | Multiversion concurrency control (MVCC) and write-ahead logging (WAL) |
| [Advanced PostgreSQL](PostgreSQLExpert.md) | Advanced data types and database internals. The [second copy](PostgreSQL_Ad.md) contains the same questions. |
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

#### Individual questions

- [1 — What is MVCC in PostgreSQL?](postgresql/001-mvcc.md)
- [2 — Explain WAL in PostgreSQL](postgresql/002-wal.md)
- [3 — What is shared_buffers in PostgreSQL?](postgresql/003-shared-buffers.md)

[Full PostgreSQL question index](postgresql/README.md)

## Messaging and event-driven systems

- [Apache Kafka](Kafka.md) covers brokers, partitions, offsets, and consumer groups.
- [RabbitMQ](RabbitMQ.md) explains exchanges, queues, routing, and message acknowledgments.
- [Messaging in Java](Java_Kafka.md) connects Spring Kafka, RabbitMQ, and JMS to event-driven application design.

## System design and architecture

- [Java system design](Java_System_desing.md) walks through interview strategy, common design problems, and production considerations.
- [Software architecture](Software_Architecture.md) explores architectural trade-offs, design patterns, and antipatterns.

### Microservices design patterns

[Chapter index](microservices/README.md) · [Complete handbook](microservices/Complete-Handbook.md)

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

[Back to table of contents](#table-of-contents)
