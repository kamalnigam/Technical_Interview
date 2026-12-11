# Microservices Design Patterns — Offline Study Guide

**Principal Architect interview preparation | Patterns 01–19 | Core, deployment and scaling**

This handbook consolidates the nineteen lessons already discussed, in their original order. It preserves the central explanations, worked examples, architecture decisions, code, comparisons and interview Q&A in an offline-friendly form. It is an edited study-guide reconstruction, not a verbatim export of every chat message. Interactive simulations are represented by worked examples and formulas; UI diagrams are recreated in Mermaid. All nineteen patterns in the original study sequence are now complete.

## Table of contents

1. [API Gateway Pattern](#pattern-01)
2. [Database per Service Pattern](#pattern-02)
3. [Circuit Breaker Pattern](#pattern-03)
4. [Service Discovery Pattern](#pattern-04)
5. [Event Sourcing Pattern](#pattern-05)
6. [CQRS — Command Query Responsibility Segregation](#pattern-06)
7. [Saga Pattern](#pattern-07)
8. [Strangler Fig Pattern](#pattern-08)
9. [Bulkhead Pattern](#pattern-09)
10. [Sidecar Pattern](#pattern-10)
11. [Multiple Service Instances per Host](#pattern-11)
12. [Service Instance per Host](#pattern-12)
13. [Service Instance per Container](#pattern-13)
14. [Serverless Deployment Pattern](#pattern-14)
15. [Blue-Green Deployment Pattern](#pattern-15)
16. [Horizontal Scaling Pattern](#pattern-16)
17. [Vertical Scaling Pattern](#pattern-17)
18. [Auto-Scaling Pattern](#pattern-18)
19. [Service Mesh Pattern](#pattern-19)

## Studying offline

Open this folder as a vault in Obsidian or use a Markdown editor with Mermaid support. All text, code, tables and Mermaid source are local. Rendering the diagrams offline requires a locally available Mermaid renderer (Obsidian includes one). Reference URLs require internet to open but are not required to read the guide.

**Important:** Code snippets are instructional, not a compiled, tested application. Imports, domain definitions, full security/transaction configuration, dependency versions, deployment configuration, serialization and integration tests may be omitted. Validate compatibility and requirements before production use. Numerical examples, dashboard data, service names and security-platform architectures are illustrative. Do not treat them as measured performance or actual proprietary implementation details.

Original reading: [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/).


---

<a id="pattern-01"></a>

## 01. API Gateway Pattern

### 1. Definition and problem

An API Gateway provides a logical entry point for external clients accessing a collection of microservices. It routes requests and can enforce cross-cutting policies such as authentication, rate limits, request size limits, TLS termination, API version routing and observability. The aim is to decouple external clients from internal service topology, not to centralize domain logic.

Without a gateway, a web/mobile client must know each service endpoint, implement separate security policies and manage service changes. Exposing every internal service directly also expands the attack surface.

```mermaid
flowchart LR
    C[Web or mobile client] --> O[Order Service]
    C --> P[Payment Service]
    C --> I[Inventory Service]
    C --> U[Customer Service]
```

With a gateway, the client interacts with a stable contract:

```mermaid
flowchart LR
    C[Web or mobile client] --> LB[External load balancer]
    LB --> G[API Gateway]
    G --> O[Order Service]
    G --> P[Payment Service]
    G --> I[Inventory Service]
    G --> U[Customer Service]
    O --> OD[(Order DB)]
    P --> PD[(Payment DB)]
```

A typical endpoint mapping:

| External request | Internal target |
|---|---|
| GET /api/orders/1001 | order-service/orders/1001 |
| POST /api/payments | payment-service/payments |
| GET /api/inventory/1001 | inventory-service/inventory/1001 |
| GET /api/customers/101 | customer-service/customers/101 |

### 2. Internal request pipeline

```mermaid
flowchart TD
    A[Incoming request] --> B[TLS and HTTP parsing]
    B --> C[Authentication and authorization]
    C --> D[Rate limit and request validation]
    D --> E[Match route predicates]
    E --> F[Apply request filters]
    F --> G[Resolve target and load balance]
    G --> H[Invoke downstream service]
    H --> I[Apply response filters and telemetry]
    I --> J[Return response]
```

Exact filter ordering varies by gateway implementation and configuration. Authorization must be enforced at the resource-owning service too; the gateway alone is not sufficient for tenant, object-level or business-specific access control. Forward trace context and authenticated identity securely; never trust arbitrary user-supplied identity headers.

### 3. Spring Cloud Gateway with Java and Spring Boot

Use the compatible Spring Boot and Spring Cloud BOM. The following demonstrates the reactive WebFlux gateway. For Spring Cloud releases that use a renamed WebFlux starter, follow the corresponding release documentation.

```xml
<dependency>
    <groupId>org.springframework.cloud</groupId>
    <artifactId>spring-cloud-starter-gateway</artifactId>
</dependency>
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-oauth2-resource-server</artifactId>
</dependency>
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
```

```java
@Configuration
public class GatewayRoutes {
    @Bean
    RouteLocator routes(RouteLocatorBuilder builder) {
        return builder.routes()
            .route("orders", r -> r.path("/api/orders/**")
                .filters(f -> f.stripPrefix(1))
                .uri("http://order-service:8080"))
            .route("payments", r -> r.path("/api/payments/**")
                .filters(f -> f.stripPrefix(1))
                .uri("http://payment-service:8080"))
            .route("inventory", r -> r.path("/api/inventory/**")
                .filters(f -> f.stripPrefix(1))
                .uri("http://inventory-service:8080"))
            .build();
    }
}
```

`stripPrefix(1)` removes `/api`, so `/api/orders/1001` becomes `/orders/1001`. Kubernetes DNS resolves the service names. With an application registry and Spring Cloud LoadBalancer, an `lb://order-service` URI can instead use client-side discovery.

JWT authentication using reactive Spring Security:

```java
@Configuration
@EnableWebFluxSecurity
public class SecurityConfiguration {
    @Bean
    SecurityWebFilterChain security(ServerHttpSecurity http) {
        return http
            // Suitable for a bearer-token-only API; revisit for cookie auth.
            .csrf(ServerHttpSecurity.CsrfSpec::disable)
            .authorizeExchange(ex -> ex
                .pathMatchers("/actuator/health").permitAll()
                .pathMatchers(HttpMethod.GET, "/api/orders/**")
                    .hasAuthority("SCOPE_order.read")
                .pathMatchers("/api/orders/**")
                    .hasAuthority("SCOPE_order.write")
                .pathMatchers("/api/payments/**")
                    .hasAuthority("SCOPE_payment.access")
                .anyExchange().authenticated())
            .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))
            .build();
    }
}
```

```yaml
spring:
  security:
    oauth2:
      resourceserver:
        jwt:
          issuer-uri: https://identity.example.com/realms/platform
  cloud:
    gateway:
      httpclient:
        connect-timeout: 500
        response-timeout: 2s
```

Validate token issuer, expiry, signature and the intended audience. Configure audience validation appropriate to the Spring Security version. Token relay and downstream trust must be designed explicitly. For mTLS, enforce certificate trust and identity at the appropriate boundaries. Do not log tokens or sensitive payloads.

### 4. Rate limiting and high availability

A token bucket replenishes tokens at a configured rate up to a bounded capacity. Each permitted request consumes tokens. When tokens are unavailable, the gateway can reject with HTTP 429 and an appropriate retry policy. Example: rate 100 tokens/s, bucket capacity 200, cost 1 token per request. A burst of 200 may pass from a full bucket, followed by approximately 100 requests/s at steady state.

A per-instance limiter is not a global limiter. Three independent gateways each configured for 100 requests/s could permit approximately 300 requests/s total. A shared Redis-backed atomic token bucket can enforce a common quota, but adds a dependency and requires an explicit fail-open/fail-closed policy. Use trusted tenant/user identities as keys rather than blindly trusting caller headers.

```mermaid
flowchart TD
    C[Clients] --> L[Load Balancer]
    L --> G1[Gateway Pod 1]
    L --> G2[Gateway Pod 2]
    L --> G3[Gateway Pod 3]
    G1 --> R[(Shared rate-limit store)]
    G2 --> R
    G3 --> R
    G1 --> S[Internal services]
    G2 --> S
    G3 --> S
```

Use stateless replicas, multi-zone deployment, readiness probes, resource limits, HPA, and connection draining. A single logical gateway should not mean a single physical instance. Apply bounded timeouts, circuit breakers and bulkheads; do not introduce unlimited retries. Keep blocking operations off reactive event-loop threads.

### 5. API Gateway vs load balancer vs ingress vs service mesh

| Component | Main responsibility | Typical layer |
|---|---|---|
| Load balancer | Distribute network connections or requests | L4/L7 |
| Kubernetes Ingress | Declare HTTP routing from outside the cluster | L7, controller-dependent |
| API Gateway | Manage external API contracts, auth, routing, quotas | L7 |
| Service mesh | Internal service communication, identity, mTLS and telemetry | L4/L7 |
| Service discovery | Locate service endpoints | Control plane/DNS |

North-south traffic enters/leaves a system; east-west traffic flows between internal services. A gateway is primarily an external API boundary. Forcing all internal traffic through it creates unnecessary hops and potential bottlenecks. Some products combine ingress, gateway and proxy responsibilities; compare functions, not merely product names.

### 6. Enterprise data-security example

```mermaid
flowchart LR
    C[Enterprise client] --> G[Gateway: JWT, quota, routing]
    G --> T[Tokenization Service]
    G --> B[Batch Transformation Service]
    G --> K[Key Management Service]
    G --> A[Audit Service]
    T --> K
    K --> H[HSM or protected key boundary]
```

Tokenization, batch processing and key administration require different quotas and scopes. A gateway can authenticate and route calls, but a service must independently check tenant, key-use policy, authorization and business rules. Cryptographic keys and sensitive plaintext must not be exposed to gateway logs. This is illustrative, not a claim about a specific product implementation.

### 7. Trade-offs and architectural decisions

| Advantages | Disadvantages |
|---|---|
| Stable external endpoint | Extra processing and possible latency |
| Central security and traffic policy | Critical availability dependency |
| Hide internal topology | Configuration and operational complexity |
| Uniform observability | Risk of accumulating business logic |
| API version routing and aggregation | Incorrect policy can affect many APIs |

Prefer a thin gateway: business orchestration belongs in the domain or application layer. Use a Backend for Frontend when clients genuinely require distinct aggregation/representation; avoid pushing complex aggregation into gateway filters. Evaluate managed gateways, Spring Cloud Gateway, Kong, NGINX, Envoy or APISIX based on protocols, security, latency, operational ownership and cost.

Monitor request throughput, P95/P99 latency, 4xx/5xx, rate-limit rejection rate, upstream timeouts, active connections, connection pools, CPU and memory, route health, and correlation across gateway/downstream traces. Test upstream outage, malformed tokens, quota-store outage and rolling deployments.

### 8. Architect-level interview questions

**Q1. Is an API Gateway a single point of failure?** A single logical entry point can be deployed as highly available stateless replicas with redundant infrastructure. Availability must be engineered.

**Q2. Can a gateway replace authentication and authorization at microservices?** No. It can authenticate and apply coarse-grained policy; resource-owning services must enforce fine-grained authorization and verify trusted identity.

**Q3. Is an API Gateway the same as a load balancer?** No. Load balancing distributes traffic; a gateway additionally handles external API concerns. A product may perform both.

**Q4. Should services communicate through the gateway?** Generally not for ordinary internal calls. Use discovery and appropriate east-west security/traffic management.

**Q5. How do you enforce a global quota across gateway replicas?** Use a shared atomic rate-limit mechanism or a distributed quota policy; local quotas alone are insufficient. Evaluate failure handling and latency.

**Q6. Should business logic be implemented in gateway filters?** No. Keep domain invariants and distributed workflows in appropriate domain services/orchestrators.

**Interview answer:** I use an API Gateway as a stable external API and security boundary. I keep domain logic out of it, validate downstream authorization, and design for redundancy, bounded resource usage, telemetry, versioning and measurable latency. I distinguish north-south API management from east-west service communication.

### References

- [GeeksforGeeks: Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Spring Cloud Gateway documentation](https://docs.spring.io/spring-cloud-gateway/reference/)
- [Spring Security OAuth2 Resource Server](https://docs.spring.io/spring-security/reference/reactive/oauth2/resource-server/jwt.html)

[Back to table of contents](#table-of-contents)


---

<a id="pattern-02"></a>

## 02. Database per Service Pattern

### 1. Definition and problem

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

### 2. Four implementation approaches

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

### 3. Spring Boot and PostgreSQL implementation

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

### 4. Cross-service queries: API Composition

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

### 5. Cross-service queries: Event-driven materialized view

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

### 6. Distributed transactions: Saga

```mermaid
flowchart TD
    A[Create order PENDING] --> B[Reserve inventory]
    B --> C{Charge payment}
    C -->|Success| D[Confirm order]
    C -->|Definitive failure| E[Release reservation]
    E --> F[Cancel order]
```

A Spring `@Transactional` cannot undo remote committed transactions. Compensations are new business operations, not global database rollbacks. See Chapter 07 for complete Saga discussion.

### 7. Transactional Outbox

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

### 8. Enterprise data-security example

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

### 9. Decisions, capacity and migration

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

### 10. Interview Q&A

**Q1. Separate physical DB mandatory?** No. Data ownership and access isolation are the essential constraints.

**Q2. Can services share PostgreSQL?** Yes, with private schemas/databases and enforced permissions. Resource and failure domains remain shared.

**Q3. Can one service own multiple DBs?** Yes. Storage follows access patterns and ownership.

**Q4. Can replicas share DB?** Yes, replicas of one logical service are not separate ownership boundaries.

**Q5. How to handle distributed transactions?** Saga when compensations and intermediate state are acceptable; 2PC only if compatible participants and strict atomicity justify it.

**Q6. How to generate reports?** API composition, materialized projections, CDC pipelines or analytical warehouses.

**Q7. Is eventual consistency mandatory everywhere?** No; local ACID transactions still work. Cross-service coordination often introduces asynchronous consistency.

**Q8. Can services copy other service data?** Yes, via authorized APIs/events, while preserving the source service as authoritative.

**Interview answer:** I distinguish logical data isolation from physical isolation, select boundaries based on business ownership and NFRs, and handle cross-service reads, consistency and event publication explicitly using composition, projections, Saga, Outbox and idempotency.

### References

- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Chris Richardson: Database per Service](https://microservices.io/patterns/data/database-per-service.html)
- [AWS: Database-per-service](https://docs.aws.amazon.com/prescriptive-guidance/latest/modernization-data-persistence/database-per-service.html)

[Back to table of contents](#table-of-contents)


---

<a id="pattern-03"></a>

## 03. Circuit Breaker Pattern

### 1. Problem and definition

Circuit Breaker prevents repeated calls to a failing or slow dependency. It detects degradation, temporarily rejects calls and permits controlled recovery. Its purpose is to limit cascading failures, not prevent every failure.

```mermaid
flowchart LR
    C[Client: 100 RPS] --> O[Order Service: 200 workers]
    O --> P[Payment Service: unresponsive]
    P -. 30 second timeouts .-> O
    O --> F[Thread pool exhaustion]
```

Worked example using Little's Law (offered concurrency = arrival rate × duration): 100 RPS × 0.05 s = 5 normal concurrent requests; 100 × 30 = 3,000 offered concurrent requests during outage. With 200 blocking workers and no completions, the pool can initially fill in 200/100 = 2 seconds. A breaker cannot necessarily protect against that first burst: configure short timeouts and concurrency limits too.

### 2. State machine

```mermaid
stateDiagram-v2
    [*] --> CLOSED
    CLOSED --> OPEN: failure or slow-call threshold reached
    OPEN --> HALF_OPEN: wait duration elapsed
    HALF_OPEN --> CLOSED: sufficient successful probes
    HALF_OPEN --> OPEN: recovery probes fail threshold
```

| State | Behavior |
|---|---|
| CLOSED | Permit calls; record outcomes and durations |
| OPEN | Reject new calls immediately; CallNotPermittedException |
| HALF_OPEN | Permit limited probes; evaluate recovery |

Worked example: 10-call window, minimum 10 calls, 50% failure threshold, 30 seconds open, four recovery probes. Sequence S,S,F,S,F,S,S,F,S,F = 40% failed; next failure evicts oldest success, yielding 50% and opening circuit. During OPEN, calls fail fast. After wait, four probes are allowed; if two fail (50%), reopen. If all succeed, close. Actual recovery rules include slow-call thresholds and implementation-specific timing.

### 3. Internal implementation: Resilience4j

Count-based window stores outcomes of the last N calls. Time-based window aggregates calls into one-second buckets covering the last N seconds. Both use subtract-on-evict and pre-aggregated metrics, providing O(1) snapshot retrieval and O(N) storage. State transitions use AtomicReference and sliding-window updates are synchronized. The actual remote invocation occurs outside the synchronized section.

| Metric | Calculation | Example |
|---|---|---|
| Failure rate | Failed / recorded calls × 100 | 5/10 = 50% |
| Slow-call rate | Slow / recorded calls × 100 | 15/20 = 75% |

A service returning HTTP 200 for every call can still open the circuit if enough calls are slow. E.g. 15 of 20 calls exceed one second and slow threshold is 70%; 75% triggers open even if failure rate is only 10%.

The sliding window is not a concurrency limit. With a window of 20, 200 concurrent invocations can be permitted while CLOSED.

### 4. Spring Boot and Resilience4j

```xml
<dependency>
    <groupId>io.github.resilience4j</groupId>
    <artifactId>resilience4j-spring-boot3</artifactId>
    <version>${resilience4j.version}</version>
</dependency>
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-aop</artifactId>
</dependency>
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
```

Assume Spring Web and compatible versions are configured.

```yaml
resilience4j:
  circuitbreaker:
    instances:
      paymentService:
        slidingWindowType: COUNT_BASED
        slidingWindowSize: 20
        minimumNumberOfCalls: 10
        failureRateThreshold: 50
        slowCallRateThreshold: 70
        slowCallDurationThreshold: 1s
        waitDurationInOpenState: 30s
        permittedNumberOfCallsInHalfOpenState: 5
        maxWaitDurationInHalfOpenState: 10s
        automaticTransitionFromOpenToHalfOpenEnabled: true
        ignoreExceptions:
          - org.springframework.web.client.HttpClientErrorException
        registerHealthIndicator: true
  bulkhead:
    instances:
      paymentService:
        maxConcurrentCalls: 20
        maxWaitDuration: 0ms
```

Ignoring all HTTP 4xx errors is a simplified example. Treat 429 and authorization/configuration failures according to actual policies. Tune thresholds based on traffic, SLOs and dependency health, not generic defaults. Configuring a bulkhead is not sufficient to apply it: decorate the operation or use `@Bulkhead` with deliberate ordering.

```java
@Configuration
public class HttpClientConfig {
    @Bean
    RestClient paymentRestClient() {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(500);
        factory.setReadTimeout(2000);
        return RestClient.builder()
            .baseUrl("http://payment-service:8080")
            .requestFactory(factory).build();
    }
}

@Service
public class PaymentClient {
    private final RestClient restClient;
    public PaymentClient(RestClient paymentRestClient) {
        this.restClient = paymentRestClient;
    }
    @CircuitBreaker(name = "paymentService", fallbackMethod = "fallback")
    public PaymentResponse getPaymentStatus(UUID orderId) {
        return restClient.get().uri("/payments/orders/{id}", orderId)
            .retrieve().body(PaymentResponse.class);
    }
    private PaymentResponse fallback(UUID id, CallNotPermittedException ex) {
        return new PaymentResponse(id, "UNKNOWN");
    }
    private PaymentResponse fallback(UUID id, HttpServerErrorException ex) {
        return new PaymentResponse(id, "UNKNOWN");
    }
    private PaymentResponse fallback(UUID id, ResourceAccessException ex) {
        return new PaymentResponse(id, "UNKNOWN");
    }
}
public record PaymentResponse(UUID orderId, String status) {}
```

Never report SUCCESS for an unknown payment. The breaker does not impose timeouts or cancel in-flight calls. Configure network timeouts and overall deadlines separately. Self-invocation of an annotated method bypasses ordinary Spring AOP proxy interception; use a separate managed bean or programmatic decorator.

```mermaid
flowchart TD
    A[Caller] --> B[Spring AOP proxy]
    B --> C{Breaker permits call?}
    C -->|No| D[CallNotPermittedException]
    C -->|Yes| E[Execute HTTP call]
    E --> F[Record duration and outcome]
    F --> G{Exception?}
    G -->|No| H[Return response]
    G -->|Yes| I[Safe fallback or propagate]
    D --> I
```

Programmatic API (use an undecorated client to avoid double wrapping):

```java
var config = CircuitBreakerConfig.custom()
    .failureRateThreshold(50)
    .slidingWindowSize(20)
    .minimumNumberOfCalls(10)
    .waitDurationInOpenState(Duration.ofSeconds(30))
    .permittedNumberOfCallsInHalfOpenState(5).build();
var registry = CircuitBreakerRegistry.of(config);
var breaker = registry.circuitBreaker("paymentService");
Supplier<PaymentResponse> call = CircuitBreaker.decorateSupplier(
    breaker, () -> rawClient.getPaymentStatus(orderId));
PaymentResponse response = call.get();
```

### 5. Complementary resilience patterns

| Pattern | Responsibility |
|---|---|
| Timeout | Bound duration of attempts |
| Retry | Recover transient faults |
| Circuit Breaker | Reject calls to unhealthy dependency |
| Bulkhead | Bound concurrent resource use |
| Rate Limiter | Bound arrival frequency |
| Fallback | Provide safe degraded outcome |

```mermaid
flowchart TD
    R[Request] --> Y[Bounded retry]
    Y --> C[Circuit Breaker]
    C --> B[Bulkhead]
    B --> T[Timeout]
    T --> P[Remote service]
```

Ordering is illustrative. Outer retry can make the breaker measure attempts rather than logical requests. Exclude circuit-open exceptions from immediate retries. With three retry-enabled boundaries and three total attempts per boundary, worst-case deepest-service calls = 3^3 = 27. Use backoff, jitter, retry budgets and idempotency keys. Do not blindly retry a timed-out charge: a response may be lost after success.

### 6. Kubernetes, mesh and application-level resilience

```mermaid
flowchart TD
    O1[Order Pod 1: OPEN] -. blocked .-> S[Payment Service]
    O2[Order Pod 2: CLOSED] --> S
    O3[Order Pod 3: HALF_OPEN] --> S
    S --> P1[Payment Pod 1]
    S --> P2[Payment Pod 2]
```

Resilience4j stores state per JVM. Replicas can have different views; restarting loses local history. Prefer local breakers unless a global limit warrants distributed coordination. A global OPEN state may block healthy regions. 100 caller pods × five probes = 500 potential recovery requests; control probe concurrency and stagger recovery where possible.

Envoy/Istio circuit-breaking mechanisms such as connection limits, pending-request limits and outlier detection are not identical to Resilience4j's three-state machine. Mesh is language-independent; application logic can classify business failures and choose safe domain fallbacks. Avoid duplicate retries at both layers.

### 7. Data-security example

```mermaid
flowchart LR
    T[Tokenization] --> B1[OPEN breaker]
    T --> B2[CLOSED breaker]
    T --> B3[CLOSED breaker]
    B1 -. blocked .-> K[Key Management]
    B2 --> P[Policy Service]
    B3 --> A[Audit Service]
```

Use fail-closed behavior when cryptographic key authorization or required policies cannot be verified. Cached policies only where security permits and revocation freshness is addressed. Audit buffering must satisfy compliance requirements. Analytics may return stale/partial results. Do not sacrifice security for availability.

### 8. Decisions and production monitoring

Classify connection errors, timeouts and HTTP 5xx as dependency failures; insufficient funds is a valid business outcome, not a broken service. HTTP 400/404 usually should not trip a breaker; 429 depends on quota/overload policy. Group breakers by meaningful failure domains (read, write, refund) without fragmenting statistics excessively. OPEN should not ordinarily cause Kubernetes liveness restart. Evaluate readiness dependencies separately.

| Metric | Purpose |
|---|---|
| resilience4j.circuitbreaker.state | State |
| resilience4j.circuitbreaker.failure.rate | Failure percentage |
| resilience4j.circuitbreaker.slow.call.rate | Slow-call percentage |
| resilience4j.circuitbreaker.calls | Outcomes/duration |
| resilience4j.circuitbreaker.not.permitted.calls | Rejections |
| resilience4j.circuitbreaker.buffered.calls | Window measurements |

Prometheus names differ. Correlate sustained OPEN, oscillation, fallbacks, pool utilization and latency; test dependency hangs, errors and recovery. Trade-off: thresholds can block healthy endpoints, and the initial burst still requires protection. Benefits: fail fast, isolation and controlled recovery.

### 9. Interview Q&A

**Q1. Is Resilience4j thread-safe?** Yes, atomic state and synchronized stats, while remote calls execute concurrently.

**Q2. What about in-flight calls?** Opening the circuit does not automatically cancel them.

**Q3. Can HTTP 200 cause OPEN?** Yes, when slow-call rate reaches threshold.

**Q4. What happens on pod restart?** Local breaker state normally resets.

**Q5. Does it guarantee HA?** No. It improves fault isolation.

**Q6. Can retry and breaker coexist?** Yes, with bounded retries, correct order and exception policy.

**Q7. Does recovery require a health-check thread?** Not necessarily. Half-open calls commonly test recovery. Automatic state-transition scheduling is optional.

**Q8. What about low traffic?** Minimum call count may not be met; tune windows accordingly.

**Q9. Virtual threads?** They reduce platform-thread blocking costs, not downstream capacity or connection exhaustion.

**Q10. Additional Resilience4j states?** METRICS_ONLY, DISABLED, FORCED_OPEN.

**Interview answer:** I use dependency-scoped breakers based on failure and slow-call rates, combine them with timeouts, bulkheads and bounded retries, and design safe domain-specific fallback and observability. I prefer per-replica state unless a shared constraint warrants global coordination.

### References

- [Resilience4j Circuit Breaker](https://resilience4j.readme.io/docs/circuitbreaker)
- [Spring Boot integration](https://resilience4j.readme.io/docs/getting-started-3)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)

[Back to table of contents](#table-of-contents)


---

<a id="pattern-04"></a>

## 04. Service Discovery Pattern

### 1. Definition and problem

Dynamic service discovery decouples a logical service identity from changing network endpoints. Pods/VMs restart, relocate and scale; hardcoded IPs become stale. Discovery supplies endpoint information; health monitoring and load balancing complement it.

```mermaid
flowchart LR
    O[Order Service] -->|Hardcoded IP| P1[Payment 10.0.1.11]
    O -->|Hardcoded IP| P2[Payment 10.0.1.12]
    O -. Stale IP .-> P3[Terminated Payment 10.0.1.13]
```

### 2. Client-side vs server-side discovery

```mermaid
flowchart TD
    subgraph Caller[Order Service]
      D[Discovery client] --> L[Client-side load balancer]
    end
    D <-->|Cached registry data| E[Eureka Registry]
    L -->|Direct HTTP call| P1[Payment P1]
    L --> P2[Payment P2]
    L --> P3[Payment P3]
    P1 -. Registration and heartbeats .-> E
    P2 -. Registration and heartbeats .-> E
    P3 -. Registration and heartbeats .-> E
```

```mermaid
flowchart TD
    O[Order Service] --> S[Stable infrastructure endpoint]
    S --> P1[Payment P1]
    S --> P2[Payment P2]
    S --> P3[Payment P3]
```

| Aspect | Client-side | Infrastructure-managed |
|---|---|---|
| Select backend | Application | Infrastructure |
| Client dependencies | Discovery/load balancer library | Usually standard networking |
| Examples | Eureka + Spring Cloud LoadBalancer | Kubernetes Service, AWS ALB |
| Network hop | Direct call | Implementation-dependent |
| Flexibility | Client policies | Infrastructure policies |

Service Registry stores names, endpoints, instance IDs, status and metadata; Discovery Client retrieves/caches data. Registry is control plane, not business request path.

### 3. Java/Spring Boot and Eureka

Use compatible Spring Cloud BOM and Spring Boot versions. Start development registry:

```xml
<dependency>
    <groupId>org.springframework.cloud</groupId>
    <artifactId>spring-cloud-starter-netflix-eureka-server</artifactId>
</dependency>
```

```java
@SpringBootApplication
@EnableEurekaServer
public class DiscoveryServerApplication {
    public static void main(String[] args) {
        SpringApplication.run(DiscoveryServerApplication.class, args);
    }
}
```

```yaml
server:
  port: 8761
spring:
  application:
    name: discovery-server
eureka:
  client:
    register-with-eureka: false
    fetch-registry: false
```

Payment Service adds `spring-cloud-starter-netflix-eureka-client`:

```yaml
spring:
  application:
    name: payment-service
server:
  port: 8081
eureka:
  client:
    service-url:
      defaultZone: http://localhost:8761/eureka/
  instance:
    instance-id: ${spring.application.name}:${server.port}
    prefer-ip-address: true
```

```java
@RestController
@RequestMapping("/payments")
public class PaymentController {
    @Value("${server.port}") private int port;
    @GetMapping("/{orderId}")
    public PaymentResponse getPayment(@PathVariable String orderId) {
        return new PaymentResponse(orderId, "SUCCESS", port);
    }
}
public record PaymentResponse(String orderId, String status, int servedByPort) {}
```

```bash
java -jar payment-service.jar --server.port=8081
java -jar payment-service.jar --server.port=8082
java -jar payment-service.jar --server.port=8083
```

Run in separate terminals. The registry dashboard at http://localhost:8761 lists the three instances. Production requires secure HA registry infrastructure. Order Service adds Eureka client and `spring-cloud-starter-loadbalancer` and uses the same Eureka URL.

```java
@Configuration
public class ClientConfig {
    @Bean @LoadBalanced
    RestClient.Builder restClientBuilder() {
        return RestClient.builder();
    }
}
@Service
public class PaymentClient {
    private final RestClient restClient;
    public PaymentClient(@LoadBalanced RestClient.Builder builder) {
        restClient = builder.build();
    }
    public PaymentResponse getPayment(String orderId) {
        return restClient.get()
            .uri("http://payment-service/payments/{id}", orderId)
            .retrieve().body(PaymentResponse.class);
    }
}
```

```mermaid
flowchart TD
    A[Order Service] --> B[RestClient interceptor]
    B --> C[ServiceInstanceListSupplier]
    C --> D[Spring Cloud LoadBalancer]
    D --> E[Reconstruct URI with selected host and port]
    E --> F[HTTP invocation]
```

Worked simulation: initial endpoints 8081,8082,8083; illustrative round robin picks P1,P2,P3,P1. After P2 removal and convergence only P1/P3 are eligible; new P4 joins the list. Actual caches and failure detection delay convergence.

### 4. Eureka internal lifecycle

| Operation | Typical REST endpoint |
|---|---|
| Register | POST /eureka/apps/{app} |
| Heartbeat | PUT /eureka/apps/{app}/{id} |
| Fetch registry | GET /eureka/apps |
| Deregister | DELETE /eureka/apps/{app}/{id} |

Typical default heartbeat 30s, lease expiration 90s, registry fetch 30s; verify against your release. Last heartbeat at 60s: lease is eligible for expiration around 150s in the simple model. Eviction scheduling, self-preservation and cache refresh can delay removal. A process being registered does not guarantee readiness or business health.

Self-preservation suppresses lease eviction when renewals fall too far below expected rate, protecting against mass removal during network partitions while allowing stale entries. Eureka is AP-oriented: availability/cached information may be preferred to immediate registry consistency. During registry outage existing clients can use cache, but new instances may not be discoverable and stale endpoints can persist.

### 5. Kubernetes native discovery

Usually no Eureka is needed for applications running entirely in Kubernetes.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: payment-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: payment-service
  template:
    metadata:
      labels:
        app: payment-service
    spec:
      containers:
        - name: payment-service
          image: payment-service:1.0
          ports:
            - containerPort: 8080
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: 8080
            periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: payment-service
spec:
  type: ClusterIP
  selector:
    app: payment-service
  ports:
    - port: 80
      targetPort: 8080
      protocol: TCP
```

Assume image and readiness endpoint are available.

```mermaid
flowchart TD
    O[Order Pod] <-->|DNS query and ClusterIP| D[CoreDNS]
    O --> S[Service virtual IP 10.96.10.50:80]
    S --> N[kube-proxy rules or alternative dataplane]
    N --> P1[10.244.1.11:8080]
    N --> P2[10.244.2.12:8080]
    N --> P3[10.244.3.13:8080]
    E[EndpointSlices] -. Endpoint changes .-> N
```

```java
@Service
public class PaymentClient {
    private final RestClient restClient = RestClient.builder()
        .baseUrl("http://payment-service").build();
    public PaymentResponse getPayment(String orderId) {
        return restClient.get().uri("/payments/{id}", orderId)
            .retrieve().body(PaymentResponse.class);
    }
}
```

DNS resolves service name to virtual IP; dataplane routes new connections to eligible backend endpoints. EndpointSlice controllers track backends and readiness. ClusterIP is not attached to an individual pod. DNS lookup alone does not select backend for a normal Service. A Kubernetes Service may be implemented via rules/eBPF rather than a separate proxy process.

| Scope | Example |
|---|---|
| Same namespace | payment-service |
| Different namespace | payment-service.finance |
| FQDN (default cluster domain) | payment-service.finance.svc.cluster.local |

NetworkPolicies must permit connectivity. Readiness prevents ordinary traffic to unready endpoints; handle graceful termination and connection draining. HPA scaling from 3 to 6 updates eligible endpoints as pods become ready while ClusterIP normally remains unchanged.

### 6. ClusterIP vs headless Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: payment-headless
spec:
  clusterIP: None
  selector:
    app: payment-service
  ports:
    - port: 8080
      targetPort: 8080
```

```mermaid
flowchart TD
    C1[Client] --> D1[DNS returns ClusterIP]
    D1 --> V[Virtual IP and service dataplane]
    V --> P1[Pod 1]
    V --> P2[Pod 2]
    C2[Headless client] --> D2[DNS returns endpoint IPs]
    D2 --> Q1[Pod 1]
    D2 --> Q2[Pod 2]
```

| Aspect | ClusterIP | Headless |
|---|---|---|
| Virtual IP | Yes | No |
| DNS | Service IP | Backend IPs |
| Selection | Infrastructure | Client/resolver |
| Use | Stateless REST | Stateful cluster peer discovery |

Useful for Kafka, Cassandra and stateful DB peer discovery. Headless DNS does not guarantee equal request distribution. DNS cache TTL and persistent connections matter for freshness. With ordinary Service, a single HTTP keep-alive connection can carry 100 requests to the same pod, and HTTP/2 or gRPC can multiplex requests. Do not assume per-request round robin; evaluate L7 mesh or endpoint-aware clients if needed.

### 7. Discovery vs mesh vs gateway

```mermaid
flowchart LR
    C[External client] --> G[API Gateway]
    G --> O[Order Service]
    O --> M1[Mesh proxy]
    M1 -->|mTLS and traffic policy| M2[Mesh proxy]
    M2 --> P[Payment Service]
    D[Discovery and control plane] -. Endpoints .-> M1
    D -. Endpoints .-> M2
```

Discovery answers where services are, mesh governs how services communicate, gateway manages external access. Example data-security platform: BDT invokes `tokenization-service`, `key-management-service` and `policy-service`; tokenization scales from 5 to 20 replicas without changing its logical name. Discovery is not authentication: enforce mTLS, identity, NetworkPolicies and resource-level authorization. Illustrative only.

| Technology | Fit |
|---|---|
| Eureka | Spring/VM registry, cached leases |
| Consul | Hybrid discovery, health and DNS |
| ZooKeeper | Coordination and ephemeral nodes |
| Kubernetes | Cloud-native Services/DNS/EndpointSlices |
| AWS Cloud Map | AWS discovery |

### 8. Architecture decisions, monitoring and troubleshooting

Prefer native discovery for Kubernetes; evaluate cross-platform registries for hybrid use. HA registry, cache and circuit breakers help tolerate control-plane outages. Process health, network reachability, readiness and business success are different. During rolling upgrades, maintain backward compatibility, probes and graceful shutdown; use separate routing policy for canary percentages. Do not globally disable JVM DNS caching without measuring consequences.

```bash
kubectl get svc payment-service
kubectl get pods -l app=payment-service
kubectl get endpointslice -l kubernetes.io/service-name=payment-service
kubectl describe svc payment-service
kubectl describe pod <pod-name>
kubectl get networkpolicy
# Run DNS and HTTP diagnostics from appropriate client/diagnostic pod:
nslookup payment-service
curl http://payment-service/actuator/health
```

```mermaid
flowchart TD
    A[Invocation fails] --> B{DNS resolves?}
    B -->|No| C[Check DNS and name]
    B -->|Yes| D{Ready endpoints?}
    D -->|No| E[Selectors and readiness]
    D -->|Yes| F{TCP succeeds?}
    F -->|No| G[Ports and network policies]
    F -->|Yes| H[HTTP status, auth, traces and latency]
```

Monitor ready/registered endpoints, registry refresh, heartbeat and DNS errors, DNS latency, connection failures, requests per pod and endpoint propagation delay. Compare HPA/deployments with breaker and error metrics. Benefits: dynamic scaling, no hardcoded IP, simpler deployments; costs: discovery dependencies, stale cache, detection delays, security and distribution pitfalls.

### 9. Interview Q&A

**Q1. Registry vs discovery?** Registry maintains information; discovery is the mechanism for locating services.

**Q2. Does each request pass through Eureka?** No; clients cache registry and call targets directly.

**Q3. Is Eureka a load balancer?** No; Spring Cloud LoadBalancer selects instances.

**Q4. Eureka inside K8s?** Usually redundant unless hybrid/legacy constraints justify it.

**Q5. Does CoreDNS balance requests?** Normal Service DNS returns VIP; dataplane selects endpoints.

**Q6. All pods unready?** DNS can resolve, but no normal eligible endpoints; connection failure or timeout is possible.

**Q7. Heartbeat vs readiness?** Lease renewal versus eligibility for traffic.

**Q8. Multiple API versions?** Yes during rolling deployments; preserve compatibility.

**Q9. Kafka discovery?** Producers/consumers discover brokers through Kafka metadata, not individual consumers.

**Q10. Discovery vs breaker?** Discovery locates endpoints; breaker protects calls to failing/slow dependencies.

**Q11. ClusterIP tied to pod?** No, service virtual IP is independent of pod lifecycle.

**Q12. Strict round robin?** Not guaranteed; connection reuse and dataplane matter.

**Interview answer:** I separate logical identity from endpoints, select client-side or native infrastructure discovery based on deployment, and design for health freshness, HA, connection behavior, version compatibility, security and resilience. I avoid unnecessary registries in Kubernetes.

### References

- [Spring Cloud Netflix](https://docs.spring.io/spring-cloud-netflix/reference/spring-cloud-netflix.html)
- [Spring Cloud LoadBalancer](https://docs.spring.io/spring-cloud-commons/reference/spring-cloud-commons/loadbalancer.html)
- [Kubernetes Services](https://kubernetes.io/docs/concepts/services-networking/service/)
- [Kubernetes DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)

[Back to table of contents](#table-of-contents)


---

<a id="pattern-05"></a>

## 05. Event Sourcing Pattern

### 1. Definition and problem

Event Sourcing persists immutable, ordered domain events as the authoritative source of business state. Current state is reconstructed by replaying those events. A CRUD database may maintain history separately, but that does not automatically make it event-sourced.

| Version | Event | Amount | Reconstructed balance |
|---:|---|---:|---:|
| 1 | AccountOpened | +10,000 | 10,000 |
| 2 | MoneyDeposited | +5,000 | 15,000 |
| 3 | MoneyWithdrawn | -3,000 | 12,000 |
| 4 | MoneyDeposited | +2,000 | 14,000 |
| 5 | MoneyWithdrawn | -2,000 | 12,000 |

CRUD overwrites the balance; Event Sourcing preserves the historical sequence. Replaying up to version 2 yields ₹15,000; version 5 yields ₹12,000. A further deposit of ₹2,000 appends version 6 with balance ₹14,000. A withdrawal of ₹20,000 would be rejected without appending a successful withdrawal event.

```mermaid
flowchart LR
    E1[Opened +10k] --> E2[Deposit +5k]
    E2 --> E3[Withdraw 3k]
    E3 --> E4[Deposit +2k]
    E4 --> E5[Withdraw 2k]
    E5 --> S[Derived balance 12k]
```

### 2. Architecture and terminology

```mermaid
flowchart TD
    C[WithdrawMoney command] --> H[Command Handler]
    H --> A[Aggregate: enforce invariants]
    E[(Event Store)] -->|Rehydrate| A
    A -->|Append MoneyWithdrawn| E
    E --> P[Projection handler]
    P --> R[(Read DB)]
    E --> B[Event publisher]
    B --> K[Kafka or other consumers]
```

| Command | Event | State |
|---|---|---|
| Intention, can be rejected | Immutable past fact | Derived condition |
| WithdrawMoney | MoneyWithdrawn | balance = 12000 |
| RotateKey | KeyRotated | key version = 2 |
| CompleteBatchJob | BatchJobCompleted | status = COMPLETED |

Apply historical events deterministically; do not re-run current command-validation rules on old facts. Event Sourcing and CQRS are independent patterns.

### 3. PostgreSQL event store

```sql
CREATE TABLE domain_events (
    event_id UUID PRIMARY KEY,
    aggregate_id UUID NOT NULL,
    aggregate_type VARCHAR(100) NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    event_version BIGINT NOT NULL CHECK (event_version > 0),
    schema_version INTEGER NOT NULL DEFAULT 1,
    payload JSONB NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (aggregate_id, event_version)
);
SELECT * FROM domain_events
WHERE aggregate_id = :account_id ORDER BY event_version;
```

Assume aggregate IDs are globally unique; otherwise include aggregate type in identity/constraints. Version orders events per aggregate; schema version describes payload format. Metadata may contain correlation ID, actor and trace IDs. Restrict runtime roles to append/read; apply controlled retention/privacy policies separately.

```json
{
  "aggregateId": "7f38a2f1-c1b7-49dc-8f17-35b8c381a101",
  "aggregateType": "BankAccount",
  "eventType": "MoneyWithdrawn",
  "eventVersion": 3,
  "schemaVersion": 1,
  "payload": {"amount": 3000, "currency": "INR"},
  "metadata": {"correlationId": "TXN-10001"}
}
```

### 4. Java 21 and Spring Boot implementation

```java
public sealed interface AccountEvent
    permits AccountOpened, MoneyDeposited, MoneyWithdrawn {
    BigDecimal amount();
}
public record AccountOpened(BigDecimal amount) implements AccountEvent {}
public record MoneyDeposited(BigDecimal amount) implements AccountEvent {}
public record MoneyWithdrawn(BigDecimal amount) implements AccountEvent {}

public final class BankAccount {
    private BigDecimal balance = BigDecimal.ZERO;
    private long version = 0;
    public static BankAccount reconstruct(List<AccountEvent> events) {
        BankAccount account = new BankAccount();
        events.forEach(account::apply);
        return account;
    }
    public AccountEvent withdraw(BigDecimal amount) {
        if (version == 0) throw new IllegalStateException("Account does not exist");
        if (amount.signum() <= 0) throw new IllegalArgumentException("Positive amount required");
        if (balance.compareTo(amount) < 0) throw new IllegalStateException("Insufficient funds");
        return new MoneyWithdrawn(amount);
    }
    public void apply(AccountEvent event) {
        balance = switch (event) {
            case AccountOpened e -> e.amount();
            case MoneyDeposited e -> balance.add(e.amount());
            case MoneyWithdrawn e -> balance.subtract(e.amount());
        };
        version++;
    }
    public BigDecimal getBalance() { return balance; }
    public long getVersion() { return version; }
}

public interface AccountEventStore {
    List<AccountEvent> load(UUID accountId);
    void append(UUID accountId, long expectedVersion, AccountEvent event);
}
```

```java
@Repository
public class PostgresEventStore implements AccountEventStore {
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    public PostgresEventStore(JdbcTemplate jdbc, ObjectMapper mapper) {
        this.jdbc = jdbc;
        this.mapper = mapper;
    }
    public void append(UUID id, long expectedVersion, AccountEvent event) {
        jdbc.update("""
            INSERT INTO domain_events (event_id, aggregate_id, aggregate_type,
               event_type, event_version, payload)
            VALUES (?, ?, ?, ?, ?, CAST(? AS JSONB))
            """, UUID.randomUUID(), id, "BankAccount",
            event.getClass().getSimpleName(), expectedVersion + 1, serialize(event));
    }
    public List<AccountEvent> load(UUID id) {
        return jdbc.query("""
            SELECT event_type, schema_version, payload FROM domain_events
            WHERE aggregate_id = ? ORDER BY event_version
            """, (rs, row) -> deserialize(rs.getString("event_type"),
                rs.getInt("schema_version"), rs.getString("payload")), id);
    }
    // Explicit allowlisted event mapping, upcasters and serialization omitted.
}
@Service
public class WithdrawMoneyHandler {
    private final AccountEventStore eventStore;
    public WithdrawMoneyHandler(AccountEventStore eventStore) { this.eventStore = eventStore; }
    @Transactional
    public void handle(UUID accountId, BigDecimal amount) {
        BankAccount account = BankAccount.reconstruct(eventStore.load(accountId));
        AccountEvent event = account.withdraw(amount);
        eventStore.append(accountId, account.getVersion(), event);
    }
}
```

This simplified append assumes a contiguous stream and callers loading the current version; robust stores enforce expected current version atomically (e.g., stream-version row compare-and-set). A unique stream/version constraint detects concurrent appends at the same next version. Multi-event appends, command idempotency and validated opening/deposit commands are omitted.

### 5. Optimistic concurrency

```mermaid
sequenceDiagram
    participant A as Thread A
    participant DB as Event Store
    participant B as Thread B
    A->>DB: Load v5, balance 10k
    B->>DB: Load v5, balance 10k
    A->>DB: Append v6 withdraw 8k
    DB-->>A: Commit, balance 2k
    B->>DB: Append v6 withdraw 7k
    DB-->>B: Unique version conflict
    B->>DB: Reload v6
    DB-->>B: Balance 2k; reject command
```

Rollback conflicting transaction, start a fresh transaction, reload, revalidate command and append only if valid. Never increment the version and blindly retry the same event. For hot aggregates evaluate serialized writers, row locks, partitioned ownership or domain decomposition. Aggregate version and command idempotency solve different issues.

### 6. Snapshots and replay performance

```mermaid
flowchart LR
    E[Historical events 1 to 999900] --> S[Snapshot v999900]
    S --> R[Replay remaining 100 events]
    R --> A[Current aggregate v1000000]
```

```sql
CREATE TABLE aggregate_snapshots (
    aggregate_id UUID NOT NULL,
    aggregate_version BIGINT NOT NULL,
    schema_version INTEGER NOT NULL,
    snapshot_data JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (aggregate_id, aggregate_version)
);
SELECT * FROM domain_events
WHERE aggregate_id = :id AND event_version > :snapshot_version
ORDER BY event_version;
```

Worked example: 1 million events × 10 microseconds = 10 seconds CPU replay. Snapshot load 5 ms + 100 × 10 microseconds = 6 ms; theoretical speedup ~1,667×, excluding DB fetch/network/serialization. Snapshots are disposable optimization, not authoritative history. Select compatible snapshot schema; regenerate when needed.

### 7. Kafka vs event store

| Feature | Kafka | Aggregate event store |
|---|---|---|
| Ordering | Partition | Aggregate stream |
| Replay | Offset-based | Stream history |
| Expected version | Not built in | Typically supported |
| Indexed aggregate lookup | Not native | Typically supported |
| Retention | Configurable | Domain history policy |
| Snapshots | App-managed | Store/framework-dependent |

```mermaid
flowchart TD
    A[Account Service] --> T[PostgreSQL transaction]
    T --> E[(domain_events)]
    T --> O[(outbox_events)]
    O --> D[Debezium CDC]
    D --> K[Kafka: key aggregateId]
    K --> R[Projection]
    K --> N[Notification]
    K --> L[Analytics]
```

Kafka can be authoritative in specially designed stream architectures, but partition offsets are not an indexed per-aggregate lookup; compacted topics do not retain all historical events. Use reliable outbox/CDC, stable aggregate key and idempotent consumers; ordering can be affected by repartitioning or retries. Do not expose all internal events as integration contracts.

Event-driven architecture transports events even if CRUD tables remain authoritative. Audit logging records activity, including rejected commands; an event store records business facts needed for reconstruction. CDC captures database changes, not necessarily domain intent.

### 8. Evolution, corrections and side effects

Old events remain immutable. Schema upcasting translates historical payloads at read time. Example version 1 deposit amount only, version 2 adds currency; add INR only if historical records were known to use INR.

```java
public JsonNode upcastMoneyDeposited(JsonNode payload, int schemaVersion) {
    ObjectNode upgraded = (ObjectNode) payload.deepCopy();
    if (schemaVersion == 1) upgraded.put("currency", "INR");
    return upgraded;
}
```

Use explicit schema versions, compatibility rules and replay regression tests. Correct incorrect deposits using a new event: Opened 10k, Deposited 50k, DepositCorrection -45k yields 15k. Preserve original and correction.

```mermaid
flowchart TD
    E[Stored PaymentProcessed] --> R[Replay apply method]
    R --> S[Reconstruct balance only]
    E --> L[Live integration consumer]
    L --> I[Controlled idempotent side effects]
```

Never charge again, resend mail or reactivate revoked keys during replay. Use deterministic state transitions; live side effects belong in separate controlled workflows.

### 9. Security lifecycle example

```mermaid
stateDiagram-v2
    [*] --> CREATED: KeyCreated
    CREATED --> ACTIVE: KeyActivated
    ACTIVE --> ACTIVE: KeyRotated
    ACTIVE --> SUSPENDED: KeySuspended
    SUSPENDED --> ACTIVE: KeyReactivated
    ACTIVE --> REVOKED: KeyRevoked
    REVOKED --> DESTROYED: KeyDestroyed
```

Event sourcing can reconstruct which key version and policy were active historically. Never persist plaintext keys, credentials or sensitive customer payloads. Replay is not key recreation. Revocation authorization must use sufficiently authoritative current state; stale projections can be unsafe. This is illustrative.

### 10. Capacity, trade-offs and recovery

At 1,000 events/sec × 1 KB × 86,400 sec = 86.4 GB/day. At 365 days = 31.536 TB raw; three storage copies = 94.608 TB, excluding indexes, WAL, backups, snapshots and compression. Use decimal units. Select event retention and partitioning based on requirements; archive without undermining reconstruction. Privacy/erasure may require opaque identifiers, separate personal data and controlled deletion or cryptographic erasure (not a blanket compliance solution).

| Benefits | Costs |
|---|---|
| Historical reconstruction and auditability | Storage growth, schema evolution |
| Meaningful domain facts | Replay and snapshot complexity |
| Rebuildable derived models | Eventual consistency of projections |
| Optimistic concurrency | Hot-stream contention |

Rebuild a projection by creating a new index/table, capturing consistent replay/checkpoint, replaying history, catching up with new changes, validating invariants, switching query traffic and retaining a rollback window. Use command IDs and stable event IDs for idempotency; consumer dedup or version-aware updates. Monitor append latency, conflict rate, replay duration, events per replay, snapshot age, consumer/projection lag, serialization errors and disk use. Test projection rebuild regularly.

Use selectively for ledger, lifecycle, security policy, claims and inventory movements rather than simple CRUD configuration. Evaluate PostgreSQL, Axon, KurrentDB, Kafka, Debezium and read stores according to domain and operational capabilities.

### 11. Interview Q&A

**Q1. Same as CQRS?** No; event sourcing is persistence, CQRS is read/write separation.

**Q2. Is Kafka required?** No; durable event persistence is required.

**Q3. Can stored events change?** Normal business correction appends new events; exceptional privacy/retention remediation needs controlled procedures.

**Q4. Ordering?** Per-aggregate version; Kafka partition by aggregate where appropriate.

**Q5. Why not timestamps?** Clocks collide/drift; versions explicitly order and protect concurrent writes.

**Q6. Improve replay?** Snapshots, indexes, caching and bounded aggregates.

**Q7. Is it audit logging?** Business history is valuable, but rejected commands and infrastructure actions may require separate audit records.

**Q8. Prevent lost updates?** Correct atomic expected-version append and revalidation.

**Q9. Exactly once?** Not inherent; command and consumer idempotency needed.

**Q10. Projection lost?** Rebuild if retained history, upcasters and logic are sufficient.

**Q11. Does it violate ACID?** No; event appends can be ACID locally.

**Q12. CDC vs Event Sourcing?** CDC captures row changes; sourcing stores business facts as truth.

**Q13. Changed business rules?** Apply new rules to new commands, replay existing facts without retroactive validation.

**Q14. Hot aggregate?** Serialized writers, bounded retries, appropriate partitioning and domain design.

**Q15. Rehydration?** Restore aggregate from events and optionally a snapshot.

**Interview answer:** I select Event Sourcing for complex histories and reconstructable state, design explicit aggregate ordering and optimistic concurrency, make replay deterministic, and address snapshots, schema evolution, idempotency, privacy and operational cost. PostgreSQL can persist domain events, Kafka distributes integration events reliably through outbox or CDC.

### References

- [Azure Event Sourcing](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)
- [AWS Event Sourcing](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/event-sourcing-pattern.html)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)

[Back to table of contents](#table-of-contents)


---

<a id="pattern-06"></a>

## 06. CQRS — Command Query Responsibility Segregation

### 1. Definition and problem

CQRS separates the model responsible for changing business state (commands) from the model responsible for reading it (queries). Commands enforce invariants; queries optimize retrieval. CQRS does not require separate services, separate databases, Kafka or Event Sourcing.

Consider an order system: 100 creates/sec + 100 updates/sec = 200 writes/sec; 3,000 searches + 5,000 detail queries + 1,800 dashboard requests = 9,800 reads/sec. Reads are 98% of traffic. A shared normalized model may require expensive joins, indexes and aggregation that compete with writes for I/O, CPU and connections.

```mermaid
flowchart LR
    C[Client] --> S[CRUD Order Service]
    S --> M[Shared entity model]
    M --> D[(PostgreSQL reads and writes)]
```

### 2. Three implementation levels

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

### 3. Command and query models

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

### 4. Basic CQRS using Spring Boot and PostgreSQL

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

### 5. Distributed CQRS with PostgreSQL, Kafka and OpenSearch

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

### 6. Idempotent projection updates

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

### 7. Eventual consistency and read-your-writes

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

### 8. CQRS + Event Sourcing, replication and materialized views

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

### 9. Independent scaling

At 10,000 RPS, 98% read traffic: 9,800 reads and 200 writes/sec. Assume 500 reads/sec per query pod and 100 writes/sec per command pod. Minimum query replicas = ceil(9800/500) = 20; command = ceil(200/100) = 2. Total = 22 theoretical pods. Account for redundancy, spikes, database capacity, target latency and utilization headroom. HPA can scale separate deployments; projection scaling depends on Kafka partition count and sink capacity.

### 10. Enterprise data-security example

```mermaid
flowchart LR
    C[BDT command: create, start, pause, cancel] --> W[(Authoritative job state)]
    W --> K[Kafka job events]
    K --> P[Progress projection]
    P --> R[(Read DB or OpenSearch)]
    Q[BDT query: progress, history, dashboard] --> R
```

Illustrative dashboard: 10,000,000 records total, 7,500,000 processed, 7,495,000 successful and 5,000 failed; progress 75%. Aggregate progress events when appropriate instead of persisting every record update. Dashboard traffic must not overload job processing. Cancel/revoke/authorization commands must verify authoritative state. This is an illustrative security architecture.

### 11. Production decisions, recovery and monitoring

Read store outage should not stop command processing if command path is independent. Broker/CDC must retain updates, projection retries or pauses, queries degrade safely, then consumers catch up. Rebuild a new projection using a consistent snapshot/checkpoint and catch-up stream, validate counts and invariants, switch query traffic and retain rollback window. CRUD-based CQRS may need a fresh database snapshot; an outbox/Kafka topic may not retain complete history. Event Sourcing can enable full replay.

Separate `SCOPE_order.write` and `SCOPE_order.read`; enforce tenant, ownership and field-level policies too. Read model must not leak sensitive fields.

| Benefits | Costs |
|---|---|
| Independent scaling and read performance | Data duplication and synchronization |
| Simpler domain models and query DTOs | Extra code and operations |
| Flexible storage, security boundaries | Stale reads, projection rebuilds |

Monitor command/query throughput and P95/P99, outbox age, consumer lag, duplicate/out-of-order events, version gaps, projection visibility lag, reconciliation errors. Example freshness SLO: 99.9% of committed order changes visible within 2 seconds (illustrative). Kafka lag alone does not measure end-to-end query visibility. Use selectively for search, reporting, tracking and complex transaction domains, not every CRUD service.

### 12. Interview Q&A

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

### References

- [Microsoft Azure CQRS](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs)
- [Martin Fowler CQRS](https://martinfowler.com/bliki/CQRS.html)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)

[Back to table of contents](#table-of-contents)


---

<a id="pattern-07"></a>

## 07. Saga Pattern

### 1. Definition and problem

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

### 2. Forward execution and compensation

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

### 3. Choreography vs Orchestration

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

### 4. Java/Spring Boot/Kafka choreography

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

### 5. Transactional Outbox and Inbox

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

### 6. Durable orchestrator design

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

### 7. Compensable, pivot and retryable steps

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

### 8. Ambiguous outcomes and compensation failure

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

### 9. Saga vs Two-Phase Commit and ACID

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

### 10. Architect decisions and real-world example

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

### 11. Monitoring, advantages and disadvantages

Illustrative 10,000 Sagas/day: 9,720 completed (97.2%), 230 compensated, 42 running/pending, 8 require manual intervention. Track duration P95/P99, step retry counts, stuck saga age, compensation failure rate, unknown outcomes, duplicate commands, outbox lag and manual intervention. Propagate Saga ID, business ID, correlation/causation IDs and OpenTelemetry trace context. Reconstruct a workflow from durable state and event logs.

| Advantages | Disadvantages |
|---|---|
| Independent local transactions | Complex compensation |
| Long-running workflow support | Intermediate states and no global isolation |
| Heterogeneous service participation | Idempotency and recovery complexity |
| Avoid global DB locks | More operational/messaging dependencies |

### 12. Interview Q&A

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

### References

- [Chris Richardson: Saga](https://microservices.io/patterns/data/saga.html)
- [Microsoft Azure Saga](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)
- [AWS Saga Patterns](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-patterns.html)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)

[Back to table of contents](#table-of-contents)

---

<a id="pattern-08"></a>

## 08. Strangler Fig Pattern


### 1. Definition and problem

Strangler Fig is an incremental modernization strategy. Instead of replacing a legacy application in one cutover, new components progressively take over business capabilities. A stable entry point hides the coexistence of the legacy system and new services. The legacy system is retired when all required responsibilities and dependencies have been removed. The name refers to the plant that grows around an existing tree and can become self-supporting.

Consider a fifteen-year-old Java/JSP/Spring MVC/Hibernate monolith with a shared Oracle database. Its modules include Customer, Product, Order, Inventory, Payment, Shipping and Reporting. We want to modernize using Java 21, Spring Boot, PostgreSQL, Kafka and Kubernetes. A simultaneous rewrite risks undocumented business rules, regression defects, database migration failures, downtime, and a difficult rollback.

```mermaid
flowchart TD
    C[Web or mobile client] --> M
    subgraph M[Legacy Java Monolith]
        P[Product]
        O[Order]
        I[Inventory]
        Y[Payment]
        U[Customer]
        S[Shipping]
        R[Reporting]
    end
    M --> D[(Shared Oracle DB)]
```

### 2. Big bang versus incremental migration

| Parameter | Big Bang | Strangler Fig |
|---|---|---|
| Approach | All at once | Capability by capability |
| Business disruption | Potentially high | Generally lower |
| First production delivery | Longer | Earlier |
| Failure impact | Broad | Usually limited to migrated capability |
| Rollback | Difficult | Easier before data ownership transfers |
| Transitional infrastructure | Less prolonged coexistence | Two systems coexist |
| Operational complexity | Concentrated at cutover | Sustained during transition |
| Feedback | Late | Continuous |

The pattern reduces the scope of a single migration failure but does not eliminate risk. Two architectures must be operated, secured, tested and monitored while they coexist.

### 3. Transform, coexist, eliminate

First place a routing facade in front of the monolith, initially forwarding every request to it. Establish a stable external contract, authentication, routing and telemetry.

```mermaid
flowchart LR
    C[Client] --> G[API Gateway]
    G --> M[Legacy Monolith]
    M --> D[(Legacy DB)]
```

Next extract a business capability, such as Product Catalog. The gateway routes its APIs to the new service, while unmigrated operations continue on the monolith. During a read-model migration, CDC may copy legacy data to the new database while the legacy database remains authoritative.

```mermaid
flowchart TD
    C[Client] --> G[API Gateway]
    G -->|Product APIs| P[Product Service]
    G -->|Other APIs| M[Legacy Monolith]
    P --> PD[(PostgreSQL)]
    M --> LD[(Oracle)]
    LD -. Temporary CDC .-> PD
```

Repeat extraction for other bounded contexts. Finally retire the old system and its obsolete infrastructure after verifying dependencies, ownership, historical data and recovery obligations. The gateway can remain as a permanent API Gateway; only the migration-specific routing rules need to disappear.

```mermaid
flowchart TD
    C[Client] --> G[API Gateway]
    G --> P[Product Service]
    G --> O[Order Service]
    G --> I[Inventory Service]
    G --> Y[Payment Service]
    P --> PD[(Product DB)]
    O --> OD[(Order DB)]
    I --> ID[(Inventory DB)]
    Y --> YD[(Payment DB)]
```

### 4. Which module should be extracted first?

Use domain boundaries, dependency graphs, runtime telemetry, business impact, data ownership and change frequency. Do not simply split Java packages into services.

| Candidate | Coupling | Business criticality | Initial decision (illustrative) |
|---|---|---|---|
| Product Catalog | Low–medium | Medium | First candidate, especially reads |
| Reporting | Low–medium | Medium | Good read-only extraction candidate |
| Customer | Medium | Medium–high | After identity and PII contracts |
| Inventory | High | High | After reservation contracts |
| Order | High | High | After related boundaries mature |
| Payment | High | Very high | Later, with reconciliation and controls |

A first extraction should be valuable, sufficiently bounded and feasible to roll back. Sometimes the highest-value capability should go first even if it is complex; the table is a starting hypothesis, not a universal sequence. Establish domain ownership using DDD bounded contexts and analyze database tables, stored procedures, batch jobs, direct internal calls and external integrations.

### 5. Java/Spring Cloud Gateway routing implementation

A Spring Cloud Gateway Server WebFlux application can route requests by path and HTTP method. Choose compatible Spring Boot and Spring Cloud release trains. This example uses the Spring Cloud Gateway 4.x style Java route DSL; versions, authentication, timeouts and deployment details are omitted.

```xml
<dependency>
    <groupId>org.springframework.cloud</groupId>
    <artifactId>spring-cloud-starter-gateway</artifactId>
</dependency>
```

```java
@Configuration
public class MigrationRoutes {

    @Bean
    RouteLocator routes(RouteLocatorBuilder builder) {
        return builder.routes()
            .route("product-reads", r -> r
                .order(0)
                .path("/api/products", "/api/products/**")
                .and().method(HttpMethod.GET)
                .uri("http://product-service:8080"))
            .route("legacy", r -> r
                .order(100)
                .path("/api/**")
                .uri("http://legacy-monolith:8080"))
            .build();
    }
}
```

With this example, GET /api/products/1001 reaches Product Service. PUT /api/products/1001 and POST /api/orders still reach the monolith. The explicit order ensures the specific route precedes the catch-all. For Kubernetes, the hostnames are Service DNS names. Both services expose compatible paths or require an explicit rewrite/adapter. The gateway must preserve authentication and authorization, headers and error contracts; deploy it with redundancy.

```java
@RestController
@RequestMapping("/api/products")
public class ProductController {
    private final ProductQueryService queries;

    public ProductController(ProductQueryService queries) {
        this.queries = queries;
    }

    @GetMapping("/{id}")
    public ProductResponse find(@PathVariable UUID id) {
        return queries.findById(id);
    }
}

public record ProductResponse(UUID id, String name,
                              BigDecimal price) {}
```

Do not implement automatic fallback from a failed new-service write to a legacy write: the first operation may already have committed. Feature flags should route each logical operation to its designated owner, not retry unknown outcomes on another owner.

### 6. Anti-Corruption Layer (ACL) and internal monolith dependencies

Gateway routing intercepts external requests, but it does not intercept method calls inside a monolith. Suppose OrderModule calls the legacy ProductRepository directly. Even after external Product APIs are migrated, this call still uses the old database. Introduce a business interface and adapter, migrate internal callers, and ultimately remove direct legacy table access.

```mermaid
flowchart LR
    O[Legacy Order Module] --> A[ProductLookup Interface]
    A --> L[Remote Product Adapter - ACL]
    L --> P[New Product API]
    P --> D[(Product DB)]
```

```java
public interface ProductLookup {
    LegacyProduct find(UUID productId);
}

@Component
public class RemoteProductAdapter implements ProductLookup {
    private final RestClient client;

    public RemoteProductAdapter(RestClient.Builder builder) {
        this.client = builder
            .baseUrl("http://product-service:8080").build();
    }

    @Override
    public LegacyProduct find(UUID productId) {
        ProductResponse product = client.get()
            .uri("/api/products/{id}", productId)
            .retrieve().body(ProductResponse.class);
        if (product == null) {
            throw new IllegalStateException("Missing response");
        }
        return new LegacyProduct(product.id(), product.name(),
                                 product.price());
    }
}
```

The ACL translates data types, semantics, errors, identity and protocol where necessary. It protects the new domain model against legacy assumptions. Configure timeouts, circuit breakers and bulkheads. Remote calls introduce failure modes not present in in-process calls. Avoid long-running remote calls inside database transactions. Identify cycles and chatty calls before migration.

### 7. Database migration: single authoritative writer

This is often the most difficult part of Strangler Fig. Splitting routing does not split database ownership. A temporary shared database can be acceptable with a planned exit, but long-lived unrestricted shared access creates distributed-monolith coupling.

Suppose products live in the Oracle PRODUCTS table. The new PostgreSQL Product DB should become the authoritative owner eventually. First migrate read traffic while keeping all product writes on Oracle.

```mermaid
flowchart TD
    W[Product write requests] --> L[Legacy product module]
    L --> O[(Oracle - authoritative writer)]
    O --> C[CDC - snapshot and change stream]
    C --> K[Kafka]
    K --> A[Idempotent projection consumer]
    A --> P[(PostgreSQL - read copy)]
    R[Product GET requests] --> N[New Product Service]
    N --> P
```

#### Migration sequence

1. Inventory dependencies and business invariants. Establish canonical IDs, type mappings, currency precision, timestamps, delete semantics, schema compatibility and access permissions.
2. Provision PostgreSQL tables and constraints. Capture a consistent initial snapshot and a corresponding CDC position using supported connector/database mechanisms. Oracle log-based CDC may use Debezium or another supported replication technology; configuration depends on Oracle version and deployment.
3. Backfill data and apply concurrent changes from the captured position. Account for inserts, updates and deletes. Do not assume a simple dump followed by starting CDC is gap-free.
4. Reconcile source and target using counts, canonicalized hashes, business invariants, samples and lag metrics. Monitor sustained replication lag and dead letters.
5. Shadow read queries to compare results. Route a controlled cohort of read traffic to the new service. Keep writes on Oracle.
6. At write cutover, quiesce/fence legacy writers, drain in-flight transactions, capture the final source checkpoint and ensure CDC has applied through that point. Include internal callers, schedulers, bulk imports and scripts in the fence.
7. Atomically coordinate the ownership epoch, route/configuration and activation of the new writer. The new Product Service becomes authoritative. Block legacy writes at the database/authorization layer, not merely the gateway. Disable old-to-new replication when it is safe to do so.
8. Migrate remaining readers to APIs, or maintain an explicitly temporary reverse projection where required. Reconcile, monitor, then remove legacy product code and tables according to retention and recovery policy.

```mermaid
sequenceDiagram
    participant G as Gateway
    participant L as Legacy writer
    participant O as Oracle
    participant C as CDC
    participant P as PostgreSQL
    participant N as New writer
    G->>L: Existing writes
    L->>O: Commit
    O-->>C: Change stream
    C->>P: Apply changes
    Note over G,L: Pause writes; drain and fence legacy writer
    Note over O,P: Capture final checkpoint; reconcile after CDC catches up
    Note over G,N: Transfer ownership and activate new writer
    G->>N: Resume writes
    N->>P: Commit authoritative change
```

#### Worked example: idempotent CDC projection

Assume the source produces a reliable monotonically increasing per-product business version, not merely a timestamp. For full-state events, guard against duplicate or older versions:

```sql
CREATE TABLE product_projection (
    product_id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    price NUMERIC(18,2) NOT NULL,
    source_version BIGINT NOT NULL
);

INSERT INTO product_projection(product_id, name, price, source_version)
VALUES (:id, :name, :price, :version)
ON CONFLICT (product_id) DO UPDATE SET
    name = EXCLUDED.name,
    price = EXCLUDED.price,
    source_version = EXCLUDED.source_version
WHERE product_projection.source_version < EXCLUDED.source_version;
```

The sample omits tombstones/deletes. Preserve delete versions or equivalent metadata to prevent old updates from resurrecting a deleted product. If the legacy application has no business version, implement ordering using appropriate connector metadata and checkpoints; do not manufacture a version from wall-clock timestamps. Incremental changes require gap detection and ordered processing, not just skipping older events.

### 8. Why not dual-write to both databases?

```java
@Transactional
public void updateProduct(Product product) {
    oracleRepository.save(product);
    postgresRepository.save(product);
}
```

An ordinary local Spring transaction cannot automatically guarantee atomic commits in two independent databases. One may commit and the other fail. Dual writes also create ownership and ordering ambiguity when both systems accept independent modifications.

Prefer a single authoritative writer and reliable replication or outbox-driven events. A local transaction can persist the business change and an outbox event together; CDC/relay delivers it to downstream projections. If both writers must exist temporarily, define disjoint ownership boundaries (for example, tenant cohorts) with enforced fencing and independent reconciliation. Do not allow uncontrolled concurrent writes to the same record.

### 9. Canary, shadow traffic and rollback

Shadowing copies safe read traffic to a new implementation without returning its response to users. Compare normalized responses, ignoring expected volatile fields. Protect customer data and ensure shadow requests have no side effects. Never mirror a payment or other real write to two production systems merely for comparison.

Canary routing directs a small controlled proportion of actual traffic to the new implementation. Use stable tenant/customer cohorts where consistency matters. Example: 1%, 5%, 25%, 50%, then 100% after defined observation gates. These values are illustrative, not production defaults.

| Stage | New read traffic | Write owner |
|---|---:|---|
| Baseline | 0% | Oracle |
| Shadow | 0% user-visible | Oracle |
| Pilot | 5% | Oracle |
| Ramp | 25%, 50%, 100% | Oracle |
| Ownership cutover | 100% | PostgreSQL (after fence and catch-up) |

At 2,000 eligible GET requests/sec, a 5% canary sends approximately 100 requests/sec to the new service and 1,900 to the legacy service, assuming uniform routing. This does not mean 5% of the entire system has migrated.

#### The rollback distinction

Before write ownership transfers, route reads back to the authoritative legacy system. After the new service accepts authoritative writes, simply flipping the gateway can lose or hide new changes. Rollback must include a tested reverse replication/reconciliation process and another single-writer handoff, or use forward recovery.

```mermaid
flowchart TD
    F[New service failure] --> W{Has new service committed writes?}
    W -->|No| R[Route reads back to legacy]
    W -->|Yes| S{Legacy has complete compatible state?}
    S -->|Yes| H[Fence new writer and reconcile final changes]
    H --> T[Transfer authority and route back]
    S -->|No| X[Forward fix or controlled recovery]
```

Do not use automatic circuit-breaker fallback to a stale database for critical writes. For reads, fallback is acceptable only if freshness and authorization requirements permit it.

### 10. Strangler Fig vs related patterns

| Pattern | Main responsibility |
|---|---|
| Strangler Fig | Incremental legacy modernization |
| API Gateway | Stable API entry point and routing |
| Anti-Corruption Layer | Translate between incompatible domain models |
| Branch by Abstraction | Replace internal implementations behind an abstraction |
| Parallel Run | Compare old and new implementations/results |
| Canary | Gradually expose a deployment or implementation to traffic |
| Blue-Green | Switch between two deployment environments |
| Database per Service | Establish independent data ownership |
| Saga | Coordinate local transactions after decomposition |

Strangler Fig is a migration strategy; canary and blue-green are release techniques. They can be combined. Branch by Abstraction is useful when the seam is inside an application rather than at an externally routable endpoint.

### 11. Security-platform example (illustrative)

Consider a legacy data protection application with tokenization, batch transformation, policy and key management modules. Extract read-oriented job history/reporting first, then a well-bounded batch job management capability. Use ACLs for policy lookup and key operations; keep enforcement and key revocation authoritative. Migrate token vaults or key management only after exact mapping reconciliation, access-control review, cryptographic boundary validation, tested backup/recovery and approved cutover.

```mermaid
flowchart TD
    C[Existing clients] --> G[Stable API facade]
    G -->|Job history| R[New reporting service]
    G -->|Legacy security APIs| L[Legacy protection application]
    L --> A[Authorized policy/key adapter]
    A --> K[Key management service or HSM boundary]
    L --> D[(Legacy metadata)]
    D -. Approved metadata events .-> Q[(Read projection)]
    R --> Q
```

Never copy raw keys or plaintext sensitive payloads into telemetry, shadow logs or Kafka merely to simplify migration. Retain appropriate key/version identifiers and audit records. Validate the same security policies across both systems. A stale policy or key-revocation projection must not authorize protected operations. This is an example architecture, not a claim about any actual CipherTrust implementation.

### 12. Production gates, observability and retirement

| Metric or gate | Why it matters |
|---|---|
| Requests by route/backend and cohort | Detect unexpected legacy traffic |
| New vs old error rate and p95/p99 latency | Regression detection |
| Contract and business result mismatches | Functional equivalence |
| CDC checkpoint and end-to-end lag | Data freshness and cutover readiness |
| Reconciliation mismatches | Data integrity |
| Duplicate/missing writes | Ownership and event-processing safety |
| Legacy direct database and internal calls | Unmigrated dependencies |
| Authorization failures and audit completeness | Security regression |
| Business KPIs (e.g. order completion) | User/business outcomes |
| Cost and resource utilization | Dual-running overhead |

Set measurable cutover gates, for example zero unresolved critical mismatches and an agreed latency/error budget over a representative observation window. These are not universal thresholds. Use correlation IDs and OpenTelemetry across both stacks. Test failure, replay, failover, reverse synchronization and recovery before write cutover. Establish a named owner and retirement deadline per migration phase.

Decommission only after verifying zero required legacy traffic, internal dependencies and scheduled jobs; removing obsolete credentials and routes; retaining required historical records and backups; validating restore and rollback/recovery procedures; and obtaining business, security and operational sign-off.

### 13. Advantages, disadvantages and when not to use

| Advantages | Disadvantages |
|---|---|
| Incremental delivery and feedback | Prolonged coexistence costs |
| Reduced migration blast radius | Temporary routing and adapter complexity |
| Retain existing client contracts | Database synchronization risk |
| Prioritized modernization | Difficult legacy internal coupling |
| Smaller releases and testing scopes | Risk of permanent hybrid architecture |
| Independently scalable new capabilities | Additional operational and security surfaces |

Do not automatically introduce microservices when a modular monolith would meet the requirements. A small system that can be safely replaced may favor a simpler migration. A legacy application with no usable seams may need preliminary refactoring or vendor-supported integration. An inability to intercept every operation does not necessarily make modernization impossible, but affects which migration method is feasible.

### 14. Architect-level interview questions and answers

**Q1. What is Strangler Fig?** Gradually replace legacy business capabilities through stable routing and incremental ownership transfer, then retire the obsolete implementation.

**Q2. Is an API Gateway mandatory?** No. A reverse proxy, facade, UI routing, internal abstraction or another seam can serve the same migration purpose. The external gateway cannot intercept internal method calls automatically.

**Q3. How do you choose the first capability?** Evaluate bounded contexts, change frequency, coupling, business value, operational risk and data ownership. Prefer a meaningful, manageable slice, often reads first.

**Q4. Can both systems share a database?** Temporarily, if controlled and with a clear exit plan. Long-term uncontrolled shared access defeats independent ownership.

**Q5. How do you migrate the database without missing updates?** Use a consistent snapshot and corresponding CDC position, catch up concurrent changes, reconcile and fence legacy writes before switching authority.

**Q6. How do you avoid dual-write inconsistency?** Maintain one authoritative writer per ownership scope, use local transactions plus outbox/CDC for replication, and enforce ownership at the database and application layers.

**Q7. Can you roll back by changing the route?** Usually for reads before authority transfer. After new writes, reconcile or reverse-replicate the data and fence the new writer before transferring authority back, or recover forward.

**Q8. What if legacy modules call each other directly?** Extract interfaces and adapters, introduce an ACL and migrate internal calls. Inspect direct SQL, batch jobs and stored procedures as well.

**Q9. What is the difference from blue-green?** Blue-green swaps deployment environments; Strangler Fig gradually replaces business functionality and ownership over a longer migration.

**Q10. What is the difference from canary?** Canary is a controlled traffic exposure technique; Strangler Fig is a modernization strategy that can use canary releases.

**Q11. Does CDC solve all migration consistency problems?** No. You still need snapshot correctness, ordering, delete handling, deduplication, validation, write fencing and recovery.

**Q12. How do you handle distributed transactions after migration?** Reassess aggregate boundaries. Use local transactions wherever possible; introduce Saga, outbox and idempotency where genuine cross-service business workflows need coordination.

**Q13. How do you avoid a distributed monolith?** Establish bounded contexts, independent data ownership, stable contracts, limited synchronous coupling, separate deployment and measurable service autonomy.

**Q14. Can the façade become a single point of failure?** Yes if poorly designed. Deploy redundant instances, health checks, capacity planning, observability and controlled routing changes.

**Q15. When is migration complete?** When required capability ownership, traffic, internal dependencies, data and operational responsibilities have been transferred, and legacy infrastructure can be safely retired.

**Principal Architect interview answer:** I use Strangler Fig to modernize business-critical systems incrementally while maintaining stable client contracts. I identify bounded contexts and seams, introduce a routing facade and ACLs, extract a manageable capability, migrate reads through validated CDC and transfer write ownership with a single-writer fence and a final consistency checkpoint. I use shadow testing, canary rollout, telemetry and business gates to control the migration. I distinguish traffic rollback from data rollback, and define retirement criteria to avoid creating a permanent distributed monolith.

### 15. Key takeaways

- Incrementally replace business capabilities, not merely code packages.
- Gateway routing and database ownership migration are separate concerns.
- Internal calls and database dependencies must also be migrated.
- Keep one authoritative writer for each business entity or cohort.
- CDC is not a substitute for reconciliation, versioning and write fencing.
- Read cutover is usually simpler to reverse than write cutover.
- Security, compatibility, observability and retirement criteria matter throughout.
- Use the simplest architecture that meets the requirements.

Code is illustrative, not a fully compiled or integration-tested application. Configuration, serialization, security, database connector details and recovery tooling depend on the target environment. Numbers and architectures are examples, not measurements.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microsoft Azure Architecture Center — Strangler Fig](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig)
- [AWS Prescriptive Guidance — Strangler Fig](https://docs.aws.amazon.com/prescriptive-guidance/latest/modernization-decomposing-monoliths/strangler-fig.html)
- [Spring Cloud Gateway](https://docs.spring.io/spring-cloud-gateway/reference/)

**Next:** 09. Bulkhead Pattern.

[Back to table of contents](#table-of-contents)

---

<a id="pattern-09"></a>

## 09. Bulkhead Pattern


### 1. Definition and problem

Bulkhead is a fault-isolation pattern that partitions limited resources so saturation in one component cannot consume all capacity required by unrelated components. The analogy is a ship divided into watertight compartments. Unlike a circuit breaker, a bulkhead controls admission and allocation even before a dependency has been classified as unhealthy.

An Order Service calls Payment (100 RPS, 100 ms normal duration), Inventory (100 RPS, 50 ms), and Recommendations (200 RPS, 200 ms). All calls share 100 blocking worker threads. If recommendations stop responding for 30 seconds, their offered concurrency is 200 × 30 = 6,000. An initially empty 100-thread pool could fill in 0.5 seconds before any call completes. Healthy payment and inventory operations then suffer starvation.

```mermaid
flowchart TD
    O[Order Service] --> S[Shared pool: 100 workers]
    S --> P[Payment healthy but starved]
    S --> I[Inventory healthy but starved]
    S --> R[Recommendations unresponsive]
    style S fill:#fee2e2,stroke:#dc2626,color:#111
    style R fill:#fee2e2,stroke:#dc2626,color:#111
```

Divide the pool into independently bounded compartments, e.g. 40 payment workers, 30 inventory workers and 30 recommendation workers. Recommendation saturation is now contained to its assigned capacity. This protects the other dependencies only if common inbound resources, CPU, memory and downstream connections also have adequate capacity.

```mermaid
flowchart TD
    O[Order Service] --> A[Payment pool: 40]
    O --> B[Inventory pool: 30]
    O --> C[Recommendation pool: 30]
    A --> P[Payment operational]
    B --> I[Inventory operational]
    C --> R[Recommendations unavailable]
    style A fill:#dcfce7,stroke:#16a34a,color:#111
    style B fill:#dcfce7,stroke:#16a34a,color:#111
    style C fill:#fee2e2,stroke:#dc2626,color:#111
```

### 2. Isolation layers

| Isolation level | Mechanism | Resource |
|---|---|---|
| Application admission | Semaphore | Concurrent calls |
| Application execution | Dedicated executor | Worker threads and queues |
| HTTP | Separate per-dependency pools | Connections and pending acquisitions |
| Database | Separate HikariCP pools | Connections |
| Messaging | Dedicated queues/consumer groups and executors | Processing capacity |
| Containers | CPU/memory requests and limits | Compute resources |
| Infrastructure | Nodes, clusters and database instances | Failure domains |
| Multi-tenancy | Cells or tenant quotas | Tenant capacity and blast radius |

### 3. Semaphore Bulkhead

The caller acquires a permit, executes in its existing execution context, and releases the permit when the work completes, including when it throws. Without a free permit, it waits only for the configured duration or fails immediately. There is no dedicated worker pool. Java Semaphore uses AQS; immediate acquisition uses atomic state updates.

```mermaid
flowchart TD
    A[Request] --> B{Permit available?}
    B -->|No| R[Reject or bounded wait]
    B -->|Yes| C[Acquire permit]
    C --> D[Execute downstream call]
    D --> E[Release permit on completion or failure]
```

```java
public final class PaymentBulkhead {
    private final Semaphore permits = new Semaphore(20);

    public <T> T execute(Supplier<T> operation) {
        if (!permits.tryAcquire()) {
            throw new RejectedExecutionException("Payment bulkhead is full");
        }
        try {
            return operation.get();
        } finally {
            permits.release();
        }
    }
}
```

Usage: `bulkhead.execute(() -> paymentClient.getPayment(orderId));`

Offline simulation: With five permits and zero waiting, the first five arrivals are admitted, the sixth is rejected, one completion releases a permit, and the seventh arrival can be admitted. The number of concurrent calls never exceeds five. For async operations release on actual completion, not when the future is returned. A local timeout does not necessarily terminate underlying remote work.

### 4. Thread Pool Bulkhead

Use a dedicated bounded executor. With 20 workers and a queue of 40, at most 20 tasks execute concurrently and 40 wait; the next task is rejected if none complete. A queue absorbs a brief burst, not sustained overload.

```mermaid
flowchart LR
    A[Incoming tasks] --> B{Capacity available?}
    B -->|Yes| Q[Bounded queue]
    Q --> W[Dedicated workers]
    W --> S[Downstream service]
    B -->|No| R[Explicit rejection]
```

```java
ExecutorService paymentExecutor = new ThreadPoolExecutor(
    20, 20, 0L, TimeUnit.MILLISECONDS,
    new ArrayBlockingQueue<>(40),
    new ThreadPoolExecutor.AbortPolicy());

ExecutorService recommendationExecutor = new ThreadPoolExecutor(
    10, 10, 0L, TimeUnit.MILLISECONDS,
    new ArrayBlockingQueue<>(20),
    new ThreadPoolExecutor.AbortPolicy());

CompletableFuture<PaymentResponse> future =
    CompletableFuture.supplyAsync(
        () -> paymentClient.getPayment(orderId), paymentExecutor);
```

Treat executors as singleton lifecycle-managed beans. Name threads, propagate necessary tracing/security context, shut down gracefully. Do not immediately join every future on a shared inbound worker, as that can cause inbound starvation. With ThreadPoolExecutor core < max, tasks normally queue after core threads are occupied; expansion toward max happens when the queue cannot accept another task.

| Rejection policy | Behavior | Consideration |
|---|---|---|
| AbortPolicy | Throws RejectedExecutionException | Explicit overload signal |
| CallerRunsPolicy | Executes on caller if executor is running | May defeat isolation |
| DiscardPolicy | Silently drops work | Dangerous for business commands |
| DiscardOldestPolicy | Drops oldest queued task and retries | Risk of data loss/reordering |

### 5. Semaphore vs thread pool

| Dimension | Semaphore | Thread pool |
|---|---|---|
| Concurrent execution limit | Yes | Yes |
| Dedicated workers | No | Yes |
| Execution context | Caller | Separate executor |
| Dedicated queue | No | Bounded |
| Overhead | Lower | Context switching and queueing |
| Context propagation | Usually stays with caller | Explicitly required |
| Blocking dependency isolation | Admission only | Stronger worker isolation |
| Virtual threads | Useful for limiting I/O | Dedicated platform pool not always needed |
| Reactive execution | Nonblocking permit acquisition | Isolate blocking work only |

Neither prevents shared JVM memory, CPU or garbage-collection contention. Neither alone protects a shared database server from other clients.

### 6. Spring Boot and Resilience4j

Use a Spring Boot 3-compatible Resilience4j release and Spring Cloud/Boot dependency management where relevant. The application also needs Spring Web, AOP and optionally Actuator and Micrometer integration.

```xml
<dependency>
  <groupId>io.github.resilience4j</groupId>
  <artifactId>resilience4j-spring-boot3</artifactId>
  <version>${resilience4j.version}</version>
</dependency>
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-aop</artifactId>
</dependency>
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
```

```yaml
resilience4j:
  bulkhead:
    instances:
      paymentService:
        maxConcurrentCalls: 20
        maxWaitDuration: 0ms
      recommendationService:
        maxConcurrentCalls: 10
        maxWaitDuration: 0ms
  thread-pool-bulkhead:
    instances:
      inventoryService:
        coreThreadPoolSize: 10
        maxThreadPoolSize: 10
        queueCapacity: 20
```

```java
@Service
public class PaymentClient {
    private final RestClient client;
    public PaymentClient(RestClient client) { this.client = client; }

    @Bulkhead(name = "paymentService", type = Bulkhead.Type.SEMAPHORE)
    public PaymentResponse find(UUID orderId) {
        return client.get().uri("/payments/{id}", orderId)
            .retrieve().body(PaymentResponse.class);
    }
}
```

```java
@Service
public class InventoryClient {
    private final RestClient client;
    public InventoryClient(RestClient client) { this.client = client; }

    @Bulkhead(name = "inventoryService", type = Bulkhead.Type.THREADPOOL)
    public CompletableFuture<InventoryResponse> find(UUID productId) {
        return CompletableFuture.completedFuture(
            client.get().uri("/inventory/{id}", productId)
                .retrieve().body(InventoryResponse.class));
    }
}
```

The thread-pool annotation schedules the method on its bulkhead executor. The completedFuture wraps the result of the blocking HTTP request executed there. Do not launch redundant asynchronous work on the common pool. Use an appropriate connect/read timeout and handle BulkheadFullException as local admission failure; return a documented 503 or policy-based fallback. A declined admission is not evidence that a payment failed. Configure AOP proxies appropriately; self-invocation can bypass annotation advice. All snippets omit imports, qualified client bean configuration and integration tests.

### Programmatic API

```java
BulkheadConfig config = BulkheadConfig.custom()
    .maxConcurrentCalls(20)
    .maxWaitDuration(Duration.ZERO)
    .build();
Bulkhead bulkhead = Bulkhead.of("paymentService", config);
Supplier<PaymentResponse> protectedCall = Bulkhead.decorateSupplier(
    bulkhead, () -> paymentClient.find(orderId));
PaymentResponse response = protectedCall.get();
```

Use an undecorated client in this programmatic example, not the already annotated method, to avoid double admission. Maintain one bulkhead instance per intended isolation scope, not a new instance per request.

### 7. Bulkhead vs Circuit Breaker vs Rate Limiter

| Pattern | Controls | Example |
|---|---|---|
| Bulkhead | Concurrent work or resource allocation | 20 in-flight payment calls |
| Circuit Breaker | Calls to unhealthy dependency | Open at observed 50% failure rate |
| Rate Limiter | Admission frequency | 100 calls/second |
| Timeout | Time spent waiting for work | 500 ms read timeout |
| Retry | Repeat transient failed operations | At most two attempts with jitter |
| Load shedding | Reject excess work | Fail fast during saturation |

A rate of 100 requests/s creates about 10 concurrent requests at 100 ms mean duration, but about 300 at three seconds. Therefore rate limiting does not replace concurrency limiting. A bulkhead protects before a circuit breaker has enough observations to open. A circuit breaker reduces repeated work after dependency degradation.

```mermaid
flowchart TD
    A[Overall request deadline] --> R[Bounded retry budget]
    R --> C[Circuit breaker]
    C --> B[Bulkhead admission]
    B --> T[Per-attempt timeout]
    T --> D[Dependency]
    B -->|Full| F[Controlled rejection]
    C -->|Open| F
```

This is one possible decorator order, not a default annotation order. With the breaker outside admission, classify local bulkhead rejections separately rather than treating them as downstream failures. With retries outside admission, release capacity between attempts; do not retry saturation or open-circuit errors in a tight loop. A permit must cover the real work lifetime, not merely a timed-out wrapper. Verify interruption/cancellation behavior of the HTTP client and executor. For payment writes, retry only with stable idempotency keys and reconcile ambiguous outcomes.

### 8. Capacity planning

Little's Law for stable average throughput: L = lambda × W. For 200 RPS at mean duration 100 ms, average concurrency is 20. With target utilization 70%, an illustrative initial concurrency allocation is ceil(20 / 0.7) = 29. Validate against downstream capacity, tail latency, burstiness and load tests; averages are not guarantees. If the downstream can support only 20 calls, allocate no more than the safe budget, reduce demand or scale it. A pool of 30 workers with 100 ms service time has a theoretical 300 RPS throughput; with 3-second service time only 10 RPS. A 40-task queue behind 20 workers each taking 500 ms could add approximately one second for the last queued task under a simple deterministic burst model. Queue time must count toward the overall deadline.

| Example | Normal | Degraded |
|---|---:|---:|
| Offered requests/s | 200 | 200 |
| Mean service duration | 0.1 s | 3 s |
| Offered concurrency | 20 | 600 |
| Capacity at 30 permits | 300 RPS | 10 RPS |

### 9. HTTP and database connection-pool isolation

A single shared HTTP connection manager can negate executor isolation. Bound connections and pending acquisitions per critical dependency; configure connect, read and acquisition timeouts. Choose separate clients/pools where necessary, not merely separate RestClient wrappers using the same connection manager.

```mermaid
flowchart LR
    A[Application] --> B[Payment HTTP pool]
    A --> C[Recommendation HTTP pool]
    B --> P[Payment]
    C --> R[Recommendations]
    A --> D[Transactional DB pool]
    A --> E[Reporting DB pool]
    D --> DB[(Database primary)]
    E --> RR[(Read replica)]
```

For database bulkheads, split transactional and reporting pools and route reporting to a suitable read replica when stale reads are acceptable. A shared physical DB still has shared CPU, I/O and lock contention. Separate DataSource/transaction managers and restrict reporting access. Illustrative Spring Boot custom binding (configure two HikariDataSource beans explicitly):

```yaml
app:
  datasource:
    transactional:
      jdbc-url: jdbc:postgresql://primary:5432/orders
      maximum-pool-size: 20
      connection-timeout: 1000
    reporting:
      jdbc-url: jdbc:postgresql://replica:5432/orders
      maximum-pool-size: 5
      connection-timeout: 1000
      read-only: true
```

These are custom property prefixes, not auto-configured by Boot without bean wiring. Use separate credentials; read-only hints are not authorization. At 10 pods these limits imply 200 primary and 50 replica connections. Account for maintenance, replication, other apps, autoscaling and pooler topology.

### 10. Kubernetes and virtual threads

A Resilience4j bulkhead is normally JVM-local: 10 pods × 20 permits = up to 200 local admissions across the fleet, not a global limit of 20. If the provider can safely accept 100 concurrent calls and HPA allows 20 replicas, a static per-pod budget of 5 gives a theoretical maximum of 100 from this caller, before other callers and headroom. Alternatives include partitioned budgets or coordinated admission at a shared gateway; coordination adds dependencies and latency. CPU/memory requests/limits and separate deployments isolate additional resources; nodes, clusters, database shards or cells may be needed for strong infrastructure isolation.

```mermaid
flowchart TD
    G[Gateway] --> C[Critical API deployment]
    G --> R[Reporting deployment]
    C --> P[Dedicated DB/connection capacity]
    R --> A[Reporting read store]
```

Java virtual threads reduce the cost of blocked platform threads, not downstream capacity or memory. `Executors.newVirtualThreadPerTaskExecutor()` is not a concurrency limiter. Combine virtual threads with explicit admission control. Reactive apps likewise need bounded concurrency, e.g. Reactor flatMap concurrency, and should not block event-loop threads waiting on permits. A reactive permit must remain held through termination/cancellation according to the actual work lifetime.

### 11. Kafka and tenant/cell isolation

A single consumer group can still share worker and database capacity across tenants. Separate critical and bulk workloads into topics/queues or bounded worker allocations, with appropriate consumer groups, lag monitoring, and downstream quotas. Kafka partitions support parallelism; they do not by themselves allocate isolated CPU, memory or I/O. Avoid creating one topic per tenant indiscriminately.

```mermaid
flowchart LR
    G[Ingress / tenant routing] --> A[Cell A: tenants 1-100]
    G --> B[Cell B: tenants 101-200]
    A --> AD[(Cell A database)]
    A --> AQ[Cell A queue and workers]
    B --> BD[(Cell B database)]
    B --> BQ[Cell B queue and workers]
```

Cells assign a tenant or cohort to an isolated service stack. A single-cell outage can affect only that cohort if shared dependencies remain healthy. For 10 equal cells a single-cell outage represents 10% of tenants, assuming equal distribution. Trade-offs: duplicated resources, uneven utilization, routing, placement, data residency, operational complexity. Common identity or control planes remain potential shared failure domains.

### 12. Enterprise data security use case

Consider a hypothetical CipherTrust-like platform with online tokenization, BDT batch processing, policy lookup and audit publication. A batch job should not exhaust the HSM sessions, CPU, HTTP workers or DB connections needed by latency-critical encryption requests. Allocate separate concurrency budgets for interactive and batch operations, dedicated worker deployments, per-tenant limits and appropriate storage capacity. Limit batch throughput based on the actual HSM and cryptographic service capacity. Use separate HSM session pools where supported and ensure the sum of allocations is below the vendor-supported safe capacity. Never bypass authorization, policy validation, key revocation or auditing to improve throughput. If protected operations cannot safely execute, fail closed. Optional reporting may degrade independently. This example is illustrative, not a description of proprietary architecture.

```mermaid
flowchart TD
    A[Security API] --> O[Online tokenization: reserved capacity]
    J[Batch scheduler] --> B[Batch workers: bounded capacity]
    O --> H[HSM / cryptographic boundary]
    B --> H
    H --> K[Shared physical capacity budget]
    A --> R[Reporting bulkhead]
```

### 13. Monitoring and testing

| Metric | Purpose |
|---|---|
| Available/max concurrent calls | Semaphore saturation |
| Active/max worker threads | Executor saturation |
| Queue depth and oldest queued age | Backlog and wait time |
| Bulkhead rejection rate | Admission failures |
| Per-dependency P95/P99 latency | Downstream degradation |
| Hikari active/pending connections | Database pressure |
| Per-tenant throughput and rejection | Noisy-neighbor impact |
| Downstream in-flight calls | Fleet-wide capacity |
| Critical endpoint SLO during optional failure | Validate actual isolation |

Resilience4j exports bulkhead metrics through Micrometer integration; verify exact names and available tags in your version. Avoid high-cardinality tenant/order ID labels in general metrics. Test via controlled fault injection: delay recommendations, flood batch traffic, exhaust one connection pool, restart workers, and verify critical endpoints retain their latency/error SLO. Monitor total inbound thread pool and common connection managers as well. Example SLO: payment P99 < 500 ms with error rate < 0.1% during a recommendation outage, provided payment dependencies remain healthy. This is an illustrative target, not measured performance.

### 14. Decisions, trade-offs and when not to use

| Advantage | Cost |
|---|---|
| Limits cascade and noisy neighbors | Idle capacity can be stranded |
| Preserves critical features | More configuration and monitoring |
| Predictable admission | Some work rejected during overload |
| Separate capacity and SLOs | Additional queues/pools and operational overhead |
| Enables tenant isolation | Cell routing and infrastructure costs |

Choose boundaries based on failure domains and business criticality, not a pool for every method. Prefer hard limits for critical and optional workloads with very different priority; controlled borrowing of spare capacity is possible with a global cap and reserved minimums. A single low-volume service with no materially distinct failure domains may not justify extensive isolation. Do not use queueing as a substitute for overload control. Return 503 for temporary service capacity rejection or 429 for an explicit caller quota/rate policy; communicate retry guidance when appropriate. Optional GET results can fall back to cache or omission, but payment and security writes require accurate state, idempotency and recovery.

### 15. Architect-level interview Q&A

**Q1: Is a semaphore a thread pool?** No. It limits admissions, executing on the caller context. A thread pool allocates separate worker threads and bounded waiting capacity.

**Q2: Can Circuit Breaker replace Bulkhead?** No. A breaker learns dependency health; concurrency can explode before enough calls complete. A bulkhead limits in-flight calls immediately.

**Q3: Can Rate Limiter replace Bulkhead?** No. Rate measures calls/time, whereas in-flight concurrency depends on rate and duration.

**Q4: Does a bulkhead automatically time out operations?** No. Configure timeouts and actual cancellation separately.

**Q5: Does timeout always free downstream resources?** No. Remote work may continue. Local cancellation and provider-side limits must be addressed.

**Q6: What happens when the bulkhead is full?** Reject, or wait for a bounded interval according to policy; thread-pool bulkheads may queue up to their bounded capacity. Avoid unbounded waiting.

**Q7: Why avoid CallerRunsPolicy?** It can execute blocked work in the caller and undermine thread isolation.

**Q8: Is 20 permits global across Kubernetes replicas?** No, typically local to each JVM; 10 pods permit up to 200 in-flight calls from that fleet.

**Q9: Are virtual threads sufficient?** No. They are cheap threads, not admission control; DB/HSM/HTTP capacity is still limited.

**Q10: How do you choose pool size?** Start with measured throughput × mean service duration, apply headroom, constrain by safe downstream capacity, then test bursts and tail latency.

**Q11: Why separate Hikari pools?** Prevent one workload from monopolizing connection slots. Shared database CPU and I/O still require protection.

**Q12: How can a noisy tenant be isolated?** Per-tenant quotas plus bounded tenant/cohort worker allocations; cells provide stronger infrastructure separation.

**Q13: Does Kafka partitioning guarantee bulkhead isolation?** No. Partitions enable parallelism; dedicated workers, quotas and physical resources provide stronger isolation.

**Q14: Should BulkheadFullException count as breaker failure?** Usually no when the breaker measures remote dependency health; it is a local admission rejection.

**Q15: Can bulkhead protect the entire JVM?** No. CPU, heap, GC and common dependencies remain shared; stronger deployment boundaries may be needed.

**Q16: Can retry amplify saturation?** Yes. Budget and jitter retries; avoid immediate retries of rejected requests and preserve idempotency.

**Q17: What if an async caller returns a future immediately?** Hold admission until the actual work completes, not just until the future is constructed.

### 16. Interview-ready explanation

Bulkhead isolates resource capacity by dependency, workload criticality or tenant. I apply semaphore limits for admission control and dedicated bounded executors when blocking operations require thread isolation. I extend isolation to HTTP/DB connection pools, queues, Kubernetes deployments and cells if required. I size limits from measured latency, throughput, downstream safe capacity and fleet size, combining them with explicit deadlines, circuit breakers and bounded retries. I validate the critical workload SLO during fault-injection and load tests. The goal is to contain the blast radius while avoiding unnecessarily fragmented capacity and operational complexity.

### 17. Key points

- Bulkheads limit resource consumption; circuit breakers evaluate dependency health.
- Semaphore does not allocate threads; a thread-pool bulkhead does.
- Bound queue sizes and waiting times; avoid silent loss.
- Independent workers are not enough if other resources are shared.
- Scale per-instance budgets against fleet-wide downstream limits.
- Use bulkheads with virtual threads and reactive models when downstream concurrency is constrained.
- Separate optional and critical workloads; test under failure.

Code and metrics are instructional examples rather than a compiled/tested production system. All numerical values are illustrative. Diagrams are Mermaid source and need a local Mermaid renderer.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Azure Architecture Center — Bulkhead](https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead)
- [Resilience4j — Bulkhead](https://resilience4j.readme.io/docs/bulkhead)
- [Resilience4j — Spring Boot integration](https://resilience4j.readme.io/docs/getting-started-3)

**Next:** 10. Sidecar Pattern.

[Back to table of contents](#table-of-contents)

---

<a id="pattern-10"></a>

## 10. Sidecar Pattern

### 1. Definition and problem

A sidecar is an auxiliary process or container colocated with an application instance. It implements infrastructure concerns (proxying, telemetry, logging, certificate delivery or configuration synchronization) separately from domain logic. The deployment boundary and lifecycle are closely related to the application, although the processes can restart independently. The name comes from a motorcycle sidecar.

Consider Java, Python, Go and Node.js services that all need TLS policy, telemetry and routing. Duplicating these capabilities in language-specific libraries increases maintenance and upgrade coupling. A reusable sidecar can standardize infrastructure behavior across stacks. Business-specific authorization and domain validation should remain in the application.

```mermaid
flowchart LR
    subgraph A[Java Pod]
      J[Java business logic] --> S1[Common sidecar]
    end
    subgraph B[Python Pod]
      P[Python business logic] --> S2[Common sidecar]
    end
    subgraph C[Go Pod]
      G[Go business logic] --> S3[Common sidecar]
    end
    S1 --> T[Infrastructure backend]
    S2 --> T
    S3 --> T
```

| Approach | Execution | Language coupling | Scaling | Overhead |
|---|---|---|---|---|
| Library | Same process | Usually language specific | With application | Low network overhead |
| Sidecar | Local separate process | Low | Usually with application instance | Per-instance CPU, memory, IPC |
| Remote service | Separate deployment | Low | Independent | Network and shared service dependency |

Use libraries when deep in-process knowledge is required; sidecars for reusable local infrastructure functionality; remote services for independently scalable shared work.

### 2. Kubernetes network and storage semantics

```mermaid
flowchart TD
    subgraph P[Pod IP 10.244.1.25]
      A[Spring Boot: 8080] --> N[Shared network namespace: localhost and port space]
      S[Sidecar: 9090] --> N
      A --> V[(Explicit shared volume)]
      S --> V
    end
    N --> E[Other pods or external network]
```

| Resource | Shared by default? |
|---|---|
| Pod IP, localhost, network namespace, TCP/UDP port space | Yes |
| Container root filesystem, JVM heap | No |
| Process namespace | No by default; optionally shared |
| Mounted volume | Only when configured |
| CPU and memory limits | Individually configured |

The Java app can call `http://localhost:9090` without a Kubernetes Service. Two ordinary containers cannot bind the same address/protocol/port simultaneously. A Pod normally has one shared Pod IP (or one per address family), not a separate routable IP per container.

### 3. Traditional vs native Kubernetes sidecar

Native sidecars were introduced in Kubernetes 1.28 (alpha), enabled by default in 1.29 (beta), and stabilized in 1.33. Traditional sidecars are ordinary entries in `spec.containers`; native sidecars are entries in `spec.initContainers` with `restartPolicy: Always`.

```yaml
# Traditional sidecar, Pod spec fragment
spec:
  containers:
    - name: application
      image: order-service:1.0
    - name: agent
      image: logging-agent:1.0
```

```yaml
# Native sidecar, Pod spec fragment
spec:
  initContainers:
    - name: agent
      image: logging-agent:1.0
      restartPolicy: Always
  containers:
    - name: application
      image: order-service:1.0
```

| Behavior | Regular init | Traditional sidecar | Native sidecar |
|---|---|---|---|
| Runs alongside app | No | Yes | Yes |
| Startup ordering | Sequential, run to completion | No special ordering | Starts in init order, keeps running |
| Probes | No | Yes | Yes |
| Jobs | Finishes before app | Can prevent completion | Does not prevent completion |
| Shutdown | Already finished | No special ordering | After app, reverse sidecar order |

A startup probe gates progress to subsequent init containers or application startup. Without a startup probe, a running sidecar process is enough for the next init stage. Readiness probes contribute to Pod readiness. A later sidecar restart does not automatically restart the app or rerun all initialization. Shutdown ordering is subject to the total Pod termination grace period; the sidecar may have little time to flush if the app uses the whole budget.

```mermaid
sequenceDiagram
    participant K as Kubelet
    participant S as Native sidecar
    participant I as Regular init
    participant A as App
    K->>S: Start sidecar
    S-->>K: Startup probe succeeds
    K->>I: Start init
    I-->>K: Exit successfully
    K->>A: Start app
    Note over S,A: Both run concurrently
    K->>A: Stop application
    A-->>K: App exited
    K->>S: Stop sidecar
```

### 4. Practical example: Java logging sidecar

Spring Boot writes application logs to `/var/log/app/application.log`. A sidecar reads the shared file and emits it to its stdout. The node logging pipeline can collect that stdout. This is a demonstration, not an exactly-once log shipper. For apps already logging to stdout, prefer ordinary node-level collection.

```yaml
# Spring Boot application.yml
logging:
  file:
    name: /var/log/app/application.log
```

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: order-service
  template:
    metadata:
      labels:
        app: order-service
    spec:
      terminationGracePeriodSeconds: 30
      initContainers:
        - name: log-sidecar
          image: busybox:1.36
          restartPolicy: Always
          command: ['sh', '-c', 'touch /logs/application.log && tail -n +1 -F /logs/application.log']
          volumeMounts:
            - name: logs
              mountPath: /logs
          resources:
            requests: {cpu: 50m, memory: 32Mi}
            limits: {cpu: 200m, memory: 64Mi}
      containers:
        - name: application
          image: order-service:1.0
          ports:
            - containerPort: 8080
          volumeMounts:
            - name: logs
              mountPath: /var/log/app
          resources:
            requests: {cpu: 500m, memory: 512Mi}
            limits: {cpu: '1', memory: 1Gi}
      volumes:
        - name: logs
          emptyDir:
            sizeLimit: 256Mi
```

Use a compatible app image and ensure both processes have the necessary volume permissions. File rotation, disk pressure, checkpointing, durable delivery and redaction require production-grade handling. `emptyDir` survives container restarts but not Pod removal. The tail example can duplicate lines on restart and does not guarantee retention of rotated files.

```mermaid
flowchart LR
    A[Spring Boot] --> F[(Shared emptyDir log file)]
    F --> S[Logging sidecar]
    S --> O[Container stdout]
    O --> N[Node log collector]
    N --> B[Logging backend]
```

```bash
kubectl get pods -l app=order-service
kubectl logs deployment/order-service -c application
kubectl logs deployment/order-service -c log-sidecar
kubectl describe pod <pod-name>
```

### 5. Network proxy: explicit local proxy vs transparent mesh

With an explicit proxy, the Java application calls a known local endpoint, e.g. `http://localhost:9090/payments/123`. The proxy must actually be configured to forward that path to Payment Service. The following Spring example uses a local reverse proxy, not the default Envoy admin port.

```java
@Service
public class PaymentClient {
    private final RestClient client;
    public PaymentClient(RestClient.Builder builder) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(500);
        factory.setReadTimeout(2000);
        this.client = builder
            .requestFactory(factory)
            .baseUrl("http://localhost:9090")
            .build();
    }
    public PaymentResponse find(UUID orderId) {
        return client.get()
            .uri("/payments/{id}", orderId)
            .retrieve()
            .body(PaymentResponse.class);
    }
}
```

With transparent mesh interception, the application can instead call `http://payment-service:8080/payments/123`. Mesh networking rules redirect selected traffic to the local proxy. The service name, port and mesh interception must be configured; localhost traffic alone is not automatically proxied.

```mermaid
sequenceDiagram
    participant O as Order app
    participant E1 as Order Envoy
    participant E2 as Payment Envoy
    participant P as Payment app
    O->>E1: Intercepted outbound HTTP
    E1->>E2: mTLS connection
    E2->>P: Forward to app
    P-->>E2: Response
    E2-->>E1: Encrypted response
    E1-->>O: Response
```

Istio sidecar mode uses Envoy proxies for the data plane. Istiod supplies discovery, configuration and workload certificate management. In common deployments, traffic interception rules are installed using Istio CNI or init-container configuration; excluded ports and protocols matter. Envoy may receive updates using xDS. Applications still need business-level authorization and appropriate deadline/idempotency semantics.

```mermaid
flowchart TD
    I[Istiod control plane] -. configuration and identity .-> E1[Order Envoy]
    I -. configuration and identity .-> E2[Payment Envoy]
    O[Order application] --> E1
    E1 <-->|mTLS| E2
    E2 --> P[Payment application]
```

Enable automatic sidecar injection for an eligible namespace using the appropriate installation labels (revision-based installations may use `istio.io/rev` instead). Existing pods must be recreated to be injected.

```bash
kubectl label namespace commerce istio-injection=enabled
kubectl rollout restart deployment/order-service -n commerce
kubectl get pods -n commerce
istioctl proxy-status
```

Example namespace-level strict mTLS policy for an installed compatible Istio control plane:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: commerce
spec:
  mtls:
    mode: STRICT
```

Validate mesh membership and compatibility before enforcing STRICT; legacy plaintext clients may fail. In typical sidecar mTLS, the inter-proxy hop is encrypted and authenticated, while local app-to-proxy traffic may be plaintext. Workload identity does not authenticate the end user or enforce business authorization. Workload certificates are usually associated with service account identity; unique private keys/certificates per workload instance do not imply unique logical identity per container.

### 6. Telemetry sidecar using OpenTelemetry

A Java SDK or Java agent can send OTLP telemetry to a colocated collector. The collector batches, filters and exports signals to a centralized collector or backend. A network proxy cannot infer all business spans, JVM heap metrics or database semantics; application instrumentation remains necessary.

```mermaid
flowchart LR
    A[Java app with OTel instrumentation] -->|OTLP localhost:4317| S[Collector sidecar]
    S --> G[Collector gateway]
    G --> B[Tracing and metrics backends]
```

```bash
OTEL_SERVICE_NAME=order-service
OTEL_EXPORTER_OTLP_PROTOCOL=grpc
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
```

Example collector configuration fragment (trace pipeline only):

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 127.0.0.1:4317
processors:
  batch: {}
exporters:
  otlp:
    endpoint: otel-gateway.observability.svc.cluster.local:4317
    tls:
      ca_file: /etc/otel/tls/ca.crt
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp]
```

Assumes a compatible Collector distribution, mounted CA, a TLS-enabled gateway, and separate instrumented app configuration. Add memory limits, bounded queues, appropriate retry/drop policies, metrics/log pipelines and sensitive-data filtering as needed. Avoid making noncritical telemetry availability a prerequisite for business traffic.

| Collector topology | Placement | Use case |
|---|---|---|
| Sidecar | Per Pod | Local custom pipeline or workload-specific isolation |
| DaemonSet | Per node | Node log/metric collection and shared local agent |
| Gateway | Shared Deployment | Centralized batching, processing and exporting |

### 7. Scaling and capacity planning

A sidecar typically scales with the Pod. With 100 replicas and per-sidecar requests of 100m CPU and 128Mi memory, additional requested capacity is 10 vCPU and 12,800 Mi = 12.5 GiB. These are requests, not measured usage. With two sidecars per Pod, sum each sidecar's allocation first. Pod scheduling accounts for concurrently running native sidecars and app containers, as well as initialization requirements.

Formula: additional CPU cores = replicas × sidecar millicores / 1000; memory GiB = replicas × sidecar Mi / 1024.

HPA can use container-specific CPU metrics instead of aggregate Pod CPU, provided resource metrics and requests are configured. Example:

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: order-service
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: order-service
  minReplicas: 3
  maxReplicas: 20
  metrics:
    - type: ContainerResource
      containerResource:
        name: cpu
        container: application
        target:
          type: Utilization
          averageUtilization: 70
```

If proxy saturation is the actual bottleneck, application-only CPU can hide it. Use measured request rates, connection pressure and latency as appropriate. Measure incremental proxy latency, CPU, memory, connection usage and tail latency with realistic payloads and TLS. Do not assume every proxy adds a fixed latency.

### 8. Failure handling and security

| Sidecar failure | Expected action |
|---|---|
| Mandatory traffic proxy crashes | Pod can lose network connectivity; fail closed where required, restart proxy, remove Pod from ready endpoints if health checks detect failure |
| Telemetry sidecar crashes | Keep business traffic operational if possible; bound buffers and signal telemetry loss |
| Certificate agent unavailable | Existing valid credentials may work until expiration, depending on policy; alert and recover before expiry |
| Sidecar memory limit exceeded | Container may be OOM-killed and restarted; tune limits and investigate |
| Control plane unavailable | Existing proxy configuration may continue temporarily; updates, discovery freshness and certificate renewal may be affected |

Use minimal privileges, non-root users, read-only filesystems where practical, explicitly scoped shared volumes, signed/pinned images and restricted admin interfaces. Containers sharing a Pod are not a strong security boundary against each other. Default Kubernetes NetworkPolicy selects Pods rather than individual containers. Avoid handing private keys to unrelated containers. Mesh mTLS is not a substitute for application-level TLS where the security boundary requires it.

Retry duplication: three total attempts in the application and three in a proxy can produce up to nine downstream attempts. Define a single retry owner, bounded deadlines, and idempotency for mutations. Never retry payment or cryptographic mutations blindly. Mesh proxy retries and application circuit breakers/bulkheads must be coordinated.

### 9. Sidecar vs Ambassador vs Adapter vs Service Mesh

| Pattern | Primary responsibility |
|---|---|
| Sidecar | Colocate auxiliary functionality |
| Ambassador | Act as a proxy for remote communication on behalf of the application |
| Adapter | Translate or normalize incompatible interfaces or representations |
| Service mesh | Govern communication across a fleet with a data plane and control plane |
| API Gateway | Provide controlled entry for clients |
| DaemonSet | Run a workload on selected nodes, rather than one per application Pod |

An ambassador or adapter may be deployed as a sidecar. A sidecar does not necessarily participate in a mesh. Istio ambient mode instead uses per-node ztunnel for L4 and optional waypoint proxies for L7, reducing per-Pod proxy overhead while changing failure and policy boundaries. Select after evaluating required features and isolation.

### 10. Security platform case study (hypothetical)

Online tokenization and batch transformation services need workload certificates, telemetry and network security. Use a proxy sidecar to enforce mesh mTLS, certificate delivery scoped to the correct workload, and application-level authorization for cryptographic operations. Keep HSM access and plaintext key material within approved cryptographic boundaries. A sidecar is not automatically FIPS validated; adding a proxy changes the end-to-end trust path and may require separate compliance review.

```mermaid
flowchart LR
    subgraph T[Tokenization Pod]
      A[Tokenization app] --> P[Mesh proxy]
      A --> C[Telemetry agent]
    end
    subgraph K[Key Management Pod]
      Q[Mesh proxy] --> M[Key management app]
    end
    P <-->|mTLS| Q
    M --> H[Authorized HSM interface]
    C --> O[Telemetry gateway]
```

Never export plaintext data, private keys or raw sensitive tokens in telemetry. Enforce authorization for key use, rotation and revocation inside the relevant trust boundary; do not bypass validation to recover availability. This architecture is illustrative and does not describe actual CipherTrust internals.

### 11. Production decisions and observability

| Metric | Purpose |
|---|---|
| Sidecar CPU/memory and restarts | Identify overhead and instability |
| Proxy P95/P99 latency, active connections | Detect bottlenecks |
| Proxy 5xx, retries, rejected requests | Diagnose traffic failures |
| Certificate expiration and renewal errors | Prevent authentication outages |
| Collector queue length, dropped spans/logs | Detect telemetry degradation |
| Configuration sync status | Detect stale policy |
| Pod readiness, termination durations | Validate lifecycle correctness |

Troubleshooting: inspect `kubectl describe pod`, per-container logs and resource usage; for Istio use `istioctl proxy-status` and `istioctl proxy-config` as appropriate. Compare proxy and app metrics. Test failure of the sidecar while the app is healthy and validate graceful shutdown, recovery and critical service SLOs.

Use sidecars where local per-instance access, isolation or common multi-language behavior matters. Avoid one agent per Pod if node-level collection meets requirements. Independently scalable shared processing may belong in a gateway. Avoid business logic in the sidecar, unnecessary privileges, and excessive per-Pod overhead. Upgrading a sidecar image in a Deployment template typically rolls out new Pods even though a sidecar process can restart independently within an existing Pod.

### 12. Advantages and disadvantages

| Advantages | Disadvantages |
|---|---|
| Language-agnostic infrastructure capabilities | Per-instance resource overhead |
| Separation of domain and infrastructure logic | Additional local process and network failure modes |
| Local communication | Co-scaling may waste resources |
| Consistent policy and telemetry | Complex lifecycle and debugging |
| Independent process isolation | Shared Pod trust boundary |
| Reusable platform components | Updates often require Pod rollout |

### 13. Principal Architect interview Q&A

**Q1. Does each container have a separate IP?** Normally no; containers share Pod networking and port space.

**Q2. Can both containers bind 8080?** Normally not on the same address/protocol; use distinct ports.

**Q3. How is a native sidecar declared?** `initContainers` with container-level `restartPolicy: Always` (stable since Kubernetes 1.33).

**Q4. How is it different from a regular init container?** It keeps running once started; the next init stage can proceed after its startup criteria are satisfied.

**Q5. Can sidecar restart independently?** Yes, but a required proxy restart can disrupt app traffic. Independent lifecycle is not independent scaling.

**Q6. Why do native sidecars matter for Jobs?** A long-running native sidecar does not keep the Job running once its primary work finishes.

**Q7. Is a sidecar mandatory for Istio?** No. Ambient mode uses a different data plane topology.

**Q8. Is mesh mTLS the same as application end-to-end TLS?** No. A typical sidecar terminates mesh encryption at the proxy; local app connections can be plaintext.

**Q9. Does mesh mTLS replace OAuth2 authorization?** No. Workload authentication and business/user authorization are distinct concerns.

**Q10. How do you prevent retry storms?** Assign retry ownership, cap total attempts, enforce deadlines, avoid retrying non-idempotent operations blindly.

**Q11. Is an OTel collector sufficient for all observability?** No. Application instrumentation provides domain spans, JVM metrics and context not available to proxies alone.

**Q12. How do you calculate sidecar resource overhead?** Multiply per-instance requests by replica count; measure actual usage and latency under load.

**Q13. When use a DaemonSet instead?** When per-node log or metric collection provides the required behavior without per-Pod duplication.

**Q14. Is a sidecar an independent security boundary?** Not a strong boundary inside a shared Pod. Apply least privilege and carefully limit credentials and volumes.

**Q15. What happens if Istiod is down?** Existing proxies can often continue with their last configuration, but updates and certificate renewals may fail; test recovery and certificate lifetime.

**Q16. What is the difference between sidecar and service mesh?** Sidecar is a placement pattern; mesh is fleet-wide communication infrastructure that may or may not use sidecars.

### 14. Interview summary

The Sidecar Pattern colocates reusable infrastructure functionality with an application instance while separating business logic and support processes. I use it for local proxies, credential delivery and telemetry when per-instance deployment provides real value. In Kubernetes I distinguish traditional and native sidecars, define startup/readiness/shutdown semantics, and account for per-replica resource overhead. I evaluate security boundaries, failure behavior, duplicated retries, observable SLOs and alternative topologies such as node agents, shared gateways or ambient mesh. A sidecar is an architectural trade-off, not a mandatory container for every service.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microsoft — Sidecar Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sidecar)
- [Kubernetes — Sidecar Containers](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/)
- [Kubernetes — HPA](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)
- [Istio — Architecture](https://istio.io/latest/docs/ops/deployment/architecture/)
- [Istio — Data Plane Modes](https://istio.io/latest/docs/overview/dataplane-modes/)
- [Istio — PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/)
- [OpenTelemetry — Agent Deployment](https://opentelemetry.io/docs/collector/deploy/agent/)

All code/configuration is illustrative and not integration-tested. Images and gateway addresses are examples. Validate compatible versions, security settings, credentials, readiness and operational behavior before production use.

---

<a id="pattern-11"></a>

## 11. Multiple Service Instances per Host Pattern

### 1. Definition and motivation

Run several independently deployed microservice instances on a physical server or VM. Instances may represent different services or replicas of the same service. Sharing the host OS and hardware can improve resource utilization and reduce overhead. The trade-off is shared CPU, memory, network, disk and host failure domains. This is a placement decision; it does not require a shared business model, database or release cycle.

```mermaid
flowchart TD
    subgraph VM[VM - Linux - 16 vCPU and 32 GiB]
        O[Order JVM :8081] --> OS[Shared Linux OS]
        P[Payment JVM :8082] --> OS
        I[Inventory JVM :8083] --> OS
        N[Notification JVM :8084] --> OS
        OS --> HW[CPU - RAM - disk - network]
    end
```

#### Worked infrastructure example

| Workload | vCPU requirement | Memory requirement |
|---|---:|---:|
| Order | 2 | 3 GiB |
| Payment | 2 | 4 GiB |
| Inventory | 1 | 2 GiB |
| Notification | 1 | 1 GiB |
| Total | 6 | 10 GiB |

Four dedicated 4-vCPU/8-GiB VMs provision 16 vCPU and 32 GiB; a shared 8-vCPU/16-GiB VM provisions 8 vCPU and 16 GiB. Allocated CPU is 37.5% vs 75%, respectively. Provisioned resources halve in this illustration, not necessarily real cost. OS overhead, burst capacity, HA and different VM pricing must be included. One shared VM is not equivalent in availability to four independent VMs.

### 2. Deployment models

```mermaid
flowchart TD
    subgraph A[Shared JVM]
        T[Tomcat JVM] --> W1[order.war]
        T --> W2[payment.war]
    end
    subgraph B[Separate JVMs on same host]
        L[Linux OS] --> J1[Order JVM]
        L --> J2[Payment JVM]
    end
    subgraph C[Containers on same host]
        R[Container runtime] --> C1[Order container]
        R --> C2[Payment container]
    end
```

| Dimension | Shared JVM | Separate JVMs | Separate containers |
|---|---|---|---|
| Heap/GC isolation | No | Yes | Yes, with one JVM each |
| Dependency isolation | Limited | Separate runtime | Image encapsulates dependencies |
| OS resources | Shared | cgroups possible | cgroups and namespaces |
| Filesystem isolation | Limited | Permissions | Container filesystem, configured mounts |
| Host failure isolation | No | No | No |

Prefer separate JVMs over a shared application server if independent deployment and heap isolation matter. Container-per-service can coexist with physical host sharing; a Kubernetes node commonly runs many Pods. The unit of deployment and physical placement are distinct dimensions.

### 3. Spring Boot implementation

Each executable JAR runs independently. Use explicit port allocation, separate service users/configuration, instance identity and health endpoints. Example Order configuration:

```yaml
spring:
  application:
    name: order-service
  lifecycle:
    timeout-per-shutdown-phase: 30s
server:
  port: ${SERVER_PORT:8081}
  shutdown: graceful
management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus
  endpoint:
    health:
      probes:
        enabled: true
```

Actuator and the relevant metrics registry must be installed; protect management endpoints. Example commands (run separately):

```bash
java -Xms512m -Xmx2g -XX:ActiveProcessorCount=2 -jar order-service.jar --server.port=8081
java -Xms512m -Xmx2g -XX:ActiveProcessorCount=2 -jar payment-service.jar --server.port=8082
java -Xms256m -Xmx1g -XX:ActiveProcessorCount=1 -jar inventory-service.jar --server.port=8083
# Another order instance on the same VM:
java -Xmx2g -jar order-service.jar --server.port=8085
```

`-Xmx` caps heap, not process memory. `ActiveProcessorCount` adjusts JVM ergonomics, not OS CPU enforcement. Multiple processes cannot ordinarily bind the same address/protocol/port simultaneously. `server.port=0` asks the OS for a free port; a discovery mechanism must publish the actual assigned port.

### 4. Production process management and cgroups

Example `/etc/systemd/system/order-service.service`, assuming the user/group and JAR directory already exist on a modern Linux host:

```ini
[Unit]
Description=Order Microservice
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=order-service
Group=order-service
WorkingDirectory=/opt/microservices/order-service
Environment=SERVER_PORT=8081
ExecStart=/usr/bin/java -Xms512m -Xmx2g -XX:ActiveProcessorCount=2 -XX:+ExitOnOutOfMemoryError -jar order-service.jar
Restart=on-failure
RestartSec=5s
MemoryHigh=3G
MemoryMax=4G
CPUQuota=200%
TasksMax=512
NoNewPrivileges=true
PrivateTmp=true
TimeoutStopSec=45s

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now order-service
sudo systemctl status order-service
journalctl -u order-service -f
```

| Setting | Meaning |
|---|---|
| MemoryHigh | Memory pressure/throttling threshold |
| MemoryMax | Hard cgroup memory boundary; OOM possible |
| CPUQuota=200% | CPU time equivalent to two logical CPUs, not exclusive cores |
| CPUWeight | Relative share under contention |
| TasksMax | Limits tasks including OS threads |
| Restart | Eligible process failure recovery, not host recovery |

CPU affinity/cpuset is a different control from CPU quota. Use cgroup budgets for disk I/O where supported, separate users and directory permissions, restricted secrets and network policies/firewall rules. Configure restart budgets and avoid synchronized restart storms. A process supervisor cannot repair a failed machine.

### 5. JVM memory sizing and the noisy-neighbor problem

A 2-GiB heap JVM could consume much more than 2 GiB. Native memory includes metaspace, code cache, platform-thread stacks, direct buffers, GC/JIT structures, JNI and native libraries. Resident memory differs from virtual reservations; cgroup memory may include charged file cache and other processes.

| Illustrative budget | GiB |
|---|---:|
| Maximum heap | 2.00 |
| Metaspace/class metadata | 0.20 |
| Code cache | 0.15 |
| Thread stacks (budget) | 0.25 |
| Direct buffers | 0.40 |
| Other native memory and margin | 0.50 |
| Total planning budget | 3.50 |

These are budget assumptions, not measured allocations. A 4-GiB cgroup limit would leave 0.5 GiB additional margin in this example. Validate peak cgroup memory and process RSS under representative load; NMT tracks HotSpot internal memory, not all third-party native memory. Enable with `-XX:NativeMemoryTracking=summary` and run `jcmd <pid> VM.native_memory summary` as an authorized user. Check `jcmd <pid> GC.heap_info`, `ps`, `free`, `vmstat`, `pidstat`, and cgroup memory/CPU metrics. In Java 21 use explicit limits or validated container-aware ergonomics (`MaxRAMPercentage`); avoid relying on default heap sizing when several unrestricted JVMs each see the same host memory.

```mermaid
flowchart LR
    B[Batch JVM - high CPU and memory] --> S[Shared host resources]
    A[Payment JVM - latency sensitive] --> S
    S --> C[Contention - P99 rises]
    B -. Limit with cgroups .-> L[Bounded batch capacity]
    A -. Reserve headroom .-> P[Critical capacity]
```

A stop-the-world GC in one independent JVM does not directly pause other JVMs; it can nevertheless consume shared CPU and memory bandwidth. Host OOM can kill a process. Cgroup-local OOM limits the affected allocation domain but cannot eliminate all shared resource effects. Different ports do not constitute resource isolation. Use CPU quota/weight, memory budgets, bounded threads/connections, IO limits and workload placement. Dedicated hosts may be justified when latency predictability or security boundaries dominate.

### 6. Capacity planning and placement

For a homogeneous workload, estimate maximum instances per host as the minimum of CPU, memory and other capacity limits. Example host: 16 vCPU, 32 GiB RAM; reserve 4 vCPU and 8 GiB for system overhead and operational headroom. Instance budget: 2 vCPU and 3.5 GiB.

```
CPU bound = floor((16 - 4) / 2) = 6
RAM bound = floor((32 - 8) / 3.5) = 6
Initial capacity = min(6, 6) = 6 instances
```

This is an upper planning estimate under the assumed budgets, not a benchmark. Validate shared disk, network, HSM sessions, connection counts, CPU steal/throttle and latency. For heterogeneous services, placement is multi-dimensional bin packing, accounting for correlated peaks and affinity constraints. Scaling replicas without scaling physical capacity may worsen latency.

#### Fleet database connection budget

Six replicas each with a 20-connection pool can open up to 120 connections. If DB has 100 connections available for this application, a static per-instance cap of 16 gives at most 96 (still account for rollout surge and other clients). CPU and RAM availability alone do not imply downstream capacity.

### 7. High availability: replicas vs failure domains

```mermaid
flowchart TD
    LB[Load balancer / discovery]
    subgraph A[Host A]
        O1[Order replica 1]
        P1[Payment replica 1]
        I1[Inventory replica 1]
    end
    subgraph B[Host B]
        O2[Order replica 2]
        P2[Payment replica 2]
        I2[Inventory replica 2]
    end
    LB --> O1
    LB --> O2
    LB --> P1
    LB --> P2
    LB --> I1
    LB --> I2
```

Three Order replicas on one host protect against some process failures, not loss of that host. Spread replicas across hosts and, where required, availability zones. In the diagram Host A failure removes one replica of every service. Ensure surviving capacity can handle failover traffic at target SLO; otherwise redundancy exists but overload still occurs. E.g. three 100-RPS hosts support a 200-RPS workload after loss of one (no headroom); at a 70% utilization target, three hosts tolerate only 140 RPS after one fails. Plan N+1 capacity, health-based routing, rolling maintenance and recovery tests. Anti-affinity/topology spread in Kubernetes or explicit scheduler constraints on VMs help placement. Failure domains include racks, power, storage, zones and shared upstreams. Independent VM hosts can still share a physical hypervisor unless placement guarantees apply.

### 8. Networking, discovery and deployment

```mermaid
flowchart LR
    C[API Gateway] --> D[Service discovery / load balancer]
    D --> O1[Host A :8081]
    D --> O2[Host A :8085]
    D --> O3[Host B :8081]
```

Register logical service name plus unique instance ID and routable host:port; don't register localhost for remote consumers. Eureka/Consul or infrastructure load balancers can discover multiple ports. Inside host, localhost is possible but hardcoding it creates colocation dependency; prefer logical service endpoints. Same port can be reused on different hosts or distinct network namespaces. Firewall internal ports, enforce mTLS where needed, and prevent exposing management endpoints. Independent database credentials are still required: deployment colocation does not change data ownership.

#### Rolling deploy sequence

```mermaid
sequenceDiagram
    participant LB as Load balancer
    participant S as Service instance
    participant M as Process manager
    LB->>S: Stop new traffic / mark draining
    S-->>LB: In-flight requests complete
    M->>S: SIGTERM and graceful stop
    M->>S: Start new artifact
    S-->>LB: Ready / healthy
    LB->>S: Resume traffic
```

Use backward-compatible APIs and expand/contract schema changes. Keep versioned immutable artifacts, retain rollback version, account for temporarily overlapping JVMs and capacity, and roll host by host to avoid taking all replicas down simultaneously. Do not route traffic until readiness is verified. Graceful termination needs bounded request and workflow deadlines; database rollback cannot undo externally committed effects.

### 9. Security and illustrative real-world use case

A hypothetical on-premises data-protection platform may deploy REST data protection, tokenization and job-management JVMs on one VM for small customer installations. Each process uses a distinct Linux user, secrets, port, independent heap and cgroup; batch transformation gets lower CPU weight and bounded IO/connection budgets. Critical low-latency online tokenization and key operations may need distinct hosts or dedicated HSM session budgets. Larger installations spread replicas across hosts. Shared OS remains a trust/failure domain; separate JVMs are not a hostile-tenant security boundary. Do not put private key material in command-line flags/logs. Use restricted credential delivery, permissions, certificate identities, audit and cryptographic boundary validation. FIPS compliance is not guaranteed by process separation. This is not a claim about any real product implementation.

### 10. Architectural decision matrix

| Requirement | Preferred action |
|---|---|
| Small/on-prem installation, limited resources | Multiple independently managed JVMs per VM can be reasonable |
| Independent release and runtime dependencies | Separate processes or containers |
| Strict performance or security boundary | Separate VM/host or stronger isolation |
| Dynamic scaling and scheduling | Container orchestration when operationally justified |
| Large batch and latency-sensitive API | Separate resource budgets; separate hosts if SLO requires |
| Host-level availability | Spread same-service replicas across failure domains |
| High utilization | Pack compatible workloads with headroom; measure correlated peaks |

Advantages: reduced host overhead, flexible co-location, potentially lower cost and independent process lifecycle. Disadvantages: noisy neighbors, shared failure domain, manual port/runtime management, patching coordination, security limitations, complicated bin packing and scaling. Compare actual TCO, operational effort and SLOs, not VM count alone.

### 11. Production monitoring and fault injection

| Metric | Purpose |
|---|---|
| Per-process RSS / cgroup memory | Identify host pressure and leaks |
| JVM heap, GC pause, allocation rate | Diagnose Java memory and GC |
| CPU utilization, throttling, steal | Identify CPU contention |
| Host free/available memory and PSI | Detect memory pressure |
| Disk latency/IOPS and network throughput | Find shared I/O bottlenecks |
| Thread count and open descriptors | Detect resource exhaustion |
| DB/HSM connection utilization | Protect downstream capacity |
| Service P95/P99 latency, errors, readiness | Validate user-visible SLO |
| Restart rate and failed host count | Validate stability |
| Replicas by host/zone | Detect poor placement |

Test in staging: saturate batch capacity and observe payment latency, stop one JVM and verify other processes stay healthy, simulate host failure and verify remaining capacity, roll releases under representative traffic. Use node metrics (e.g., node_exporter) plus process/JVM Micrometer metrics and distributed tracing. Set alert thresholds from SLOs and baselines rather than arbitrary percentages.

### 12. Architect-level interview questions

**Q1. Is hosting several services on one VM a monolith?** No. Deployment placement is independent of service boundaries, contracts, data ownership and release autonomy.

**Q2. Can several JVMs use one port?** Generally not the same address/protocol/port in the same namespace. Use separate ports, addresses or namespaces.

**Q3. Does `-Xmx2g` bound process memory?** No. Heap is only one part of process and cgroup memory.

**Q4. What does `ActiveProcessorCount` do?** Changes JVM CPU-count ergonomics; does not enforce CPU quota or reserve cores.

**Q5. Can GC in one JVM pause another?** Not directly; shared CPU/memory contention can degrade other JVMs.

**Q6. Does multiple process deployment provide high availability?** Only against some process faults. Host failure removes all colocated instances.

**Q7. How do you handle noisy neighbors?** cgroup controls, bounded pools, I/O limits, host headroom, placement and dedicated capacity when necessary.

**Q8. Does systemd recover host failure?** No; use external orchestration, health-based routing and redundant hosts.

**Q9. How do you choose instance count?** Use measured resource budgets and multidimensional packing, validated against load, downstream capacities, rollout surge and N+1 failover.

**Q10. Can colocated services use different Java versions?** Yes with distinct JVM paths/runtime installations or containers; manage patches and compatibility separately.

**Q11. How do you maintain discovery?** Register unique instance ID and routable host:port under the logical service name, remove or drain unhealthy endpoints.

**Q12. Is a shared host a security boundary?** No; process/user isolation reduces exposure but shares kernel and host administration. Select stronger boundaries when required.

**Q13. Can microservices share a DB because they share a host?** Physical placement does not change data ownership; avoid unrestricted shared tables and credentials.

**Q14. How does this relate to Kubernetes?** Nodes commonly host multiple Pods, but container-level deployment provides a different isolation and scheduling abstraction.

**Q15. What happens if scaling from 3 to 10 JVMs on same host?** It may improve throughput only until shared resources or downstream limits are reached; measure contention rather than assume linear scaling.

**Q16. How do you roll out without downtime?** Drain one replica, replace versioned artifact, wait for readiness, restore routing and continue while preserving enough surviving capacity.

### 13. Interview summary

Multiple Service Instances per Host is an infrastructure placement pattern that runs independent microservice instances on a common VM or physical server to improve resource utilization. I prefer independent JVMs and supervised execution for VM-based deployments, with cgroup controls and resource-aware placement. I account for heap and native memory, downstream pools, host failure correlation and N+1 capacity. I use service discovery and graceful rolling deployments while preserving domain and data ownership. For stronger security or latency isolation, I consider separate hosts; for automated dynamic scheduling, containers may be a better operational choice. The decision is driven by measured TCO, SLOs and blast radius, not just instance density.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microservices.io — Multiple service instances per host](https://microservices.io/patterns/deployment/multiple-services-per-host.html)
- [systemd resource control](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)
- [Java 21 JVM options](https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html)
- [Java 21 Native Memory Tracking](https://docs.oracle.com/en/java/javase/21/vm/native-memory-tracking.html)
- [Spring Boot Actuator endpoints](https://docs.spring.io/spring-boot/reference/actuator/endpoints.html)

Code/configuration examples are instructional and not integration-tested. Numerical resource allocations are illustrative. Validate host and JVM versions, privileges, process lifecycle, resource accounting, security and operational SLOs before adopting.

Next: 12. Service Instance per Host.

---

<a id="pattern-12"></a>

## 12. Service Instance per Host Pattern


**Deployment patterns — 2 of 5 | Principal Architect interview preparation**

### 1. Definition and motivation

Deploy one independently running business service instance per host environment. A host can be a physical server or VM; the container refinement is covered separately in Chapter 13. Three replicas of Order Service require three host environments, not one host dedicated to all Order replicas. OS, monitoring and management agents may still run alongside the application. This is a placement decision rather than a business decomposition or database ownership rule.

```mermaid
flowchart TD
    LB[Load balancer] --> O1[Host A - Order instance 1]
    LB --> O2[Host B - Order instance 2]
    LB --> O3[Host C - Order instance 3]
    O1 --> DB[(Order database)]
    O2 --> DB
    O3 --> DB
```

The main benefit is predictable resource allocation, independent configuration and a narrower host-level blast radius. It does not eliminate failures in shared storage, network, database, hypervisor or downstream dependencies.

### 2. Comparison with multiple service instances per host

```mermaid
flowchart LR
    subgraph S[Shared host - 8 vCPU]
        R[Reporting - 7 CPU]
        P[Payment - 0.5 CPU]
        O[Order - 0.5 CPU]
    end
    subgraph A[Dedicated host A]
        R2[Reporting]
    end
    subgraph B[Dedicated host B]
        P2[Payment]
    end
    subgraph C[Dedicated host C]
        O2[Order]
    end
```

| Dimension | Multiple instances per host | Single instance per host |
|---|---|---|
| Utilization | Higher potential | May be lower |
| Workload isolation | Shared OS and resources | Stronger at chosen boundary |
| Port allocation | Conflicts possible | Same port can be reused on separate hosts |
| Host loss | Multiple colocated instances | One business instance per logical host |
| Deployment | Coordinate shared resources | Independent host replacement |
| Cost attribution | Requires allocation | Simpler |
| Operational overhead | Fewer OS installations | More OS images and hosts |

Reporting can exhaust its own VM's CPU without directly taking all CPU from Payment's guest OS. Physical hypervisor contention may remain. This is a deployment-level application of Bulkhead (Chapter 9).

### 3. Physical, VM and container isolation

```mermaid
flowchart TD
    subgraph BareA[Physical server A]
        S1[Payment 1] --> OS1[OS 1] --> HW1[Hardware A]
    end
    subgraph BareB[Physical server B]
        S2[Payment 2] --> OS2[OS 2] --> HW2[Hardware B]
    end
    subgraph HV[Virtualized physical server]
        subgraph VM1[VM 1]
            V1[Payment 1] --> G1[Guest OS 1]
        end
        subgraph VM2[VM 2]
            V2[Payment 2] --> G2[Guest OS 2]
        end
        G1 --> H[Hypervisor]
        G2 --> H
        H --> HW[Shared hardware]
    end
    subgraph Node[Container host]
        C1[Container 1] --> K[Shared kernel]
        C2[Container 2] --> K
        K --> N[Hardware]
    end
```

| Dimension | Physical server | VM | Container |
|---|---|---|---|
| Independent OS kernel | Yes | Yes | Usually no |
| Physical sharing | No at server boundary | Possible | Yes |
| Startup overhead | Higher | Moderate | Generally lower |
| Resource density | Lower | Medium | Higher |
| Isolation mechanism | Hardware | Hypervisor | Namespaces and cgroups |

A Type 1 hypervisor (e.g. ESXi, Hyper-V) operates at the virtualization layer; a Type 2 hypervisor (e.g. VirtualBox) runs through a host OS. Four vCPUs are not necessarily four exclusive physical cores. Understand CPU scheduling, memory overcommitment, virtual disk performance and placement. Separate VMs are not automatically separate physical failure domains.

### 4. Spring Boot deployment on separate VMs

Example: Order 10.0.1.10, Payment 10.0.1.20, Inventory 10.0.1.30. All may listen on port 8080. Do not hardcode these IPs in business code.

```yaml
spring:
  application:
    name: payment-service
  lifecycle:
    timeout-per-shutdown-phase: 30s
server:
  port: 8080
  shutdown: graceful
management:
  endpoint:
    health:
      probes:
        enabled: true
  endpoints:
    web:
      exposure:
        include: health,info,prometheus
```

For an 8 GiB VM:

```bash
java -Xms2g -Xmx4g -XX:+UseG1GC \
  -XX:+ExitOnOutOfMemoryError -jar payment-service.jar
## Alternative sizing: evaluate MaxRAMPercentage instead of explicit Xmx
java -XX:MaxRAMPercentage=50.0 -jar payment-service.jar
```

Heap is only one portion of process memory; allow for native memory, GC, threads, direct buffers, agents and OS overhead. A dedicated VM still benefits from explicit budgets.

`/etc/systemd/system/payment-service.service`:

```ini
[Unit]
Description=Payment Microservice
After=network-online.target
Wants=network-online.target
[Service]
Type=simple
User=payment
Group=payment
WorkingDirectory=/opt/payment
ExecStart=/usr/bin/java -Xms2g -Xmx4g -XX:+ExitOnOutOfMemoryError -jar payment-service.jar
Restart=on-failure
RestartSec=5s
TimeoutStopSec=45s
NoNewPrivileges=true
PrivateTmp=true
[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now payment-service
sudo systemctl status payment-service
curl http://localhost:8080/actuator/health/readiness
```

Assumes service account, artifact, compatible Java runtime and Actuator are installed. Prometheus metrics need the relevant registry dependency and secure endpoint exposure. systemd recovers process failures, not host failures.

### 5. AWS EC2 architecture and tenancy distinctions

```mermaid
flowchart TD
    C[Clients] --> ALB[Application Load Balancer]
    subgraph AZA[Availability Zone A]
        A1[Payment VM 1]
        A2[Payment VM 2]
    end
    subgraph AZB[Availability Zone B]
        B1[Payment VM 3]
        B2[Payment VM 4]
    end
    ALB --> A1
    ALB --> A2
    ALB --> B1
    ALB --> B2
    ASG[Auto Scaling group - Launch template] -. manages .-> A1
    ASG -. manages .-> A2
    ASG -. manages .-> B1
    ASG -. manages .-> B2
    A1 --> D[(HA Payment DB)]
    A2 --> D
    B1 --> D
    B2 --> D
```

One service instance per EC2 VM does not imply AWS Dedicated Host tenancy.

| EC2 tenancy | Meaning | Typical reason |
|---|---|---|
| Default | VMs may share hardware with other accounts | General-purpose deployments |
| Dedicated Instances | Hardware isolated from other AWS accounts, limited placement visibility | Account-level physical isolation |
| Dedicated Hosts | Physical server allocated for customer use, host visibility and placement control | Licensing or explicit physical-placement requirements |

Dedicated Instances and Dedicated Hosts can still run multiple VMs belonging to your account. If one business instance per physical server is required, enforce that placement separately. A dedicated host is not automatically a dedicated AZ or HA solution.

### 6. Immutable deployment pipeline

```mermaid
flowchart LR
    A[Git commit] --> B[Build and test JAR]
    B --> S[Security scan and sign]
    S --> I[Build versioned VM image - AMI]
    I --> T[Launch template version]
    T --> R[ASG instance refresh]
    R --> H[Readiness and business validation]
    H --> C[Drain and replace old VMs]
```

Prefer immutable VM images over SSH-based changes on running hosts. Separate environment configuration and secrets from the image. Use instance roles, external secret management, encrypted disks and health checks. Use versioned launch templates and instance refresh with adequate minimum healthy capacity; rollout batches must allow startup and warm-up. Roll back to the previous compatible image/template, but database schema changes may need forward recovery. Never bake live credentials into an AMI.

### 7. High availability and failure capacity

```mermaid
flowchart TD
    LB[Load balancer] --> A[AZ A - VM 1]
    LB --> B[AZ B - VM 2]
    LB --> C[AZ C - VM 3]
    A --> DB[(Database with independent HA)]
    B --> DB
    C --> DB
```

Three VMs each support 250 RPS at full measured capacity. Target utilization is 70%, required demand 400 RPS.

- Normal capacity = 750 RPS, utilization = 53.3%.
- After one VM failure = 500 RPS, utilization = 80%, exceeding the target.
- Required replicas with one failure and 70% utilization: ceil(400 / (250 x 0.7)) + 1 = 4.
- Four replicas after one failure provide 750 RPS; 400 / 750 = 53.3%.

General formula: N = f + ceil(traffic / (per-instance capacity x target utilization)), assuming f independent instance losses. For an AZ failure, f is the number of replicas lost in the largest modeled zone; solve for placement and capacity together. Account for startup delay, downstream bottlenecks, deployment surge, unequal traffic distribution and peak demand. Separate hosts do not guarantee independent physical hardware; place replicas across verified failure domains.

### 8. Cost and utilization worked example

Hypothetical rates only, not live cloud prices. Four workloads require 2 CPU each and 3 GiB each. Each dedicated 4 CPU/8 GiB VM costs $0.20/hour, while one 8 CPU/16 GiB shared VM costs $0.45/hour. Assume 730 hours/month.

| Model | Hourly | Monthly | Allocated CPU utilization |
|---|---:|---:|---:|
| Four dedicated VMs | $0.80 | $584.00 | 50% |
| One shared VM | $0.45 | $328.50 | 100% |

The latter is NOT an equivalent production design: it has no CPU headroom and a wider failure domain. Compare equivalent SLOs, redundancy, capacity and peak performance. Cost per successful request, licenses, disk, network, OS operations, and recovery costs matter. Independently right-size VMs, select appropriate instance families, use autoscaling for variable workloads and purchase commitments only against predictable demand.

### 9. Deployment lifecycle and discovery

```mermaid
sequenceDiagram
    participant ASG as Deployment controller
    participant V as New VM
    participant LB as Load balancer
    participant O as Old VM
    ASG->>V: Launch versioned image
    V->>V: Initialize and warm up JVM
    V-->>LB: Register and pass readiness
    LB->>V: Start serving requests
    ASG->>LB: Deregister old VM
    LB->>O: Drain existing connections
    ASG->>O: Graceful shutdown and terminate
```

Use health checks that reflect ability to serve; avoid endless replacement loops caused by shared dependencies. Service discovery or load balancers maintain dynamic endpoints. Avoid using local disk or memory as the only durable state; persistent business state belongs in separately protected stores. Manage shutdown of requests and background jobs with deadlines, checkpoints and idempotency. Separate VM replicas may share a service identity but should not share private keys unnecessarily.

### 10. Security and enterprise use case

Illustrative CipherTrust-like platform: separate hosts for low-latency REST tokenization and CPU-intensive batch transformation. Key Management may run on a more tightly controlled host environment, with HSM access, restricted network policies and managed identity. Dedicated hosts may be justified when contractual or licensing requirements explicitly require hardware separation; do not claim FIPS compliance based solely on physical isolation or TLS. Verify the validated cryptographic module and its operational boundary. Use independently provisioned credentials, OS hardening, patch automation, least privilege, controlled outbound network access, encrypted volumes and monitoring. HSM, database, network and CA remain potential shared dependencies; reserve capacity by business criticality.

### 11. Monitoring and failure tests

| Metric | Purpose |
|---|---|
| CPU utilization and steal time | Guest/host contention |
| Memory RSS and native memory | JVM and process sizing |
| GC pause and heap pressure | Latency and memory stability |
| Disk latency and network errors | Underlying shared bottlenecks |
| Target health and healthy replicas | Availability |
| P95/P99 latency, error rate | Service SLO |
| Instance replacement/warm-up time | Recovery time |
| Replica distribution by AZ | Correlated failure risk |
| DB/HSM connection/session usage | Shared downstream budget |
| Cost per successful operation | Cost efficiency |

Test instance termination, AZ loss where practical, rolling image updates, traffic surges and degraded database connections. A healthy VM is not evidence that business transactions work. Track request success and validated business outcomes.

### 12. When to use and when not to use

Use when stronger guest OS isolation, predictable latency, independent OS/runtime stacks, licensing, simple VM-based on-prem operations or explicit hardware boundaries justify it. Avoid defaulting to bare metal for small low-utilization services or assuming one VM per instance automatically solves HA or security. Containers may be more efficient when large numbers of small services are deployed and their threat model permits shared kernels. Prefer independent data ownership regardless of deployment topology. For one VM per service instance, additional infrastructure costs, OS patching, slower image provisioning, and potential fragmentation of unused capacity must be justified by SLO and security benefits.

### 13. Interview questions and answers

**Q1. Does one service per host mean one host per service type?** No; one host per running instance. Three replicas mean three host environments.

**Q2. Are all three replicas necessarily on different physical servers?** No; separate VMs can share a hypervisor. Explicit placement or fault-domain policies are needed.

**Q3. Does this pattern require AWS Dedicated Hosts?** No. Standard EC2 VMs can implement the logical pattern. Dedicated Host tenancy is a distinct physical allocation choice.

**Q4. Dedicated Instance vs Dedicated Host?** Both isolate hardware from other AWS accounts; Dedicated Hosts additionally offer physical-host visibility and placement control.

**Q5. Can two services listen on port 8080?** Yes, when they are in different hosts/network namespaces.

**Q6. Does a dedicated VM guarantee a latency SLO?** No. Hypervisor, network, storage and downstream bottlenecks remain.

**Q7. Does a dedicated host guarantee HA?** No. Deploy replicas across independent failure domains with sufficient post-failure capacity.

**Q8. How do you calculate capacity for N+1?** Compute the healthy replicas required at target utilization, then add enough replicas to absorb one modeled instance loss.

**Q9. How do you deploy without downtime?** Build a versioned image, launch replacement capacity, warm up, pass readiness, drain old traffic and terminate gracefully.

**Q10. Does systemd recover VM failure?** No. A service supervisor restarts processes; external orchestration must replace failed hosts.

**Q11. Can the VM store session state locally?** Only if losing it is acceptable or appropriately replicated; external durable stores usually improve replaceability.

**Q12. How does one service per VM differ from one service per container?** VMs have independent guest kernels; conventional containers share a kernel with namespace/cgroup isolation.

**Q13. Does Xmx limit all JVM process memory?** No. Account for native memory, GC, thread stacks and buffers.

**Q14. Is a dedicated host sufficient for FIPS 140-3 compliance?** No. The applicable validated module, configuration and cryptographic boundary must be evaluated.

**Q15. What is the most important trade-off?** Workload isolation and predictability versus cost, resource density and operational overhead.

### 14. Principal Architect interview answer

The pattern assigns each service instance an independent host boundary. For VM deployments, I prefer immutable images, independent JVM tuning, supervised startup, health-based load balancing and automated replacement. I distinguish logical VM isolation from physical placement and design replica distribution and post-failure capacity explicitly. Shared downstream dependencies still require bulkheads, timeouts and independent HA. I select this architecture when latency predictability, security boundaries, operational simplicity or licensing justify the infrastructure footprint, rather than mandating dedicated hardware for every microservice.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microservices.io — Single Service Instance per Host](https://microservices.io/patterns/deployment/single-service-per-host.html)
- [Microservices.io — Service Instance per VM](https://microservices.io/patterns/deployment/service-per-vm.html)
- [AWS EC2 Dedicated Hosts](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/dedicated-hosts-overview.html)
- [AWS EC2 Dedicated Instances](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/dedicated-instance.html)
- [AWS EC2 Auto Scaling launch template advanced settings](https://docs.aws.amazon.com/autoscaling/ec2/userguide/advanced-settings-for-your-launch-template.html)

All metrics, cost figures and architectures are illustrative, not measurements or actual cloud pricing. Configuration snippets are instructional and have not been integration-tested.

Next: 13. Service Instance per Container.

---

<a id="pattern-13"></a>

## 13. Service Instance per Container Pattern

**Deployment patterns — 3 of 5 | Principal Architect interview preparation**

### 1. Definition and motivation

Package each independently running service instance in a container. Five replicas of Order Service mean five application containers created from an image. Auxiliary sidecars can run alongside the main container; this does not mean the service instance needs an entire machine or must have exactly one process in all circumstances. The aim is reproducible deployment, portability, independently replaceable instances, resource controls and efficient use of infrastructure without a guest OS per application.

```mermaid
flowchart TD
    H[Physical or virtual host] --> K[Linux kernel]
    K --> R[Container runtime]
    R --> O[Order container - Java 21]
    R --> P[Payment container - Java 17]
    R --> A[Analytics container - Python]
```

A shared host can otherwise accumulate incompatible runtime installations and configuration drift; a dedicated VM per instance adds guest OS overhead. Containers package user-space dependencies. Portability still depends on CPU architecture, OS/kernel compatibility and external configuration.

### 2. Compare deployment patterns

| Aspect | Shared host processes | VM per instance | Container per instance |
|---|---|---|---|
| Guest kernel | Shared | Separate | Normally shared |
| Deployment unit | JAR/package | Machine image | Container image |
| Dependencies | Managed on host | Per VM | Per image |
| Resource enforcement | OS controls | Hypervisor and guest OS | cgroups |
| Network | Shared by default | Separate virtual network | Network namespace (Pod-level in Kubernetes) |
| Startup | Process startup | Guest boot plus app startup | Process startup plus image/runtime overhead |
| Density | High | Lower | High |
| Security boundary | Process | Hypervisor | Namespace/cgroup + security controls |

```mermaid
flowchart TD
    subgraph Shared[Shared host]
      J1[Order JVM]
      J2[Payment JVM]
    end
    subgraph VM[Physical host with hypervisor]
      V1[Order VM and guest OS]
      V2[Payment VM and guest OS]
    end
    subgraph Containers[Host kernel and runtime]
      C1[Order container]
      C2[Payment container]
    end
```

Containers do not eliminate host-level correlated failures or shared downstream bottlenecks. Isolation and availability are distinct.

### 3. Image versus container and image layers

An image is the packaged, content-addressed artifact with filesystem layers and configuration. A container is a runtime instance with its own lifecycle and normally a writable layer. An image may create any number of replicas. A tag can be moved; a digest identifies immutable content.

```mermaid
flowchart TD
    I[order-service image] --> C1[Container 1 / JVM 1]
    I --> C2[Container 2 / JVM 2]
    I --> C3[Container 3 / JVM 3]
```

```mermaid
flowchart TD
    W[Container writable layer] --> A[Application JAR layer]
    A --> J[Java runtime layer]
    J --> B[Base filesystem layers]
```

Read-only image layers can be reused by containers on a node. OverlayFS and similar storage mechanisms can copy a lower-layer file into the writable layer when it is modified. Business-critical state must survive container replacement, so use a persistent volume or external data service with appropriate durability and backup. `EXPOSE` is metadata, not port publication.

### 4. Docker internals: namespaces, cgroups and OCI

```mermaid
flowchart TD
    CLI[Docker CLI] --> D[dockerd]
    D --> C[containerd]
    C --> S[Runtime shim]
    S --> R[OCI runtime - runc]
    R --> P[Container application process]
    P --> K[Linux kernel]
    K --> N[Namespaces]
    K --> G[cgroups]
    K --> F[Filesystem and security controls]
```

A typical container launch resolves image content, prepares filesystem and runtime configuration, establishes namespaces and resource controls, then starts and supervises the process. OCI image/runtime specifications enable compatible tools to exchange images and run containers. Kubernetes communicates with a CRI-compatible runtime such as containerd or CRI-O; it does not require Docker Engine.

| Namespace | Purpose |
|---|---|
| PID | Process IDs and process visibility |
| NET | Network interfaces, ports, routing |
| MNT | Filesystem mounts |
| IPC | Interprocess communication |
| UTS | Hostname |
| USER | UID/GID mappings when configured |
| CGROUP | Cgroup hierarchy visibility |

Cgroups provide CPU quota/weight, memory and task limits, and I/O accounting/control. Namespaces control visibility; cgroups govern resource consumption. Linux capabilities, seccomp and MAC controls provide additional security. Containers share the kernel, unlike conventional VMs.

### 5. Java 21 / Spring Boot implementation

Assume a Maven Spring Boot project with web, Actuator, and Micrometer Prometheus dependencies and an executable JAR. Example API:

```java
@RestController
@RequestMapping("/api/orders")
public class OrderController {
    @GetMapping("/{id}")
    public OrderResponse find(@PathVariable UUID id) {
        return new OrderResponse(id, "CONFIRMED", new BigDecimal("5000"));
    }
}
public record OrderResponse(UUID orderId, String status, BigDecimal amount) {}
```

`application.yml`:

```yaml
spring:
  application:
    name: order-service
  lifecycle:
    timeout-per-shutdown-phase: 30s
server:
  port: 8080
  shutdown: graceful
management:
  endpoint:
    health:
      probes:
        enabled: true
  endpoints:
    web:
      exposure:
        include: health,info,prometheus
```

Secure management endpoints; expose metrics only to authorized monitoring systems. Configure Maven `<build><finalName>order-service</finalName></build>` and the Spring Boot Maven plugin so the executable JAR is named `order-service.jar`.

#### Multi-stage Dockerfile

```dockerfile
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /workspace
COPY pom.xml .
RUN mvn -B dependency:go-offline
COPY src ./src
RUN mvn -B clean package

FROM eclipse-temurin:21-jre
WORKDIR /app
COPY --from=build /workspace/target/order-service.jar /app/order-service.jar
USER 10001:10001
EXPOSE 8080
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=60.0 -XX:+ExitOnOutOfMemoryError"
ENTRYPOINT ["java", "-jar", "/app/order-service.jar"]
```

```mermaid
flowchart LR
    S[Source and Maven project] --> B[Build stage: Maven + JDK]
    B --> J[Executable JAR]
    J --> R[Runtime stage: JRE + JAR]
    R --> I[Versioned container image]
```

Only the required JAR is transferred from the build stage. Use a `.dockerignore`, approved base images pinned by digest, SBOM and vulnerability scanning, and build secrets instead of embedding credentials. Example tags must be verified in the registry. Exec-form ENTRYPOINT makes Java the main process, allowing it to receive SIGTERM directly (unless another runtime init process is configured).

```bash
docker build -t order-service:1.0 .
docker run -d --name order-service \
  --cpus=2 --memory=1g --memory-swap=1g \
  --restart=on-failure -p 127.0.0.1:8081:8080 order-service:1.0
curl http://localhost:8081/actuator/health/readiness
docker ps
docker stats order-service
docker logs order-service
docker inspect order-service
```

For three replicas, use unique names and host ports (8081, 8082, 8083); they may all listen internally on 8080. Stop or remove a prior container occupying those host ports before running replacements. Apply resource and security constraints to each replica.

### 6. Networking

```mermaid
flowchart TD
    H1[Host port 8081] --> C1[Order container 1:8080]
    H2[Host port 8082] --> C2[Order container 2:8080]
    H3[Host port 8083] --> C3[Order container 3:8080]
```

```bash
docker network create commerce
docker run -d --name payment-service --network commerce payment-service:1.0
# Use a new name/port if previous demo is still running.
docker run -d --name order-network-demo --network commerce \
  -e PAYMENT_BASE_URL=http://payment-service:8080 \
  -p 127.0.0.1:8084:8080 order-service:1.0
```

Docker user-defined bridge networking supports name resolution. `localhost` is the current network namespace, not another independently networked container or host. Kubernetes containers within a single Pod instead share networking, so ordinary bindings to the same IP/port conflict. Kubernetes Services provide stable discovery across Pods.

```java
@Service
public class PaymentClient {
    private final RestClient client;
    public PaymentClient(RestClient.Builder builder,
                         @Value("${payment.base-url}") String url) {
        this.client = builder.baseUrl(url).build();
    }
}
```

Configure real client deadlines, auth and resilience policies before use.

### 7. JVM container awareness and memory

On supported Linux configurations, Java 21 HotSpot uses container resource information for runtime ergonomics. A 64 GiB/32 CPU host with a 1 GiB/2 CPU container should not be sized as an unconstrained host JVM.

```bash
java -XshowSettings:system -version
java -Xlog:os+container=trace -version
```

Run these inside the relevant container to inspect its limits. `UseContainerSupport` is enabled by default on supported platforms. `ActiveProcessorCount` adjusts reported/ergonomic CPU count, not the operating-system quota. `MaxRAMPercentage` affects maximum heap sizing, not total memory. Explicit `-Xmx` overrides percentage-based maximum heap ergonomics.

```java
public class RuntimeDiagnostics {
    public static void main(String[] args) {
        Runtime r = Runtime.getRuntime();
        System.out.println("Available processors: " + r.availableProcessors());
        System.out.println("Maximum heap MiB: " + r.maxMemory() / (1024 * 1024));
    }
}
```

A 1 GiB limit does not mean `-Xmx1g` is safe. The container accounts for other memory as well: metaspace, code cache, thread stacks, direct buffers, JNI, GC and filesystem cache depending on the workload.

| Planning component | MiB |
|---|---:|
| Heap (60% approx.) | 614 |
| Metaspace and code cache | 110 |
| Thread stacks | 80 |
| Direct and other native memory | 130 |
| Remaining headroom | 90 |
| Total | 1024 |

Offline worked calculator: heap estimate = limit × heap percentage / 100; spare = limit - heap - estimated native/nonheap budget. With 1024 MiB, 60%, 300 MiB other usage, approximately 110 MiB remains. With 90%, about -198 MiB remains. These estimates are not a guarantee of actual heap alignment or working set. Load test and monitor cgroup memory, JVM memory pools, GC and RSS. Enable NMT at startup when needed and inspect `jcmd <pid> VM.native_memory summary` using a compatible JDK tool; NMT excludes some native library allocations.

### 8. Kubernetes deployment

One service instance per application container commonly maps to one main application container per Pod, with optional sidecars. A Deployment manages ReplicaSets and the desired number of interchangeable Pods. The scheduler assigns Pods to nodes, kubelet invokes the runtime, and Services route to eligible endpoints.

```mermaid
flowchart TD
    D[Deployment: 3 replicas] --> RS[ReplicaSet]
    RS --> P1[Pod 1 - Order JVM]
    RS --> P2[Pod 2 - Order JVM]
    RS --> P3[Pod 3 - Order JVM]
    S[ClusterIP Service] --> P1
    S --> P2
    S --> P3
```

Example Deployment and Service (publish image to your registry first, replace the placeholder, provision compatible nodes and configure monitoring security):

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: order-service
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: order-service
    spec:
      terminationGracePeriodSeconds: 45
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        seccompProfile:
          type: RuntimeDefault
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: kubernetes.io/hostname
          whenUnsatisfiable: DoNotSchedule
          labelSelector:
            matchLabels:
              app: order-service
      containers:
        - name: application
          image: registry.example.com/order-service:1.0
          ports:
            - name: http
              containerPort: 8080
          resources:
            requests:
              cpu: 500m
              memory: 768Mi
            limits:
              cpu: "2"
              memory: 1Gi
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
          volumeMounts:
            - name: tmp
              mountPath: /tmp
          startupProbe:
            httpGet:
              path: /actuator/health/liveness
              port: http
            periodSeconds: 5
            failureThreshold: 30
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: http
            periodSeconds: 5
          livenessProbe:
            httpGet:
              path: /actuator/health/liveness
              port: http
            periodSeconds: 10
      volumes:
        - name: tmp
          emptyDir:
            sizeLimit: 128Mi
---
apiVersion: v1
kind: Service
metadata:
  name: order-service
spec:
  selector:
    app: order-service
  ports:
    - port: 8080
      targetPort: http
  type: ClusterIP
```

Use a digest in production and mount any required writable paths explicitly. Test that the runtime works with non-root user and read-only root filesystem. Topology spread balances across eligible domains; it does not guarantee one Pod per host or availability-zone redundancy. Add zone spread and validate actual scheduling where needed. A PDB can limit voluntary disruptions such as node drains, not involuntary failures or Deployment rolling-update behavior.

```bash
kubectl apply -f order-service.yaml
kubectl get pods -l app=order-service -o wide
kubectl rollout status deployment/order-service
kubectl get endpointslices -l kubernetes.io/service-name=order-service
kubectl port-forward service/order-service 8080:8080
```

### 9. Requests, limits and CPU throttling

| Setting | Meaning |
|---|---|
| CPU request 500m | Scheduler accounts for half a CPU; relative CPU weight under contention |
| CPU limit 2 | CPU time quota equivalent to two CPUs; not two exclusive cores |
| Memory request 768Mi | Scheduler capacity accounting and eviction-related behavior |
| Memory limit 1Gi | cgroup memory enforcement; excess can trigger OOM kill |

If an application requires 3 CPU-seconds per second but has a 2 CPU limit, it may be throttled despite spare host CPU. The exact throttling behavior depends on cgroup configuration and workload bursts. Measure throttling counters, P99 latency and CPU pressure. Avoid blindly removing limits or imposing them universally: match workload SLOs and multi-tenant governance.

QoS classes: Guaranteed requires matching CPU and memory requests/limits for every relevant container under conventional per-container resources; Burstable has requests/limits but does not qualify as Guaranteed; BestEffort has neither CPU nor memory requests or limits. QoS influences eviction/OOM handling, but is not an uptime guarantee. The manifest above is Burstable.

### 10. OOMKilled versus JVM OutOfMemoryError

```mermaid
flowchart TD
    M[Memory pressure] --> A{Which boundary fails?}
    A -->|Java allocation fails| J[Java OutOfMemoryError]
    A -->|Kernel cgroup OOM| K[Process killed by kernel]
    J --> L[Java logs or heap dump if configured]
    K --> O[Container termination may show OOMKilled]
    O --> R[Kubelet restart according to policy]
```

A JVM can throw `OutOfMemoryError` even below the cgroup limit (e.g. Java heap exhausted). Kernel OOM can kill the process without a Java exception or heap dump. Exit code 137 means termination by SIGKILL conventionally, not proof of OOM. Inspect the termination reason and node events. `CrashLoopBackOff` is a restart backoff status, not the root cause.

```bash
kubectl describe pod <pod>
kubectl logs <pod> -c application --previous
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[0].lastState.terminated}'
kubectl top pod <pod> --containers
```

Investigate heap pressure, direct memory, thread count, native allocations, page cache and node memory pressure. Don't increase heap blindly. Heap dumps can include secrets; handle them as sensitive artifacts with access and retention controls.

### 11. Availability, autoscaling and deployment

```mermaid
flowchart TD
    S[Service] --> A[Node A - Order Pod]
    S --> B[Node B - Order Pod]
    S --> C[Node C - Order Pod]
```

Three Pods on the same node protect against some process failures but not node failure. Spread across failure domains, use readiness and sufficient spare capacity. If each Pod supports 200 RPS and the target post-failure utilization is 70%, at 400 RPS with one Pod lost, ceil(400 / 140) + 1 = 4 replicas, assuming balanced independent failures. A zone loss can remove more than one replica.

```mermaid
sequenceDiagram
    participant D as Deployment
    participant N as New Pod
    participant S as Service
    participant O as Old Pod
    D->>N: Create new version
    N-->>D: Startup and readiness succeed
    S->>N: Route eligible traffic
    D->>O: Terminate old Pod
    O->>O: Graceful shutdown
    Note over D,O: Repeat until rollout completes
```

Endpoint removal and app termination are asynchronous. Allow propagation/drain time where required, use bounded deadlines and idempotency, test long-lived connections and Kafka consumer shutdown. With 3 replicas, maxSurge 1 and maxUnavailable 0, plan for at least 4 nonterminating Pods; terminating Pods can temporarily consume extra resources. A rollback of the image does not reverse a database migration. Use expand/contract schema changes.

```bash
kubectl set image deployment/order-service application=registry.example.com/order-service:2.0
kubectl rollout status deployment/order-service
kubectl rollout undo deployment/order-service
```

HPA scales the replica count; node autoscaling provides node capacity when eligible Pods cannot be placed. HPA based on CPU utilization uses requests as its denominator. Use latency, queue lag or throughput signals when more meaningful. Additional replicas multiply connection pools and downstream demand: 20 Pods × 10 DB connections = 200 potential connections, before rollout surge. If DB allocation is 150, reduce pool size or constrain fleet size with headroom.

### 12. Container security and supply chain

Run as non-root, drop unnecessary capabilities, use a read-only root filesystem, mount only required paths and apply seccomp and NetworkPolicies (with an enforcing CNI). Avoid privileged containers and exposing the Docker socket. Disable unnecessary service account token mounts. Use scoped identity, external secrets, approved base images, digest pinning, SBOM, scanning, signing and admission policy. A Kubernetes Secret encoded in base64 is not encryption; configure encryption at rest and RBAC. Never bake secrets into image layers or build arguments. Kernel sharing is a meaningful threat-model boundary; consider sandboxed runtimes or separate VMs/nodes when required.

### 13. Security-platform example

Hypothetical data security platform: online tokenization requires low latency; batch transformation requires throughput; key management requires restricted access and controlled HSM capacity. Separate deployments/images, resource controls, node placement where justified, and separate HSM session budgets. Keep keys out of image layers and logs. Use workload identity and mTLS where appropriate. FIPS 140-3 compliance depends on validated cryptographic modules, approved configurations and boundaries, not on containerization alone. This is not a claim about actual CipherTrust internals.

```mermaid
flowchart TD
    G[API Gateway] --> O[Online tokenization Pods]
    Q[Batch queue] --> B[Batch worker Pods]
    O --> OB[Online session budget]
    B --> BB[Batch session budget]
    OB --> H[HSM / key service]
    BB --> H
```

### 14. Architect decisions and production monitoring

| Decision | Reasoning |
|---|---|
| One container per service instance | Independent lifecycle and release; allow tightly coupled sidecars in same Pod |
| Stateless app containers | External durable state enables replacement |
| Dedicated VM or container | Evaluate security and performance boundaries, density and operational cost |
| Resource requests and limits | Measured CPU/memory behavior; account for peak load and startup |
| Rollout | Readiness, graceful shutdown, compatible APIs/schema, surge capacity |
| Dependency limits | Pool sizes, HSM sessions and broker budgets scale with replicas |
| Failure domains | Spread workloads and reserve post-failure capacity |

Monitor container CPU, throttling, memory working set/RSS, OOM kills, restart counts, pending Pods, image-pull failures, JVM heap/GC/native memory, readiness, startup time, latency, error rate and downstream saturation. Use Prometheus/Micrometer/OpenTelemetry; test node loss, memory spikes and rolling upgrades. Example diagnostic commands: `kubectl get events --sort-by=.metadata.creationTimestamp`, `kubectl describe pod`, `kubectl logs --previous`, `kubectl top pods --containers`, `docker stats`.

Advantages: portable artifacts, runtime consistency, higher density, replaceability, resource controls, orchestration. Disadvantages: shared kernel, node failure domain, image supply chain, distributed networking and orchestration complexity, resource tuning, image pull and JVM warm-up delay.

### 15. Architect-level interview Q&A

**1. Image vs container?** Image is packaged content/configuration; a container is a runtime instance. Many instances may use one image.

**2. Is a container a VM?** No. Conventional Linux containers share the host kernel; VMs run guest kernels.

**3. Namespaces vs cgroups?** Namespaces isolate visibility; cgroups account for and control resources.

**4. Can different containers use port 8080?** Yes in separate network namespaces; containers within one Kubernetes Pod share its port space.

**5. Does Kubernetes require Docker?** No. It uses CRI-compatible runtimes such as containerd or CRI-O.

**6. Why multi-stage builds?** Keep build toolchain and sources out of runtime image where unnecessary; reduce size and attack surface.

**7. Does Xmx equal container memory?** No. Native memory and other usage count as well.

**8. Is OOMKilled the same as Java OutOfMemoryError?** No. Kernel kill may terminate without a Java exception; Java allocation failure can happen below container limit.

**9. Does exit code 137 prove OOM?** No; inspect termination reason and events.

**10. Request vs limit?** Requests influence placement and CPU shares; limits enforce resource ceilings with distinct CPU and memory behavior.

**11. What happens if CPU limit is reached?** Work can be throttled; not normally killed for exceeding CPU quota.

**12. Can sidecars coexist with this pattern?** Yes. One main app container per instance, with auxiliary containers in the same Pod where justified.

**13. Does 3 replicas guarantee HA?** No. Placement, dependency availability and remaining capacity matter.

**14. Is a read-only root filesystem enough for security?** No. Combine least privilege, identity, network policy, supply-chain controls and appropriate isolation.

**15. What happens to files on restart?** A container's writable layer is tied to its container lifecycle; replacement can lose it. Kubernetes emptyDir survives container restarts but not Pod removal; persistent storage is separate.

**16. Does autoscaling always improve throughput?** No. Downstream capacity, connection pools and node availability can limit scaling.

**17. Why exec-form ENTRYPOINT?** It avoids an intermediary shell that may not forward signals to Java; supports predictable shutdown.

**18. How would you choose VM vs container?** Compare threat model, kernel requirements, resource predictability, SLOs, cost, and operational maturity.

### 16. Interview-ready explanation

Service Instance per Container packages each service instance with its user-space runtime and dependencies into an independently replaceable execution unit. I use OCI images, immutable delivery, resource requests and limits, workload identity and orchestration to improve deployment consistency and infrastructure efficiency. For Java services I validate container awareness, heap and native memory, CPU throttling, startup and graceful shutdown. I design placement across independent failure domains, bound shared downstream resources, and harden the image supply chain. Containers are not dedicated VMs; I choose stronger isolation where the threat model or compliance requirements demand it.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microservices.io — Service Instance per Container](https://microservices.io/patterns/deployment/service-per-container.html)
- [Docker — Resource constraints](https://docs.docker.com/engine/containers/resource_constraints/)
- [Docker — Multi-stage builds](https://docs.docker.com/build/building/multi-stage/)
- [Java 21 command reference](https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html)
- [Kubernetes — Resource Management](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- [Kubernetes — Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)
- [Kubernetes — Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)

Examples and capacity values are illustrative; snippets are not a complete integration-tested project. The offline guide converts chat diagrams to Mermaid and interactive controls to worked calculations.

Next: 14. Serverless Deployment Pattern.

---

<a id="pattern-14"></a>

## 14. Serverless Deployment Pattern

**Deployment patterns — 4 of 5 | Principal Architect interview preparation**

### 1. Definition and motivation

Serverless deployment abstracts much of server provisioning, infrastructure lifecycle and scaling from the application team. Servers still exist. The team remains responsible for code, data, IAM, observability, business consistency, dependencies and cost. Function-as-a-Service (FaaS), such as AWS Lambda, is one implementation; managed container platforms such as Fargate and Cloud Run are also serverless approaches. This chapter focuses on conventional AWS Lambda event functions with Java 21 rather than newer specialized Lambda execution models. Verify current limits for the selected execution model and region.

```mermaid
flowchart TD
    H[HTTP via API Gateway] --> L[Lambda function]
    S[S3 event] --> L
    Q[SQS event source mapping] --> L
    T[EventBridge schedule] --> L
    L --> E1[Execution environment 1]
    L --> E2[Execution environment 2]
    L --> EN[Execution environment N]
    E1 --> D[(Durable state)]
    E2 --> D
    EN --> D
```

A document-processing system may have traffic ranging from 5 to 1000 requests/s. Fixed capacity sized for peak can be underutilized. Serverless can dynamically provision capacity subject to quotas, scaling rates and downstream limits. It is useful for intermittent, asynchronous and bursty workloads but is not automatically cheaper or faster.

### 2. Microservice vs function; comparison with previous deployment patterns

One bounded context may own multiple function entry points. Do not equate each handler with a microservice. For example CreateOrder, GetOrder, CancelOrder and OrderEventHandler can share the Order domain model and database ownership. A different bounded context should not bypass that ownership.

```mermaid
flowchart TD
    G[API Gateway] --> A[CreateOrder]
    G --> B[GetOrder]
    G --> C[CancelOrder]
    Q[Order events] --> E[OrderEventHandler]
    subgraph Order[Order bounded context]
        A --> D[(Order DB)]
        B --> D
        C --> D
        E --> D
    end
```

| Dimension | VM | Kubernetes | Lambda event functions |
|---|---|---|---|
| Deployment unit | JAR or VM image | Pod/container image | Function package or compatible image |
| Scaling | VM fleet | Pod/controller | Execution environments |
| Idle cost | Usually provisioned time | Node/pod resources | Usually usage-based on demand |
| Runtime control | High | High | More constrained |
| Startup | OS + app | Image + app | Initialization or restoration |
| Long-running work | Suitable | Suitable | Bounded invocation duration |
| Best fit | OS-specific services | Steady or complex workloads | Intermittent and event-driven work |

### 3. Lambda internals and cold starts

```mermaid
sequenceDiagram
    participant C as Client
    participant G as API Gateway
    participant L as Lambda service
    participant E as Execution environment
    participant D as Database
    C->>G: GET order
    G->>L: Invoke
    alt Cold invocation
        L->>E: Initialize runtime and code
    else Warm invocation
        L->>E: Reuse available environment
    end
    E->>D: Retrieve order
    D-->>E: Result
    E-->>G: Response via Lambda
    G-->>C: HTTP response
```

```mermaid
stateDiagram-v2
    [*] --> Init
    Init --> Invoke
    Invoke --> Idle
    Idle --> Invoke: reuse
    Idle --> Shutdown: retire
    Invoke --> Shutdown: failure or retirement
    Shutdown --> [*]
```

An environment may be retained or frozen after execution, then reused. Reuse is not guaranteed. The ordinary event-function model handles one invocation at a time per environment; concurrent requests generally require additional environments. Java cold starts may include JVM startup, class loading, dependency injection and SDK initialization. Example (hypothetical): 1500 ms initialization + 200 ms handler = 1700 ms cold response; warm handler = 200 ms. Actual end-to-end times also include network, gateway and downstream delays. Warm environments can still encounter JIT compilation, stale connections or downstream latency.

### 4. Java 21 handler and client reuse

Use Maven dependencies `com.amazonaws:aws-lambda-java-core`, `com.amazonaws:aws-lambda-java-events`, `software.amazon.awssdk:dynamodb` with compatible pinned versions (an AWS SDK BOM can manage SDK module versions). Package dependencies in a deployment ZIP or shaded JAR using supported build tooling. Set the handler class to `com.example.orders.OrderHandler::handleRequest`. The example uses direct JSON invocation, not API Gateway proxy event types.

```java
package com.example.orders;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;

public class OrderHandler
        implements RequestHandler<OrderRequest, OrderResponse> {
    @Override
    public OrderResponse handleRequest(OrderRequest request, Context context) {
        context.getLogger().log("Processing order: " + request.orderId());
        return new OrderResponse(request.orderId(), "CONFIRMED");
    }
}
```

```java
public record OrderRequest(String orderId) {}
public record OrderResponse(String orderId, String status) {}
```

The records can be placed in separate source files. The hardcoded success is an instructional stub, not real payment/order logic.

```java
public class OrderRepository {
    private static final DynamoDbClient CLIENT = DynamoDbClient.create();

    public Map<String, AttributeValue> find(String orderId) {
        return CLIENT.getItem(builder -> builder
            .tableName(System.getenv("ORDER_TABLE"))
            .key(Map.of("orderId", AttributeValue.fromS(orderId)))
            .consistentRead(true)).item();
    }
}
```

A reusable SDK client can remain available across warm invocations. Avoid authoritative state, user-specific data, credentials or operation identifiers in static mutable state. `/tmp` is temporary and scoped to an environment. Validate cached connections after idle time. For HTTP use corresponding API Gateway event types. Plain Java is a good lightweight option; Spring Cloud Function, AWS Serverless Java Container, Micronaut, Quarkus or native images may fit different requirements. Benchmark startup and steady-state throughput.

### 5. Concurrency, reserved and provisioned capacity

Little's Law: average concurrency = invocation rate (per second) × average duration (seconds). 100 RPS × 2 s = 200 concurrent invocations. With concurrency capped at 100, theoretical steady-state throughput is 50 RPS at 2 seconds, excluding quotas, scaling delay and workload variation. Short invocations can be constrained by request-rate quotas as well as concurrency. Increasing downstream latency consumes more slots.

| Concept | Meaning | Typical use |
|---|---|---|
| Unreserved concurrency | Shared regional account capacity | General functions |
| Reserved concurrency | Exclusive capacity allocation and upper concurrency bound | Protect critical functions and downstream systems |
| Provisioned concurrency | Preinitialized execution environments for published versions/aliases | Latency-sensitive workload |
| SnapStart | Restore initialized snapshot for compatible published versions | Reduce Java cold-start latency |

Reserved concurrency does not prewarm execution environments and does not add an extra compute charge by itself. Provisioned concurrency adds capacity charges; demand above it may spill into on-demand environments if allowed. Reserved concurrency is still bounded by account quotas. If both are configured, provisioned concurrency must fit within reserved concurrency. Example: reserved 100, provisioned 30, 70 concurrent invocations -> roughly 30 preinitialized slots and 40 on-demand slots, subject to availability and routing. At 120 simultaneous invocations, up to 100 admitted at that point; excess is throttled or retained/retried according to source.

```mermaid
flowchart TD
    A[Invocation demand] --> B{Reserved limit reached?}
    B -->|Yes| T[Throttle or event-source retry]
    B -->|No| C{Preinitialized slot available?}
    C -->|Yes| P[Provisioned environment]
    C -->|No| W[On-demand environment]
    W --> D[Cold start or warm reuse]
```

AWS CLI example:

```bash
aws lambda put-function-concurrency \
  --function-name order-worker \
  --reserved-concurrent-executions 20

aws lambda put-provisioned-concurrency-config \
  --function-name order-api \
  --qualifier live \
  --provisioned-concurrent-executions 10
```

Assumes deployed functions and a published version or alias `live`. Do not use provisioned concurrency and SnapStart together for the same function version.

### 6. Java SnapStart and security

```mermaid
flowchart TD
    P[Publish version] --> I[Initialize Java runtime and app]
    I --> S[Encrypted environment snapshot]
    S --> R1[Restore environment A]
    S --> R2[Restore environment B]
    R1 --> A[Handle request A]
    R2 --> B[Handle request B]
```

SnapStart initializes at version publication and restores from an encrypted snapshot rather than repeating full initialization for every new environment. Java 11 and later managed runtimes are supported according to current AWS documentation. Use published versions/aliases, not `$LATEST`. Check supported packaging, storage and region constraints. Java managed runtime SnapStart has no additional SnapStart charge per AWS docs; normal invocation billing still applies. It cannot be combined with provisioned concurrency. No guarantee of zero cold-start latency.

A snapshot can replicate initial application state. Do not generate a per-execution-environment unique ID, key, nonce, cached timestamp or custom PRNG state during initialization and assume uniqueness after restoration. Generate unique values after restoration/in invocation; use approved randomness and assess validated crypto module behavior. Reconnect or validate DB connections; refresh temporary credentials. CRaC runtime hooks are available for compatible Java implementations. Example of incorrect uniqueness:

```java
private static final String INSTANCE_ID = UUID.randomUUID().toString();
```

If captured in snapshot, restored environments may share the value. Generate a per-operation identifier at the appropriate business boundary and preserve the same logical idempotency key across retries instead of generating a fresh one on every retry.

### 7. SQS integration: push vs pull

```mermaid
sequenceDiagram
    participant P as Producer
    participant Q as SQS standard queue
    participant E as Lambda event source mapping
    participant L as Java handler
    P->>Q: Send message
    E->>Q: Poll for messages
    Q-->>E: Batch (temporarily invisible)
    E->>L: Invoke with batch
    L-->>E: Success or item failures
    E->>Q: Delete successful messages
    Note over Q: Failed messages become visible for retry
```

SQS does not directly push the message to Lambda. The managed event source mapping polls and invokes the function with a batch. Messages remain hidden during visibility timeout; successful processing leads to deletion. Failed messages can be delivered again. Standard queues permit duplicates and unordered delivery. FIFO ordering is scoped to message group, not the entire queue unless one group is used. FIFO deduplication does not guarantee exactly-once business effects.

AWS recommends visibility timeout at least six times the Lambda timeout plus configured batching window. Example: timeout 20 seconds, batching window 2 seconds -> at least 122 seconds. Use 130 seconds for illustration. Configure redrive policy and DLQ, partial batch responses, alarms and replay procedures. Batch size 10, mean batch time 2 s, max concurrency 20 -> theoretical 100 messages/s, assuming full batches and serial processing per invocation; actual throughput depends on source scaling, failures and dependencies.

```java
public class OrderQueueHandler
        implements RequestHandler<SQSEvent, SQSBatchResponse> {
    @Override
    public SQSBatchResponse handleRequest(SQSEvent event, Context context) {
        var failures = new ArrayList<SQSBatchResponse.BatchItemFailure>();
        for (SQSEvent.SQSMessage message : event.getRecords()) {
            try {
                processIdempotently(message.getBody());
            } catch (Exception ex) {
                context.getLogger().log("Failed message: " + message.getMessageId());
                failures.add(new SQSBatchResponse.BatchItemFailure(message.getMessageId()));
            }
        }
        return new SQSBatchResponse(failures);
    }
}
```

`processIdempotently` represents a transactional domain implementation. This is a standard-queue example. For FIFO stop after first failure and return failed plus unprocessed messages (or apply a verified group-aware processor). Do not swallow exceptions without reporting failures. Enable `ReportBatchItemFailures` on the mapping; if handler throws, entire batch is treated as failed. Queue redrive, not Lambda asynchronous invocation DLQ settings, controls the SQS failure destination.

#### SAM template fragment

```yaml
Transform: AWS::Serverless-2016-10-31
Resources:
  OrderDLQ:
    Type: AWS::SQS::Queue
  OrderQueue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 130
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt OrderDLQ.Arn
        maxReceiveCount: 5
  OrderWorker:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: java21
      Handler: com.example.orders.OrderQueueHandler::handleRequest
      CodeUri: target/order-worker.jar
      MemorySize: 1024
      Timeout: 20
      ReservedConcurrentExecutions: 20
      Policies:
        - SQSPollerPolicy:
            QueueName: !GetAtt OrderQueue.QueueName
      Events:
        Orders:
          Type: SQS
          Properties:
            Queue: !GetAtt OrderQueue.Arn
            BatchSize: 10
            MaximumBatchingWindowInSeconds: 2
            FunctionResponseTypes:
              - ReportBatchItemFailures
            ScalingConfig:
              MaximumConcurrency: 20
```

Package the Java deployment artifact with dependencies; use `sam build` / `sam deploy --guided` as applicable to your build. Configure additional least-privilege domain DB access, encryption, logs and networking separately. This snippet is illustrative and untested. Event-source maximum concurrency limits the mapping, whereas reserved concurrency limits the whole function. Multiple mappings must share the function's reserved budget. For other SQS scaling modes check their specific settings.

### 8. Exactly-once business outcomes and single aggregator

Lambda and SQS can redeliver work. An atomic inbox plus domain mutation plus outbox avoids duplicate business effects for local transactional changes.

```sql
CREATE TABLE processed_operations (
    operation_id UUID PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

```java
@Transactional
public void apply(OrderEvent event) {
    if (!inbox.tryInsert(event.operationId())) return;
    orders.apply(event);
    outbox.save(OrderUpdated.from(event));
}
```

Insert via `INSERT ... ON CONFLICT DO NOTHING`, check affected rows, and commit all three changes in the same transaction. Spring proxy transaction configuration must actually be present; a plain Lambda handler alone does not create a Spring transaction. Use stable domain operation IDs, not Lambda request IDs. For external payment use provider idempotency keys, durable attempt records and reconciliation. Timeout is ambiguous, not proof of failure.

Single aggregator: reserved concurrency 1 on a conventional event function caps it at one concurrent invocation across its versions, but does not guarantee only-once execution or fixed physical environment. SQS maximum concurrency setting is not a single-worker knob (minimum 2 in standard mode); for serialized SQS work consider FIFO with one message group, idempotency and correct FIFO failure handling. If strict singleton ownership is required across different functions/processes, use durable conditional ownership/fencing and transactional business invariants. Do not rely on a Java static lock across environments.

### 9. Database connections and backpressure

```mermaid
flowchart TD
    Q[SQS backlog] --> E[Event source mapping max concurrency 20]
    E --> L[Up to 20 active invocations]
    L --> P[RDS Proxy or bounded connection management]
    P --> D[(PostgreSQL)]
```

100 environments each with a pool maximum of 10 could create up to 1000 DB connections, even if only 100 invocations run concurrently. Idle retained environments, deployment versions and other consumers also matter. If database safe active-work budget is 40 and other services need 10 slots, allocate at most 30 active DB operations to this function fleet, with extra operational headroom. Small per-environment pools, concurrency limits, RDS Proxy when compatible, query timeouts and queue buffering can help. RDS Proxy does not remove database capacity limits or guarantee multiplexing for pinned sessions. Avoid open transactions across invocation boundaries.

### 10. Invocation semantics and orchestration

| Source | Invocation style | Recovery responsibility |
|---|---|---|
| API Gateway | Synchronous | Caller/API retry with idempotency and deadlines |
| S3/EventBridge | Asynchronous integration | Configured source and Lambda async retry/destinations |
| SQS | Managed poller | Visibility timeout, batch response and redrive |
| Kafka/Kinesis | Managed event source mapping | Batch/partition/shard ordering and source-specific retry policy |

For multi-step workflows use durable orchestration rather than nested synchronous Lambda calls or a function waiting for human approval. Step Functions or another durable workflow engine coordinates steps, timeouts and compensation. A Saga still requires explicit business compensation.

```mermaid
flowchart TD
    A[Create order] --> B[Reserve inventory]
    B --> C[Authorize payment]
    C --> D{Success?}
    D -->|Yes| E[Confirm order]
    D -->|No definitive success| F[Reconcile or release reservation]
    F --> G[Cancel or manual review]
```

### 11. Cost estimation and memory tuning

Illustrative rates only (not live AWS pricing): $0.20 per million requests and $0.0000166667 per GB-second. For 1 million invocations × 1 GB × 0.2 seconds = 200,000 GB-seconds. Compute $3.33 + request $0.20 = $3.53, before free tier, taxes, API Gateway, SQS, data transfer, logs, database and other services. Provisioned concurrency adds charges. Check selected region/architecture pricing. Example memory tuning: 512 MiB × 1 s = 0.5 GB-s; 1024 MiB × 0.4 s = 0.4 GB-s. Increasing memory can increase CPU resources, reduce runtime and lower cost in some cases. Use measured billed duration and SLOs. Lambda isn't always cheaper for continuous workloads; compare the full cost for equivalent availability/performance.

### 12. Deployment and security

```mermaid
flowchart LR
    G[Git commit] --> B[Build and test Java]
    B --> S[Scan artifact and dependencies]
    S --> V[Publish immutable function version]
    V --> A[Alias weighted rollout]
    A --> M[Monitor and promote or roll back]
```

Use versioned function artifacts, aliases, IaC (SAM/CDK/Terraform) and safe schema changes. Version rollback cannot reverse previously committed business effects. Least-privilege IAM roles per bounded workload, scoped resource policies, encrypted durable stores, Secrets Manager or appropriate credential services, VPC/private connectivity where required and redacted logs. Serverless does not mean no operational responsibility. Use bounded timeout/deadline, retry budgets and idempotency; protect the function with concurrency limits and upstream rate limiting. Keep durable business state outside the execution environment. Check timeout, memory, payload, ephemeral storage and networking constraints against current quotas for chosen compute type.

### 13. Hypothetical enterprise data-security architecture

```mermaid
flowchart TD
    U[Customer uploads batch file] --> S[(Object storage)]
    S --> Q[SQS job queue]
    Q --> L[Lambda validates metadata and creates job]
    L --> W[Durable workflow]
    W --> B[Container or batch workers]
    B --> H[Authorized HSM / tokenization backend]
    B --> R[(Staged results)]
    R --> V[Validate and publish]
    V --> N[Lambda notification]
```

Use functions for job intake, metadata validation, event routing and notifications. Long-running or HSM-session-intensive transformation may be better on Kubernetes, Fargate or AWS Batch. Use bounded workers, per-tenant authorization, safe retries, audit and explicit reconciliation. Never log raw sensitive values or key material. SnapStart requires special scrutiny for unique entropy, cryptographic state and reconnecting HSM sessions. FIPS 140-3 depends on validated modules, approved operating modes and actual boundaries, not serverless branding. This is illustrative, not actual CipherTrust architecture.

### 14. Observability and architect decisions

| Signal | Interpretation |
|---|---|
| Invocations, Errors, Throttles | Invocation health and admission pressure |
| Duration p95/p99 | Handler latency (measure external end-to-end separately) |
| Init/Restore duration | Cold-start impact |
| ConcurrentExecutions | Fleet capacity consumption |
| ProvisionedConcurrencySpilloverInvocations | Requests beyond provisioned capacity |
| ApproximateAgeOfOldestMessage | SQS backlog age |
| DLQ depth | Failed work requiring reconciliation |
| Database connection utilization | Downstream constraint |
| Cost per successful business operation | Efficiency incl. retries |

Use CloudWatch, structured logs, tracing and correlation IDs. Avoid putting high-cardinality IDs into metric dimensions. Alarm on backlog age, errors, throttles and business SLO. Diagnose upstream throttles, downstream latency, configuration and scaling separately. Choose Lambda for event-driven bursty work, Kubernetes/VMs for long-running, stable high utilization or specific runtime/security/network requirements. Hybrid architecture is often best. Balance reduced infrastructure management against provider coupling, quotas, cold starts, observability and workload fit.

### 15. Interview questions and answers

1. **Does serverless mean no servers?** No; provider manages much of the infrastructure lifecycle.
2. **Is one Lambda one microservice?** Not necessarily. A bounded context can have several handlers.
3. **What is a cold start?** Initialization or restoration of an execution environment before invocation.
4. **Can a Java static field retain state?** It may survive warm reuse in one environment but is neither durable nor globally shared.
5. **Reserved vs provisioned concurrency?** Reserved isolates account capacity and caps execution; provisioned preinitializes environments.
6. **Can reserved concurrency eliminate cold starts?** No.
7. **Can provisioned concurrency guarantee no cold start ever?** No; spillover and environment reset can still cause latency.
8. **What is SnapStart?** Snapshot initialized state at publication and restore compatible environments on demand.
9. **Can SnapStart and provisioned concurrency be combined?** Not for the same function version.
10. **What risks exist when snapshotting Java state?** Replicated unique identifiers, entropy, stale credentials and invalid network sessions.
11. **Is SQS push or pull with Lambda?** Managed event source mapping polls SQS and invokes Lambda.
12. **Why partial batch response?** Avoid retrying successful messages when individual items fail.
13. **Does FIFO guarantee exactly-once processing?** No; business effects need idempotency and durable state.
14. **How to ensure only one aggregator invocation?** Reserved concurrency 1 for a conventional event function, but use durable coordination for cross-process singleton and deduplication. FIFO single group can serialize queue processing.
15. **How to protect database from scale-out?** Bound concurrency, connection pools and event-source admission; optionally use compatible RDS Proxy.
16. **What if the payment handler times out?** Reconcile using original operation ID; do not assume failure or charge again blindly.
17. **When choose Kubernetes over Lambda?** Long-lived, predictable, intensive or specialized workloads; validate cost and operational requirements.
18. **Does Lambda remove the need for Saga?** No, distributed business consistency still needs explicit coordination and compensation.
19. **What is the difference between DLQ and retry?** Retry repeats transient failure; DLQ isolates unresolved records for diagnosis and controlled replay.
20. **Can more memory reduce cost?** Sometimes, since faster completion can reduce GB-seconds; benchmark.

### 16. Principal Architect interview answer

The Serverless Deployment Pattern delegates infrastructure lifecycle and scaling to managed services. I select it based on workload duration, traffic variability, latency, security and cost. For Java Lambda I evaluate cold starts, SnapStart, provisioned concurrency, connection reuse and JVM memory. I protect shared downstream services using concurrency budgets and queue-based backpressure, and design idempotent event processing, partial batch failures, dead-letter handling and durable state. I compare the full operational and infrastructure cost against containers and VMs and use durable workflow orchestration for multi-step processes. Serverless is a deployment model, not a replacement for business domain boundaries or distributed consistency.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [AWS Lambda execution environment](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)
- [Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
- [SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html)
- [SQS integration](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)
- [SQS configuration](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [SQS error handling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [SQS scaling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html)
- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Lambda pricing](https://aws.amazon.com/lambda/pricing/)

Code/configuration is illustrative and not integration-tested. Diagrams are Mermaid source for offline rendering. Numerical examples are hypothetical, not measured results or current region-specific prices. Next pattern: Blue-Green Deployment.

---

<a id="pattern-15"></a>

## 15. Blue-Green Deployment Pattern


**Deployment patterns — 5 of 5 | Principal Architect interview preparation**

### 1. Definition and motivation

Blue-Green is a release strategy with two production-capable application environments. Blue runs the current production version; Green runs a candidate version and is validated before receiving live traffic. After promotion, Green serves production while Blue remains available for a defined rollback window. Colors represent roles rather than permanent version numbers. The next release may reverse the roles. Unlike a permanent duplicate production stack, both versions need coexist only for the required preparation, promotion and rollback periods.

```mermaid
flowchart TD
    C[Production clients] --> L[Stable load balancer or Service]
    L -->|100 percent before cutover| B[Blue v1 - 3 replicas]
    T[Authorized testers] --> P[Preview endpoint]
    P --> G[Green v2 - 3 replicas]
    B --> D[(Compatible authoritative database)]
    G --> D
```

```mermaid
flowchart TD
    C[Production clients] --> L[Stable endpoint]
    L -->|New traffic after promotion| G[Green v2]
    B[Blue v1 - retained for rollback] -. Drain existing connections .-> D[(Shared database)]
    G --> D
```

A traditional five-minute stop-and-replace deployment at 5,000 requests/sec exposes up to 1.5 million incoming requests to buffering, retries or rejection. Blue-Green allows initialization and validation without stopping the old version. Zero downtime is an objective, not a guarantee: propagation, capacity, readiness, connections and data compatibility determine the result.

### 2. Comparison with other deployment strategies

| Strategy | Mechanism | Temporary capacity | Initial exposure | Rollback |
|---|---|---|---|---|
| Recreate | Stop old and start new | Low | All at once | Redeploy old version |
| Rolling | Replace replicas incrementally | Usually limited surge | Gradual | Replace/reconfigure replicas |
| Blue-Green | Prepare parallel version and switch traffic | Can approach double | Potentially all users | Route back if compatible and ready |
| Canary | Expose limited traffic cohort to candidate | Variable | Small cohort | Remove candidate traffic |

Blue-Green isolates deployment preparation; Canary limits initial production exposure. They can be combined using two environments and weighted routing. Replica percentages are not necessarily traffic percentages. Strangler Fig is a longer-term capability migration strategy, not simply a version release.

### 3. Lifecycle and release gates

```mermaid
flowchart TD
    A[Blue serves production] --> B[Deploy Green]
    B --> C[Readiness and integration tests]
    C --> D{Prepromotion gates pass?}
    D -->|No| E[Keep Blue active]
    D -->|Yes| F[Switch production route]
    F --> G[Drain Blue and observe SLOs]
    G --> H{Postpromotion gates pass?}
    H -->|Yes| I[Retire Blue after rollback window]
    H -->|No| J{Old version compatible with state?}
    J -->|Yes| K[Restore Blue routing and ownership]
    J -->|No| R[Reconcile or recover forward]
```

```mermaid
sequenceDiagram
    participant CI as CI/CD
    participant B as Blue
    participant G as Green
    participant L as Load balancer
    CI->>G: Deploy immutable artifact
    CI->>G: Validate preview
    G-->>CI: Ready and tests pass
    CI->>L: Promote Green
    L->>G: New production connections
    Note over B: Drain old connections
    CI->>G: Observe business SLOs
    alt Healthy
        CI->>B: Retire after rollback window
    else Regression
        CI->>L: Restore Blue if safe
    end
```

Deployment means installing the application; release means exposing it to users. Gate on unit/integration tests, image signature and security scan, startup, readiness, contract checks, data compatibility, downstream capacity, production metrics and business outcomes. Use a named rollback owner and tested recovery runbook. Preview tests must not accidentally send real payments, emails or destructive writes.

### 4. Java 21 / Spring Boot demo

```java
@RestController
@RequestMapping("/api")
public class VersionController {
    @Value("${app.version:unknown}")
    private String version;

    @GetMapping("/version")
    public Map<String, String> version() {
        return Map.of("service", "order-service", "version", version);
    }
}
```

```yaml
server:
  port: 8080
  shutdown: graceful
spring:
  lifecycle:
    timeout-per-shutdown-phase: 30s
management:
  endpoint:
    health:
      probes:
        enabled: true
```

Include Spring Boot Actuator and secure management endpoints. A readiness success is necessary but not sufficient to establish production suitability.

### 5. Manual Kubernetes deployment

Use distinct Deployments with nonoverlapping selectors, a stable production Service and a restricted preview Service. Example `order-blue.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-blue
spec:
  replicas: 3
  selector:
    matchLabels:
      app: order-service
      color: blue
  template:
    metadata:
      labels:
        app: order-service
        color: blue
    spec:
      terminationGracePeriodSeconds: 45
      containers:
        - name: application
          image: registry.example.com/order-service:1.0
          ports:
            - name: http
              containerPort: 8080
          env:
            - name: APP_VERSION
              value: "1.0"
          resources:
            requests:
              cpu: 500m
              memory: 768Mi
            limits:
              memory: 1Gi
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: http
            periodSeconds: 5
```

For `order-green.yaml`, copy this manifest, replace Deployment name with `order-green`, replace **both** color labels with `green`, and set image tag `2.0` and APP_VERSION `2.0`. Use approved digests in production. Add tested startup/liveness probes and security context as appropriate.

`order-services.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: order-service
spec:
  selector:
    app: order-service
    color: blue
  ports:
    - port: 8080
      targetPort: http
  type: ClusterIP
---
apiVersion: v1
kind: Service
metadata:
  name: order-preview
spec:
  selector:
    app: order-service
    color: green
  ports:
    - port: 8080
      targetPort: http
  type: ClusterIP
```

```bash
kubectl apply -f order-blue.yaml
kubectl apply -f order-services.yaml
kubectl apply -f order-green.yaml
kubectl rollout status deployment/order-green
kubectl port-forward svc/order-preview 8082:8080
# Separate terminal:
curl http://localhost:8082/api/version
```

After validation:

```bash
kubectl patch service order-service --type=merge \
  -p '{"spec":{"selector":{"color":"green"}}}'
kubectl get endpointslices \
  -l kubernetes.io/service-name=order-service -o yaml
```

Rollback when safe:

```bash
kubectl patch service order-service --type=merge \
  -p '{"spec":{"selector":{"color":"blue"}}}'
```

The stable Service name and ClusterIP remain unchanged. Kubernetes updates EndpointSlices and service dataplane routing asynchronously. An API patch does not instantly move all existing TCP connections; HTTP keep-alive, HTTP/2, gRPC and WebSockets may stay attached to old backends. Verify actual version distribution and drain old connections with a bounded grace period. Keep old Pods available during convergence. A ClusterIP preview endpoint alone is not a security boundary: restrict access via authentication and enforcing network policies. In GitOps environments use the designated controller or desired-state change instead of unmanaged patches. Repoint or restrict preview for subsequent releases.

```mermaid
flowchart TD
    A[Service selector patch] --> B[EndpointSlice controller]
    B --> C[EndpointSlices updated]
    C --> D[Node service dataplane converges]
    D --> E[New connections target Green]
    F[Existing connections to Blue] --> G[Drain or reconnect]
```

### 6. Production automation with Argo Rollouts

Argo Rollouts is a Kubernetes progressive-delivery controller. Install its CRDs/controller and CLI plugin first. It maintains ReplicaSets and updates active and preview Service selectors. Example Rollout replaces the manual Deployments; do not let both controllers own overlapping workloads. Create two Services `order-active` and `order-preview` with `app: order-service` and port 8080; Argo manages the revision hash selector.

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: order-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: order-service
  template:
    metadata:
      labels:
        app: order-service
    spec:
      containers:
        - name: application
          image: registry.example.com/order-service:2.0
          ports:
            - containerPort: 8080
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: 8080
  strategy:
    blueGreen:
      activeService: order-active
      previewService: order-preview
      autoPromotionEnabled: false
      scaleDownDelaySeconds: 300
```

```bash
kubectl argo rollouts get rollout order-service --watch
kubectl argo rollouts promote order-service
```

Use prePromotionAnalysis and postPromotionAnalysis with tested AnalysisTemplates, e.g. Prometheus SLO gates. A five-minute scale-down delay is illustrative, not a universal safe rollback window. Ensure analysis duration, grace periods and retention are compatible. The controller documentation warns that AWS ALB target group updates can introduce a traffic gap in certain integrations; test the actual data plane. Argo handles rollout coordination, not database rollback or exactly-once business execution.

### 7. AWS implementation

```mermaid
flowchart TD
    C[Clients] --> L[Application Load Balancer production listener]
    T[Restricted test listener] --> G[Green target group]
    L --> B[Blue target group]
    B --> O[Old ECS tasks or EC2 fleet]
    G --> N[New ECS tasks or EC2 fleet]
    P[Deployment controller] -. Promote and drain .-> L
```

For ECS, managed blue/green deployments or supported CodeDeploy integrations can manage target groups, test listeners, readiness, traffic shifting and rollback. EC2 can use separate Auto Scaling Groups and CodeDeploy. Exact features depend on deployment controller and load balancer. Use a stable production DNS name; DNS-only cutover is subject to resolver caching and TTL behavior. An ALB route change can still require convergence and deregistration delay. For Lambda, versioned functions and aliases can support controlled version routing; see the previous chapter for event-source considerations.

### 8. Database schema compatibility — the critical issue

Both application versions commonly access one authoritative database. Separate application stacks do not require copying the database. Sharing a database within the same bounded context is compatible with Database per Service. Do not create independent writable database copies merely to implement Blue-Green.

Example: v1 reads `orders.status`; v2 wants `orders.order_status`. Immediately renaming the column breaks v1 and makes rollback unsafe.

```sql
-- Unsafe while v1 is still running:
ALTER TABLE orders RENAME COLUMN status TO order_status;
```

Instead use Expand and Contract. First add a compatible column. Deploy a compatibility mechanism covering **all** writers, including v1 and batch jobs; while v1 may still write, v2 can read the old authoritative column, and a trigger can mirror it into the new column. Then backfill existing rows in bounded transactions and reconcile. Once every old writer is retired, move authority to the new column, maintain any needed reverse compatibility during the rollback window, and only later remove the old field. The example below uses old-column authority during coexistence.

```sql
ALTER TABLE orders ADD COLUMN order_status text;

CREATE FUNCTION mirror_order_status() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    NEW.order_status := NEW.status;
    RETURN NEW;
END;
$$;

CREATE TRIGGER orders_status_compat
BEFORE INSERT OR UPDATE ON orders
FOR EACH ROW EXECUTE FUNCTION mirror_order_status();

-- Repeat in bounded primary-key ranges; example single batch:
UPDATE orders
SET order_status = status
WHERE id >= :start_id AND id < :end_id
  AND order_status IS DISTINCT FROM status;
```

Use Flyway or Liquibase in a controlled migration job rather than allowing every application replica to initiate a risky migration. DDL can take locks; measure lock durations and use appropriate lock timeouts, backups and migration procedures. Adapt types, constraints, identifiers and syntax to the real schema. Do not use the above trigger after new-column authority is enabled without replacing it. It exists only to preserve old-column authority during compatibility.

```mermaid
flowchart LR
    A[Expand - add compatible field] --> B[Compatibility writes and backfill]
    B --> C[Deploy Green with compatible behavior]
    C --> D[Promote and observe]
    D --> E[Retire old writers and transfer authority]
    E --> F[Contract after rollback window]
```

```java
// During coexistence, read and write the old authoritative column.
@Transactional
public void confirmOrder(UUID id) {
    jdbc.update("UPDATE orders SET status = ? WHERE id = ?",
                "CONFIRMED", id);
}
```

Only after the compatibility contract is satisfied should new code treat `order_status` as authoritative. Do not let Blue write the old column while Green writes the new column independently. Otherwise, they diverge. Backfill, validation and compatibility logic must cover concurrent writes, deletes and schema semantics.

| State | Blue rollback |
|---|---|
| Additive schema, compatible writes | Generally possible |
| Green writes new state that Blue understands | Generally possible |
| Green writes new enum values Blue cannot parse | Unsafe until translated or reconciled |
| Old column dropped | Unsafe without schema/data repair |
| Separate Green database has accepted authoritative writes | Requires controlled data ownership recovery |

Separate databases require snapshot/CDC, fencing, reconciliation and reverse synchronization or forward recovery, as discussed in Strangler Fig. Restoring a pre-release backup may discard valid post-cutover customer transactions and is not an ordinary rollback plan.

### 9. Kafka consumers, batch jobs and background ownership

HTTP route switching does not stop background activity. A Green consumer using Blue's Kafka group can receive partitions as soon as it joins, before HTTP promotion. A different group usually receives its own copy of the stream, potentially producing duplicate effects. Spring Kafka can start listeners disabled with a deployment-controlled setting:

```java
@KafkaListener(topics = "orders",
               groupId = "order-processing",
               autoStartup = "${app.consumer.enabled:false}")
public void consume(OrderEvent event) {
    orderProcessor.processIdempotently(event);
}
```

```mermaid
sequenceDiagram
    participant C as Release controller
    participant B as Blue consumer
    participant K as Kafka
    participant G as Green consumer
    C->>B: Stop admission and drain work
    B->>K: Commit completed offsets and leave group
    C->>G: Enable active consumer
    G->>K: Join same group and resume
    Note over G,K: Idempotency handles redelivery
```

Use a coordinated handoff of consumer activity, scheduled jobs, queue processing and singleton ownership. Graceful stop may not guarantee zero overlap under failures; use durable ownership/fencing where exclusivity is required. Preserve offsets and idempotency keys. Event schema changes require compatibility for old and new producers and consumers. A read-only shadow processor must not send production notifications or mutate real data. If Green already wrote new incompatible events, restoring Blue HTTP routing cannot retract them.

### 10. Sessions, caches and long-lived connections

Externalize durable session state or use compatible stateless authentication. Both versions must understand the session serialization and token validation policy. Cache namespaces should be versioned when payloads are incompatible; prewarm Green and plan cold-cache pressure. Keep compatible cache invalidation across versions. HTTP/2 multiplexing and WebSockets can continue on existing Blue connections after route cutover. Apply bounded draining and reconnect policies; do not assume every request switches at the same instant. Monitor active connections and version headers. For payment requests, carry stable operation IDs across retries and reconcile ambiguous outcomes; never automatically replay unknown writes against another version.

### 11. Capacity planning

For 10 production replicas, each requesting 500m CPU and 1 GiB RAM, a fully provisioned Green requires another 5 vCPU and 10 GiB RAM. During overlap the total request is 10 vCPU and 20 GiB RAM, excluding sidecars and headroom. If each replica opens up to 20 DB connections, the combined potential is 400 connections, not 200. A database budget of 300 requires smaller pools or a different capacity plan (15 per replica before any other consumers). A preview with fewer replicas saves cost but must scale to production capacity and become ready before promotion.

For N+1 capacity, if peak workload is 4,000 RPS, measured capacity per replica is 1,000 RPS and post-failure target utilization is 70%, need ceil(4000/700)=6 healthy replicas plus one spare = 7 per active environment. Full overlap of two seven-replica environments requires 14 replicas. Account for zone losses and rollbacks separately. If the standby is scaled to zero, rollback includes startup time.

Hypothetical cost: 10 additional Pods at $0.08/pod-hour retained for 2 hours cost $1.60 extra compute per release. This is not a cloud quotation, and excludes infrastructure minimum billing, storage and dependent services. Compare equal SLOs.

### 12. Monitoring and rollback criteria

| Metric | Example pre/post promotion gate |
|---|---|
| Ready endpoints | Required replica count healthy |
| Error rate | Below agreed baseline tolerance |
| P99 latency | Below business SLO |
| Payment success / order completion | No meaningful degradation |
| DB connection use | Within planned budget |
| Kafka lag and duplicate operations | Within workload SLO |
| Version-tagged request count | Green receives intended traffic |
| Blue connection count | Drained before retirement |
| Security/audit errors | No unacceptable regression |

Illustrative dashboard: Blue P99 180ms, Green P99 195ms; Blue error rate 0.1%, Green 0.12%; 10/10 ready replicas. A postpromotion gate might require P99 < 250ms and error rate < 0.5% over a representative window with sufficient request samples. For high-impact security or financial anomalies, trigger immediate incident handling rather than relying solely on averaged thresholds. Use OpenTelemetry version attributes, Micrometer/Prometheus, Grafana, logs and business reconciliation. Define thresholds from real SLOs, not these illustrative values.

### 13. Enterprise data security example

Hypothetical CipherTrust-like tokenization service: v1 serves production while v2 introduces a new cryptographic provider configuration. Preview tests validate known-answer vectors, legacy token compatibility, authorization, HSM capacity, key references, performance and audit records. Avoid real customer data in test calls and never log raw cryptographic keys or plaintext protected values. Keep one authoritative token vault. Ensure both versions interpret token mappings and policy changes consistently. Reserve HSM sessions for each stack and prevent preview from starting production jobs. A new irreversible token/key format can break Blue rollback; use a versioned compatibility design and explicit transition plan. FIPS 140-3 compliance requires separately validated module and approved configuration; deployment strategy does not confer compliance. Illustrative only, not actual proprietary implementation.

```mermaid
flowchart TD
    C[Production clients] --> A[Stable Gateway]
    A --> B[Blue tokenization]
    T[Authorized validation] --> G[Green tokenization]
    B --> V[(Authoritative token vault)]
    G --> V
    B --> H[HSM reserved capacity]
    G --> H
```

### 14. Architect decisions and trade-offs

| Concern | Decision |
|---|---|
| Traffic switch | Stable routing abstraction; verify convergence |
| Database | One authoritative writer scope; compatible schema |
| Deployment automation | Argo Rollouts or cloud-native controller; avoid conflicting GitOps edits |
| Rollback retention | Size according to measured recovery objective and data compatibility |
| Consumers | Explicit ownership handoff and idempotency |
| Initial blast radius | Canary or weighted traffic when risk warrants |
| Infrastructure | Budget parallel workloads, shared dependencies and surge |
| Security | Protect preview endpoints; validate permissions and cryptographic compatibility |
| Feature exposure | Feature flags can decouple code deployment from activation |

Advantages: independent preview testing, reduced interruption, rapid routing rollback, predictable release preparation and repeatable artifacts. Disadvantages: temporary duplicate compute, shared dependency pressure, database and event compatibility, cutover failure risk, and duplicate background side effects. Do not choose Blue-Green for all workloads regardless of risk or cost.

### 15. Interview questions and answers

1. **What is Blue-Green?** Parallel production-capable environments; validate the candidate and switch production routing.
2. **How does it differ from Rolling?** Rolling replaces instances incrementally; Blue-Green prepares a distinct target environment before promotion.
3. **How does it differ from Canary?** Canary deliberately limits early production exposure; Blue-Green focuses on deployment isolation and cutover. Combine them when useful.
4. **Does it guarantee zero downtime?** No. Routing convergence, draining, compatibility and capacity must be engineered and tested.
5. **Are separate databases mandatory?** No. Compatible versions of one bounded context can share its authoritative database.
6. **How do you change a database schema safely?** Expand, maintain compatibility for every writer, backfill, validate, promote and contract after old versions are retired.
7. **What happens to connections during a Service selector switch?** Endpoint updates propagate asynchronously; established connections may continue targeting Blue.
8. **Why retain Blue after promotion?** For fast rollback and draining, subject to data compatibility and capacity.
9. **Can you roll back after Green has accepted writes?** Only if Blue understands the resulting data and effects, or after controlled reconciliation/ownership recovery. Otherwise recover forward.
10. **How do you prevent duplicate scheduled jobs?** Explicit activity ownership, coordinated handoff, idempotency and durable fencing where needed.
11. **How do Kafka consumer groups affect Blue-Green?** Same group can rebalance onto Green before promotion; different groups can repeat business processing.
12. **What is the purpose of the preview Service?** Authorized testing of the candidate without routing ordinary production traffic there.
13. **What is Argo Rollouts?** A Kubernetes controller for progressive delivery including active/preview Service management and analysis gates.
14. **What is the infrastructure cost?** Parallel full-size stacks can approach twice the compute and multiply downstream resource demand during overlap.
15. **When is Blue-Green not ideal?** When duplicate resources are impractical, data changes are incompatible, or a limited canary provides a better risk/cost balance.
16. **Can feature flags complement Blue-Green?** Yes. They decouple deployment from feature exposure, but do not undo persisted side effects.

### 16. Principal Architect interview answer

Blue-Green is a release strategy that prepares a production-capable candidate alongside the current application and promotes it through a stable routing boundary. I validate the candidate with readiness, contracts, security, performance and business SLOs. I design backward-compatible schema and event changes, explicit background-worker ownership, connection draining, downstream capacity and a measured rollback window. I automate release gates with Argo Rollouts or managed cloud deployment controllers, and combine the strategy with canary exposure where limiting customer impact is important. Routing rollback is not data rollback. I prefer forward recovery when returning to the old version would violate business consistency. I select Blue-Green based on measurable release risk, recovery objectives and total infrastructure cost.

### 17. References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Argo Rollouts BlueGreen](https://argoproj.github.io/argo-rollouts/features/bluegreen/)
- [Argo Rollouts Analysis](https://argoproj.github.io/argo-rollouts/features/analysis/)
- [Kubernetes Services](https://kubernetes.io/docs/concepts/services-networking/service/)
- [Kubernetes EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)
- [Kubernetes Pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/)
- [Amazon ECS ALB resources for blue/green deployments](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/alb-resources-for-blue-green.html)

Code and configuration are instructional and not integration-tested. Diagrams are Mermaid source for offline rendering. Interactive examples are represented as static scenarios and calculations. Next: Pattern 16 — Horizontal Scaling.


---

<a id="pattern-16"></a>

## 16. Horizontal Scaling Pattern

**Category:** Scaling patterns (1/4) | **Audience:** Principal Architect, Java/Spring Boot

### 1. Definition and motivation

Horizontal scaling (scale-out) increases capacity by adding independently executing instances. Vertical scaling increases resources of an instance. A replica can improve throughput only if work reaches it and the downstream system supports the added load. Redundancy improves availability only when failure domains and post-failure capacity are addressed. A festival sale might increase product reads from 1,000 to 10,000 RPS, orders from 200 to 2,000 RPS and payments from 150 to 1,500 RPS; independently scale each capability based on measured demand, not identical replica counts.

```mermaid
flowchart TD
    C[Clients] --> LB[Load balancer]
    LB --> A[Order replica 1]
    LB --> B[Order replica 2]
    LB --> D[Order replica 3]
    A --> DB[(Order DB)]
    B --> DB
    D --> DB
```

| Factor | Horizontal | Vertical |
|---|---|---|
| Mechanism | More instances | Larger instance |
| Application state | Externalize or partition | May remain local |
| Availability | Independent replicas can help | No extra redundancy by itself |
| Constraints | Coordination, shared dependencies, networking | Single machine ceiling |
| Cost | Measure equivalent SLO and capacity | Measure equivalent SLO and capacity |

### 2. Scale Cube

X-axis = clones behind load balancing; Y-axis = functional decomposition; Z-axis = partition by entity/tenant or data subset. Combine all three when justified. Replication is different from partitioning: replicas hold or serve the same logical workload; shards own distinct subsets.

```mermaid
flowchart TD
    G[Gateway] --> O[Order Service]
    G --> P[Payment Service]
    O --> O1[Order replica 1]
    O --> O2[Order replica 2]
    O1 --> R[Shard router]
    O2 --> R
    R --> S1[(Tenant shard A)]
    R --> S2[(Tenant shard B)]
```

### 3. Stateless application design

A ConcurrentHashMap is thread-safe within one JVM, not shared between replicas. If a POST writes a shopping cart on Pod 1 and a GET reaches Pod 2, the cart can appear empty. Externalize authoritative state. Local caches are fine when correctness does not depend on their persistence or cross-pod coherence. Stateful systems such as Kafka and PostgreSQL can also scale by replication or partitioning, but require explicit ownership and recovery design.

```mermaid
flowchart LR
    C[Client] --> L[Load balancer]
    L --> A[Order Pod 1]
    L --> B[Order Pod 2]
    A --> R[(Redis cart store)]
    B --> R
```

```java
@Service
public class CartService {
    private final StringRedisTemplate redis;
    public CartService(StringRedisTemplate redis) { this.redis = redis; }
    public void addItem(String customerId, String productId) {
        redis.opsForList().rightPush("cart:" + customerId, productId);
    }
    public List<String> getItems(String customerId) {
        return redis.opsForList().range("cart:" + customerId, 0, -1);
    }
}
```

Authenticate and authorize customer IDs; ensure Redis durability, retention and retry idempotency match business needs. Sticky sessions can be a transitional measure but create imbalance and do not provide durable recovery. HTTP keep-alive, gRPC and HTTP/2 can cause connection-level imbalance. Use L7 request-level routing where necessary. Round robin fits similar backends; weighted routing fits differing capacity; least requests helps variable service times; consistent hashing supports locality but can cause skew.

### 4. Capacity planning

Assume load tests demonstrate 500 RPS per replica at the SLO boundary; use a target operating fraction of 70%, so 350 RPS per replica. For 2,000 peak RPS, ceil(2000/350)=6 healthy replicas. To tolerate one replica loss, provision 7. For a zone failure, count all replicas in that zone. Example: three zones with three replicas each, one zone loss leaves six replicas, supporting 2,100 RPS at target. Validate placement, dependencies and traffic distribution.

Formula: N = ceil(peak RPS / (measured capacity * target utilization)) + tolerated replica losses. Use measurements at the required p99 and error rate, not CPU core counts alone.

| Replicas | Ideal capacity at 350 RPS each | With database ceiling 1,800 RPS |
|---:|---:|---:|
| 1 | 350 | 350 |
| 3 | 1,050 | 1,050 |
| 6 | 2,100 | 1,800 |
| 10 | 3,500 | 1,800 |

### 5. Kubernetes: manual scaling and HPA

Assume a deployment and Service exist, image is available, and readiness probes work. Set replicas manually only when no autoscaler owns that field, or change its configuration instead.

```bash
kubectl scale deployment/order-service --replicas=6
kubectl get pods -l app=order-service -o wide
kubectl get endpointslices -l kubernetes.io/service-name=order-service
```

Example HPA (resource metrics require Metrics Server or equivalent):

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: order-service
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: order-service
  minReplicas: 3
  maxReplicas: 12
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 60
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
```

For a 500m CPU request and average usage 450m, utilization is 90%. With four replicas, basic HPA recommendation ceil(4 * 90 / 60) = 6. Actual controller behavior also accounts for tolerance, missing metrics, readiness, policies and bounds. CPU percentage is relative to requests, not CPU limits. Sidecar CPU can influence pod metrics; consider ContainerResource metrics where appropriate.

```mermaid
flowchart LR
    M[Metrics API] --> H[HPA controller]
    H --> D[Deployment scale subresource]
    D --> R[ReplicaSet controller]
    R --> S[Scheduler and Pods]
    S --> M
```

HPA scales Pods, not worker nodes. If nodes lack requested resources, Pods can remain Pending until node provisioning or another scheduling change. Node autoscalers such as Cluster Autoscaler or Karpenter (where supported) address node capacity. Startup/JIT warmup and metric delays mean scaling is not instantaneous. Use minimum headroom, scheduled capacity for known peaks, graceful draining and load shedding. PDBs restrict certain voluntary evictions, not all disruptions or HPA scale-down. Use topology spread constraints and test recovery capacity.

### 6. Throughput vs latency and the scaling ceiling

Amdahl's Law for a fixed workload: S(N)=1/(s+(1-s)/N). If 10% of work is serial, speedup at 10 workers is 5.26x, at 100 workers 9.17x, theoretical maximum 10x. This models fixed-workload parallel speedup, not an exact throughput formula for independent requests. Shared DB locks, coordination, network and contention can limit or reverse scaling gains. Little's Law L=lambda*W: 2,000 RPS at mean 100ms means ~200 average in-flight requests. At 1s, ~2,000. Bound concurrent calls, queues and retries.

```mermaid
flowchart LR
    U[Incoming workload] --> A[Many app replicas]
    A --> B[Shared DB / HSM bottleneck]
    B --> C[Limited throughput]
```

### 7. Database scaling and connection budget

20 Pods with HikariCP maximum 15 connections = 300 potential connections; DB budget is 200, so oversubscribed by 100. For 20 Pods plus two rollout surge Pods, floor(200/22)=9 connections each before reserve for other users or terminating replicas. Configure max pool and connection timeout; do not assume pool size is actual usage. Monitor active, pending and acquisition latency. If CPU or lock contention is the problem, a proxy or larger pool will not resolve it.

```yaml
spring:
  datasource:
    hikari:
      maximum-pool-size: 8
      connection-timeout: 1000
```

Read replicas improve read capacity but can lag; route read-after-write to primary or use explicit consistency controls. Caching absorbs repeated reads, CQRS can separate read/write load, and sharding partitions write ownership; beware hot keys, resharding and cross-shard transactions. Optimize queries/indexes before adding nodes. Avoid using stale reads to authorize sensitive operations.

```mermaid
flowchart TD
    W[Write requests] --> P[(Primary DB)]
    R[Read requests] --> C[Cache or read routing]
    C --> R1[(Read replica 1)]
    C --> R2[(Read replica 2)]
    P -. Replication .-> R1
    P -. Replication .-> R2
```

### 8. Kafka consumer scaling

For conventional consumer groups, one partition is assigned to at most one consumer in the group at a time. With 12 partitions and one consumer per Pod, 6 Pods may handle two partitions each, 12 Pods one each, 20 Pods leave at least 8 consumers idle. This is not a claim about Kafka share groups. Spring listener concurrency multiplies consumers per Pod. Rebalancing may disrupt progress; ensure graceful shutdown, offset handling and idempotency. A hot partition cannot be fixed solely by adding consumers. Use well-distributed business keys, maintain order where needed; increasing partitions can change key-to-partition mapping and affect ordering across the transition. Broker scaling and partition reassignment are separate from consumer scaling.

```mermaid
flowchart TD
    T[Topic - 4 partitions] --> P0[P0]
    T --> P1[P1]
    T --> P2[P2]
    T --> P3[P3]
    P0 --> C1[Consumer 1]
    P1 --> C1
    P2 --> C2[Consumer 2]
    P3 --> C2
```

Lag example: arrival 6,000 events/s, per-consumer capacity 500/s, 12 partitions. 12 consumers match arrivals but cannot drain a backlog. A 120,000-event backlog with 8,000/s aggregate capacity drains in 60 seconds at steady input. This requires enough partitions/parallelism and downstream capacity. KEDA can scale using lag metrics; configure authentication and target lag, not only CPU. A full example is provided here (KEDA installed, Deployment exists, TLS/SASL configured through TriggerAuthentication where required):

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: order-worker
spec:
  scaleTargetRef:
    name: order-worker
  minReplicaCount: 2
  maxReplicaCount: 12
  triggers:
    - type: kafka
      metadata:
        bootstrapServers: kafka:9092
        consumerGroup: order-processing
        topic: orders
        lagThreshold: "1000"
```

Example assumes trusted lab networking; configure authentication and TLS in production. Avoid competing HPA controllers on the same deployment. By default Kafka KEDA scaler considers partition count when calculating useful replicas.

### 9. Correctness: local synchronization is not distributed synchronization

Two Pods can simultaneously process the last inventory item. A synchronized Java method only serializes threads in its own JVM. Use atomic conditional SQL or optimistic locking for the authoritative entity, with idempotency and transaction boundaries. Example:

```sql
UPDATE inventory
SET available = available - :quantity
WHERE product_id = :product_id
  AND available >= :quantity;
```

```java
@Transactional
public void reserve(UUID productId, int quantity) {
    if (quantity <= 0) throw new IllegalArgumentException("quantity");
    int updated = jdbcTemplate.update("""
        UPDATE inventory SET available = available - ?
        WHERE product_id = ? AND available >= ?
        """, quantity, productId, quantity);
    if (updated != 1) throw new InsufficientInventoryException();
}
```

For retried operations, atomically claim a unique business operation ID in the same transaction before decrementing inventory. For cross-service consistency use Saga/outbox; external effects require provider idempotency and reconciliation. Use distributed leases/fencing only when necessary for work ownership, not instead of DB invariants. A lease holder may resume after its lease expires; fencing must be enforced by the resource.

```mermaid
sequenceDiagram
    participant A as Pod A
    participant B as Pod B
    participant D as Inventory DB
    A->>D: Conditional reserve one item
    B->>D: Conditional reserve one item
    D-->>A: Updated 1 row
    D-->>B: Updated 0 rows
    Note over A,B: Exactly one decrement succeeds when stock was 1
```

### 10. Data security platform case study

Hypothetical tokenization/BDT platform, not actual CipherTrust implementation. Online tokenization scales based on measured throughput and p99; BDT workers on queue lag and completion SLO. Maintain unique workload identities, protected token mappings and separate HSM session budgets. Example 120 HSM sessions: reserve 80 online and 40 batch; at 10 online replicas, maximum 8 online sessions each before rollout headroom. More replicas cannot increase fixed HSM throughput. Use bulkheads and admission limits. No fallback should bypass authorization, key revocation, tenant isolation or cryptographic policy. FIPS validation remains separate.

```mermaid
flowchart TD
    A[Online API] --> O[Online replicas]
    Q[Batch queue] --> B[Batch workers]
    O --> H1[Online HSM budget]
    B --> H2[Batch HSM budget]
    H1 --> H[HSM backend]
    H2 --> H
```

### 11. Monitoring and decision framework

Measure throughput, p95/p99, error rate, CPU throttling, GC pause, memory, ready vs desired replicas, pending Pods, HPA status, per-replica load skew, connection pool acquisition time, DB CPU/locks/replication lag, Kafka per-partition lag and HSM capacity. If adding Pods doesn't improve throughput, find the bottleneck before further scaling. Use load tests for cold starts, downstream outage, bursts and zone failure. Guard max replicas with downstream budgets, not just cluster CPU. Avoid retry storms; bounded queues and safe load shedding matter. Plan scale-in with request draining, consumer offsets and durable job state.

| Situation | Decision |
|---|---|
| Stateless HTTP service, CPU saturation | Scale out if downstream supports it |
| DB lock contention, app CPU low | Fix transaction/query contention first |
| Single hot Kafka partition | Revisit key/partition design |
| Memory per operation too large | Evaluate vertical scaling or change algorithm |
| Known sales event | Pre-scale based on demand and startup time |
| Critical security dependency | Bound admission; do not bypass validation |

Advantages: independent scaling, efficient elasticity, redundancy, rolling releases. Drawbacks: coordination, replicated caches and pools, network overhead, state complexity, balancing skew, shared resource bottlenecks and operational complexity.

### 12. Interview Q&A

1. **Horizontal vs vertical?** Add instances vs increase resources per instance.
2. **Does doubling instances double throughput?** Only if work distributes effectively and bottlenecks do not limit scaling.
3. **Must all services be stateless?** No; stateless compute is easier to replicate, stateful services need explicit partitioning/replication and recovery.
4. **Does synchronized prevent concurrent updates across Pods?** No, use authoritative atomic operations and idempotency.
5. **How does HPA calculate replicas?** Basic ceil(current replicas * observed metric / target metric), adjusted for readiness, missing metrics, policies and bounds.
6. **Is CPU utilization based on limit?** For utilization target, it is relative to CPU requests.
7. **HPA vs node autoscaler?** HPA changes workload replica count; node autoscaler manages infrastructure capacity.
8. **How many consumers for 12 partitions?** At most 12 actively assigned consumers in a conventional group, assuming one topic with 12 partitions.
9. **Why scale by lag?** CPU may be low during I/O waits even as message backlog grows; lag and processing SLO reflect demand.
10. **Can more Pods overload PostgreSQL?** Yes, each can create its own pool; cap total potential connections, including rollout capacity.
11. **Read replicas vs sharding?** Replication copies data for reads/redundancy, sharding splits ownership and can distribute writes.
12. **How do you handle hot keys?** Analyze workload distribution; partition where business ordering permits, cache safe reads, isolate heavy tenants.
13. **How do you design HA?** Spread replicas across failure domains and calculate capacity after modeled failures.
14. **Why might P99 increase after scaling?** Contention, connection churn, cold caches, retries, GC, rebalances or saturation of shared dependencies.
15. **Can a PodDisruptionBudget guarantee no outage?** No, it only covers applicable voluntary disruptions, not all failures or scale-down.
16. **How do you protect a fixed HSM capacity?** Partition session/throughput budgets, cap fleet concurrency, queue batch workloads and reject excess safely.
17. **What is Amdahl's Law?** A serial fraction limits fixed-workload parallel speedup; do not mistake it for a universal service throughput equation.
18. **How to prevent overselling inventory?** Conditional DB updates or version checks plus transactional idempotency.

### 13. Interview-ready answer

Horizontal scaling adds independently executable replicas, with load balancing, externalized authoritative state and explicit coordination of shared resources. I measure throughput at the business SLO, plan for peak demand and failed replicas, and bound scaling according to database, Kafka and HSM capacity. I design autoscaling signals and placement, but also validate invariants, idempotency, backpressure and graceful scale-in. Scaling application replicas is only useful if end-to-end throughput improves without violating consistency or security.

### References

- [Original GeeksforGeeks article](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Kubernetes Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
- [Scale Cube](https://microservices.io/articles/scalecube.html)
- [Kafka documentation](https://kafka.apache.org/documentation/)
- [KEDA Kafka scaler](https://keda.sh/docs/2.18/scalers/apache-kafka/)

All examples are illustrative, not tested deployable projects. Mermaid source is local and requires an offline-capable renderer. Next: Vertical Scaling (17/19).

---

<a id="pattern-17"></a>

## 17. Vertical Scaling Pattern

**Category:** Scaling patterns (2/4) | **Audience:** Principal Architect, Java/Spring Boot

### 1. Definition and motivation

Vertical scaling (scale up) increases CPU, memory, I/O or other resources per logical service instance rather than increasing the number of instances. Scale down reduces those resources. A resize can require replacing or restarting an execution environment. It does not itself add availability or remove downstream bottlenecks.

```mermaid
flowchart LR
    A[Payment instance: 4 vCPU, 8 GiB] -->|Scale up| B[Payment instance: 16 vCPU, 32 GiB]
```

For a batch transformation service with an indivisible operation requiring 12 GiB of memory, ten 4 GiB containers cannot automatically provide that operation with 40 GiB of addressable memory. A larger instance may be appropriate, or redesign the algorithm to stream or partition data. The same reasoning applies to databases and large analytical queries.

| Factor | Vertical | Horizontal |
|---|---|---|
| Mechanism | Larger instance | More instances |
| Memory boundary | Larger address space per process | Separate address spaces |
| State management | Often simpler | Shared or partitioned state |
| Availability | No additional redundancy | Can add redundancy across failure domains |
| Maximum capacity | Machine ceiling | Distributed system and dependency ceilings |
| Disruption | Resize may restart | Add capacity before removing old replicas |

### 2. Identify the resource constraint

| Bottleneck | Possible scaling action | Alternative to investigate |
|---|---|---|
| CPU saturation | More or faster cores | Profile, parallelize, optimize algorithm |
| JVM memory | Larger memory limit and heap | Streaming, fix leaks, bounded cache |
| Disk IOPS | Higher provisioned IOPS | Indexes, query optimization, batching |
| Network | More bandwidth | Compression, reduce unnecessary transfers |
| HSM or database saturation | Scale the actual dependency | Bulkhead, admission control, optimization |

Do not scale all resources indiscriminately. For example, extra CPU may not help if the workload is blocked on disk.

### 3. Java CPU scalability and Amdahl's Law

```java
public long sum(long[] values) {
    long result = 0;
    for (long value : values) result += value;
    return result;
}

public long parallelSum(long[] values) {
    return Arrays.stream(values).parallel().sum();
}
```

Extra cores can improve concurrent request throughput even if each request is serial. A single serial calculation does not automatically become parallel. Parallel streams usually use the common ForkJoinPool; evaluate splitting costs, contention, memory bandwidth and dedicated executors. Amdahl's fixed-workload speedup is `1 / (s + (1-s)/N)`. With 20% serial work and 16 execution units, speedup is about 4x, with a theoretical ceiling of 5x. This is not an exact service-throughput formula.

### 4. JVM sizing and native memory

A VM upgrade from 4 vCPU/8 GiB to 16 vCPU/32 GiB does not change an explicitly configured `-Xmx4g`. Similarly, fixed executor sizes and connection pools remain configured unless changed.

```bash
java -Xms8g -Xmx20g -XX:+UseG1GC \
  -XX:MaxGCPauseMillis=200 \
  -Xlog:gc*:file=gc.log:time,uptime,level,tags \
  -jar transformation-service.jar
```

Alternatively, `-XX:MaxRAMPercentage=60.0` gives a nominal heap estimate of 19.2 GiB when the JVM sees 32 GiB at startup. Actual heap ergonomics and alignment vary. A pause-time target is not a guarantee.

| Memory component | Illustrative budget |
|---|---:|
| Heap | 20 GiB |
| Native and non-heap | 4 GiB |
| OS | 3 GiB |
| Agents | 2 GiB |
| Headroom | 3 GiB |
| Total | 32 GiB |

```mermaid
flowchart TD
    M[32 GiB VM] --> H[20 GiB Java heap]
    M --> N[4 GiB native/non-heap]
    M --> O[3 GiB OS]
    M --> A[2 GiB agents]
    M --> R[3 GiB headroom]
```

Native memory includes thread stacks, metaspace, code cache, GC structures, direct buffers and native libraries. NMT does not account for every third-party allocation. A memory leak is not fixed by adding RAM. Compressed ordinary object pointer behavior can change with large heaps; the common 32 GiB threshold is not universal, since alignment and implementation matter.

```bash
java -Xmx40g -XX:+PrintFlagsFinal -version | grep -E 'UseCompressedOops|ObjectAlignmentInBytes'
java -XshowSettings:system -version
jcmd <pid> GC.heap_info
jcmd <pid> VM.native_memory summary
jcmd <pid> JFR.start name=scale-test duration=60s filename=scale-test.jfr
```

Enable NMT at JVM startup with `-XX:NativeMemoryTracking=summary`. Diagnostic commands require suitable tools and permissions. Protect diagnostic data.

### 5. Garbage collectors and hardware effects

| Collector | Consideration |
|---|---|
| Parallel GC | Throughput-oriented, pauses may be longer |
| G1 | General server workloads, pause-time goals |
| ZGC | Very low pause objectives, concurrent work requires resources |
| Serial | Small heaps, constrained workloads |

Java 21 generational ZGC example:

```bash
java -Xmx20g -XX:+UseZGC -XX:+ZGenerational -jar transformation-service.jar
```

Options vary by Java release. Larger heaps can reduce collection frequency, but live set, allocation rate, GC work, memory bandwidth and CPU affect pauses and throughput. On larger multi-socket systems, NUMA makes access to local memory generally cheaper than remote memory. Inspect `lscpu`, `numactl --hardware` and `numastat -p <pid>` when supported. Benchmark placement, memory access and collector behavior; do not blindly force NUMA policies. vCPUs are not necessarily exclusive physical cores. `-XX:ActiveProcessorCount` changes JVM ergonomics, not OS CPU enforcement.

### 6. Kubernetes manual vertical scaling

Original Pod resources:

```yaml
resources:
  requests:
    cpu: 500m
    memory: 1Gi
  limits:
    cpu: '1'
    memory: 2Gi
```

Resize the Deployment template:

```bash
kubectl set resources deployment/transformation-service -c application \
  --requests=cpu=2,memory=4Gi --limits=cpu=4,memory=8Gi
kubectl rollout status deployment/transformation-service
kubectl get pods -o wide
```

This normally triggers replacement Pods via a new ReplicaSet. It does not change the number of desired replicas. Sufficient node capacity, rollout surge, readiness, topology constraints and downstream headroom are necessary. The JVM may need a compatible heap configuration in the new Pods. A container CPU limit enforces CPU time, not exclusive cores. A memory limit is not Java heap size.

```mermaid
flowchart TD
    A[Deployment template resource change] --> B[New ReplicaSet]
    B --> C[Schedule larger Pod]
    C --> D[Initialize JVM and readiness]
    D --> E[Drain old Pod]
```

### 7. Vertical Pod Autoscaler (VPA)

VPA is an add-on with a CRD, unlike core HPA. It analyzes resource use and recommends resource requests, and depending on policy can update limits. Components: recommender, updater, admission controller. Requires resource metrics, commonly Metrics Server.

```mermaid
flowchart TD
    M[Metrics and OOM history] --> R[VPA recommender]
    R --> S[VPA status recommendations]
    S --> U[Updater]
    S --> A[Admission webhook]
    U -->|Evict or resize depending on mode| P[Workload Pod]
    A -->|Set resources at creation| P
```

Begin with recommendation-only mode:

```yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: transformation-vpa
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: transformation-service
  updatePolicy:
    updateMode: 'Off'
  resourcePolicy:
    containerPolicies:
      - containerName: application
        minAllowed:
          cpu: 500m
          memory: 1Gi
        maxAllowed:
          cpu: '4'
          memory: 8Gi
        controlledResources: [cpu, memory]
        controlledValues: RequestsAndLimits
```

```bash
kubectl apply -f vpa.yaml
kubectl describe vpa transformation-vpa
kubectl get vpa transformation-vpa -o yaml
```

Typical recommendation fields: lowerBound, target, upperBound, uncappedTarget. They are estimates rather than performance guarantees. Modes:

| Mode | Behavior |
|---|---|
| Off | Recommend only |
| Initial | Apply at Pod creation only |
| Recreate | Evict eligible Pods to apply changed sizing on replacement |
| InPlaceOrRecreate | Try in-place resource changes, fall back to recreation |
| InPlace | Version/feature-gated mode, retries/defer without eviction |
| Auto | Deprecated alias for Recreate in current documented VPA |

Verify deployed VPA and Kubernetes versions and feature gates. In-place resizing does not imply that an already-running Java heap maximum or fixed executors dynamically grow. A Pod can remain pending or resize deferred if nodes lack capacity. PDBs help with applicable voluntary evictions, not every disruption. For memory shrink, validate live memory and restart policy.

### 8. HPA and VPA interactions

HPA CPU utilization uses usage divided by CPU request. At 4 replicas with 400m CPU usage each and requests of 500m, utilization is 80%; HPA target 60% gives ceil(4*80/60)=6. If VPA changes the request to 1 CPU with unchanged usage, utilization becomes 40%, giving ceil(4*40/60)=3. The workload has not changed, but the denominator has. Actual HPA applies further control policies.

```mermaid
flowchart LR
    V[VPA changes CPU request] --> D[HPA utilization denominator changes]
    D --> H[HPA changes replica count]
    H --> L[Per-Pod workload changes]
    L --> V
```

Avoid independently controlling the same resource metric without coordinated policies. Options: VPA Off; HPA on request rate/queue depth and VPA on resource requests; HPA CPU and VPA memory only if interactions are understood. HPA changes replicas, VPA changes Pod sizing, node autoscaling changes infrastructure capacity. Fixed JVM maxima can defeat recommendations. Use bounds and observe behavior under real workloads.

### 9. AWS EC2 resize and high availability

Changing an existing compatible EBS-backed EC2 instance type generally requires stopping it first. For a replicated service, replace/resize one instance at a time while retaining adequate capacity, or introduce a new fleet using a revised launch template. Validate CPU architecture, drivers, network and storage compatibility, backup, instance store implications, readiness, and rollback. Do not assume data on instance-store disks survives a stop.

```mermaid
sequenceDiagram
    participant L as Load balancer
    participant O as Old small VM
    participant N as New larger VM
    N->>N: Launch and warm JVM
    N-->>L: Readiness succeeds
    L->>N: Route traffic
    L->>O: Drain traffic
    O->>O: Retire or retain for rollback
```

A single larger host does not create redundancy. Use independent failure domains and plan post-failure capacity.

### 10. PostgreSQL vertical scaling

A single PostgreSQL primary can benefit from increased RAM for caching, additional CPU for concurrent queries and higher storage throughput. But locks, WAL/fsync, hot rows, query plans and serial work can still constrain it.

Example configuration to evaluate for a dedicated 32 GiB DB host:

```conf
shared_buffers = 8GB
work_mem = 16MB
maintenance_work_mem = 512MB
effective_cache_size = 24GB
max_connections = 150
```

These are illustrative starting points, not production recommendations. PostgreSQL shared_buffers around 25% RAM is a common initial choice for a dedicated server; benchmark and leave OS cache. effective_cache_size is a planner estimate, not an allocation. work_mem can be used by multiple sort/hash operations per query and parallel worker; hash operations may use a multiplier. 100 concurrent queries with two 16 MiB operations each could consume roughly 3,200 MiB just for these operations, before other overhead. max_connections is not a throughput target. More connections increase memory and contention. Use pooling when appropriate. Changing some settings requires restart; others reload or are session-level. Inspect `pg_settings.context` and `pending_restart`.

```sql
SELECT name, setting, unit, context, pending_restart
FROM pg_settings
WHERE name IN ('shared_buffers','work_mem','max_connections','effective_cache_size');

SELECT wait_event_type, wait_event, count(*)
FROM pg_stat_activity
WHERE state = 'active'
GROUP BY 1,2;
```

Use EXPLAIN (ANALYZE, BUFFERS) carefully; ANALYZE executes the statement. Use representative test environments for expensive or mutating statements. Read replicas scale eligible reads; sharding can scale write ownership with added complexity. Optimize queries before buying more hardware.

### 11. Capacity planning, throughput and cost

Illustrative benchmark results at the same latency SLO:

| VM | Throughput | Hypothetical hourly cost | Cost per million requests at full measured throughput |
|---|---:|---:|---:|
| 4 vCPU / 8 GiB | 400 RPS | $0.20 | $0.139 |
| 8 vCPU / 16 GiB | 720 RPS | $0.40 | $0.154 |
| 16 vCPU / 32 GiB | 1150 RPS | $0.80 | $0.193 |
| 32 vCPU / 64 GiB | 1500 RPS | $1.60 | $0.296 |

Cost per million = hourly price * 1,000,000 / (RPS * 3600). Prices and throughput are fictional. 4x CPU yields 2.875x throughput in this model; relative scaling efficiency is 71.875%. Compare at equal SLO, actual utilization, availability and total costs, not just VM price.

```mermaid
flowchart TD
    A[Measure latency and saturation] --> B{Identify limiting resource}
    B -->|CPU/RAM per operation| C[Scale up and tune]
    B -->|Independent requests| D[Evaluate scale out]
    B -->|Database or HSM| E[Optimize or scale dependency]
    C --> F[Load test and compare SLO/cost]
    D --> F
    E --> F
```

Example hybrid sizing: peak 2,000 RPS; larger replica measured 720 RPS; target 70%; tolerate one failure. ceil(2000/(720*0.7))+1 = 5 replicas. Smaller 400 RPS replicas need ceil(2000/280)+1 = 9. Compare capacity after modeled host/zone failures, rollout headroom, cost and workload memory boundaries.

### 12. Security platform example

Hypothetical CipherTrust-like BDT workers can be scaled vertically for large in-memory or parallel transformations while online tokenization scales horizontally. Prefer bounded streaming/chunk processing if the file can be decomposed. HSM session and TPS capacity do not increase merely because the Java VM grows. Reserve separate online and batch capacity; maintain key authorization, tenant isolation and audit controls. FIPS 140-3 requirements must be assessed for the validated module and approved configuration. This is not a description of actual proprietary implementation.

```mermaid
flowchart TD
    Q[Batch queue] --> W[Larger BDT worker: 16 CPU / 32 GiB]
    R[Online API] --> P[Multiple online replicas]
    W --> B[Batch HSM bulkhead]
    P --> O[Online HSM bulkhead]
    B --> H[Shared HSM capacity]
    O --> H
```

### 13. Production monitoring and runbook

Monitor CPU saturation, throttling, CPU steal, run queue, RSS, cgroup memory, allocation rate, GC P99, native memory, disk I/O latency, network, DB lock waits, connection wait time, Kafka lag, HSM saturation, P99 business latency, throughput and cost per successful operation.

```bash
lscpu
free -h
vmstat 1
iostat -xz 1
kubectl top pods --containers
kubectl describe pod <pod-name>
kubectl describe vpa transformation-vpa
```

Use Java Flight Recorder and GC logs, Micrometer/Prometheus and database metrics. Establish baseline, select resource change, test under representative load, validate dependency budgets, deploy gradually, compare SLOs, revert if compatible and necessary. Do not mask a memory leak, deadlock or slow dependency by buying larger machines.

### 14. Architect decision matrix

| Scenario | Decision |
|---|---|
| Indivisible operation requires more RAM | Scale up or redesign for streaming |
| Independent REST requests with CPU saturation | Evaluate scale out |
| Shared DB primary CPU/I/O bottleneck | Optimize, then evaluate larger DB host |
| Hot row or serial lock | Remove contention or redesign |
| JVM leak | Fix leak, do not rely on additional memory |
| CPU throttling despite node spare capacity | Review limit and workload sizing |
| VPA recommends larger memory but heap unchanged | Coordinate JVM startup configuration |
| Strict availability | Combine vertical sizing with redundancy |
| Unpredictable workloads | Evaluate hybrid horizontal/vertical autoscaling |

Benefits: simple state management, larger per-instance working set, fewer distributed coordination costs. Drawbacks: machine ceiling, potential resize interruption, larger per-instance blast radius, nonlinear cost/performance and no added redundancy.

### 15. Interview Q&A

1. **What is vertical scaling?** Increase resource capacity per logical instance rather than instance count.
2. **Does adding cores accelerate one serial thread?** Not inherently; concurrent requests or parallel algorithms may benefit.
3. **Can four 4 GiB Pods run one operation requiring 12 GiB?** Not without distributing or redesigning that operation.
4. **Does larger container RAM change explicit Xmx?** No; coordinate JVM configuration.
5. **What is MaxRAMPercentage?** A JVM heap-sizing input based on applicable memory at initialization, not total process memory.
6. **Does a larger heap always mean longer GC pauses?** No; collector, live set, allocation and CPU matter.
7. **What is NUMA?** Memory access cost varies according to CPU/memory locality.
8. **What is VPA?** Kubernetes add-on that recommends and can apply resource sizing.
9. **Does VPA always restart Pods?** No; mode, versions, resize policy and capacity determine behavior.
10. **Does in-place resize increase Java heap maximum?** Not automatically for an already-running JVM with fixed max heap.
11. **Why can HPA and VPA conflict?** VPA modifies request denominators used by utilization-based HPA, affecting replica decisions.
12. **Does vertical scaling guarantee HA?** No; use redundant instances and independent failure domains.
13. **Does a larger PostgreSQL VM eliminate hot row locks?** No; serialized business operations require design changes.
14. **Is work_mem per connection?** Not a fixed per-connection allocation; individual operations and parallel workers can each consume it.
15. **Is effective_cache_size allocated memory?** No, a planner estimate.
16. **When should vertical scaling be preferred?** Large single-operation memory needs, stateful components, or proven resource constraints where simplicity justifies the cost.
17. **How do you compare cost effectiveness?** Measured successful throughput and SLOs under equivalent availability, security and workload requirements.
18. **Can scaling up solve memory leaks?** It delays exhaustion, not the root cause.

### 16. Interview-ready answer

Vertical scaling increases per-instance resources to address measured compute, memory or I/O constraints. I first establish the bottleneck through profiling, load tests and end-to-end SLOs. For Java workloads, I coordinate JVM heap/native memory, GC, processor count and executor sizing; for Kubernetes I begin with VPA recommendations and explicitly assess resize behavior and interaction with HPA. I evaluate database and HSM capacity, hardware ceilings, NUMA, cost per successful request, and post-failure availability. I combine vertical and horizontal scaling where the workload requires both larger execution environments and independent replicas. I never use larger instances as a substitute for correcting architectural contention or memory leaks.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Kubernetes — Vertical Pod Autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/vertical-pod-autoscale/)
- [Oracle — Java 21 command options](https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html)
- [Oracle — G1 tuning](https://docs.oracle.com/en/java/javase/21/gctuning/garbage-first-garbage-collector-tuning.html)
- [PostgreSQL — Resource Consumption](https://www.postgresql.org/docs/current/runtime-config-resource.html)
- [AWS — Change EC2 instance type](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/change-instance-type-of-ebs-backed-instance.html)

Examples are instructional and have not been integration-tested. All benchmark and cost numbers are illustrative. Next: Pattern 18 — Auto-Scaling.

---

<a id="pattern-18"></a>

## 18. Auto-Scaling Pattern

**Category:** Scaling patterns (3/4) | **Audience:** Principal Architect, Java/Spring Boot

### 1. Definition and motivation

Auto-scaling adjusts computing capacity automatically in response to measured demand, utilization, events, forecasts or schedules. Horizontal autoscaling changes replica counts; vertical autoscaling changes resources per instance; infrastructure autoscaling changes worker capacity. Its objective is to meet business SLOs economically, not to maximize instance counts. Scalability is the ability to handle growth; elasticity is the ability to grow and shrink with demand; auto-scaling is the mechanism. None alone guarantees availability.

```mermaid
flowchart TD
    C[Clients] --> L[Load Balancer]
    L --> P[Application replicas]
    P --> M[Metrics collection]
    M --> A[Autoscaling controller]
    A -->|Adjust desired capacity| P
```

Example: an e-commerce application might need 3 replicas overnight, 8 during normal hours and 20 at peak. Fixed peak capacity wastes resources during quiet periods. Reactive capacity may lag behind a traffic surge, so capacity must be managed together with overload protection.

| Type | Trigger | Example |
|---|---|---|
| Reactive | Current observed metric | CPU target |
| Scheduled | Known future demand | Festival sale |
| Predictive | Forecast demand | Daily repeating peak |
| Event-driven | Outstanding work | Kafka lag, SQS backlog |
| Vertical | Resource usage | VPA |
| Infrastructure | Scheduling requirements | Cluster Autoscaler, Karpenter |

### 2. Kubernetes architecture and control loops

```mermaid
flowchart TD
    H[HPA] -->|Replica count| D[Deployment]
    V[VPA] -->|Resource sizing| P[Pods]
    D --> P
    P --> S[Scheduler]
    S -->|Insufficient eligible capacity| N[Node autoscaling]
    N --> W[Worker nodes]
    W --> S
```

HPA manages replicas. VPA recommends/applies Pod resources. Cluster Autoscaler manages node group capacity, while Karpenter provisions nodes according to scheduling requirements. KEDA supplies event-derived metrics and manages event-based activation. These loops must cooperate, not compete. HPA cannot itself provide worker nodes. Pending Pods may result from capacity, affinity, quotas or storage constraints; adding nodes will not necessarily resolve all of them.

### 3. HPA internal algorithm

```mermaid
flowchart TD
    P[Application Pods] --> M[Resource Metrics API]
    X[Prometheus or external metrics] --> A[Metrics adapter]
    M --> H[HPA controller]
    A --> H
    H --> R[Raw replica recommendation]
    R --> B[Bounds, tolerance and behavior policies]
    B --> D[Deployment scale subresource]
    D --> RS[ReplicaSet controller]
    RS --> P
```

HPA periodically reads metrics and updates the scale subresource (default reconciliation interval 15 seconds; configurable). It does not directly start containers. Basic model: desired = ceil(current replicas × observed metric / target metric). For CPU utilization, the denominator is resource requests, not limits. If a Pod requests 500m CPU and uses 450m, utilization is 90%. At a 60% target, four replicas yield ceil(4 × 90/60) = 6. A Pod requesting 500m and using 1000m is at 200% request utilization even if its limit is 2 CPU.

| Condition | Effect |
|---|---|
| Failed or deleting Pods | Excluded in relevant per-Pod calculations |
| Missing metrics on scale-up | Conservative zero-usage assumption |
| Missing metrics on scale-down | Conservative target-level assumption |
| Not-yet-ready Pods during CPU scale-up | May dampen scale-up |
| Small deviation | Tolerance can prevent change |
| Multiple metrics | Largest valid recommendation wins |
| Failed metric retrieval | Can prevent scale-down; justified scale-up can still proceed |

Example: four equal Pods, three measured at 90% and one missing, target 60%. On scale-up, adjusted average = (90+90+90+0)/4 = 67.5%. ceil(4×67.5/60)=5, rather than 6, subject to further checks. Default tolerance is commonly 10%; confirm cluster/version settings. If four Pods average 63% at a 60% target, ratio 1.05 is within 10% tolerance, so no change is required. Recommendations are not actual ready capacity.

### 4. Production HPA configuration

Assume a Spring Boot Deployment named order-service with CPU and memory requests and a functioning resource metrics API. A starting policy:

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: order-service
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: order-service
  minReplicas: 3
  maxReplicas: 20
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 60
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 0
      policies:
        - type: Percent
          value: 100
          periodSeconds: 60
        - type: Pods
          value: 4
          periodSeconds: 60
      selectPolicy: Max
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
        - type: Percent
          value: 25
          periodSeconds: 60
      selectPolicy: Min
```

```bash
kubectl apply -f hpa.yaml
kubectl get hpa order-service -w
kubectl describe hpa order-service
```

Min/max bounds constrain desired replicas. Policies constrain the rate of change, and selectPolicy Max chooses the most permissive policy while Min chooses the least permissive. Stabilization retains recent recommendations (scale-down considers the highest recent recommendation), rather than simply sleeping for the window. Warm-up allows new capacity to become useful. Tolerance ignores small deviations. Fast scale-out and conservative scale-in are a useful starting point for latency-sensitive APIs, but tune for actual startup latency and workload.

### 5. Scaling delays and overload control

```mermaid
sequenceDiagram
    participant C as Clients
    participant H as HPA
    participant S as Scheduler
    participant P as New Java Pod
    C->>H: Demand reflected in metrics
    H->>S: Higher desired replica count via controllers
    S->>P: Place and start container
    P->>P: JVM initialization and readiness
    P-->>C: Ready capacity available via Service
```

Illustrative timeline: traffic spike at 0s, HPA detects demand at 15s, scheduling at 25s, containers/JVM initialize at 45s, readiness at 60s. Node provisioning can extend the delay. Four Pods each with 500 RPS support 2,000 RPS; a sudden 5,000 RPS spike lasting 60s before added capacity arrives offers (5000-2000)×60 = 180,000 excess requests. Buffer, rate limit, reject safely, or pre-scale. Unbounded buffering causes latency and memory exhaustion. Repeated scale up/down causes churn, cold caches, JIT startup, connection churn and Kafka rebalances. Autoscaling cannot replace immediate overload protection.

### 6. Metric selection

| Workload | Useful signal |
|---|---|
| CPU-intensive encryption | CPU |
| REST API | Arrival rate, active requests or CPU |
| Kafka worker | Lag, arrival and processing rate |
| SQS worker | Queue depth, oldest message age |
| Memory-intensive process | Resource sizing/VPA |
| Proxy | Connections and throughput |
| Database-bound service | Dependency capacity and concurrency |

Do not blindly scale on P99 latency: database saturation may increase latency, which causes more application replicas and database connections, which further saturates the DB. Use latency as SLO and correlate with workload and downstream metrics.

```mermaid
flowchart LR
    A[Database saturation] --> B[High latency]
    B --> C[More app replicas]
    C --> D[More DB traffic/connections]
    D --> A
```

### 7. Spring Boot, Prometheus and custom metrics

Add dependencies (versions managed by Spring Boot BOM):

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
<dependency>
    <groupId>io.micrometer</groupId>
    <artifactId>micrometer-registry-prometheus</artifactId>
</dependency>
```

```yaml
management:
  endpoints:
    web:
      exposure:
        include: health,prometheus
```

Restrict metrics endpoint access. Prometheus scrapes metrics, adapter exposes custom metrics, HPA consumes them.

```mermaid
flowchart LR
    J[Java service] --> P[Prometheus]
    P --> A[Prometheus Adapter]
    A --> H[HPA]
    H --> D[Deployment]
```

Example request rate (namespace/pod labels supplied by scrape configuration):

```promql
sum by (namespace, pod) (
  rate(http_server_requests_seconds_count{namespace="commerce",uri!~"/actuator.*"}[2m])
)
```

Example Prometheus Adapter Helm values rule (verify chart, labels and discovery):

```yaml
rules:
  custom:
    - seriesQuery: 'http_server_requests_seconds_count{namespace!="",pod!=""}'
      resources:
        overrides:
          namespace:
            resource: namespace
          pod:
            resource: pod
      name:
        matches: "^http_server_requests_seconds_count$"
        as: "http_requests_per_second"
      metricsQuery: |
        sum(rate(<<.Series>>{<<.LabelMatchers>>,uri!~"/actuator.*"}[2m])) by (<<.GroupBy>>)
```

HPA spec.metrics fragment:

```yaml
metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 60
  - type: Pods
    pods:
      metric:
        name: http_requests_per_second
      target:
        type: AverageValue
        averageValue: "200"
```

Four replicas at 90% CPU (target 60%) recommend 6; at 400 RPS per Pod (target 200) recommend 8; HPA selects the largest valid recommendation before policies. A completed-request rate is not always offered load; gateway arrival rate or backlog can better reveal overload. A custom metrics API and correct metric-to-resource mapping are required.

### 8. Event-driven scaling with KEDA and Kafka

```mermaid
flowchart TD
    K[Kafka topic] --> L[Lag metric for consumer group]
    L --> E[KEDA scaler and metrics API]
    E --> H[Managed HPA]
    H --> D[Worker Deployment]
    D --> C[Kafka consumers]
    C --> K
```

Example assumes one consumer per Pod, 24 topic partitions, and an installed KEDA version supporting the shown fields. Lab Kafka endpoint; use production TLS/SASL authentication through TriggerAuthentication and secure credentials.

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: order-worker
spec:
  scaleTargetRef:
    name: order-worker
  pollingInterval: 15
  cooldownPeriod: 300
  minReplicaCount: 2
  maxReplicaCount: 24
  triggers:
    - type: kafka
      metadata:
        bootstrapServers: kafka:9092
        consumerGroup: order-processing
        topic: orders
        lagThreshold: "1000"
        offsetResetPolicy: earliest
```

KEDA supplies metrics to its managed HPA for active scaling (1 to N) and handles activation from zero for supported configurations. CooldownPeriod primarily controls scaling to zero, not ordinary HPA downscaling from N to 1. Avoid independent HPAs targeting the same Deployment. Kafka lag is offset difference, not universally exact count of useful unprocessed records. With 12,000 aggregate lag and a 1,000 target per replica, raw lag-driven target is 12 replicas, constrained by configuration, partition count and controller behavior. Conventional group parallelism is limited by eligible partition count; 24 partitions, 2 consumers per Pod => 12 fully assigned Pods in a balanced idealization. One hot partition cannot be split across conventional consumers without repartitioning/rethinking processing. Check per-partition lag and lag age. Ensure deliberate offset reset strategy, existing committed offsets and safe idempotency when scaling to zero. KEDA defaults may constrain replicas by partitions. Verify installed scaler/version behavior.

### 9. Queue backlog and recovery deadline

Let B=backlog, lambda=arrival rate per second, mu=processing capacity per worker per second, T=desired backlog drain time. Required workers N=ceil((lambda+B/T)/mu), assuming stable rates, balanced partitions and no new bottlenecks. Example: 120,000 outstanding messages, 6,000 events/sec arrival, 500 events/sec per worker, 60-second recovery target => ceil((6000+120000/60)/500)=16 workers. With 12 workers, capacity exactly matches arrivals and backlog does not shrink. With 16 workers, excess 2000/sec clears the backlog in 60 seconds, ignoring startup and rebalance overhead. Need enough Kafka partitions and DB/HSM capacity. If only 12 partitions, adding workers cannot achieve the 16-worker effective capacity under conventional serial per-partition processing.

### 10. Java worker lifecycle

```java
@KafkaListener(topics = "orders", groupId = "order-processing",
               concurrency = "1")
public void consume(OrderEvent event) {
    orderProcessor.processIdempotently(event);
}
```

```yaml
spring:
  lifecycle:
    timeout-per-shutdown-phase: 30s
  kafka:
    consumer:
      enable-auto-commit: false
    listener:
      ack-mode: record
server:
  shutdown: graceful
```

Record acknowledgement is an illustrative configuration for record listeners. Commit offsets only after successful durable business processing; configure failure handling and retry/dead-letter routing explicitly. Do not swallow processing errors. Handle rebalances, bound max.poll.interval.ms vs processing time, and stop/drain listener containers on termination. Keep Kubernetes terminationGracePeriodSeconds sufficient for all shutdown phases. Idempotency is required because a successful DB commit can precede a failed Kafka offset commit. HTTP readiness alone does not control Kafka consumption. Use durable operation IDs, bounded processing and graceful ownership handover. Avoid assuming all new Java replicas are fully productive the moment they start; warm-up and caches affect performance.

### 11. Node autoscaling, topology and VPA

HPA may request 30 Pods while nodes can host only 15. The remaining Pods can be Pending; the node autoscaler may provision eligible nodes. Quotas, node group limits, required topology, affinity and unavailable instance types may block provisioning. Node launch, image pull and readiness take time. Reserve headroom/pre-scale for high-priority workloads. Design zone-spread and post-failure capacity; PDB only governs certain voluntary evictions, not all failures or Deployment/HPA scale-downs. Use HPA with VPA recommendation-only, VPA memory-only where safe or HPA demand-based metrics with coordinated resource sizing. If VPA doubles CPU requests while usage stays constant, utilization halves; HPA may reduce replicas even though workload has not changed.

### 12. AWS EC2 Auto Scaling

```mermaid
flowchart TD
    U[Clients] --> L[Application Load Balancer]
    L --> I[EC2 instances across AZs]
    I --> M[CloudWatch metrics]
    M --> A[Auto Scaling policy]
    A --> G[Auto Scaling Group]
    G --> I
```

ASG has min, desired and max capacity; launch template and AMI specify instance configuration. Health checks replace unhealthy instances independently of demand scaling. Target tracking aims at a target metric (CPU, ALB requests per target, or suitable proportional custom metric). Step scaling applies predefined adjustments at alarm thresholds; scheduled scaling changes capacity for known events; predictive scaling forecasts demand and can launch ahead of recurring peaks. Instance warmup excludes or accounts for new capacity in scaling decisions according to AWS policy. It does not substitute for load balancer health/readiness. Use default instance warmup based on measured behavior. Example assumes existing ASG and CLI credentials:

```bash
aws autoscaling put-scaling-policy \
  --auto-scaling-group-name order-asg \
  --policy-name order-cpu-target \
  --policy-type TargetTrackingScaling \
  --target-tracking-configuration \
  '{"PredefinedMetricSpecification":{"PredefinedMetricType":"ASGAverageCPUUtilization"},"TargetValue":60.0}'
```

Do not let GitOps or independent infrastructure automation repeatedly reset the desired count. Define scale-in/drain hooks and safe termination. Predictive scaling should be checked against forecasts and backed by reactive policies.

### 13. Capacity and cost calculations

A service with tested 500 RPS per replica, 70% target utilization, 2,000 peak RPS and one-instance loss tolerance requires ceil(2000/(500×0.7))+1=7 replicas, provided downstream can sustain the load. Choose minimum replicas from required steady and failure capacity, maximum from downstream budgets and quotas. Example: DB budget 200 connections, 20 reserved, 2 temporary rollout replicas, pool=10 per JVM. Maximum normal replicas=floor((200-20)/10)-2=16; terminating replicas and other consumers need additional accounting. At 20 replicas plus 2 surge, pool capacity=220, above budget. RDS Proxy/PgBouncer may improve connection management but cannot manufacture query processing capacity. Include HSM sessions, Kafka partitions and Redis capacity.

Illustrative cost: fixed 20 replicas ×24h=480 replica-hours/day. Variable workload: 3 replicas ×8h + 8×8h + 20×8h = 248 replica-hours/day. Savings in replica-hours 232/480=48.33%. At hypothetical $0.10 per replica-hour, $48 versus $24.80/day. Actual billing depends on node utilization, cloud commitments, node scale-down and shared costs; not a current price quotation. Autoscaling Pods without releasing underlying nodes may not reduce cloud compute charges.

### 14. Enterprise data-security use case

Hypothetical CipherTrust-like architecture, not actual proprietary implementation. Online tokenization scales based on arrival rate and CPU, batch transformation by Kafka lag and job deadlines. HSM backend has illustrative 120-session budget, 80 reserved online and 40 batch. With 8 online replicas and 2 rollout replicas, 80/10=8 sessions per live instance maximum, before additional reserve. Batch workers must not consume online allocation. Bound admission even when HPA requests more replicas. Preserve key authorization, revocation, audit and tenant isolation. FIPS compliance requires separate validation of module, approved configuration and boundary.

```mermaid
flowchart TD
    API[Online tokenization requests] --> H[Demand-based HPA]
    Q[Batch Kafka queue] --> K[Lag-based KEDA]
    H --> O[Online Pods]
    K --> B[Batch Pods]
    O --> OB[80-session online bulkhead]
    B --> BB[40-session batch bulkhead]
    OB --> X[HSM backend]
    BB --> X
```

### 15. Monitoring and troubleshooting runbook

Monitor desired/current/ready replicas, HPA conditions, request rate, P99 latency, errors, CPU throttling, CPU requests, JVM startup time, pending Pods, node provisioning duration, lag by partition, oldest message age, downstream connection usage and cost per successful business operation. Distinguish capacity desired from capacity ready. If maxReplicas reached, check whether dependency capacity permits expansion; if Pending, inspect scheduling constraints; if metric unknown, check metrics pipeline and requests; if CPU low but lag high, investigate partition skew or blocked downstream I/O.

```bash
kubectl get hpa
kubectl describe hpa order-service
kubectl get pods -o wide
kubectl top pods --containers
kubectl get apiservice | grep metrics
kubectl get --raw /apis/custom.metrics.k8s.io/v1beta1
kubectl get events --sort-by=.metadata.creationTimestamp
kubectl get scaledobject
kubectl describe scaledobject order-worker
```

API version for custom metrics depends on the installed adapter; use discovery. Use CloudWatch ASG activity and warmup, Prometheus, Grafana, OpenTelemetry, Kafka group metrics and business SLOs. Load test spikes, dependency failures, scale-down, queue rebalances and AZ loss.

### 16. Architectural decisions and trade-offs

| Scenario | Decision |
|---|---|
| Predictable peak | Scheduled/predictive pre-scaling plus reactive policy |
| Sudden burst | Warm capacity, admission control and bounded queues |
| CPU-bound stateless service | CPU or request rate scaling |
| High lag with low CPU | KEDA lag/age scaling if downstream/partitions permit |
| DB saturated | Protect and optimize DB before increasing app replicas |
| HPA + VPA CPU feedback | Coordinate, or use independent scaling metrics |
| HPA + GitOps | Keep one authority for replica count |
| Unreliable metric | Alert and design safe fallback |
| Critical HSM workload | Bound concurrency across fleet and rollout |

Advantages: elasticity, reduced manual operations, cost optimization, workload-specific capacity. Disadvantages: startup delay, feedback instability, metric dependency, scaling ceilings, downstream exhaustion, extra monitoring and coordination. Autoscaling is not a substitute for high availability or correctness.

### 17. Interview questions and answers

1. **Scalability vs elasticity?** Ability to grow vs ability to adapt capacity up and down.
2. **Horizontal vs automatic scaling?** Horizontal describes the scaling dimension; automatic describes decision mechanism.
3. **HPA formula?** ceil(current replicas × observed/target), adjusted by policies and constraints.
4. **CPU requests or limits?** Utilization targets use requests; raw-value targets are different.
5. **Why may HPA skip a change?** Tolerance, missing metrics, readiness, bounds, stabilization or rate limits.
6. **Multiple HPA metrics?** Largest valid recommendation, with conservative handling when some metrics fail.
7. **Does HPA create nodes?** No. Node provisioners handle infrastructure.
8. **Why avoid CPU-only scaling for Kafka?** I/O waits can leave CPU low while backlog grows.
9. **What is KEDA?** Kubernetes event-driven scaler providing metrics and activation, managing HPA for active scaling.
10. **KEDA cooldown vs stabilization?** Cooldown chiefly governs return to zero; HPA behavior governs ordinary replica changes.
11. **Why is partition count important?** Conventional consumer-group assignment constrains partition-level concurrency.
12. **How to calculate backlog recovery?** N=ceil((arrival rate + backlog/deadline)/worker rate), constrained by real bottlenecks.
13. **Does scale-out instantly help?** No; metrics, scheduling, image pull, JVM initialization and readiness delay capacity.
14. **Can VPA conflict with HPA?** Yes, by changing utilization denominator or inducing resize/restart behavior.
15. **How to prevent scaling oscillation?** Tolerance, stabilization, rate limits and measured startup behavior.
16. **Reserved Lambda concurrency vs ASG max?** Different execution models; both can bound a capacity allocation, but do not imply identical semantics.
17. **Why can latency-based scaling worsen performance?** Latency from downstream overload may induce more callers and contention.
18. **Does autoscaling guarantee HA?** No. Failure-domain placement and post-failure capacity matter.
19. **How to avoid duplicated Kafka effects on scale-down?** Graceful consumer shutdown, correct offset commits and transactional idempotency.
20. **How to verify cost savings?** Compare actual billed infrastructure and successful workload at equivalent SLOs, not replica count alone.

### 18. Principal Architect interview response

I implement auto-scaling as a controlled feedback loop, with workload-specific metrics, minimum warm capacity, maximum downstream resource budgets and explicit scale-in/scale-out policies. In Kubernetes, I distinguish HPA, VPA, event-driven KEDA and node capacity provisioning. For Java workloads I account for JVM startup, cache warm-up, graceful Kafka processing and idempotency. I calculate backlog recovery and post-failure capacity, rather than blindly using CPU. I combine reactive scaling with scheduled or predictive scaling for known traffic peaks, and combine all scaling with bounded concurrency, backpressure and monitoring. I validate business throughput, latency, availability and infrastructure cost through load and failure tests.

### References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Kubernetes Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
- [KEDA ScaledObject specification](https://keda.sh/docs/2.21/reference/scaledobject-spec/)
- [KEDA Apache Kafka scaler](https://keda.sh/docs/2.18/scalers/apache-kafka/)
- [Prometheus Adapter](https://github.com/kubernetes-sigs/prometheus-adapter)
- [AWS target tracking scaling](https://docs.aws.amazon.com/autoscaling/ec2/userguide/as-scaling-target-tracking.html)
- [AWS predictive scaling](https://docs.aws.amazon.com/autoscaling/ec2/userguide/predictive-scaling-policy-overview.html)

All code and manifest fragments are instructional and not integration-tested. Numeric metrics and prices are illustrative. Mermaid source is included for offline rendering with a compatible local editor.

---

<a id="pattern-19"></a>

## 19. Service Mesh Pattern


**Principal Architect study guide | Scaling patterns 4/4 | Final chapter**

### 1. Definition and motivation

A service mesh separates common service-to-service networking functions from business logic. It supplies workload authentication, traffic management, load balancing, transport resilience and telemetry through a managed data plane. It does not implement business transactions, authorization of individual domain objects, or idempotency. Istio, Linkerd, Consul and Kuma are examples. This chapter uses Istio on Kubernetes with Java 21 and Spring Boot.

```mermaid
flowchart LR
    Client --> Gateway[API Gateway]
    subgraph OrderPod[Order Pod]
        O[Order JVM] --> OE[Envoy]
    end
    subgraph PaymentPod[Payment Pod]
        PE[Envoy] --> P[Payment JVM]
    end
    subgraph InventoryPod[Inventory Pod]
        IE[Envoy] --> V[Inventory JVM]
    end
    Gateway --> OE
    OE <-->|mTLS| PE
    OE <-->|mTLS| IE
    I[Istiod] -. configuration .-> OE
    I -. configuration .-> PE
    I -. configuration .-> IE
```

API gateways manage external API access (north–south), discovery supplies endpoint information, and a mesh primarily governs internal communication (east–west). These capabilities overlap. Kubernetes Services and DNS remain useful in a mesh; a mesh is not a substitute for business API design.

### 2. Control plane and data plane

Istiod watches Kubernetes resources and mesh policies, translates them into proxy configurations, and provides certificate authority capabilities. Envoy processes the actual traffic in sidecar mode. Istiod is not in the request path. Existing proxies generally continue using accepted configuration when the control plane is unavailable, but endpoint changes, certificates and new workloads may be affected. Availability depends on the failure and certificate lifetimes.

| xDS API | Purpose |
|---|---|
| LDS | Listeners and filters |
| RDS | HTTP routing |
| CDS | Upstream clusters (logical destinations) |
| EDS | Endpoint membership |
| SDS | TLS certificate and secret distribution, typically via local Istio agent for workload credentials |
| ADS | Coordinated stream of discovery resources |

```mermaid
sequenceDiagram
    participant K as Kubernetes API
    participant I as Istiod
    participant E as Envoy
    K->>I: Payment endpoints change
    I->>E: Update endpoint configuration
    E-->>I: ACK or NACK
    Note over E: Use accepted configuration
```

xDS configuration converges asynchronously. ACK is not proof that every request will succeed. Envoy cluster is an upstream grouping, not a Kubernetes cluster. SDS can deliver workload certificates and keys from a local agent; not all secrets are sent directly by Istiod over ADS.

### 3. Request path and transparent interception

A Spring Boot caller uses `http://payment.commerce.svc.cluster.local:8080`. DNS resolves the Kubernetes Service. In a typical sidecar setup, Istio CNI or an init container configures redirection rules in the Pod network namespace (commonly iptables). Outbound traffic reaches the local Envoy; its listener and route select an upstream cluster and endpoint. The source proxy establishes or reuses an authenticated encrypted connection to the destination proxy, which enforces inbound policy and forwards to the Java server. Return traffic travels back along the connection. Proxy traffic is excluded from capture to avoid loops. Exact behavior depends on protocol, interception configuration and excluded ports.

```mermaid
sequenceDiagram
    participant O as Order JVM
    participant A as Order Envoy
    participant B as Payment Envoy
    participant P as Payment JVM
    O->>A: HTTP via network redirection
    A->>A: Route and choose endpoint
    A->>B: mTLS protected connection
    B->>B: Authenticate and authorize
    B->>P: Forward HTTP
    P-->>B: Response
    B-->>A: Encrypted response
    A-->>O: HTTP response
```

Ordinary sidecar mTLS protects the proxy-to-proxy hop; application-to-proxy hops may be plaintext. A Pod's shared network namespace is a trust boundary, not a substitute for end-to-end application TLS when that is required. A proxy cannot inspect HTTP paths inside opaque application TLS unless an appropriate termination/inspection design is configured.

### 4. Practical three-service lab

Prerequisites: supported Kubernetes and Istio versions, a matching istioctl client, three Spring Boot Deployments, and a Service for each. Install a supported sidecar profile following the official documentation. The examples assume default trust domain `cluster.local`, namespace `commerce`, `app` and `version` Pod labels, service accounts `order`, `payment`, `inventory`, and HTTP port 8080. Payment v1 and v2 Deployments have distinct selectors; both match the payment Service's `app: payment` selector. Applications use their corresponding `serviceAccountName`. Do not mix sidecar and ambient labels on the same workloads. Example commands are instructional, not executed against a live cluster.

```bash
kubectl create namespace commerce
kubectl label namespace commerce istio-injection=enabled
kubectl -n commerce create serviceaccount order
kubectl -n commerce create serviceaccount payment
kubectl -n commerce create serviceaccount inventory
# After creating the three application Deployments and Services:
kubectl -n commerce rollout restart deployment/order deployment/payment-v1 deployment/payment-v2 deployment/inventory
kubectl -n commerce get pods
istioctl proxy-status
```

Injection is normally performed on Pod creation, not retroactively on existing Pods. For revision-based installations, use the appropriate `istio.io/rev` label instead of assuming the default injection label. A conventional injected application Pod commonly reports 2/2 ready containers.

```yaml
apiVersion: v1
kind: Service
metadata:
  name: payment
  namespace: commerce
spec:
  selector:
    app: payment
  ports:
    - name: http
      port: 8080
      targetPort: 8080
```

Java 21 / Spring Boot 3.2+ RestClient example. Define the `payment.base-url` property and include the web starter. Connect and read timeouts are not a comprehensive end-to-end deadline; connection acquisition, retries and other work also consume time.

```java
@Configuration
class PaymentClientConfiguration {
    @Bean
    RestClient paymentClient(@Value("${payment.base-url}") String url) {
        var requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(200);
        requestFactory.setReadTimeout(1500);
        return RestClient.builder()
            .baseUrl(url)
            .requestFactory(requestFactory)
            .build();
    }
}

@Service
class PaymentClient {
    private final RestClient client;
    PaymentClient(@Qualifier("paymentClient") RestClient client) {
        this.client = client;
    }
    PaymentResponse find(UUID id) {
        return client.get().uri("/payments/{id}", id)
            .retrieve().body(PaymentResponse.class);
    }
}
record PaymentResponse(UUID id, String status) {}
```

```yaml
payment:
  base-url: http://payment.commerce.svc.cluster.local:8080
```

The mesh does not require a Java-specific mesh SDK. Use proper pooled HTTP clients for high-throughput production workloads. The example assumes the endpoint exists and that both Pods are enrolled in the mesh.

### 5. Mutual TLS and workload identity

Ordinary server TLS authenticates the server; mutual TLS authenticates both peers using certificates in addition to encrypting traffic. TLS establishes session keys and validates identities according to trust configuration. Istio commonly represents workload identity using SPIFFE-style URI SANs derived from the trust domain, namespace and Kubernetes service account, e.g. `spiffe://cluster.local/ns/commerce/sa/order`. Multiple replicas sharing that service account share the logical identity, even when they possess different certificates and keys. Workload identity is not necessarily a unique Pod identity.

```mermaid
sequenceDiagram
    participant A as Order Istio agent
    participant I as Istio CA
    participant E as Envoy
    A->>A: Generate private key and CSR
    A->>I: Authenticate and request certificate
    I-->>A: Signed workload certificate
    A->>E: Supply credentials via SDS
    Note over E: Establish mTLS to peer proxy
```

Keys remain under the workload credential-handling architecture. Agents renew certificates automatically. Validate rotation, expiry, CA trust and recovery; do not assume that transport encryption implies FIPS validation.

Namespace-wide strict inbound mTLS (sidecar lab, migrate all clients first):

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: require-mtls
  namespace: commerce
spec:
  mtls:
    mode: STRICT
```

`PERMISSIVE` accepts plaintext or mTLS, useful during migration; `STRICT` requires mTLS for applicable inbound workload traffic. `DISABLE` turns off peer mTLS where supported (not applicable as a normal ambient mode option). PeerAuthentication controls inbound acceptance; DestinationRule client TLS settings control outbound origination. Istio auto mTLS normally chooses the appropriate mode for known mesh workloads if no conflicting explicit policy exists.

### 6. Authorization and end-user identity

Authentication says who called. Authorization says what they can do. Strict mTLS alone does not prohibit every authenticated workload from calling Payment. An explicit ALLOW policy can limit that workload to Order's service account and selected HTTP operations.

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: payment-allow-order
  namespace: commerce
spec:
  selector:
    matchLabels:
      app: payment
  action: ALLOW
  rules:
    - from:
        - source:
            principals: ["cluster.local/ns/commerce/sa/order"]
      to:
        - operation:
            methods: ["GET"]
            paths: ["/payments/*"]
```

Other required callers, health checks and operations must be planned explicitly. With applicable ALLOW policies, unmatched traffic is denied. DENY takes precedence over ALLOW; policy composition and protocol detection matter. This is a sidecar selector-based policy; ambient waypoint L7 policies use appropriate targetRefs.

End-user JWT identity is a different trust problem. Istio RequestAuthentication validates a presented JWT; a corresponding AuthorizationPolicy is needed to require authenticated requests. Spring Security should enforce tenant, object-level and business authorization. Never trust arbitrary forwarded identity headers.

### 7. VirtualService and DestinationRule: 90/10 canary

VirtualService determines which destination receives matching traffic. DestinationRule defines subsets and policies for a selected destination. Kubernetes Service supplies a stable endpoint and membership. All payment Pods have `app: payment`; versions use `version: v1` and `version: v2`.

```yaml
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: payment
  namespace: commerce
spec:
  host: payment.commerce.svc.cluster.local
  trafficPolicy:
    loadBalancer:
      simple: LEAST_REQUEST
    connectionPool:
      tcp:
        maxConnections: 50
      http:
        http2MaxRequests: 100
    outlierDetection:
      consecutive5xxErrors: 5
      interval: 10s
      baseEjectionTime: 30s
      maxEjectionPercent: 50
  subsets:
    - name: v1
      labels:
        version: v1
    - name: v2
      labels:
        version: v2
---
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: payment
  namespace: commerce
spec:
  hosts:
    - payment.commerce.svc.cluster.local
  http:
    - match:
        - method:
            exact: GET
      timeout: 1s
      retries:
        attempts: 1
        perTryTimeout: 400ms
        retryOn: connect-failure,reset,503
      route:
        - destination:
            host: payment.commerce.svc.cluster.local
            subset: v1
          weight: 90
        - destination:
            host: payment.commerce.svc.cluster.local
            subset: v2
          weight: 10
    - timeout: 1s
      retries:
        attempts: 0
      route:
        - destination:
            host: payment.commerce.svc.cluster.local
            subset: v1
```

The GET route is assumed side-effect-free. The fallback route disables proxy retries for other methods and sends them to v1. The preceding authorization policy permits only Order GET requests, so other methods would require a separate authorization change. The retry policy is bounded by the route timeout. These settings are illustrative, not universal tuning values. Explicit TLS settings are omitted to allow auto mTLS.

```mermaid
flowchart LR
    A[Order Envoy] --> R[VirtualService routing]
    R -->|90 percent GET| V1[Payment v1 subset]
    R -->|10 percent GET| V2[Payment v2 subset]
    V1 --> P1[Pod v1]
    V2 --> P2[Pod v2]
```

Weights are approximate over eligible requests, not a guaranteed split per short interval or a stable user cohort. Long-lived connections/streams and opaque TCP routing behave differently. Keep candidate capacity sufficient, observe version-specific business SLOs, then promote or revert. Persisted state must remain compatible. Never mirror real payment writes into a side-effecting preview system.

### 8. Circuit breaking, outlier detection, retries and bulkheads

Envoy connection-pool circuit breaking limits concurrent upstream resources (connections, outstanding requests, pending requests, retries). Outlier detection observes failures and temporarily ejects unhealthy endpoints from the caller proxy's load balancing set. These mechanisms are not identical to a Resilience4j circuit breaker with CLOSED/OPEN/HALF_OPEN states, sliding windows and business-specific fallback. Ejection is proxy-local and can be affected by minimum healthy capacity and policy. It does not restart Pods.

For the illustrative DestinationRule, 20 caller proxies each with a 100 outstanding-request limit could permit up to roughly 2,000 outstanding requests across those proxies, depending on clusters, priorities and endpoint configuration. This is not a global concurrency limit. Protect databases and HSMs using fleet-wide budgets and authoritative admission control.

If application retry allows three total attempts and each mesh request allows three total upstream attempts, one operation can produce up to nine upstream attempts (before other layers). Configure a single retry owner per call path, bounded total deadlines and retry budgets; use jittered backoff where appropriate. Never retry a non-idempotent operation blindly. A lost payment response does not prove that the payment failed. Use stable idempotency keys and reconciliation. Fail closed when security decisions cannot be safely evaluated.

### 9. Sidecar versus ambient mesh

```mermaid
flowchart LR
    subgraph NodeA[Node A]
        O[Order Pod] --> ZA[ztunnel A]
    end
    subgraph NodeB[Node B]
        ZB[ztunnel B] --> P[Payment Pod]
    end
    ZA <-->|HBONE mTLS| ZB
    ZA -. L7 path when enrolled .-> W[Envoy waypoint]
    W -. onward secure transport .-> ZB
    I[Istiod] -. configuration .-> ZA
    I -. configuration .-> ZB
    I -. configuration .-> W
```

Ambient uses per-node Rust ztunnel proxies for L3/L4 secure transport, workload authentication, L4 authorization and telemetry. HBONE uses HTTP CONNECT tunneling over mTLS. ztunnel does not inspect workload HTTP headers or implement L7 routing. Optional Envoy waypoint proxies supply L7 routing, authorization and telemetry for enrolled destinations. They run independently of application Pods. Scope, destination type, ingress interoperation and supported APIs vary; consult installed-release docs. Do not assume traffic to Pod IPs or from unenrolled clients follows the same waypoint path as Service-addressed ambient traffic.

| Aspect | Sidecar | Ambient |
|---|---|---|
| Proxy placement | Per application Pod | Per-node ztunnel, optional waypoint |
| L7 | Envoy sidecar | Enrolled waypoint |
| Enrollment | Usually Pod recreation for injection | Ambient namespace/workload enrollment |
| Resource overhead | Per Pod | Shared infrastructure and optional L7 |
| Failure boundary | Individual proxy/Pod | Node and waypoint capacity/failures |
| API design | VirtualService, DestinationRule, etc. | Prefer supported Gateway API HTTPRoute for waypoint routing; targetRefs for L7 policy |

Illustrative ambient lab in a DIFFERENT namespace, with ambient components installed, Gateway API CRDs and appropriate waypoint support:

```bash
kubectl create namespace commerce-ambient
kubectl label namespace commerce-ambient istio.io/dataplane-mode=ambient
istioctl waypoint apply -n commerce-ambient --enroll-namespace
kubectl get gateway -n commerce-ambient
```

A waypoint must be sized, replicated and monitored. Verify that relevant traffic actually traverses it before depending on L7 policies.

### 10. Observability and troubleshooting

Monitor traffic, error rate, duration, saturation, mTLS handshake failures, certificate expiry, config sync, proxy CPU/memory, outlier ejections, circuit-breaker overflow and retries. Proxy metrics provide network-level visibility, not full business observability. Java applications should propagate W3C trace context across outgoing calls and add application spans (OpenTelemetry), with sensitive payloads and labels redacted.

Example PromQL (requires Istio standard metrics collected by Prometheus):

```promql
sum(rate(istio_requests_total{reporter="destination",destination_service_name="payment",destination_service_namespace="commerce",response_code=~"5.."}[5m]))
/
sum(rate(istio_requests_total{reporter="destination",destination_service_name="payment",destination_service_namespace="commerce"}[5m]))
```

Handle zero traffic, scrape gaps and TCP services separately; histogram quantiles require correct bucket aggregation. Use one reporter consistently to avoid double counting.

```bash
istioctl analyze -n commerce
istioctl proxy-status
istioctl proxy-config listeners <order-pod> -n commerce
istioctl proxy-config routes <order-pod> -n commerce
istioctl proxy-config clusters <order-pod> -n commerce
istioctl proxy-config endpoints <order-pod> -n commerce
istioctl proxy-config secret <order-pod> -n commerce
kubectl logs -n commerce <order-pod> -c istio-proxy
kubectl get endpointslices -n commerce -l kubernetes.io/service-name=payment
```

403: check authorization policy, principal, path, JWT requirements and proxy/application origin. 503: inspect response flags such as UH (no healthy upstream), UF (upstream connection failure), UO (overflow), endpoint readiness, TLS and connectivity. 504 or timeout: identify route/try/client deadline and actual upstream latency. Do not diagnose solely by HTTP status; correlate logs, flags, traces and application results. Protect diagnostic/admin endpoints and avoid exporting secrets.

### 11. Capacity and failure planning

100 sidecars requesting 100m CPU and 128 MiB each consume 10 requested CPU cores and 12.5 GiB requested memory. At 500 Pods the corresponding requests are 50 cores and 62.5 GiB. These are planning assumptions, not benchmarks. Measure proxy overhead, encryption cost and P99 at realistic load and connection reuse. For an application requesting 500m and using 250m, plus a proxy requesting 200m and using 190m, combined CPU utilization is 440/700 = 62.86%, masking a proxy at 95% of request. Consider HPA ContainerResource metrics for application CPU plus separate proxy saturation alarms; size both components. Ambient shared proxies still consume resources and need capacity planning.

Control plane outage: verify config age, new Pod initialization and certificate renewals; keep Istiod redundant. Sidecar crash: Pod networking can be disrupted, so use health monitoring and controlled rollouts. Shared waypoint failure: affects enrolled destinations; spread replicas and test failure. CA outage: new issuance/rotation may fail. NetworkPolicy and egress controls remain important: ServiceEntry and registry-only mode alone are not a complete egress security boundary. For stringent isolation evaluate dedicated nodes or VMs; do not assume shared-kernel containers or transport mTLS meet FIPS 140-3 requirements.

### 12. Enterprise data security use case

Hypothetical CipherTrust-like platform: online tokenization calls Key Management and Token Vault services using workload-specific identities, strict mTLS and least-privilege authorization. Batch workers use separate service accounts and HSM concurrency budgets. A canary provider change must validate known-answer tests, existing token formats and rollback compatibility. Never emit raw keys, plaintext sensitive data, tokens or credentials into mesh logs or traces. Mesh protects transport, but cryptographic module validation, key lifecycle, authorization and tenant isolation remain domain responsibilities. This is not actual proprietary architecture.

```mermaid
flowchart TD
    G[API Gateway] --> T[Online tokenization]
    Q[Batch queue] --> B[Batch workers]
    T -->|mTLS plus authorization| K[Key management]
    B -->|mTLS plus separate budget| K
    K --> H[HSM]
    T --> V[(Token vault)]
```

### 13. Principal Architect decisions

| Situation | Decision |
|---|---|
| Small homogeneous platform | Native Kubernetes networking and libraries may suffice |
| Many polyglot services with consistent workload security needs | Evaluate mesh |
| Only L4 identity and encryption needed | Consider ambient secure overlay |
| Header routing, canary, L7 authorization | Use sidecar or enrolled waypoint with supported policies |
| Application-specific recovery and transaction consistency | Keep in application |
| Downstream overload | Bound concurrency and scale actual dependency |
| Sensitive traffic | Design end-to-end security and approved cryptographic boundary |

Adopt incrementally: baseline latency and cost; select pilot namespace; establish workload identity and telemetry; migrate permissive to strict only after validating clients; apply authorization; test failure and upgrades; expand with policy ownership and rollback. Prefer one owner per retry policy, resource budgets and GitOps-managed configuration. Avoid a mesh purely because microservices exist.

### 14. Interview questions and answers

1. **What is service mesh?** Infrastructure managing service-to-service traffic and associated transport policy.
2. **API Gateway versus mesh?** Gateway primarily governs external API access; mesh primarily governs internal communication. They can coexist.
3. **Does Istiod process every request?** No, proxies execute accepted configuration in the data plane.
4. **What is xDS?** Discovery APIs for dynamically updating proxy resources.
5. **What happens if Istiod fails?** Existing proxies may keep last accepted configuration; new changes, initialization and renewal may be impaired.
6. **How can Java communicate without an Istio SDK?** Transparent interception captures ordinary network traffic for enrolled workloads.
7. **Does mTLS authenticate users?** It authenticates peer workloads, not necessarily end users.
8. **Does mTLS imply authorization?** No, explicitly authorize sources and operations.
9. **Are all Pod certificates the same?** Different replicas may have distinct keys/certificates while sharing one logical service-account identity.
10. **VirtualService vs DestinationRule?** VirtualService selects routes; DestinationRule defines subsets and upstream policies.
11. **Is 90/10 a guaranteed per-user split?** No, it is weighted routing, not stable cohort assignment.
12. **Is outlier detection Resilience4j?** No, it ejects endpoints based on observed failures, while app breakers may model domain failure and recovery.
13. **Why avoid retries at multiple layers?** They multiply load and can violate deadlines or duplicate operations.
14. **Can a mesh guarantee exactly-once business execution?** No. Idempotency and transactions are application responsibilities.
15. **What is ztunnel?** Ambient per-node L4 secure transport proxy.
16. **What is a waypoint?** Independently deployed Envoy for enrolled L7 processing in ambient mode.
17. **Does ambient remove all proxy overhead?** No; it changes placement and sharing of overhead and failure boundaries.
18. **Does mesh replace NetworkPolicy?** No, use complementary network and workload-level controls.
19. **Does a mesh automatically provide distributed tracing?** Proxy spans/metrics help; applications must propagate context and instrument internal work.
20. **When not to adopt a mesh?** When existing infrastructure meets requirements and mesh operational cost, latency or security trade-offs outweigh benefits.

### 15. Architect interview pitch

A service mesh provides a programmable communication layer decoupled from business logic. I use workload identity, strict peer authentication, explicit authorization and version-aware routing to establish consistent networking across polyglot services. I distinguish proxy-level resilience from domain consistency, bound retry amplification, and size proxies and shared dependencies. I evaluate sidecar versus ambient using L4/L7 requirements, operational complexity, security boundaries, failure domains and measured latency. I adopt it only when the value is justified by business SLOs and platform needs.

### 16. References and limitations

- [GeeksforGeeks Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Istio architecture](https://istio.io/latest/docs/ops/deployment/architecture/)
- [Istio security](https://istio.io/latest/docs/concepts/security/)
- [VirtualService](https://istio.io/latest/docs/reference/config/networking/virtual-service/)
- [DestinationRule](https://istio.io/latest/docs/reference/config/networking/destination-rule/)
- [AuthorizationPolicy](https://istio.io/latest/docs/reference/config/security/authorization-policy/)
- [Ambient overview](https://istio.io/latest/docs/ambient/overview/)
- [Waypoint proxies](https://istio.io/latest/docs/ambient/usage/waypoint/)
- [Proxy diagnostics](https://istio.io/latest/docs/ops/diagnostic-tools/proxy-cmd/)

Examples are instructional and have not been compiled or deployed. Validate supported APIs, labels, application dependencies, security policy and runtime version compatibility before using them. Numerical examples are hypothetical. Mermaid diagrams are stored as local text, requiring a Mermaid-capable renderer to display offline.

**Series complete: 19/19 patterns.**
