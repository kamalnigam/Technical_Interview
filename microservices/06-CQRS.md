# 06. CQRS — Command Query Responsibility Segregation

[Back to index](README.md) | [Previous](05-Event-Sourcing.md) | [Next](07-Saga.md)

## 1. Definition and problem

CQRS separates the model responsible for changing business state (commands) from the model responsible for reading it (queries). Commands enforce invariants; queries optimize retrieval. CQRS does not require separate services, separate databases, Kafka or Event Sourcing.

Consider an order system: 100 creates/sec + 100 updates/sec = 200 writes/sec; 3,000 searches + 5,000 detail queries + 1,800 dashboard requests = 9,800 reads/sec. Reads are 98% of traffic. A shared normalized model may require expensive joins, indexes and aggregation that compete with writes for I/O, CPU and connections.

```mermaid
flowchart LR
    C[Client] --> S[CRUD Order Service]
    S --> M[Shared entity model]
    M --> D[(PostgreSQL reads and writes)]
```

## 2. Three implementation levels

```mermaid
flowchart TD
    subgraph L1[Level 1: separate models same tables]
      C1[Command handler and JPA] --> DB1[(Shared tables)]
      Q1[Query handler and SQL DTO] --> DB1
    end
    subgraph L2[Level 2: separate tables same DB]
      C2[Command handler] --> W2[(Write tables)]
      W2 -->|Transactional or async projection| R2[(Read tables)]
      Q2[Query handler] --> R2
    end
    subgraph L3[Level 3: independent stores]
      C3[Command service] --> W3[(PostgreSQL)]
      W3 --> K[CDC or event broker]
      K --> P[Projection]
      P --> R3[(OpenSearch)]
      Q3[Query service] --> R3
    end
```

| Aspect | Level 1 | Level 2 | Level 3 |
|---|---|---|---|
| Distinct conceptual models | Yes | Yes | Yes |
| Separate tables | No | Yes | Yes |
| Separate physical stores | No | No | Optional/yes |
| Data duplication | Not required | Yes | Yes |
| Eventual consistency | Not required | Optional | Common |
| Infrastructure complexity | Low | Medium | High |

Prefer the simplest adequate level. Read replicas may solve capacity problems without CQRS; materialized views may be enough for query shape optimization. CQRS is a conceptual separation, not just database read/write splitting.

## 3. Command and query models

Write model: business behavior and normalized domain relationships. Query model: DTOs and denormalized representations that answer specific client needs. Use business commands such as CancelOrder, ConfirmPayment, ReserveInventory, RevokeKey rather than arbitrary field updates.

```java
@Entity
public class Order {
    @Id private UUID id;
    private UUID customerId;
    private OrderStatus status;
    private BigDecimal totalAmount;
    @Version private Long version;

    public void cancel() {
        if (status == OrderStatus.SHIPPED) {
            throw new IllegalStateException("Shipped orders cannot be cancelled");
        }
        status = OrderStatus.CANCELLED;
    }
    // Factory, getters, other state transitions omitted.
}
public record CreateOrderCommand(UUID customerId, BigDecimal amount) {}
public record CancelOrderCommand(UUID orderId) {}
public record OrderSummary(UUID orderId, BigDecimal amount, String status) {}
```

## 4. Basic CQRS using Spring Boot and PostgreSQL

```java
@Service
public class OrderCommandService {
    private final OrderRepository repository;
    public OrderCommandService(OrderRepository repository) { this.repository = repository; }
    @Transactional
    public UUID createOrder(CreateOrderCommand command) {
        Order order = Order.create(command.customerId(), command.amount());
        repository.save(order);
        return order.getId();
    }
    @Transactional
    public void cancelOrder(CancelOrderCommand command) {
        Order order = repository.findById(command.orderId()).orElseThrow();
        order.cancel(); // JPA dirty checking
    }
}
@Service
public class OrderQueryService {
    private final JdbcTemplate jdbc;
    public OrderQueryService(JdbcTemplate jdbc) { this.jdbc = jdbc; }
    @Transactional(readOnly = true)
    public List<OrderSummary> findByCustomer(UUID customerId) {
        return jdbc.query("""
            SELECT id, total_amount, status FROM orders
            WHERE customer_id = ? ORDER BY created_at DESC
            """, (rs, row) -> new OrderSummary(rs.getObject("id", UUID.class),
                rs.getBigDecimal("total_amount"), rs.getString("status")), customerId);
    }
}
```

Separate controllers:

```java
@RestController
@RequestMapping("/orders")
public class OrderCommandController {
    private final OrderCommandService service;
    public OrderCommandController(OrderCommandService service) { this.service = service; }
    @PostMapping
    public ResponseEntity<UUID> create(@RequestBody CreateOrderCommand command) {
        UUID id = service.createOrder(command);
        return ResponseEntity.created(URI.create("/orders/" + id)).body(id);
    }
    @PostMapping("/{id}/cancel")
    public ResponseEntity<Void> cancel(@PathVariable UUID id) {
        service.cancelOrder(new CancelOrderCommand(id));
        return ResponseEntity.noContent().build();
    }
}
@RestController
@RequestMapping("/orders")
public class OrderQueryController {
    private final OrderQueryService service;
    public OrderQueryController(OrderQueryService service) { this.service = service; }
    @GetMapping
    public List<OrderSummary> findOrders(@RequestParam UUID customerId) {
        return service.findByCustomer(customerId);
    }
}
```

Suggested packages: `command` (commands, handler, controller), `query` (DTO, query service, controller), `domain` (aggregate), `infrastructure` (repository). Read-only transaction is not a security boundary. Enforce DB permissions, tenant and resource authorization, pagination, validation and compatible versions.

## 5. Distributed CQRS with PostgreSQL, Kafka and OpenSearch

```mermaid
flowchart TD
    U[Web or mobile client] --> G[API Gateway]
    G -->|POST or command| C[Order Command Service]
    G -->|GET or query| Q[Order Query Service]
    C --> DB[(PostgreSQL orders and outbox)]
    DB --> D[Debezium CDC]
    D --> K[Kafka order-state-events]
    K --> P[Projection Consumer]
    P --> R[(OpenSearch order_summary)]
    Q --> R
```

Write commits before projection catches up. PostgreSQL remains authoritative; OpenSearch holds derived documents with order, customer, payment and delivery information optimized for queries. In a normal CRUD-based write model, events may be full state snapshots; an Event Sourcing implementation instead uses immutable history as source of truth.

```java
@Transactional
public UUID createOrder(CreateOrderCommand command) {
    Order order = Order.create(command.customerId(), command.amount());
    orderRepository.saveAndFlush(order);
    outboxRepository.save(new OutboxEvent(UUID.randomUUID(), order.getId(),
        "OrderCreated", serializeOrderState(order)));
    return order.getId();
}
```

DB and outbox commit in one transaction. CDC publishes later. Direct DB+Kafka dual writes can lose or expose an invalid event. Maintain retention and recovery of pending outbox records.

## 6. Idempotent projection updates

For this concrete example use a PostgreSQL read database instead of OpenSearch; the same principle applies via an appropriate atomic version-aware update API in other stores.

```sql
CREATE TABLE order_summary (
    order_id UUID PRIMARY KEY,
    customer_id UUID NOT NULL,
    total_amount NUMERIC(18,2),
    status VARCHAR(30),
    version BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);
INSERT INTO order_summary
    (order_id, customer_id, total_amount, status, version, updated_at)
VALUES (?, ?, ?, ?, ?, NOW())
ON CONFLICT (order_id) DO UPDATE SET
    customer_id = EXCLUDED.customer_id,
    total_amount = EXCLUDED.total_amount,
    status = EXCLUDED.status,
    version = EXCLUDED.version,
    updated_at = NOW()
WHERE order_summary.version < EXCLUDED.version;
```

```java
@Component
public class OrderProjectionConsumer {
    private final JdbcTemplate jdbc;
    // Constructor and UPSERT_SQL constant omitted.
    @KafkaListener(topics = "order-state-events", groupId = "order-query-service")
    @Transactional("readTransactionManager")
    public void consume(OrderStateEvent event) {
        jdbc.update(UPSERT_SQL, event.orderId(), event.customerId(),
            event.amount(), event.status(), event.version());
    }
}
```

Worked example:

| Received event | Version | Action | Projection |
|---|---:|---|---|
| OrderCreated | 1 | Apply | CREATED |
| OrderConfirmed | 2 | Apply | CONFIRMED |
| OrderShipped | 3 | Apply | SHIPPED |
| OrderConfirmed duplicate | 2 | Ignore | SHIPPED |
| OrderCreated late | 1 | Ignore | SHIPPED |
| OrderDelivered | 4 | Apply | DELIVERED |

Acknowledge after projection commit. Crash between DB commit and Kafka offset commit leads to redelivery; UPSERT handles it. Safe for complete state replacement events, not incremental changes: delta events require ordering, gap detection and replay/reconciliation. Projections spanning multiple independent aggregates need separate source versions, not a fictional global version.

## 7. Eventual consistency and read-your-writes

```mermaid
sequenceDiagram
    participant C as Client
    participant W as Command service
    participant Q as Query service
    participant P as Projection
    C->>W: POST /orders at 0 ms
    W-->>C: Commit success at 30 ms, version 1
    C->>Q: GET at 40 ms
    Q-->>C: Not yet visible or stale
    W-->>P: CDC event at 80 ms
    Note over P: Projection visible at 120 ms
    C->>Q: GET at 150 ms
    Q-->>C: 200 OK, version 1
```

Illustrative timing. At 40 ms, authoritative DB has the order; query projection does not. At 150 ms, it is visible. Approaches:

| Strategy | Trade-off |
|---|---|
| Return authoritative state and version from POST | Immediate UI response |
| Optimistic UI | Reconcile failed commands |
| Bounded version-aware query | Wait or return documented pending response |
| Polling | Extra traffic |
| SSE/WebSocket | Notification infrastructure |
| Authorized authoritative read | Additional command DB load |

```http
HTTP/1.1 201 Created
Location: /orders/1001

{"orderId":"1001","status":"CREATED","version":1}
```

Example custom API contract `GET /orders/1001?minVersion=1`. A bounded wait or authoritative read can meet read-your-writes; this is not standardized HTTP behavior. For flight bookings or key revocation, command side must validate authoritative state rather than rely on stale projection.

## 8. CQRS + Event Sourcing, replication and materialized views

```mermaid
flowchart TD
    C[Command] --> H[Handler]
    H --> E[(Immutable Event Store)]
    E -->|Replay| H
    E --> P[Projection consumer]
    P --> R1[(OpenSearch search)]
    P --> R2[(PostgreSQL detail views)]
    P --> R3[(ClickHouse analytics)]
```

| Feature | CQRS | Event Sourcing | Read replica |
|---|---|---|---|
| Focus | Separate models | Authoritative event history | Distribute reads |
| Events required | No | Yes | No domain events |
| Separate stores | Optional | Optional | Replicated store |
| Replay required | No | Core capability | Database replication |
| Different logical schema | Possible | Optional | Typically same schema |

A materialized view can support a read model but alone does not imply CQRS. A read replica may be preferable if the only need is unloading the primary database.

## 9. Independent scaling

At 10,000 RPS, 98% read traffic: 9,800 reads and 200 writes/sec. Assume 500 reads/sec per query pod and 100 writes/sec per command pod. Minimum query replicas = ceil(9800/500) = 20; command = ceil(200/100) = 2. Total = 22 theoretical pods. Account for redundancy, spikes, database capacity, target latency and utilization headroom. HPA can scale separate deployments; projection scaling depends on Kafka partition count and sink capacity.

## 10. Enterprise data-security example

```mermaid
flowchart LR
    C[BDT command: create, start, pause, cancel] --> W[(Authoritative job state)]
    W --> K[Kafka job events]
    K --> P[Progress projection]
    P --> R[(Read DB or OpenSearch)]
    Q[BDT query: progress, history, dashboard] --> R
```

Illustrative dashboard: 10,000,000 records total, 7,500,000 processed, 7,495,000 successful and 5,000 failed; progress 75%. Aggregate progress events when appropriate instead of persisting every record update. Dashboard traffic must not overload job processing. Cancel/revoke/authorization commands must verify authoritative state. This is an illustrative security architecture.

## 11. Production decisions, recovery and monitoring

Read store outage should not stop command processing if command path is independent. Broker/CDC must retain updates, projection retries or pauses, queries degrade safely, then consumers catch up. Rebuild a new projection using a consistent snapshot/checkpoint and catch-up stream, validate counts and invariants, switch query traffic and retain rollback window. CRUD-based CQRS may need a fresh database snapshot; an outbox/Kafka topic may not retain complete history. Event Sourcing can enable full replay.

Separate `SCOPE_order.write` and `SCOPE_order.read`; enforce tenant, ownership and field-level policies too. Read model must not leak sensitive fields.

| Benefits | Costs |
|---|---|
| Independent scaling and read performance | Data duplication and synchronization |
| Simpler domain models and query DTOs | Extra code and operations |
| Flexible storage, security boundaries | Stale reads, projection rebuilds |

Monitor command/query throughput and P95/P99, outbox age, consumer lag, duplicate/out-of-order events, version gaps, projection visibility lag, reconciliation errors. Example freshness SLO: 99.9% of committed order changes visible within 2 seconds (illustrative). Kafka lag alone does not measure end-to-end query visibility. Use selectively for search, reporting, tracking and complex transaction domains, not every CRUD service.

## 12. Interview Q&A

**Q1. Architectural or design pattern?** Architectural separation of command and query models.

**Q2. Two DBs mandatory?** No, shared storage is valid.

**Q3. Kafka mandatory?** No, synchronize locally or through CDC/messages when required.

**Q4. Always eventual consistency?** No, shared/local transactional data can provide immediate visibility.

**Q5. CQS vs CQRS?** CQS is method-level separation; CQRS is architectural model separation.

**Q6. Can command return data?** Yes, e.g., ID, version or operation result.

**Q7. Can queries modify data?** Client query must not modify business state; a projection handler updates derived state.

**Q8. Can command read?** Yes, to validate invariants.

**Q9. Duplicate events?** Idempotency, atomic version-aware updates, strict sequencing for deltas.

**Q10. Same as read/write splitting?** No, distinct conceptual models are essential.

**Q11. Multiple read models?** Yes, one write model can feed search, analytics and detail projections.

**Q12. Inconsistent projection?** Find checkpoint, investigate failed/missing events, replay/rebuild and reconcile.

**Q13. Solve distributed transactions?** No, Saga may coordinate distributed writes.

**Q14. Can a monolith use CQRS?** Yes.

**Q15. Business consistency?** Enforce on authoritative command side, not stale projections.

**Interview answer:** I separate command models and query representations based on workload and business requirements. I start with logical separation and only introduce independent stores when measurable benefits justify synchronization complexity. Distributed CQRS requires reliable outbox/CDC, Kafka delivery, idempotent projections, read-your-writes strategies and measurable freshness SLOs.

## References

- [Microsoft Azure CQRS](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs)
- [Martin Fowler CQRS](https://martinfowler.com/bliki/CQRS.html)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
