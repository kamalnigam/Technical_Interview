# 09. Bulkhead Pattern

[Back to index](README.md) | [Previous](08-Strangler-Fig.md) | [Next](10-Sidecar.md)

## 1. Definition and problem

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

## 2. Isolation layers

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

## 3. Semaphore Bulkhead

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

## 4. Thread Pool Bulkhead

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

## 5. Semaphore vs thread pool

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

## 6. Spring Boot and Resilience4j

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

## 7. Bulkhead vs Circuit Breaker vs Rate Limiter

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

## 8. Capacity planning

Little's Law for stable average throughput: L = lambda × W. For 200 RPS at mean duration 100 ms, average concurrency is 20. With target utilization 70%, an illustrative initial concurrency allocation is ceil(20 / 0.7) = 29. Validate against downstream capacity, tail latency, burstiness and load tests; averages are not guarantees. If the downstream can support only 20 calls, allocate no more than the safe budget, reduce demand or scale it. A pool of 30 workers with 100 ms service time has a theoretical 300 RPS throughput; with 3-second service time only 10 RPS. A 40-task queue behind 20 workers each taking 500 ms could add approximately one second for the last queued task under a simple deterministic burst model. Queue time must count toward the overall deadline.

| Example | Normal | Degraded |
|---|---:|---:|
| Offered requests/s | 200 | 200 |
| Mean service duration | 0.1 s | 3 s |
| Offered concurrency | 20 | 600 |
| Capacity at 30 permits | 300 RPS | 10 RPS |

## 9. HTTP and database connection-pool isolation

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

## 10. Kubernetes and virtual threads

A Resilience4j bulkhead is normally JVM-local: 10 pods × 20 permits = up to 200 local admissions across the fleet, not a global limit of 20. If the provider can safely accept 100 concurrent calls and HPA allows 20 replicas, a static per-pod budget of 5 gives a theoretical maximum of 100 from this caller, before other callers and headroom. Alternatives include partitioned budgets or coordinated admission at a shared gateway; coordination adds dependencies and latency. CPU/memory requests/limits and separate deployments isolate additional resources; nodes, clusters, database shards or cells may be needed for strong infrastructure isolation.

```mermaid
flowchart TD
    G[Gateway] --> C[Critical API deployment]
    G --> R[Reporting deployment]
    C --> P[Dedicated DB/connection capacity]
    R --> A[Reporting read store]
```

Java virtual threads reduce the cost of blocked platform threads, not downstream capacity or memory. `Executors.newVirtualThreadPerTaskExecutor()` is not a concurrency limiter. Combine virtual threads with explicit admission control. Reactive apps likewise need bounded concurrency, e.g. Reactor flatMap concurrency, and should not block event-loop threads waiting on permits. A reactive permit must remain held through termination/cancellation according to the actual work lifetime.

## 11. Kafka and tenant/cell isolation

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

## 12. Enterprise data security use case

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

## 13. Monitoring and testing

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

## 14. Decisions, trade-offs and when not to use

| Advantage | Cost |
|---|---|
| Limits cascade and noisy neighbors | Idle capacity can be stranded |
| Preserves critical features | More configuration and monitoring |
| Predictable admission | Some work rejected during overload |
| Separate capacity and SLOs | Additional queues/pools and operational overhead |
| Enables tenant isolation | Cell routing and infrastructure costs |

Choose boundaries based on failure domains and business criticality, not a pool for every method. Prefer hard limits for critical and optional workloads with very different priority; controlled borrowing of spare capacity is possible with a global cap and reserved minimums. A single low-volume service with no materially distinct failure domains may not justify extensive isolation. Do not use queueing as a substitute for overload control. Return 503 for temporary service capacity rejection or 429 for an explicit caller quota/rate policy; communicate retry guidance when appropriate. Optional GET results can fall back to cache or omission, but payment and security writes require accurate state, idempotency and recovery.

## 15. Architect-level interview Q&A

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

## 16. Interview-ready explanation

Bulkhead isolates resource capacity by dependency, workload criticality or tenant. I apply semaphore limits for admission control and dedicated bounded executors when blocking operations require thread isolation. I extend isolation to HTTP/DB connection pools, queues, Kubernetes deployments and cells if required. I size limits from measured latency, throughput, downstream safe capacity and fleet size, combining them with explicit deadlines, circuit breakers and bounded retries. I validate the critical workload SLO during fault-injection and load tests. The goal is to contain the blast radius while avoiding unnecessarily fragmented capacity and operational complexity.

## 17. Key points

- Bulkheads limit resource consumption; circuit breakers evaluate dependency health.
- Semaphore does not allocate threads; a thread-pool bulkhead does.
- Bound queue sizes and waiting times; avoid silent loss.
- Independent workers are not enough if other resources are shared.
- Scale per-instance budgets against fleet-wide downstream limits.
- Use bulkheads with virtual threads and reactive models when downstream concurrency is constrained.
- Separate optional and critical workloads; test under failure.

Code and metrics are instructional examples rather than a compiled/tested production system. All numerical values are illustrative. Diagrams are Mermaid source and need a local Mermaid renderer.

## References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Azure Architecture Center — Bulkhead](https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead)
- [Resilience4j — Bulkhead](https://resilience4j.readme.io/docs/bulkhead)
- [Resilience4j — Spring Boot integration](https://resilience4j.readme.io/docs/getting-started-3)

**Next:** 10. Sidecar Pattern.
