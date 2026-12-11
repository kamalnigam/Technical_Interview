# 13. Service Instance per Container Pattern

[Back to index](README.md) | [Previous](12-Service-Instance-per-Host.md) | [Next](14-Serverless-Deployment.md)

**Deployment patterns — 3 of 5 | Principal Architect interview preparation**

## 1. Definition and motivation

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

## 2. Compare deployment patterns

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

## 3. Image versus container and image layers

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

## 4. Docker internals: namespaces, cgroups and OCI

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

## 5. Java 21 / Spring Boot implementation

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

### Multi-stage Dockerfile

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

## 6. Networking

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

## 7. JVM container awareness and memory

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

## 8. Kubernetes deployment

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

## 9. Requests, limits and CPU throttling

| Setting | Meaning |
|---|---|
| CPU request 500m | Scheduler accounts for half a CPU; relative CPU weight under contention |
| CPU limit 2 | CPU time quota equivalent to two CPUs; not two exclusive cores |
| Memory request 768Mi | Scheduler capacity accounting and eviction-related behavior |
| Memory limit 1Gi | cgroup memory enforcement; excess can trigger OOM kill |

If an application requires 3 CPU-seconds per second but has a 2 CPU limit, it may be throttled despite spare host CPU. The exact throttling behavior depends on cgroup configuration and workload bursts. Measure throttling counters, P99 latency and CPU pressure. Avoid blindly removing limits or imposing them universally: match workload SLOs and multi-tenant governance.

QoS classes: Guaranteed requires matching CPU and memory requests/limits for every relevant container under conventional per-container resources; Burstable has requests/limits but does not qualify as Guaranteed; BestEffort has neither CPU nor memory requests or limits. QoS influences eviction/OOM handling, but is not an uptime guarantee. The manifest above is Burstable.

## 10. OOMKilled versus JVM OutOfMemoryError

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

## 11. Availability, autoscaling and deployment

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

## 12. Container security and supply chain

Run as non-root, drop unnecessary capabilities, use a read-only root filesystem, mount only required paths and apply seccomp and NetworkPolicies (with an enforcing CNI). Avoid privileged containers and exposing the Docker socket. Disable unnecessary service account token mounts. Use scoped identity, external secrets, approved base images, digest pinning, SBOM, scanning, signing and admission policy. A Kubernetes Secret encoded in base64 is not encryption; configure encryption at rest and RBAC. Never bake secrets into image layers or build arguments. Kernel sharing is a meaningful threat-model boundary; consider sandboxed runtimes or separate VMs/nodes when required.

## 13. Security-platform example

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

## 14. Architect decisions and production monitoring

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

## 15. Architect-level interview Q&A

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

## 16. Interview-ready explanation

Service Instance per Container packages each service instance with its user-space runtime and dependencies into an independently replaceable execution unit. I use OCI images, immutable delivery, resource requests and limits, workload identity and orchestration to improve deployment consistency and infrastructure efficiency. For Java services I validate container awareness, heap and native memory, CPU throttling, startup and graceful shutdown. I design placement across independent failure domains, bound shared downstream resources, and harden the image supply chain. Containers are not dedicated VMs; I choose stronger isolation where the threat model or compliance requirements demand it.

## References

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
