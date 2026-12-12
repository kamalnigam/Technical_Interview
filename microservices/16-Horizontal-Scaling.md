# 16. Horizontal Scaling Pattern

[Back to index](README.md) | [Previous](15-Blue-Green-Deployment.md) | [Next](17-Vertical-Scaling.md)

**Category:** Scaling patterns (1/4) | **Audience:** Principal Architect, Java/Spring Boot

## 1. Definition and motivation

Horizontal scaling (scale-out) increases capacity by adding independently executing instances. Vertical scaling increases resources of an instance. A replica can improve throughput only if work reaches it and the downstream system supports the added load. Redundancy improves availability only when failure domains and post-failure capacity are addressed. A festival sale might increase product reads from 1,000 to 10,000 RPS, orders from 200 to 2,000 RPS and payments from 150 to 1,500 RPS; independently scale each capability based on measured demand, not identical replica counts.

```mermaid
flowchart TD
    C[Clients] --> LB[Load balancer]
    LB --> A[Order replica 1]
    LB --> B[Order replica 2]
    LB --> D[Order replica 3]
    A --> DB[(Order DB)]
    B --> DB
    D --> DB
```

| Factor | Horizontal | Vertical |
|---|---|---|
| Mechanism | More instances | Larger instance |
| Application state | Externalize or partition | May remain local |
| Availability | Independent replicas can help | No extra redundancy by itself |
| Constraints | Coordination, shared dependencies, networking | Single machine ceiling |
| Cost | Measure equivalent SLO and capacity | Measure equivalent SLO and capacity |

## 2. Scale Cube

X-axis = clones behind load balancing; Y-axis = functional decomposition; Z-axis = partition by entity/tenant or data subset. Combine all three when justified. Replication is different from partitioning: replicas hold or serve the same logical workload; shards own distinct subsets.

```mermaid
flowchart TD
    G[Gateway] --> O[Order Service]
    G --> P[Payment Service]
    O --> O1[Order replica 1]
    O --> O2[Order replica 2]
    O1 --> R[Shard router]
    O2 --> R
    R --> S1[(Tenant shard A)]
    R --> S2[(Tenant shard B)]
```

## 3. Stateless application design

A ConcurrentHashMap is thread-safe within one JVM, not shared between replicas. If a POST writes a shopping cart on Pod 1 and a GET reaches Pod 2, the cart can appear empty. Externalize authoritative state. Local caches are fine when correctness does not depend on their persistence or cross-pod coherence. Stateful systems such as Kafka and PostgreSQL can also scale by replication or partitioning, but require explicit ownership and recovery design.

```mermaid
flowchart LR
    C[Client] --> L[Load balancer]
    L --> A[Order Pod 1]
    L --> B[Order Pod 2]
    A --> R[(Redis cart store)]
    B --> R
```

```java
@Service
public class CartService {
    private final StringRedisTemplate redis;
    public CartService(StringRedisTemplate redis) { this.redis = redis; }
    public void addItem(String customerId, String productId) {
        redis.opsForList().rightPush("cart:" + customerId, productId);
    }
    public List<String> getItems(String customerId) {
        return redis.opsForList().range("cart:" + customerId, 0, -1);
    }
}
```

Authenticate and authorize customer IDs; ensure Redis durability, retention and retry idempotency match business needs. Sticky sessions can be a transitional measure but create imbalance and do not provide durable recovery. HTTP keep-alive, gRPC and HTTP/2 can cause connection-level imbalance. Use L7 request-level routing where necessary. Round robin fits similar backends; weighted routing fits differing capacity; least requests helps variable service times; consistent hashing supports locality but can cause skew.

## 4. Capacity planning

Assume load tests demonstrate 500 RPS per replica at the SLO boundary; use a target operating fraction of 70%, so 350 RPS per replica. For 2,000 peak RPS, ceil(2000/350)=6 healthy replicas. To tolerate one replica loss, provision 7. For a zone failure, count all replicas in that zone. Example: three zones with three replicas each, one zone loss leaves six replicas, supporting 2,100 RPS at target. Validate placement, dependencies and traffic distribution.

Formula: N = ceil(peak RPS / (measured capacity * target utilization)) + tolerated replica losses. Use measurements at the required p99 and error rate, not CPU core counts alone.

| Replicas | Ideal capacity at 350 RPS each | With database ceiling 1,800 RPS |
|---:|---:|---:|
| 1 | 350 | 350 |
| 3 | 1,050 | 1,050 |
| 6 | 2,100 | 1,800 |
| 10 | 3,500 | 1,800 |

## 5. Kubernetes: manual scaling and HPA

Assume a deployment and Service exist, image is available, and readiness probes work. Set replicas manually only when no autoscaler owns that field, or change its configuration instead.

```bash
kubectl scale deployment/order-service --replicas=6
kubectl get pods -l app=order-service -o wide
kubectl get endpointslices -l kubernetes.io/service-name=order-service
```

Example HPA (resource metrics require Metrics Server or equivalent):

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
  maxReplicas: 12
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 60
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
```

For a 500m CPU request and average usage 450m, utilization is 90%. With four replicas, basic HPA recommendation ceil(4 * 90 / 60) = 6. Actual controller behavior also accounts for tolerance, missing metrics, readiness, policies and bounds. CPU percentage is relative to requests, not CPU limits. Sidecar CPU can influence pod metrics; consider ContainerResource metrics where appropriate.

```mermaid
flowchart LR
    M[Metrics API] --> H[HPA controller]
    H --> D[Deployment scale subresource]
    D --> R[ReplicaSet controller]
    R --> S[Scheduler and Pods]
    S --> M
```

HPA scales Pods, not worker nodes. If nodes lack requested resources, Pods can remain Pending until node provisioning or another scheduling change. Node autoscalers such as Cluster Autoscaler or Karpenter (where supported) address node capacity. Startup/JIT warmup and metric delays mean scaling is not instantaneous. Use minimum headroom, scheduled capacity for known peaks, graceful draining and load shedding. PDBs restrict certain voluntary evictions, not all disruptions or HPA scale-down. Use topology spread constraints and test recovery capacity.

## 6. Throughput vs latency and the scaling ceiling

Amdahl's Law for a fixed workload: S(N)=1/(s+(1-s)/N). If 10% of work is serial, speedup at 10 workers is 5.26x, at 100 workers 9.17x, theoretical maximum 10x. This models fixed-workload parallel speedup, not an exact throughput formula for independent requests. Shared DB locks, coordination, network and contention can limit or reverse scaling gains. Little's Law L=lambda*W: 2,000 RPS at mean 100ms means ~200 average in-flight requests. At 1s, ~2,000. Bound concurrent calls, queues and retries.

```mermaid
flowchart LR
    U[Incoming workload] --> A[Many app replicas]
    A --> B[Shared DB / HSM bottleneck]
    B --> C[Limited throughput]
```

## 7. Database scaling and connection budget

20 Pods with HikariCP maximum 15 connections = 300 potential connections; DB budget is 200, so oversubscribed by 100. For 20 Pods plus two rollout surge Pods, floor(200/22)=9 connections each before reserve for other users or terminating replicas. Configure max pool and connection timeout; do not assume pool size is actual usage. Monitor active, pending and acquisition latency. If CPU or lock contention is the problem, a proxy or larger pool will not resolve it.

```yaml
spring:
  datasource:
    hikari:
      maximum-pool-size: 8
      connection-timeout: 1000
```

Read replicas improve read capacity but can lag; route read-after-write to primary or use explicit consistency controls. Caching absorbs repeated reads, CQRS can separate read/write load, and sharding partitions write ownership; beware hot keys, resharding and cross-shard transactions. Optimize queries/indexes before adding nodes. Avoid using stale reads to authorize sensitive operations.

```mermaid
flowchart TD
    W[Write requests] --> P[(Primary DB)]
    R[Read requests] --> C[Cache or read routing]
    C --> R1[(Read replica 1)]
    C --> R2[(Read replica 2)]
    P -. Replication .-> R1
    P -. Replication .-> R2
```

## 8. Kafka consumer scaling

For conventional consumer groups, one partition is assigned to at most one consumer in the group at a time. With 12 partitions and one consumer per Pod, 6 Pods may handle two partitions each, 12 Pods one each, 20 Pods leave at least 8 consumers idle. This is not a claim about Kafka share groups. Spring listener concurrency multiplies consumers per Pod. Rebalancing may disrupt progress; ensure graceful shutdown, offset handling and idempotency. A hot partition cannot be fixed solely by adding consumers. Use well-distributed business keys, maintain order where needed; increasing partitions can change key-to-partition mapping and affect ordering across the transition. Broker scaling and partition reassignment are separate from consumer scaling.

```mermaid
flowchart TD
    T[Topic - 4 partitions] --> P0[P0]
    T --> P1[P1]
    T --> P2[P2]
    T --> P3[P3]
    P0 --> C1[Consumer 1]
    P1 --> C1
    P2 --> C2[Consumer 2]
    P3 --> C2
```

Lag example: arrival 6,000 events/s, per-consumer capacity 500/s, 12 partitions. 12 consumers match arrivals but cannot drain a backlog. A 120,000-event backlog with 8,000/s aggregate capacity drains in 60 seconds at steady input. This requires enough partitions/parallelism and downstream capacity. KEDA can scale using lag metrics; configure authentication and target lag, not only CPU. A full example is provided here (KEDA installed, Deployment exists, TLS/SASL configured through TriggerAuthentication where required):

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: order-worker
spec:
  scaleTargetRef:
    name: order-worker
  minReplicaCount: 2
  maxReplicaCount: 12
  triggers:
    - type: kafka
      metadata:
        bootstrapServers: kafka:9092
        consumerGroup: order-processing
        topic: orders
        lagThreshold: "1000"
```

Example assumes trusted lab networking; configure authentication and TLS in production. Avoid competing HPA controllers on the same deployment. By default Kafka KEDA scaler considers partition count when calculating useful replicas.

## 9. Correctness: local synchronization is not distributed synchronization

Two Pods can simultaneously process the last inventory item. A synchronized Java method only serializes threads in its own JVM. Use atomic conditional SQL or optimistic locking for the authoritative entity, with idempotency and transaction boundaries. Example:

```sql
UPDATE inventory
SET available = available - :quantity
WHERE product_id = :product_id
  AND available >= :quantity;
```

```java
@Transactional
public void reserve(UUID productId, int quantity) {
    if (quantity <= 0) throw new IllegalArgumentException("quantity");
    int updated = jdbcTemplate.update("""
        UPDATE inventory SET available = available - ?
        WHERE product_id = ? AND available >= ?
        """, quantity, productId, quantity);
    if (updated != 1) throw new InsufficientInventoryException();
}
```

For retried operations, atomically claim a unique business operation ID in the same transaction before decrementing inventory. For cross-service consistency use Saga/outbox; external effects require provider idempotency and reconciliation. Use distributed leases/fencing only when necessary for work ownership, not instead of DB invariants. A lease holder may resume after its lease expires; fencing must be enforced by the resource.

```mermaid
sequenceDiagram
    participant A as Pod A
    participant B as Pod B
    participant D as Inventory DB
    A->>D: Conditional reserve one item
    B->>D: Conditional reserve one item
    D-->>A: Updated 1 row
    D-->>B: Updated 0 rows
    Note over A,B: Exactly one decrement succeeds when stock was 1
```

## 10. Data security platform case study

Hypothetical tokenization/BDT platform, not actual CipherTrust implementation. Online tokenization scales based on measured throughput and p99; BDT workers on queue lag and completion SLO. Maintain unique workload identities, protected token mappings and separate HSM session budgets. Example 120 HSM sessions: reserve 80 online and 40 batch; at 10 online replicas, maximum 8 online sessions each before rollout headroom. More replicas cannot increase fixed HSM throughput. Use bulkheads and admission limits. No fallback should bypass authorization, key revocation, tenant isolation or cryptographic policy. FIPS validation remains separate.

```mermaid
flowchart TD
    A[Online API] --> O[Online replicas]
    Q[Batch queue] --> B[Batch workers]
    O --> H1[Online HSM budget]
    B --> H2[Batch HSM budget]
    H1 --> H[HSM backend]
    H2 --> H
```

## 11. Monitoring and decision framework

Measure throughput, p95/p99, error rate, CPU throttling, GC pause, memory, ready vs desired replicas, pending Pods, HPA status, per-replica load skew, connection pool acquisition time, DB CPU/locks/replication lag, Kafka per-partition lag and HSM capacity. If adding Pods doesn't improve throughput, find the bottleneck before further scaling. Use load tests for cold starts, downstream outage, bursts and zone failure. Guard max replicas with downstream budgets, not just cluster CPU. Avoid retry storms; bounded queues and safe load shedding matter. Plan scale-in with request draining, consumer offsets and durable job state.

| Situation | Decision |
|---|---|
| Stateless HTTP service, CPU saturation | Scale out if downstream supports it |
| DB lock contention, app CPU low | Fix transaction/query contention first |
| Single hot Kafka partition | Revisit key/partition design |
| Memory per operation too large | Evaluate vertical scaling or change algorithm |
| Known sales event | Pre-scale based on demand and startup time |
| Critical security dependency | Bound admission; do not bypass validation |

Advantages: independent scaling, efficient elasticity, redundancy, rolling releases. Drawbacks: coordination, replicated caches and pools, network overhead, state complexity, balancing skew, shared resource bottlenecks and operational complexity.

## 12. Interview Q&A

1. **Horizontal vs vertical?** Add instances vs increase resources per instance.
2. **Does doubling instances double throughput?** Only if work distributes effectively and bottlenecks do not limit scaling.
3. **Must all services be stateless?** No; stateless compute is easier to replicate, stateful services need explicit partitioning/replication and recovery.
4. **Does synchronized prevent concurrent updates across Pods?** No, use authoritative atomic operations and idempotency.
5. **How does HPA calculate replicas?** Basic ceil(current replicas * observed metric / target metric), adjusted for readiness, missing metrics, policies and bounds.
6. **Is CPU utilization based on limit?** For utilization target, it is relative to CPU requests.
7. **HPA vs node autoscaler?** HPA changes workload replica count; node autoscaler manages infrastructure capacity.
8. **How many consumers for 12 partitions?** At most 12 actively assigned consumers in a conventional group, assuming one topic with 12 partitions.
9. **Why scale by lag?** CPU may be low during I/O waits even as message backlog grows; lag and processing SLO reflect demand.
10. **Can more Pods overload PostgreSQL?** Yes, each can create its own pool; cap total potential connections, including rollout capacity.
11. **Read replicas vs sharding?** Replication copies data for reads/redundancy, sharding splits ownership and can distribute writes.
12. **How do you handle hot keys?** Analyze workload distribution; partition where business ordering permits, cache safe reads, isolate heavy tenants.
13. **How do you design HA?** Spread replicas across failure domains and calculate capacity after modeled failures.
14. **Why might P99 increase after scaling?** Contention, connection churn, cold caches, retries, GC, rebalances or saturation of shared dependencies.
15. **Can a PodDisruptionBudget guarantee no outage?** No, it only covers applicable voluntary disruptions, not all failures or scale-down.
16. **How do you protect a fixed HSM capacity?** Partition session/throughput budgets, cap fleet concurrency, queue batch workloads and reject excess safely.
17. **What is Amdahl's Law?** A serial fraction limits fixed-workload parallel speedup; do not mistake it for a universal service throughput equation.
18. **How to prevent overselling inventory?** Conditional DB updates or version checks plus transactional idempotency.

## 13. Interview-ready answer

Horizontal scaling adds independently executable replicas, with load balancing, externalized authoritative state and explicit coordination of shared resources. I measure throughput at the business SLO, plan for peak demand and failed replicas, and bound scaling according to database, Kafka and HSM capacity. I design autoscaling signals and placement, but also validate invariants, idempotency, backpressure and graceful scale-in. Scaling application replicas is only useful if end-to-end throughput improves without violating consistency or security.

## References

- [Original GeeksforGeeks article](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Kubernetes Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
- [Scale Cube](https://microservices.io/articles/scalecube.html)
- [Kafka documentation](https://kafka.apache.org/documentation/)
- [KEDA Kafka scaler](https://keda.sh/docs/2.18/scalers/apache-kafka/)

All examples are illustrative, not tested deployable projects. Mermaid source is local and requires an offline-capable renderer. Next: Vertical Scaling (17/19).
