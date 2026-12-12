# 07. Saga Pattern

[Back to index](README.md) | [Previous](06-CQRS.md) | [Next](08-Strangler-Fig.md)

## 1. Definition and problem

Saga coordinates a distributed business transaction as a sequence of independently committed local transactions. On a definitive failure, completed reversible operations can be corrected using compensating transactions. If T3 fails before committing, C2 and C1 may run; compensation order depends on business dependencies. Saga provides recoverable business outcomes, not global database rollback or automatic ACID isolation.

```mermaid
flowchart TD
    O[Order Service] --> OD[(Order DB)]
    I[Inventory Service] --> ID[(Inventory DB)]
    P[Payment Service] --> PD[(Payment DB)]
    S[Shipping Service] --> SD[(Shipping DB)]
    O --> I --> P --> S
```

A monolith can roll back database changes participating in one transaction. `@Transactional` on Order Service cannot undo already committed remote REST calls. Even a monolith cannot automatically roll back an external payment-provider operation.

## 2. Forward execution and compensation

```mermaid
flowchart TD
    T1[Create order PENDING] --> T2[Reserve two products]
    T2 -->|Success| T3[Charge INR 5000]
    T2 -->|Definitive rejection| C1[Cancel order]
    T3 -->|Success| T4[Schedule shipment]
    T3 -->|Definitive rejection| C2[Release inventory]
    T4 -->|Success| T5[Confirm order]
    T4 -->|Definitive rejection| C3[Refund payment]
    C3 --> C2
    C2 --> C1
```

Worked failure scenarios (assume definite business failure and successful compensation):

| Failure | Completed transactions | Compensating operations | Final state |
|---|---|---|---|
| None | Order, inventory, payment, shipment, confirmation | None | CONFIRMED |
| Inventory | Create order | Cancel order | CANCELLED |
| Payment | Create order, reserve stock | Release exact reservation, cancel | CANCELLED, no charge |
| Shipping | Order, inventory, charge | Refund exact charge, release, cancel | CANCELLED, refunded |

A refund is a new business operation after a committed charge, not rollback of an uncommitted database update. Fees, settlement delays, external effects and historical records can remain. Use financial ledgers and provider APIs rather than directly overwriting balances. A compensation can fail and must be tracked explicitly.

## 3. Choreography vs Orchestration

### Choreography

```mermaid
sequenceDiagram
    participant O as Order Service
    participant K as Kafka
    participant I as Inventory Service
    participant P as Payment Service
    participant S as Shipping Service
    O->>K: OrderCreated
    K->>I: OrderCreated
    I->>K: InventoryReserved
    K->>P: InventoryReserved
    P->>K: PaymentCompleted
    K->>S: PaymentCompleted
    S->>K: ShipmentCreated
    K->>O: ShipmentCreated
    Note over O: Confirm order
```

On `PaymentFailed`, Inventory releases its reservation and emits `InventoryReleased`; Order cancels. Each participant reacts to relevant facts; no dedicated central workflow coordinator. Simple flows are a good fit; branching, cycles and cross-service debugging become harder as complexity increases.

### Orchestration

```mermaid
flowchart TD
    C[Client] --> O[Saga Orchestrator]
    O --> DB[(Durable workflow state)]
    O <-->|Create or cancel| A[Order Service]
    O <-->|Reserve or release| I[Inventory Service]
    O <-->|Charge or refund| P[Payment Service]
    O <-->|Schedule or cancel| S[Shipping Service]
```

The orchestrator sends explicit commands, evaluates replies, persists progress, and schedules recovery. Complex multi-step workflows with deadlines, branching, approvals and compensation benefit from orchestration.

| Parameter | Choreography | Orchestration |
|---|---|---|
| Coordinator | No dedicated coordinator | Explicit workflow coordinator |
| Communication | Domain events | Commands and replies |
| Visibility | Distributed | Central workflow state |
| Coupling | Event contracts | Command/reply contracts |
| Compensation | Distributed | Coordinated centrally |
| Fit | Simple collaboration | Complex workflows |

## 4. Java/Spring Boot/Kafka choreography

The simplified example uses three business services (shipping omitted in this implementation). Define events with stable `eventId`, `sagaId` and business IDs. Use PostgreSQL local transactions, inbox/outbox and Debezium for publication.

```java
public record OrderCreated(UUID eventId, UUID sagaId, UUID orderId,
    UUID productId, int quantity, BigDecimal amount) {}
public record InventoryReserved(UUID eventId, UUID sagaId, UUID orderId,
    UUID reservationId, BigDecimal amount) {}
public record PaymentCompleted(UUID eventId, UUID sagaId, UUID orderId,
    UUID paymentId) {}
public record PaymentFailed(UUID eventId, UUID sagaId, UUID orderId,
    UUID reservationId, String reason) {}
```

Order Service creates PENDING order and outbox record atomically:

```java
@Transactional
public UUID createOrder(CreateOrderRequest request) {
    UUID sagaId = UUID.randomUUID();
    Order order = Order.create(request, sagaId, OrderStatus.PENDING);
    orderRepository.save(order);
    outboxRepository.save(OutboxEvent.from(new OrderCreated(
        UUID.randomUUID(), sagaId, order.getId(), request.productId(),
        request.quantity(), request.amount())));
    return order.getId();
}
```

Inventory Service consumes the event, deduplicates, reserves stock and persists next event:

```java
@KafkaListener(topics = "order-created", groupId = "inventory-service")
@Transactional
public void handle(OrderCreated event) {
    if (!inboxRepository.tryInsert(event.eventId())) return;
    Optional<Reservation> reservation = inventoryService.tryReserve(
        event.orderId(), event.productId(), event.quantity());
    if (reservation.isPresent()) {
        outboxRepository.save(OutboxEvent.from(new InventoryReserved(
            UUID.randomUUID(), event.sagaId(), event.orderId(),
            reservation.get().getId(), event.amount())));
    } else {
        outboxRepository.save(OutboxEvent.from(new InventoryRejected(
            UUID.randomUUID(), event.sagaId(), event.orderId(), "INSUFFICIENT_STOCK")));
    }
}
```

Atomic local inventory reservation:

```sql
UPDATE inventory SET available_quantity = available_quantity - :quantity
WHERE product_id = :product_id AND available_quantity >= :quantity;
```

Validate quantity is positive; zero updated rows means reservation failure. Store exact reservation record in same local transaction. Release only a reservation still in RESERVED state, atomically with inventory increment, so repeated releases do not inflate stock.

Payment Service (assumes a local ledger debit, not external HTTP side effect):

```java
@KafkaListener(topics = "inventory-reserved", groupId = "payment-service")
@Transactional
public void handle(InventoryReserved event) {
    if (!inboxRepository.tryInsert(event.eventId())) return;
    PaymentResult result = internalPaymentService.tryDebit(event.orderId(), event.amount());
    if (result.successful()) {
        outboxRepository.save(OutboxEvent.from(new PaymentCompleted(
            UUID.randomUUID(), event.sagaId(), event.orderId(), result.paymentId())));
    } else {
        outboxRepository.save(OutboxEvent.from(new PaymentFailed(
            UUID.randomUUID(), event.sagaId(), event.orderId(),
            event.reservationId(), result.reason())));
    }
}
```

Inventory compensation:

```java
@KafkaListener(topics = "payment-failed", groupId = "inventory-service")
@Transactional
public void compensate(PaymentFailed event) {
    if (!inboxRepository.tryInsert(event.eventId())) return;
    inventoryService.releaseReservation(event.reservationId());
    outboxRepository.save(OutboxEvent.from(new InventoryReleased(
        UUID.randomUUID(), event.sagaId(), event.orderId())));
}
```

Order completion:

```java
@KafkaListener(topics = "payment-completed", groupId = "order-service")
@Transactional
public void confirmOrder(PaymentCompleted event) {
    if (!inboxRepository.tryInsert(event.eventId())) return;
    orderRepository.findById(event.orderId()).orElseThrow().confirm();
}
@KafkaListener(topics = {"inventory-released", "inventory-rejected"}, groupId = "order-service")
@Transactional
public void cancelOrder(OrderFailureEvent event) {
    if (!inboxRepository.tryInsert(event.eventId())) return;
    orderRepository.findById(event.orderId()).orElseThrow().cancel();
}
```

Illustrative snippets omit the shared event interface, constructors, listener converters, repositories and validated state transitions. For external providers persist durable operation-attempt state, use idempotency keys and reconcile unknown outcomes.

## 5. Transactional Outbox and Inbox

```mermaid
flowchart TD
    K1[Incoming Kafka event] --> T[One local transaction]
    T --> I[(Inbox dedup)]
    T --> B[(Business state)]
    T --> O[(Outbox)]
    O --> D[Debezium or relay]
    D --> K2[Outgoing Kafka event]
    K2 --> N[Next participant]
```

```sql
CREATE TABLE processed_events (
    event_id UUID PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
INSERT INTO processed_events(event_id) VALUES (:event_id)
ON CONFLICT DO NOTHING;
```

Zero rows means duplicate under this design. Inbox insert + business update + outbox insert must commit atomically, then acknowledge consumed message. Failed transaction rolls back dedup too. Business-level idempotency is still needed if different event IDs represent the same logical operation. Kafka EOS does not automatically cover arbitrary external payments or databases.

## 6. Durable orchestrator design

```sql
CREATE TABLE order_saga (
    saga_id UUID PRIMARY KEY,
    order_id UUID NOT NULL UNIQUE,
    state VARCHAR(50) NOT NULL,
    version BIGINT NOT NULL DEFAULT 0,
    retry_count INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    deadline_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

```mermaid
stateDiagram-v2
    [*] --> WAITING_FOR_INVENTORY
    WAITING_FOR_INVENTORY --> WAITING_FOR_PAYMENT: Reserved
    WAITING_FOR_INVENTORY --> CANCELLING_ORDER: Rejected
    WAITING_FOR_PAYMENT --> WAITING_FOR_SHIPPING: Paid
    WAITING_FOR_PAYMENT --> RELEASING_INVENTORY: Definitive failure
    WAITING_FOR_PAYMENT --> PAYMENT_OUTCOME_UNKNOWN: Timeout
    PAYMENT_OUTCOME_UNKNOWN --> WAITING_FOR_SHIPPING: Reconciled success
    PAYMENT_OUTCOME_UNKNOWN --> RELEASING_INVENTORY: Reconciled failure
    PAYMENT_OUTCOME_UNKNOWN --> MANUAL_INTERVENTION_REQUIRED: Unresolved
    WAITING_FOR_SHIPPING --> WAITING_FOR_ORDER_CONFIRMATION: Shipment created
    WAITING_FOR_SHIPPING --> REFUNDING_PAYMENT: Definitive rejection
    WAITING_FOR_ORDER_CONFIRMATION --> COMPLETED: Confirmed
    REFUNDING_PAYMENT --> RELEASING_INVENTORY: Refund completed
    REFUNDING_PAYMENT --> MANUAL_INTERVENTION_REQUIRED: Recovery exhausted
    RELEASING_INVENTORY --> CANCELLING_ORDER: Released
    CANCELLING_ORDER --> COMPENSATED: Cancelled
```

```java
@Service
public class OrderSagaOrchestrator {
    private final SagaRepository sagaRepository;
    private final InboxRepository inboxRepository;
    private final OutboxRepository outboxRepository;

    @Transactional
    public void onInventoryReserved(InventoryReserved event) {
        if (!inboxRepository.tryInsert(event.eventId())) return;
        OrderSaga saga = sagaRepository.findById(event.sagaId()).orElseThrow();
        if (saga.getState() != SagaState.WAITING_FOR_INVENTORY) {
            throw new UnexpectedSagaStateException();
        }
        saga.transitionTo(SagaState.WAITING_FOR_PAYMENT);
        outboxRepository.save(OutboxEvent.from(new ChargePayment(
            saga.getSagaId(), saga.getOrderId(), event.amount())));
    }
    @Transactional
    public void onPaymentFailed(PaymentFailed event) {
        if (!inboxRepository.tryInsert(event.eventId())) return;
        OrderSaga saga = sagaRepository.findById(event.sagaId()).orElseThrow();
        if (saga.getState() != SagaState.WAITING_FOR_PAYMENT) {
            throw new UnexpectedSagaStateException();
        }
        saga.transitionTo(SagaState.RELEASING_INVENTORY);
        outboxRepository.save(OutboxEvent.from(new ReleaseInventory(
            saga.getSagaId(), event.reservationId())));
    }
}
```

Use `@Version` on saga entity to detect conflicting transitions. Handle unexpected or late replies by explicit transition/reconciliation policies, not unlimited retries. Persist state change and next outgoing command atomically. Use durable timers/deadlines; stable business command IDs; independently scalable replicas and HA state store.

```mermaid
flowchart TD
    K[Kafka commands and replies] --> O1[Orchestrator replica 1]
    K --> O2[Orchestrator replica 2]
    K --> O3[Orchestrator replica 3]
    O1 --> DB[(Persistent saga state and outbox)]
    O2 --> DB
    O3 --> DB
```

An in-memory HashMap alone loses state on process crash. Central logical orchestration is not synonymous with a single physical instance.

## 7. Compensable, pivot and retryable steps

```mermaid
flowchart LR
    A[Reserve inventory] --> B[Authorize payment]
    B --> C[Irreversible dispatch: pivot]
    C --> D[Confirm order]
    D --> E[Notify customer]
    A -. backward recovery .-> X[Release stock]
    B -. backward recovery .-> Y[Release authorization]
    C -. forward recovery .-> F[Retry or remediate remaining operations]
```

| Type | Meaning | Example |
|---|---|---|
| Compensable | Can reverse business effects | Reserve/release stock |
| Pivot | Boundary after which backward recovery is inappropriate | Irreversible dispatch |
| Retryable | Complete remaining steps safely | Record confirmation |

An HSM key destruction cannot be undone by recreating the original key. Validate approvals and safety before destruction; after irreversible action recover metadata/audit operations without recreating destroyed material.

## 8. Ambiguous outcomes and compensation failure

A timeout is not proof of failure. The payment may have succeeded but the HTTP response was lost. Persist UNKNOWN, query provider using the original reference, or retry with the same provider-supported idempotency key. If definitively successful, continue; if definitively failed, retry where permitted or compensate prior steps. A refund uses a distinct stable operation ID.

```http
POST /payments
Idempotency-Key: ORD-1001-CHARGE

{"orderId":"ORD-1001","amount":5000,"currency":"INR"}
```

```http
POST /refunds
Idempotency-Key: ORD-1001-REFUND
```

If shipping fails after charge and refund fails, keep Saga COMPENSATION_PENDING; customer is still charged. Persist state, retry with bounded exponential backoff and jitter, reuse refund idempotency key, reconcile provider status, escalate unresolved cases to authorized manual remediation. DLQ stores failed messages, not a completed business recovery. Avoid restoring old whole-row values; other valid transactions may have changed them.

## 9. Saga vs Two-Phase Commit and ACID

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Resource A
    participant B as Resource B
    C->>A: Prepare
    C->>B: Prepare
    A-->>C: Prepared
    B-->>C: Prepared
    Note over C: Persist commit decision
    C->>A: Commit
    C->>B: Commit
```

PostgreSQL supports `PREPARE TRANSACTION 'order-txn-1001';`, `COMMIT PREPARED 'order-txn-1001';`, `ROLLBACK PREPARED 'order-txn-1001';`. Requires enabled prepared transactions, correct coordinator, compatible resources and recovery procedures. Participants may retain locks while waiting for decisions. 2PC may fit strict atomicity among compatible transactional resources, not arbitrary external REST APIs.

| Aspect | 2PC | Saga |
|---|---|---|
| Global atomicity | Supported | No instantaneous global atomicity |
| Isolation | Transaction-system dependent | Not inherent |
| Recovery | Coordinated commit/abort | Compensation/forward recovery |
| Locks | May persist during prepare | Local transaction only |
| Long-running workflows | Poor fit | Good fit |
| External business APIs | Usually unsupported | Supported via explicit operations |

Local transactions retain ACID guarantees. Overall Saga can expose intermediate state. Countermeasures: semantic locks (PENDING, RESERVED), optimistic locks, local reservations, conditional updates, rereading authoritative state and commutative operations. Semantic locking is a business restriction, not a long-lived DB row lock. Handle concurrent cancellation by coordinated state machine (e.g., CANCELLATION_REQUESTED), not blindly setting CANCELLED during payment.

## 10. Architect decisions and real-world example

Parallel independent steps may reduce latency: inventory reservation and payment authorization can run in parallel; if either fails, reconcile the other and release completed authorizations/reservations. Workflow deadline, step timeout, retries, reservation expiration and compensation deadline must be explicit. Long workflows can return HTTP 202 Accepted with Saga/order status URL; 201 Created with PENDING is also valid if order resource exists. Poll, SSE, WebSocket or webhook for final result.

```mermaid
flowchart TD
    A[Create BDT job] --> B[Validate protection policy]
    B --> C[Acquire authorized key handle]
    C --> D[Reserve processing capacity]
    D --> E[Transform records into staging]
    E --> F[Validate and publish final result]
```

A data-security batch job transforming five million records may compensate by cancelling job, releasing key handles/capacity and quarantining unpublished artifacts. If three million records are already transformed, blindly detokenizing them may be unauthorized. Stage output until validated; after irreversible publication use controlled forward remediation. Illustrative, not a claim about actual CipherTrust implementation.

| Technology | Fit |
|---|---|
| Spring Boot/Kafka/PostgreSQL | Lightweight custom choreography/orchestration |
| Temporal | Durable code-based workflow |
| Camunda 8 | BPMN, complex business processes |
| Conductor ecosystem | Distributed task orchestration |
| AWS Step Functions | Managed AWS workflows |
| Azure Durable Functions | Azure orchestration |
| Eventuate Tram Sagas | Java microservice Sagas |
| Axon | Event-driven DDD/Saga coordination |

Workflow engines do not remove the need for business compensation or idempotent integrations. Do not coordinate optional analytics/email as a reason to cancel an otherwise valid order unless required by business policy.

## 11. Monitoring, advantages and disadvantages

Illustrative 10,000 Sagas/day: 9,720 completed (97.2%), 230 compensated, 42 running/pending, 8 require manual intervention. Track duration P95/P99, step retry counts, stuck saga age, compensation failure rate, unknown outcomes, duplicate commands, outbox lag and manual intervention. Propagate Saga ID, business ID, correlation/causation IDs and OpenTelemetry trace context. Reconstruct a workflow from durable state and event logs.

| Advantages | Disadvantages |
|---|---|
| Independent local transactions | Complex compensation |
| Long-running workflow support | Intermediate states and no global isolation |
| Heterogeneous service participation | Idempotency and recovery complexity |
| Avoid global DB locks | More operational/messaging dependencies |

## 12. Interview Q&A

**Q1. Global ACID?** No. Independent local transactions plus business coordination.

**Q2. Kafka mandatory?** No. REST, gRPC, brokers or workflow engines can participate.

**Q3. Saga vs Event Sourcing?** Workflow coordination versus authoritative event persistence.

**Q4. Choreography or orchestration?** Simple collaborations versus complex explicitly coordinated workflows.

**Q5. Compensation always reverse?** No, depends on dependencies and business semantics.

**Q6. Crash halfway?** Durable state, replay/retry, idempotency and recovery resume pending work.

**Q7. `@Transactional` across services?** Not automatically across ordinary HTTP/gRPC calls.

**Q8. Prevent duplicate charges?** Stable operation IDs, durable idempotency, provider support and reconciliation.

**Q9. Exactly once?** Saga alone cannot guarantee this; design effectively-once business effects.

**Q10. Duplicate Kafka event?** Atomic inbox plus business-level idempotency.

**Q11. Prevent dirty business reads?** Intermediate states, semantic locks, reservations and state validation.

**Q12. Replace circuit breaker?** No; breaker protects dependency calls, Saga manages business recovery.

**Q13. Pivot transaction?** Boundary beyond which forward recovery is normally required.

**Q14. Backward vs forward recovery?** Compensation versus completing remaining operations by retry/remediation.

**Q15. Saga with CQRS?** Yes; command-side workflow updates query projections for client visibility.

**Interview answer:** I use Saga to coordinate independent local transactions and make compensation explicit. I choose choreography for simple collaboration and durable orchestration for complex workflows. I address inbox/outbox, idempotency, optimistic concurrency, semantic locking, unknown outcomes, pivot transactions, deadlines and compensation recovery. The goal is a recoverable acceptable business outcome rather than pretending to provide global database rollback.

## References

- [Chris Richardson: Saga](https://microservices.io/patterns/data/saga.html)
- [Microsoft Azure Saga](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)
- [AWS Saga Patterns](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-patterns.html)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
