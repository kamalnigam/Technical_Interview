# 03. Circuit Breaker Pattern

[Back to index](README.md) | [Previous](02-Database-Per-Service.md) | [Next](04-Service-Discovery.md)

## 1. Problem and definition

Circuit Breaker prevents repeated calls to a failing or slow dependency. It detects degradation, temporarily rejects calls and permits controlled recovery. Its purpose is to limit cascading failures, not prevent every failure.

```mermaid
flowchart LR
    C[Client: 100 RPS] --> O[Order Service: 200 workers]
    O --> P[Payment Service: unresponsive]
    P -. 30 second timeouts .-> O
    O --> F[Thread pool exhaustion]
```

Worked example using Little's Law (offered concurrency = arrival rate × duration): 100 RPS × 0.05 s = 5 normal concurrent requests; 100 × 30 = 3,000 offered concurrent requests during outage. With 200 blocking workers and no completions, the pool can initially fill in 200/100 = 2 seconds. A breaker cannot necessarily protect against that first burst: configure short timeouts and concurrency limits too.

## 2. State machine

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

## 3. Internal implementation: Resilience4j

Count-based window stores outcomes of the last N calls. Time-based window aggregates calls into one-second buckets covering the last N seconds. Both use subtract-on-evict and pre-aggregated metrics, providing O(1) snapshot retrieval and O(N) storage. State transitions use AtomicReference and sliding-window updates are synchronized. The actual remote invocation occurs outside the synchronized section.

| Metric | Calculation | Example |
|---|---|---|
| Failure rate | Failed / recorded calls × 100 | 5/10 = 50% |
| Slow-call rate | Slow / recorded calls × 100 | 15/20 = 75% |

A service returning HTTP 200 for every call can still open the circuit if enough calls are slow. E.g. 15 of 20 calls exceed one second and slow threshold is 70%; 75% triggers open even if failure rate is only 10%.

The sliding window is not a concurrency limit. With a window of 20, 200 concurrent invocations can be permitted while CLOSED.

## 4. Spring Boot and Resilience4j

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

## 5. Complementary resilience patterns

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

## 6. Kubernetes, mesh and application-level resilience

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

## 7. Data-security example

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

## 8. Decisions and production monitoring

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

## 9. Interview Q&A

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

## References

- [Resilience4j Circuit Breaker](https://resilience4j.readme.io/docs/circuitbreaker)
- [Spring Boot integration](https://resilience4j.readme.io/docs/getting-started-3)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
