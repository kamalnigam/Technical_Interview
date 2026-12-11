# 15. Blue-Green Deployment Pattern

[Back to index](README.md) | [Previous](14-Serverless-Deployment.md) | [Next](16-Horizontal-Scaling.md)

**Deployment patterns — 5 of 5 | Principal Architect interview preparation**

## 1. Definition and motivation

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

## 2. Comparison with other deployment strategies

| Strategy | Mechanism | Temporary capacity | Initial exposure | Rollback |
|---|---|---|---|---|
| Recreate | Stop old and start new | Low | All at once | Redeploy old version |
| Rolling | Replace replicas incrementally | Usually limited surge | Gradual | Replace/reconfigure replicas |
| Blue-Green | Prepare parallel version and switch traffic | Can approach double | Potentially all users | Route back if compatible and ready |
| Canary | Expose limited traffic cohort to candidate | Variable | Small cohort | Remove candidate traffic |

Blue-Green isolates deployment preparation; Canary limits initial production exposure. They can be combined using two environments and weighted routing. Replica percentages are not necessarily traffic percentages. Strangler Fig is a longer-term capability migration strategy, not simply a version release.

## 3. Lifecycle and release gates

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

## 4. Java 21 / Spring Boot demo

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

## 5. Manual Kubernetes deployment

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

## 6. Production automation with Argo Rollouts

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

## 7. AWS implementation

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

## 8. Database schema compatibility — the critical issue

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

## 9. Kafka consumers, batch jobs and background ownership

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

## 10. Sessions, caches and long-lived connections

Externalize durable session state or use compatible stateless authentication. Both versions must understand the session serialization and token validation policy. Cache namespaces should be versioned when payloads are incompatible; prewarm Green and plan cold-cache pressure. Keep compatible cache invalidation across versions. HTTP/2 multiplexing and WebSockets can continue on existing Blue connections after route cutover. Apply bounded draining and reconnect policies; do not assume every request switches at the same instant. Monitor active connections and version headers. For payment requests, carry stable operation IDs across retries and reconcile ambiguous outcomes; never automatically replay unknown writes against another version.

## 11. Capacity planning

For 10 production replicas, each requesting 500m CPU and 1 GiB RAM, a fully provisioned Green requires another 5 vCPU and 10 GiB RAM. During overlap the total request is 10 vCPU and 20 GiB RAM, excluding sidecars and headroom. If each replica opens up to 20 DB connections, the combined potential is 400 connections, not 200. A database budget of 300 requires smaller pools or a different capacity plan (15 per replica before any other consumers). A preview with fewer replicas saves cost but must scale to production capacity and become ready before promotion.

For N+1 capacity, if peak workload is 4,000 RPS, measured capacity per replica is 1,000 RPS and post-failure target utilization is 70%, need ceil(4000/700)=6 healthy replicas plus one spare = 7 per active environment. Full overlap of two seven-replica environments requires 14 replicas. Account for zone losses and rollbacks separately. If the standby is scaled to zero, rollback includes startup time.

Hypothetical cost: 10 additional Pods at $0.08/pod-hour retained for 2 hours cost $1.60 extra compute per release. This is not a cloud quotation, and excludes infrastructure minimum billing, storage and dependent services. Compare equal SLOs.

## 12. Monitoring and rollback criteria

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

## 13. Enterprise data security example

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

## 14. Architect decisions and trade-offs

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

## 15. Interview questions and answers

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

## 16. Principal Architect interview answer

Blue-Green is a release strategy that prepares a production-capable candidate alongside the current application and promotes it through a stable routing boundary. I validate the candidate with readiness, contracts, security, performance and business SLOs. I design backward-compatible schema and event changes, explicit background-worker ownership, connection draining, downstream capacity and a measured rollback window. I automate release gates with Argo Rollouts or managed cloud deployment controllers, and combine the strategy with canary exposure where limiting customer impact is important. Routing rollback is not data rollback. I prefer forward recovery when returning to the old version would violate business consistency. I select Blue-Green based on measurable release risk, recovery objectives and total infrastructure cost.

## 17. References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Argo Rollouts BlueGreen](https://argoproj.github.io/argo-rollouts/features/bluegreen/)
- [Argo Rollouts Analysis](https://argoproj.github.io/argo-rollouts/features/analysis/)
- [Kubernetes Services](https://kubernetes.io/docs/concepts/services-networking/service/)
- [Kubernetes EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)
- [Kubernetes Pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/)
- [Amazon ECS ALB resources for blue/green deployments](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/alb-resources-for-blue-green.html)

Code and configuration are instructional and not integration-tested. Diagrams are Mermaid source for offline rendering. Interactive examples are represented as static scenarios and calculations. Next: Pattern 16 — Horizontal Scaling.
