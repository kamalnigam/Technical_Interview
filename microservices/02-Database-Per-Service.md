# 02. Database per Service Pattern

[Back to index](README.md) | [Previous](01-API-Gateway.md) | [Next](03-Circuit-Breaker.md)

## 1. Definition and problem

Each microservice owns and manages its persistent data. Other services do not access its tables directly; they use well-defined APIs or events. Independent data ownership does not necessarily mean an independent physical server.

```mermaid
flowchart TD
    O[Order Service] --> D[(Shared database)]
    P[Payment Service] --> D
    I[Inventory Service] --> D
    C[Customer Service] --> D
```

A shared database enables cross-service joins but creates schema coupling, deployment coordination, resource contention, excessive permissions and a distributed monolith at the data layer.

```sql
SELECT o.id, c.name, p.status, i.available_quantity
FROM orders o
JOIN customers c ON o.customer_id = c.id
JOIN payments p ON o.id = p.order_id
JOIN inventory i ON o.product_id = i.product_id;
```

With exclusive ownership:

```mermaid
flowchart TD
    G[API Gateway] --> O[Order Service]
    G --> P[Payment Service]
    G --> I[Inventory Service]
    G --> C[Customer Service]
    O --> OD[(Order DB)]
    P --> PD[(Payment DB)]
    I --> ID[(Inventory DB)]
    C --> CD[(Customer DB)]
    O -. API or events .-> P
    O -. API or events .-> C
```

## 2. Four implementation approaches

```mermaid
flowchart TB
    subgraph A[Private tables per service]
      A1[Order] --> AT[orders and order_items]
      A2[Payment] --> AP[payments and refunds]
      AT --- AD[(Same database and schema)]
      AP --- AD
    end
    subgraph B[Schema per service]
      B1[Order] --> BS[order_schema]
      B2[Payment] --> BP[payment_schema]
      BS --- BD[(Same database)]
      BP --- BD
    end
    subgraph C[Logical database per service]
      C1[Order] --> CO[(order_db)]
      C2[Payment] --> CP[(payment_db)]
      CO --- CS[Same PostgreSQL instance]
      CP --- CS
    end
    subgraph D[Instance per service]
      D1[Order] --> DO[(Dedicated instance)]
      D2[Payment] --> DP[(Dedicated instance)]
    end
```

| Parameter | Tables | Schemas | Logical DBs | Dedicated instances |
|---|---|---|---|---|
| Cost | Very low | Low | Low-medium | High |
| Logical isolation | Low | Medium | High | High |
| Resource/failure isolation | Low | Low | Low | Higher |
| Independent infrastructure scaling | No | No | Limited | Yes |
| Different engines | No | No | No on same engine | Yes |

Evaluate security, workload, cost, recovery and noisy-neighbor constraints. A service may own multiple databases, and replicas of the same service share the logical owned database.

## 3. Spring Boot and PostgreSQL implementation

```sql
CREATE ROLE order_user LOGIN;
CREATE ROLE payment_user LOGIN;
CREATE DATABASE order_db OWNER order_user;
CREATE DATABASE payment_db OWNER payment_user;
REVOKE CONNECT ON DATABASE order_db FROM PUBLIC;
REVOKE CONNECT ON DATABASE payment_db FROM PUBLIC;
GRANT CONNECT ON DATABASE order_db TO order_user;
GRANT CONNECT ON DATABASE payment_db TO payment_user;
```

Set credentials securely. Production should separate owner, migration and runtime roles with least privilege; ensure other grants do not undermine isolation.

Order Service `application.yml`:

```yaml
spring:
  datasource:
    url: jdbc:postgresql://postgres:5432/order_db
    username: order_user
    password: ${ORDER_DB_PASSWORD}
  jpa:
    hibernate:
      ddl-auto: validate
  flyway:
    enabled: true
```

Payment Service uses `payment_db`, `payment_user` and `${PAYMENT_DB_PASSWORD}` with independent migrations.

```java
@Entity
@Table(name = "orders")
public class Order {
    @Id private UUID id;
    private UUID customerId;
    private BigDecimal amount;
    @Enumerated(EnumType.STRING)
    private OrderStatus status;
}

@Entity
@Table(name = "payments")
public class Payment {
    @Id private UUID id;
    private UUID orderId;
    private BigDecimal amount;
    @Enumerated(EnumType.STRING)
    private PaymentStatus status;
}
```

Do not create a cross-service JPA `@ManyToOne` or foreign key. Store the logical ID and validate relevant invariants through the owning service or authorized events. Normal foreign keys within one service remain appropriate.

## 4. Cross-service queries: API Composition

```mermaid
flowchart TD
    C[Client] --> A[Order Aggregator]
    A --> O[Order Service: amount]
    A --> U[Customer Service: name]
    A --> P[Payment Service: status]
    A --> S[Shipping Service: delivery]
```

```java
public OrderDetails getOrderDetails(UUID orderId) {
    OrderResponse order = orderClient.getOrder(orderId);
    var customer = CompletableFuture.supplyAsync(
        () -> customerClient.getCustomer(order.customerId()), executor);
    var payment = CompletableFuture.supplyAsync(
        () -> paymentClient.getPayment(orderId), executor);
    var shipping = CompletableFuture.supplyAsync(
        () -> shippingClient.getShipping(orderId), executor);
    CompletableFuture.allOf(customer, payment, shipping).join();
    return new OrderDetails(order, customer.join(), payment.join(), shipping.join());
}
```

Worked example: Order 50 ms, Customer 100 ms, Payment 150 ms, Shipping 200 ms. Sequential = 500 ms. Order first then concurrent remaining calls = 50 + max(100,150,200) = 250 ms (50% reduction, ignoring overhead). Use bounded executors, end-to-end deadlines, circuit breakers, and explicit partial-response policy. Independent current responses do not guarantee a common global snapshot.

## 5. Cross-service queries: Event-driven materialized view

```mermaid
flowchart TD
    O[Order Service] --> K[Kafka]
    C[Customer Service] --> K
    P[Payment Service] --> K
    S[Shipping Service] --> K
    K --> PR[Projection Service]
    PR --> DB[(order_summary)]
    Q[Query API] --> DB
```

```sql
CREATE TABLE order_summary (
    order_id UUID PRIMARY KEY,
    customer_name VARCHAR(200),
    amount NUMERIC(15,2),
    payment_status VARCHAR(30),
    delivery_status VARCHAR(30),
    updated_at TIMESTAMPTZ
);
```

| Parameter | API composition | Materialized view |
|---|---|---|
| Read latency | Depends on dependencies | Usually low |
| Freshness | Individual current responses | Eventually consistent |
| Data duplication | Minimal | Yes |
| Complexity | Lower | Higher |
| Dashboards/reporting | Limited | Good fit |

Use composition for simple low-volume access; projections or a warehouse for complex high-volume reads. Protect copied data and reconcile projection lag.

## 6. Distributed transactions: Saga

```mermaid
flowchart TD
    A[Create order PENDING] --> B[Reserve inventory]
    B --> C{Charge payment}
    C -->|Success| D[Confirm order]
    C -->|Definitive failure| E[Release reservation]
    E --> F[Cancel order]
```

A Spring `@Transactional` cannot undo remote committed transactions. Compensations are new business operations, not global database rollbacks. See Chapter 07 for complete Saga discussion.

## 7. Transactional Outbox

Direct DB write + Kafka send has a dual-write failure window. DB may commit without publication; Kafka may receive a record for a failed transaction.

```mermaid
flowchart TD
    A[Order Service] --> T[Local transaction]
    T --> O[(orders)]
    T --> X[(outbox_events)]
    X --> C[Debezium CDC or relay]
    C --> K[Kafka]
    K --> R[Idempotent consumer]
```

```java
@Transactional
public UUID createOrder(CreateOrderRequest request) {
    Order order = Order.create(request);
    orderRepository.save(order);
    outboxRepository.save(new OutboxEvent(
        UUID.randomUUID(), order.getId(), "OrderCreated", serialize(order)));
    return order.getId();
}
```

Business row and event intent commit atomically. A relay may deliver duplicates, so consumers must be idempotent. Retain enough outbox/CDC history to recover after outages.

## 8. Enterprise data-security example

| Service | Owned data | Illustrative storage |
|---|---|---|
| Tokenization | Token mappings | PostgreSQL |
| Key Management | Key metadata and policies | PostgreSQL/HSM boundary |
| Batch Transformation | Job metadata | PostgreSQL |
| Audit | Audit records | Durable storage and search index |
| Policy | Protection policies | PostgreSQL |
| Analytics | Usage aggregates | ClickHouse |

```mermaid
flowchart LR
    T[Tokenization] -->|Authorized API or key handle| K[Key Management]
    T --> TD[(Token DB)]
    K --> KD[(Key metadata DB)]
    K --> H[HSM]
```

Do not permit Tokenization Service to query Key Management tables. Key material can remain inside a protected cryptographic boundary. Separate ownership helps least privilege, auditing and blast-radius reduction. This is illustrative.

## 9. Decisions, capacity and migration

Polyglot persistence: PostgreSQL for transactional work, Redis for cache, OpenSearch for text search, DynamoDB for distributed key/value workloads, MongoDB for documents, ClickHouse for analytics. Standardize on a limited set unless requirements justify operational diversity.

Connection calculation: 20 services × 5 pods × 10 connections per pod = **1,000 potential connections**. If on one server, consider PgBouncer, right-sized HikariCP pools, DB capacity and HPA limits. Use bounded pools and measure connection acquisition latency.

Incremental migration: identify bounded contexts; assign every table an owner; replace cross-domain SQL with APIs/events; introduce private credentials/schemas; migrate data and synchronize with CDC as needed; validate consistency and switch consumers; remove obsolete permissions. Avoid a big-bang split.

| Benefits | Costs |
|---|---|
| Independent schema evolution | Cross-service JOIN complexity |
| Loose coupling and deployment autonomy | Distributed transactions |
| Flexible storage and security | Duplicated data and eventual consistency |
| Potential resource isolation | Backup and recovery coordination |

Monitor DB connections, P95/P99 query latency, deadlocks, replication lag, outbox age, Kafka lag, projection freshness, compensation failures and restore tests. RTO/RPO and cross-service reconciliation matter when restoring individual databases.

Prefer a modular monolith where boundaries are unclear, cross-module atomic transactions dominate, or distributed operations cannot be supported reliably.

## 10. Interview Q&A

**Q1. Separate physical DB mandatory?** No. Data ownership and access isolation are the essential constraints.

**Q2. Can services share PostgreSQL?** Yes, with private schemas/databases and enforced permissions. Resource and failure domains remain shared.

**Q3. Can one service own multiple DBs?** Yes. Storage follows access patterns and ownership.

**Q4. Can replicas share DB?** Yes, replicas of one logical service are not separate ownership boundaries.

**Q5. How to handle distributed transactions?** Saga when compensations and intermediate state are acceptable; 2PC only if compatible participants and strict atomicity justify it.

**Q6. How to generate reports?** API composition, materialized projections, CDC pipelines or analytical warehouses.

**Q7. Is eventual consistency mandatory everywhere?** No; local ACID transactions still work. Cross-service coordination often introduces asynchronous consistency.

**Q8. Can services copy other service data?** Yes, via authorized APIs/events, while preserving the source service as authoritative.

**Interview answer:** I distinguish logical data isolation from physical isolation, select boundaries based on business ownership and NFRs, and handle cross-service reads, consistency and event publication explicitly using composition, projections, Saga, Outbox and idempotency.

## References

- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Chris Richardson: Database per Service](https://microservices.io/patterns/data/database-per-service.html)
- [AWS: Database-per-service](https://docs.aws.amazon.com/prescriptive-guidance/latest/modernization-data-persistence/database-per-service.html)
