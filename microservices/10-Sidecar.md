# 10. Sidecar Pattern

[Back to index](README.md) | [Previous](09-Bulkhead.md) | [Next](11-Multiple-Service-Instances-per-Host.md)

## 1. Definition and problem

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

## 2. Kubernetes network and storage semantics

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

## 3. Traditional vs native Kubernetes sidecar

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

## 4. Practical example: Java logging sidecar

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

## 5. Network proxy: explicit local proxy vs transparent mesh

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

## 6. Telemetry sidecar using OpenTelemetry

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

## 7. Scaling and capacity planning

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

## 8. Failure handling and security

| Sidecar failure | Expected action |
|---|---|
| Mandatory traffic proxy crashes | Pod can lose network connectivity; fail closed where required, restart proxy, remove Pod from ready endpoints if health checks detect failure |
| Telemetry sidecar crashes | Keep business traffic operational if possible; bound buffers and signal telemetry loss |
| Certificate agent unavailable | Existing valid credentials may work until expiration, depending on policy; alert and recover before expiry |
| Sidecar memory limit exceeded | Container may be OOM-killed and restarted; tune limits and investigate |
| Control plane unavailable | Existing proxy configuration may continue temporarily; updates, discovery freshness and certificate renewal may be affected |

Use minimal privileges, non-root users, read-only filesystems where practical, explicitly scoped shared volumes, signed/pinned images and restricted admin interfaces. Containers sharing a Pod are not a strong security boundary against each other. Default Kubernetes NetworkPolicy selects Pods rather than individual containers. Avoid handing private keys to unrelated containers. Mesh mTLS is not a substitute for application-level TLS where the security boundary requires it.

Retry duplication: three total attempts in the application and three in a proxy can produce up to nine downstream attempts. Define a single retry owner, bounded deadlines, and idempotency for mutations. Never retry payment or cryptographic mutations blindly. Mesh proxy retries and application circuit breakers/bulkheads must be coordinated.

## 9. Sidecar vs Ambassador vs Adapter vs Service Mesh

| Pattern | Primary responsibility |
|---|---|
| Sidecar | Colocate auxiliary functionality |
| Ambassador | Act as a proxy for remote communication on behalf of the application |
| Adapter | Translate or normalize incompatible interfaces or representations |
| Service mesh | Govern communication across a fleet with a data plane and control plane |
| API Gateway | Provide controlled entry for clients |
| DaemonSet | Run a workload on selected nodes, rather than one per application Pod |

An ambassador or adapter may be deployed as a sidecar. A sidecar does not necessarily participate in a mesh. Istio ambient mode instead uses per-node ztunnel for L4 and optional waypoint proxies for L7, reducing per-Pod proxy overhead while changing failure and policy boundaries. Select after evaluating required features and isolation.

## 10. Security platform case study (hypothetical)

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

## 11. Production decisions and observability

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

## 12. Advantages and disadvantages

| Advantages | Disadvantages |
|---|---|
| Language-agnostic infrastructure capabilities | Per-instance resource overhead |
| Separation of domain and infrastructure logic | Additional local process and network failure modes |
| Local communication | Co-scaling may waste resources |
| Consistent policy and telemetry | Complex lifecycle and debugging |
| Independent process isolation | Shared Pod trust boundary |
| Reusable platform components | Updates often require Pod rollout |

## 13. Principal Architect interview Q&A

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

## 14. Interview summary

The Sidecar Pattern colocates reusable infrastructure functionality with an application instance while separating business logic and support processes. I use it for local proxies, credential delivery and telemetry when per-instance deployment provides real value. In Kubernetes I distinguish traditional and native sidecars, define startup/readiness/shutdown semantics, and account for per-replica resource overhead. I evaluate security boundaries, failure behavior, duplicated retries, observable SLOs and alternative topologies such as node agents, shared gateways or ambient mesh. A sidecar is an architectural trade-off, not a mandatory container for every service.

## References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microsoft — Sidecar Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sidecar)
- [Kubernetes — Sidecar Containers](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/)
- [Kubernetes — HPA](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)
- [Istio — Architecture](https://istio.io/latest/docs/ops/deployment/architecture/)
- [Istio — Data Plane Modes](https://istio.io/latest/docs/overview/dataplane-modes/)
- [Istio — PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/)
- [OpenTelemetry — Agent Deployment](https://opentelemetry.io/docs/collector/deploy/agent/)

All code/configuration is illustrative and not integration-tested. Images and gateway addresses are examples. Validate compatible versions, security settings, credentials, readiness and operational behavior before production use.
