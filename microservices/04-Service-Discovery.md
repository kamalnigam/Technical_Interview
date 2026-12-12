# 04. Service Discovery Pattern

[Back to index](README.md) | [Previous](03-Circuit-Breaker.md) | [Next](05-Event-Sourcing.md)

## 1. Definition and problem

Dynamic service discovery decouples a logical service identity from changing network endpoints. Pods/VMs restart, relocate and scale; hardcoded IPs become stale. Discovery supplies endpoint information; health monitoring and load balancing complement it.

```mermaid
flowchart LR
    O[Order Service] -->|Hardcoded IP| P1[Payment 10.0.1.11]
    O -->|Hardcoded IP| P2[Payment 10.0.1.12]
    O -. Stale IP .-> P3[Terminated Payment 10.0.1.13]
```

## 2. Client-side vs server-side discovery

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

## 3. Java/Spring Boot and Eureka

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

## 4. Eureka internal lifecycle

| Operation | Typical REST endpoint |
|---|---|
| Register | POST /eureka/apps/{app} |
| Heartbeat | PUT /eureka/apps/{app}/{id} |
| Fetch registry | GET /eureka/apps |
| Deregister | DELETE /eureka/apps/{app}/{id} |

Typical default heartbeat 30s, lease expiration 90s, registry fetch 30s; verify against your release. Last heartbeat at 60s: lease is eligible for expiration around 150s in the simple model. Eviction scheduling, self-preservation and cache refresh can delay removal. A process being registered does not guarantee readiness or business health.

Self-preservation suppresses lease eviction when renewals fall too far below expected rate, protecting against mass removal during network partitions while allowing stale entries. Eureka is AP-oriented: availability/cached information may be preferred to immediate registry consistency. During registry outage existing clients can use cache, but new instances may not be discoverable and stale endpoints can persist.

## 5. Kubernetes native discovery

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

## 6. ClusterIP vs headless Service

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

## 7. Discovery vs mesh vs gateway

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

## 8. Architecture decisions, monitoring and troubleshooting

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

## 9. Interview Q&A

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

## References

- [Spring Cloud Netflix](https://docs.spring.io/spring-cloud-netflix/reference/spring-cloud-netflix.html)
- [Spring Cloud LoadBalancer](https://docs.spring.io/spring-cloud-commons/reference/spring-cloud-commons/loadbalancer.html)
- [Kubernetes Services](https://kubernetes.io/docs/concepts/services-networking/service/)
- [Kubernetes DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
