# 01. API Gateway Pattern

[Back to index](README.md) | [Next](02-Database-Per-Service.md)

## 1. Definition and problem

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

## 2. Internal request pipeline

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

## 3. Spring Cloud Gateway with Java and Spring Boot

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

## 4. Rate limiting and high availability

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

## 5. API Gateway vs load balancer vs ingress vs service mesh

| Component | Main responsibility | Typical layer |
|---|---|---|
| Load balancer | Distribute network connections or requests | L4/L7 |
| Kubernetes Ingress | Declare HTTP routing from outside the cluster | L7, controller-dependent |
| API Gateway | Manage external API contracts, auth, routing, quotas | L7 |
| Service mesh | Internal service communication, identity, mTLS and telemetry | L4/L7 |
| Service discovery | Locate service endpoints | Control plane/DNS |

North-south traffic enters/leaves a system; east-west traffic flows between internal services. A gateway is primarily an external API boundary. Forcing all internal traffic through it creates unnecessary hops and potential bottlenecks. Some products combine ingress, gateway and proxy responsibilities; compare functions, not merely product names.

## 6. Enterprise data-security example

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

## 7. Trade-offs and architectural decisions

| Advantages | Disadvantages |
|---|---|
| Stable external endpoint | Extra processing and possible latency |
| Central security and traffic policy | Critical availability dependency |
| Hide internal topology | Configuration and operational complexity |
| Uniform observability | Risk of accumulating business logic |
| API version routing and aggregation | Incorrect policy can affect many APIs |

Prefer a thin gateway: business orchestration belongs in the domain or application layer. Use a Backend for Frontend when clients genuinely require distinct aggregation/representation; avoid pushing complex aggregation into gateway filters. Evaluate managed gateways, Spring Cloud Gateway, Kong, NGINX, Envoy or APISIX based on protocols, security, latency, operational ownership and cost.

Monitor request throughput, P95/P99 latency, 4xx/5xx, rate-limit rejection rate, upstream timeouts, active connections, connection pools, CPU and memory, route health, and correlation across gateway/downstream traces. Test upstream outage, malformed tokens, quota-store outage and rolling deployments.

## 8. Architect-level interview questions

**Q1. Is an API Gateway a single point of failure?** A single logical entry point can be deployed as highly available stateless replicas with redundant infrastructure. Availability must be engineered.

**Q2. Can a gateway replace authentication and authorization at microservices?** No. It can authenticate and apply coarse-grained policy; resource-owning services must enforce fine-grained authorization and verify trusted identity.

**Q3. Is an API Gateway the same as a load balancer?** No. Load balancing distributes traffic; a gateway additionally handles external API concerns. A product may perform both.

**Q4. Should services communicate through the gateway?** Generally not for ordinary internal calls. Use discovery and appropriate east-west security/traffic management.

**Q5. How do you enforce a global quota across gateway replicas?** Use a shared atomic rate-limit mechanism or a distributed quota policy; local quotas alone are insufficient. Evaluate failure handling and latency.

**Q6. Should business logic be implemented in gateway filters?** No. Keep domain invariants and distributed workflows in appropriate domain services/orchestrators.

**Interview answer:** I use an API Gateway as a stable external API and security boundary. I keep domain logic out of it, validate downstream authorization, and design for redundancy, bounded resource usage, telemetry, versioning and measurable latency. I distinguish north-south API management from east-west service communication.

## References

- [GeeksforGeeks: Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Spring Cloud Gateway documentation](https://docs.spring.io/spring-cloud-gateway/reference/)
- [Spring Security OAuth2 Resource Server](https://docs.spring.io/spring-security/reference/reactive/oauth2/resource-server/jwt.html)
