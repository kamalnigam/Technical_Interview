# 19. Service Mesh Pattern

[Back to index](README.md) | [Previous](18-Auto-Scaling.md)

**Principal Architect study guide | Scaling patterns 4/4 | Final chapter**

## 1. Definition and motivation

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

## 2. Control plane and data plane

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

## 3. Request path and transparent interception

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

## 4. Practical three-service lab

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

## 5. Mutual TLS and workload identity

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

## 6. Authorization and end-user identity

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

## 7. VirtualService and DestinationRule: 90/10 canary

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

## 8. Circuit breaking, outlier detection, retries and bulkheads

Envoy connection-pool circuit breaking limits concurrent upstream resources (connections, outstanding requests, pending requests, retries). Outlier detection observes failures and temporarily ejects unhealthy endpoints from the caller proxy's load balancing set. These mechanisms are not identical to a Resilience4j circuit breaker with CLOSED/OPEN/HALF_OPEN states, sliding windows and business-specific fallback. Ejection is proxy-local and can be affected by minimum healthy capacity and policy. It does not restart Pods.

For the illustrative DestinationRule, 20 caller proxies each with a 100 outstanding-request limit could permit up to roughly 2,000 outstanding requests across those proxies, depending on clusters, priorities and endpoint configuration. This is not a global concurrency limit. Protect databases and HSMs using fleet-wide budgets and authoritative admission control.

If application retry allows three total attempts and each mesh request allows three total upstream attempts, one operation can produce up to nine upstream attempts (before other layers). Configure a single retry owner per call path, bounded total deadlines and retry budgets; use jittered backoff where appropriate. Never retry a non-idempotent operation blindly. A lost payment response does not prove that the payment failed. Use stable idempotency keys and reconciliation. Fail closed when security decisions cannot be safely evaluated.

## 9. Sidecar versus ambient mesh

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

## 10. Observability and troubleshooting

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

## 11. Capacity and failure planning

100 sidecars requesting 100m CPU and 128 MiB each consume 10 requested CPU cores and 12.5 GiB requested memory. At 500 Pods the corresponding requests are 50 cores and 62.5 GiB. These are planning assumptions, not benchmarks. Measure proxy overhead, encryption cost and P99 at realistic load and connection reuse. For an application requesting 500m and using 250m, plus a proxy requesting 200m and using 190m, combined CPU utilization is 440/700 = 62.86%, masking a proxy at 95% of request. Consider HPA ContainerResource metrics for application CPU plus separate proxy saturation alarms; size both components. Ambient shared proxies still consume resources and need capacity planning.

Control plane outage: verify config age, new Pod initialization and certificate renewals; keep Istiod redundant. Sidecar crash: Pod networking can be disrupted, so use health monitoring and controlled rollouts. Shared waypoint failure: affects enrolled destinations; spread replicas and test failure. CA outage: new issuance/rotation may fail. NetworkPolicy and egress controls remain important: ServiceEntry and registry-only mode alone are not a complete egress security boundary. For stringent isolation evaluate dedicated nodes or VMs; do not assume shared-kernel containers or transport mTLS meet FIPS 140-3 requirements.

## 12. Enterprise data security use case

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

## 13. Principal Architect decisions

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

## 14. Interview questions and answers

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

## 15. Architect interview pitch

A service mesh provides a programmable communication layer decoupled from business logic. I use workload identity, strict peer authentication, explicit authorization and version-aware routing to establish consistent networking across polyglot services. I distinguish proxy-level resilience from domain consistency, bound retry amplification, and size proxies and shared dependencies. I evaluate sidecar versus ambient using L4/L7 requirements, operational complexity, security boundaries, failure domains and measured latency. I adopt it only when the value is justified by business SLOs and platform needs.

## 16. References and limitations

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
