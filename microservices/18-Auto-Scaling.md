# 18. Auto-Scaling Pattern

[Back to index](README.md) | [Previous](17-Vertical-Scaling.md) | [Next](19-Service-Mesh.md)

**Category:** Scaling patterns (3/4) | **Audience:** Principal Architect, Java/Spring Boot

## 1. Definition and motivation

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

## 2. Kubernetes architecture and control loops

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

## 3. HPA internal algorithm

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

## 4. Production HPA configuration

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

## 5. Scaling delays and overload control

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

## 6. Metric selection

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

## 7. Spring Boot, Prometheus and custom metrics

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

## 8. Event-driven scaling with KEDA and Kafka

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

## 9. Queue backlog and recovery deadline

Let B=backlog, lambda=arrival rate per second, mu=processing capacity per worker per second, T=desired backlog drain time. Required workers N=ceil((lambda+B/T)/mu), assuming stable rates, balanced partitions and no new bottlenecks. Example: 120,000 outstanding messages, 6,000 events/sec arrival, 500 events/sec per worker, 60-second recovery target => ceil((6000+120000/60)/500)=16 workers. With 12 workers, capacity exactly matches arrivals and backlog does not shrink. With 16 workers, excess 2000/sec clears the backlog in 60 seconds, ignoring startup and rebalance overhead. Need enough Kafka partitions and DB/HSM capacity. If only 12 partitions, adding workers cannot achieve the 16-worker effective capacity under conventional serial per-partition processing.

## 10. Java worker lifecycle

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

## 11. Node autoscaling, topology and VPA

HPA may request 30 Pods while nodes can host only 15. The remaining Pods can be Pending; the node autoscaler may provision eligible nodes. Quotas, node group limits, required topology, affinity and unavailable instance types may block provisioning. Node launch, image pull and readiness take time. Reserve headroom/pre-scale for high-priority workloads. Design zone-spread and post-failure capacity; PDB only governs certain voluntary evictions, not all failures or Deployment/HPA scale-downs. Use HPA with VPA recommendation-only, VPA memory-only where safe or HPA demand-based metrics with coordinated resource sizing. If VPA doubles CPU requests while usage stays constant, utilization halves; HPA may reduce replicas even though workload has not changed.

## 12. AWS EC2 Auto Scaling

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

## 13. Capacity and cost calculations

A service with tested 500 RPS per replica, 70% target utilization, 2,000 peak RPS and one-instance loss tolerance requires ceil(2000/(500×0.7))+1=7 replicas, provided downstream can sustain the load. Choose minimum replicas from required steady and failure capacity, maximum from downstream budgets and quotas. Example: DB budget 200 connections, 20 reserved, 2 temporary rollout replicas, pool=10 per JVM. Maximum normal replicas=floor((200-20)/10)-2=16; terminating replicas and other consumers need additional accounting. At 20 replicas plus 2 surge, pool capacity=220, above budget. RDS Proxy/PgBouncer may improve connection management but cannot manufacture query processing capacity. Include HSM sessions, Kafka partitions and Redis capacity.

Illustrative cost: fixed 20 replicas ×24h=480 replica-hours/day. Variable workload: 3 replicas ×8h + 8×8h + 20×8h = 248 replica-hours/day. Savings in replica-hours 232/480=48.33%. At hypothetical $0.10 per replica-hour, $48 versus $24.80/day. Actual billing depends on node utilization, cloud commitments, node scale-down and shared costs; not a current price quotation. Autoscaling Pods without releasing underlying nodes may not reduce cloud compute charges.

## 14. Enterprise data-security use case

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

## 15. Monitoring and troubleshooting runbook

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

## 16. Architectural decisions and trade-offs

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

## 17. Interview questions and answers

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

## 18. Principal Architect interview response

I implement auto-scaling as a controlled feedback loop, with workload-specific metrics, minimum warm capacity, maximum downstream resource budgets and explicit scale-in/scale-out policies. In Kubernetes, I distinguish HPA, VPA, event-driven KEDA and node capacity provisioning. For Java workloads I account for JVM startup, cache warm-up, graceful Kafka processing and idempotency. I calculate backlog recovery and post-failure capacity, rather than blindly using CPU. I combine reactive scaling with scheduled or predictive scaling for known traffic peaks, and combine all scaling with bounded concurrency, backpressure and monitoring. I validate business throughput, latency, availability and infrastructure cost through load and failure tests.

## References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Kubernetes Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
- [KEDA ScaledObject specification](https://keda.sh/docs/2.21/reference/scaledobject-spec/)
- [KEDA Apache Kafka scaler](https://keda.sh/docs/2.18/scalers/apache-kafka/)
- [Prometheus Adapter](https://github.com/kubernetes-sigs/prometheus-adapter)
- [AWS target tracking scaling](https://docs.aws.amazon.com/autoscaling/ec2/userguide/as-scaling-target-tracking.html)
- [AWS predictive scaling](https://docs.aws.amazon.com/autoscaling/ec2/userguide/predictive-scaling-policy-overview.html)

All code and manifest fragments are instructional and not integration-tested. Numeric metrics and prices are illustrative. Mermaid source is included for offline rendering with a compatible local editor.
