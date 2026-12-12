# 08. Strangler Fig Pattern

[Back to index](README.md) | [Previous](07-Saga.md) | [Next](09-Bulkhead.md)

## 1. Definition and problem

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

## 2. Big bang versus incremental migration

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

## 3. Transform, coexist, eliminate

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

## 4. Which module should be extracted first?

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

## 5. Java/Spring Cloud Gateway routing implementation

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

## 6. Anti-Corruption Layer (ACL) and internal monolith dependencies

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

## 7. Database migration: single authoritative writer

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

### Migration sequence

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

### Worked example: idempotent CDC projection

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

## 8. Why not dual-write to both databases?

```java
@Transactional
public void updateProduct(Product product) {
    oracleRepository.save(product);
    postgresRepository.save(product);
}
```

An ordinary local Spring transaction cannot automatically guarantee atomic commits in two independent databases. One may commit and the other fail. Dual writes also create ownership and ordering ambiguity when both systems accept independent modifications.

Prefer a single authoritative writer and reliable replication or outbox-driven events. A local transaction can persist the business change and an outbox event together; CDC/relay delivers it to downstream projections. If both writers must exist temporarily, define disjoint ownership boundaries (for example, tenant cohorts) with enforced fencing and independent reconciliation. Do not allow uncontrolled concurrent writes to the same record.

## 9. Canary, shadow traffic and rollback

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

### The rollback distinction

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

## 10. Strangler Fig vs related patterns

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

## 11. Security-platform example (illustrative)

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

## 12. Production gates, observability and retirement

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

## 13. Advantages, disadvantages and when not to use

| Advantages | Disadvantages |
|---|---|
| Incremental delivery and feedback | Prolonged coexistence costs |
| Reduced migration blast radius | Temporary routing and adapter complexity |
| Retain existing client contracts | Database synchronization risk |
| Prioritized modernization | Difficult legacy internal coupling |
| Smaller releases and testing scopes | Risk of permanent hybrid architecture |
| Independently scalable new capabilities | Additional operational and security surfaces |

Do not automatically introduce microservices when a modular monolith would meet the requirements. A small system that can be safely replaced may favor a simpler migration. A legacy application with no usable seams may need preliminary refactoring or vendor-supported integration. An inability to intercept every operation does not necessarily make modernization impossible, but affects which migration method is feasible.

## 14. Architect-level interview questions and answers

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

## 15. Key takeaways

- Incrementally replace business capabilities, not merely code packages.
- Gateway routing and database ownership migration are separate concerns.
- Internal calls and database dependencies must also be migrated.
- Keep one authoritative writer for each business entity or cohort.
- CDC is not a substitute for reconciliation, versioning and write fencing.
- Read cutover is usually simpler to reverse than write cutover.
- Security, compatibility, observability and retirement criteria matter throughout.
- Use the simplest architecture that meets the requirements.

Code is illustrative, not a fully compiled or integration-tested application. Configuration, serialization, security, database connector details and recovery tooling depend on the target environment. Numbers and architectures are examples, not measurements.

## References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microsoft Azure Architecture Center — Strangler Fig](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig)
- [AWS Prescriptive Guidance — Strangler Fig](https://docs.aws.amazon.com/prescriptive-guidance/latest/modernization-decomposing-monoliths/strangler-fig.html)
- [Spring Cloud Gateway](https://docs.spring.io/spring-cloud-gateway/reference/)

**Next:** 09. Bulkhead Pattern.
