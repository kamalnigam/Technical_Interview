# 17. Vertical Scaling Pattern

[Back to index](README.md) | [Previous](16-Horizontal-Scaling.md) | [Next](18-Auto-Scaling.md)

**Category:** Scaling patterns (2/4) | **Audience:** Principal Architect, Java/Spring Boot

## 1. Definition and motivation

Vertical scaling (scale up) increases CPU, memory, I/O or other resources per logical service instance rather than increasing the number of instances. Scale down reduces those resources. A resize can require replacing or restarting an execution environment. It does not itself add availability or remove downstream bottlenecks.

```mermaid
flowchart LR
    A[Payment instance: 4 vCPU, 8 GiB] -->|Scale up| B[Payment instance: 16 vCPU, 32 GiB]
```

For a batch transformation service with an indivisible operation requiring 12 GiB of memory, ten 4 GiB containers cannot automatically provide that operation with 40 GiB of addressable memory. A larger instance may be appropriate, or redesign the algorithm to stream or partition data. The same reasoning applies to databases and large analytical queries.

| Factor | Vertical | Horizontal |
|---|---|---|
| Mechanism | Larger instance | More instances |
| Memory boundary | Larger address space per process | Separate address spaces |
| State management | Often simpler | Shared or partitioned state |
| Availability | No additional redundancy | Can add redundancy across failure domains |
| Maximum capacity | Machine ceiling | Distributed system and dependency ceilings |
| Disruption | Resize may restart | Add capacity before removing old replicas |

## 2. Identify the resource constraint

| Bottleneck | Possible scaling action | Alternative to investigate |
|---|---|---|
| CPU saturation | More or faster cores | Profile, parallelize, optimize algorithm |
| JVM memory | Larger memory limit and heap | Streaming, fix leaks, bounded cache |
| Disk IOPS | Higher provisioned IOPS | Indexes, query optimization, batching |
| Network | More bandwidth | Compression, reduce unnecessary transfers |
| HSM or database saturation | Scale the actual dependency | Bulkhead, admission control, optimization |

Do not scale all resources indiscriminately. For example, extra CPU may not help if the workload is blocked on disk.

## 3. Java CPU scalability and Amdahl's Law

```java
public long sum(long[] values) {
    long result = 0;
    for (long value : values) result += value;
    return result;
}

public long parallelSum(long[] values) {
    return Arrays.stream(values).parallel().sum();
}
```

Extra cores can improve concurrent request throughput even if each request is serial. A single serial calculation does not automatically become parallel. Parallel streams usually use the common ForkJoinPool; evaluate splitting costs, contention, memory bandwidth and dedicated executors. Amdahl's fixed-workload speedup is `1 / (s + (1-s)/N)`. With 20% serial work and 16 execution units, speedup is about 4x, with a theoretical ceiling of 5x. This is not an exact service-throughput formula.

## 4. JVM sizing and native memory

A VM upgrade from 4 vCPU/8 GiB to 16 vCPU/32 GiB does not change an explicitly configured `-Xmx4g`. Similarly, fixed executor sizes and connection pools remain configured unless changed.

```bash
java -Xms8g -Xmx20g -XX:+UseG1GC \
  -XX:MaxGCPauseMillis=200 \
  -Xlog:gc*:file=gc.log:time,uptime,level,tags \
  -jar transformation-service.jar
```

Alternatively, `-XX:MaxRAMPercentage=60.0` gives a nominal heap estimate of 19.2 GiB when the JVM sees 32 GiB at startup. Actual heap ergonomics and alignment vary. A pause-time target is not a guarantee.

| Memory component | Illustrative budget |
|---|---:|
| Heap | 20 GiB |
| Native and non-heap | 4 GiB |
| OS | 3 GiB |
| Agents | 2 GiB |
| Headroom | 3 GiB |
| Total | 32 GiB |

```mermaid
flowchart TD
    M[32 GiB VM] --> H[20 GiB Java heap]
    M --> N[4 GiB native/non-heap]
    M --> O[3 GiB OS]
    M --> A[2 GiB agents]
    M --> R[3 GiB headroom]
```

Native memory includes thread stacks, metaspace, code cache, GC structures, direct buffers and native libraries. NMT does not account for every third-party allocation. A memory leak is not fixed by adding RAM. Compressed ordinary object pointer behavior can change with large heaps; the common 32 GiB threshold is not universal, since alignment and implementation matter.

```bash
java -Xmx40g -XX:+PrintFlagsFinal -version | grep -E 'UseCompressedOops|ObjectAlignmentInBytes'
java -XshowSettings:system -version
jcmd <pid> GC.heap_info
jcmd <pid> VM.native_memory summary
jcmd <pid> JFR.start name=scale-test duration=60s filename=scale-test.jfr
```

Enable NMT at JVM startup with `-XX:NativeMemoryTracking=summary`. Diagnostic commands require suitable tools and permissions. Protect diagnostic data.

## 5. Garbage collectors and hardware effects

| Collector | Consideration |
|---|---|
| Parallel GC | Throughput-oriented, pauses may be longer |
| G1 | General server workloads, pause-time goals |
| ZGC | Very low pause objectives, concurrent work requires resources |
| Serial | Small heaps, constrained workloads |

Java 21 generational ZGC example:

```bash
java -Xmx20g -XX:+UseZGC -XX:+ZGenerational -jar transformation-service.jar
```

Options vary by Java release. Larger heaps can reduce collection frequency, but live set, allocation rate, GC work, memory bandwidth and CPU affect pauses and throughput. On larger multi-socket systems, NUMA makes access to local memory generally cheaper than remote memory. Inspect `lscpu`, `numactl --hardware` and `numastat -p <pid>` when supported. Benchmark placement, memory access and collector behavior; do not blindly force NUMA policies. vCPUs are not necessarily exclusive physical cores. `-XX:ActiveProcessorCount` changes JVM ergonomics, not OS CPU enforcement.

## 6. Kubernetes manual vertical scaling

Original Pod resources:

```yaml
resources:
  requests:
    cpu: 500m
    memory: 1Gi
  limits:
    cpu: '1'
    memory: 2Gi
```

Resize the Deployment template:

```bash
kubectl set resources deployment/transformation-service -c application \
  --requests=cpu=2,memory=4Gi --limits=cpu=4,memory=8Gi
kubectl rollout status deployment/transformation-service
kubectl get pods -o wide
```

This normally triggers replacement Pods via a new ReplicaSet. It does not change the number of desired replicas. Sufficient node capacity, rollout surge, readiness, topology constraints and downstream headroom are necessary. The JVM may need a compatible heap configuration in the new Pods. A container CPU limit enforces CPU time, not exclusive cores. A memory limit is not Java heap size.

```mermaid
flowchart TD
    A[Deployment template resource change] --> B[New ReplicaSet]
    B --> C[Schedule larger Pod]
    C --> D[Initialize JVM and readiness]
    D --> E[Drain old Pod]
```

## 7. Vertical Pod Autoscaler (VPA)

VPA is an add-on with a CRD, unlike core HPA. It analyzes resource use and recommends resource requests, and depending on policy can update limits. Components: recommender, updater, admission controller. Requires resource metrics, commonly Metrics Server.

```mermaid
flowchart TD
    M[Metrics and OOM history] --> R[VPA recommender]
    R --> S[VPA status recommendations]
    S --> U[Updater]
    S --> A[Admission webhook]
    U -->|Evict or resize depending on mode| P[Workload Pod]
    A -->|Set resources at creation| P
```

Begin with recommendation-only mode:

```yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: transformation-vpa
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: transformation-service
  updatePolicy:
    updateMode: 'Off'
  resourcePolicy:
    containerPolicies:
      - containerName: application
        minAllowed:
          cpu: 500m
          memory: 1Gi
        maxAllowed:
          cpu: '4'
          memory: 8Gi
        controlledResources: [cpu, memory]
        controlledValues: RequestsAndLimits
```

```bash
kubectl apply -f vpa.yaml
kubectl describe vpa transformation-vpa
kubectl get vpa transformation-vpa -o yaml
```

Typical recommendation fields: lowerBound, target, upperBound, uncappedTarget. They are estimates rather than performance guarantees. Modes:

| Mode | Behavior |
|---|---|
| Off | Recommend only |
| Initial | Apply at Pod creation only |
| Recreate | Evict eligible Pods to apply changed sizing on replacement |
| InPlaceOrRecreate | Try in-place resource changes, fall back to recreation |
| InPlace | Version/feature-gated mode, retries/defer without eviction |
| Auto | Deprecated alias for Recreate in current documented VPA |

Verify deployed VPA and Kubernetes versions and feature gates. In-place resizing does not imply that an already-running Java heap maximum or fixed executors dynamically grow. A Pod can remain pending or resize deferred if nodes lack capacity. PDBs help with applicable voluntary evictions, not every disruption. For memory shrink, validate live memory and restart policy.

## 8. HPA and VPA interactions

HPA CPU utilization uses usage divided by CPU request. At 4 replicas with 400m CPU usage each and requests of 500m, utilization is 80%; HPA target 60% gives ceil(4*80/60)=6. If VPA changes the request to 1 CPU with unchanged usage, utilization becomes 40%, giving ceil(4*40/60)=3. The workload has not changed, but the denominator has. Actual HPA applies further control policies.

```mermaid
flowchart LR
    V[VPA changes CPU request] --> D[HPA utilization denominator changes]
    D --> H[HPA changes replica count]
    H --> L[Per-Pod workload changes]
    L --> V
```

Avoid independently controlling the same resource metric without coordinated policies. Options: VPA Off; HPA on request rate/queue depth and VPA on resource requests; HPA CPU and VPA memory only if interactions are understood. HPA changes replicas, VPA changes Pod sizing, node autoscaling changes infrastructure capacity. Fixed JVM maxima can defeat recommendations. Use bounds and observe behavior under real workloads.

## 9. AWS EC2 resize and high availability

Changing an existing compatible EBS-backed EC2 instance type generally requires stopping it first. For a replicated service, replace/resize one instance at a time while retaining adequate capacity, or introduce a new fleet using a revised launch template. Validate CPU architecture, drivers, network and storage compatibility, backup, instance store implications, readiness, and rollback. Do not assume data on instance-store disks survives a stop.

```mermaid
sequenceDiagram
    participant L as Load balancer
    participant O as Old small VM
    participant N as New larger VM
    N->>N: Launch and warm JVM
    N-->>L: Readiness succeeds
    L->>N: Route traffic
    L->>O: Drain traffic
    O->>O: Retire or retain for rollback
```

A single larger host does not create redundancy. Use independent failure domains and plan post-failure capacity.

## 10. PostgreSQL vertical scaling

A single PostgreSQL primary can benefit from increased RAM for caching, additional CPU for concurrent queries and higher storage throughput. But locks, WAL/fsync, hot rows, query plans and serial work can still constrain it.

Example configuration to evaluate for a dedicated 32 GiB DB host:

```conf
shared_buffers = 8GB
work_mem = 16MB
maintenance_work_mem = 512MB
effective_cache_size = 24GB
max_connections = 150
```

These are illustrative starting points, not production recommendations. PostgreSQL shared_buffers around 25% RAM is a common initial choice for a dedicated server; benchmark and leave OS cache. effective_cache_size is a planner estimate, not an allocation. work_mem can be used by multiple sort/hash operations per query and parallel worker; hash operations may use a multiplier. 100 concurrent queries with two 16 MiB operations each could consume roughly 3,200 MiB just for these operations, before other overhead. max_connections is not a throughput target. More connections increase memory and contention. Use pooling when appropriate. Changing some settings requires restart; others reload or are session-level. Inspect `pg_settings.context` and `pending_restart`.

```sql
SELECT name, setting, unit, context, pending_restart
FROM pg_settings
WHERE name IN ('shared_buffers','work_mem','max_connections','effective_cache_size');

SELECT wait_event_type, wait_event, count(*)
FROM pg_stat_activity
WHERE state = 'active'
GROUP BY 1,2;
```

Use EXPLAIN (ANALYZE, BUFFERS) carefully; ANALYZE executes the statement. Use representative test environments for expensive or mutating statements. Read replicas scale eligible reads; sharding can scale write ownership with added complexity. Optimize queries before buying more hardware.

## 11. Capacity planning, throughput and cost

Illustrative benchmark results at the same latency SLO:

| VM | Throughput | Hypothetical hourly cost | Cost per million requests at full measured throughput |
|---|---:|---:|---:|
| 4 vCPU / 8 GiB | 400 RPS | $0.20 | $0.139 |
| 8 vCPU / 16 GiB | 720 RPS | $0.40 | $0.154 |
| 16 vCPU / 32 GiB | 1150 RPS | $0.80 | $0.193 |
| 32 vCPU / 64 GiB | 1500 RPS | $1.60 | $0.296 |

Cost per million = hourly price * 1,000,000 / (RPS * 3600). Prices and throughput are fictional. 4x CPU yields 2.875x throughput in this model; relative scaling efficiency is 71.875%. Compare at equal SLO, actual utilization, availability and total costs, not just VM price.

```mermaid
flowchart TD
    A[Measure latency and saturation] --> B{Identify limiting resource}
    B -->|CPU/RAM per operation| C[Scale up and tune]
    B -->|Independent requests| D[Evaluate scale out]
    B -->|Database or HSM| E[Optimize or scale dependency]
    C --> F[Load test and compare SLO/cost]
    D --> F
    E --> F
```

Example hybrid sizing: peak 2,000 RPS; larger replica measured 720 RPS; target 70%; tolerate one failure. ceil(2000/(720*0.7))+1 = 5 replicas. Smaller 400 RPS replicas need ceil(2000/280)+1 = 9. Compare capacity after modeled host/zone failures, rollout headroom, cost and workload memory boundaries.

## 12. Security platform example

Hypothetical CipherTrust-like BDT workers can be scaled vertically for large in-memory or parallel transformations while online tokenization scales horizontally. Prefer bounded streaming/chunk processing if the file can be decomposed. HSM session and TPS capacity do not increase merely because the Java VM grows. Reserve separate online and batch capacity; maintain key authorization, tenant isolation and audit controls. FIPS 140-3 requirements must be assessed for the validated module and approved configuration. This is not a description of actual proprietary implementation.

```mermaid
flowchart TD
    Q[Batch queue] --> W[Larger BDT worker: 16 CPU / 32 GiB]
    R[Online API] --> P[Multiple online replicas]
    W --> B[Batch HSM bulkhead]
    P --> O[Online HSM bulkhead]
    B --> H[Shared HSM capacity]
    O --> H
```

## 13. Production monitoring and runbook

Monitor CPU saturation, throttling, CPU steal, run queue, RSS, cgroup memory, allocation rate, GC P99, native memory, disk I/O latency, network, DB lock waits, connection wait time, Kafka lag, HSM saturation, P99 business latency, throughput and cost per successful operation.

```bash
lscpu
free -h
vmstat 1
iostat -xz 1
kubectl top pods --containers
kubectl describe pod <pod-name>
kubectl describe vpa transformation-vpa
```

Use Java Flight Recorder and GC logs, Micrometer/Prometheus and database metrics. Establish baseline, select resource change, test under representative load, validate dependency budgets, deploy gradually, compare SLOs, revert if compatible and necessary. Do not mask a memory leak, deadlock or slow dependency by buying larger machines.

## 14. Architect decision matrix

| Scenario | Decision |
|---|---|
| Indivisible operation requires more RAM | Scale up or redesign for streaming |
| Independent REST requests with CPU saturation | Evaluate scale out |
| Shared DB primary CPU/I/O bottleneck | Optimize, then evaluate larger DB host |
| Hot row or serial lock | Remove contention or redesign |
| JVM leak | Fix leak, do not rely on additional memory |
| CPU throttling despite node spare capacity | Review limit and workload sizing |
| VPA recommends larger memory but heap unchanged | Coordinate JVM startup configuration |
| Strict availability | Combine vertical sizing with redundancy |
| Unpredictable workloads | Evaluate hybrid horizontal/vertical autoscaling |

Benefits: simple state management, larger per-instance working set, fewer distributed coordination costs. Drawbacks: machine ceiling, potential resize interruption, larger per-instance blast radius, nonlinear cost/performance and no added redundancy.

## 15. Interview Q&A

1. **What is vertical scaling?** Increase resource capacity per logical instance rather than instance count.
2. **Does adding cores accelerate one serial thread?** Not inherently; concurrent requests or parallel algorithms may benefit.
3. **Can four 4 GiB Pods run one operation requiring 12 GiB?** Not without distributing or redesigning that operation.
4. **Does larger container RAM change explicit Xmx?** No; coordinate JVM configuration.
5. **What is MaxRAMPercentage?** A JVM heap-sizing input based on applicable memory at initialization, not total process memory.
6. **Does a larger heap always mean longer GC pauses?** No; collector, live set, allocation and CPU matter.
7. **What is NUMA?** Memory access cost varies according to CPU/memory locality.
8. **What is VPA?** Kubernetes add-on that recommends and can apply resource sizing.
9. **Does VPA always restart Pods?** No; mode, versions, resize policy and capacity determine behavior.
10. **Does in-place resize increase Java heap maximum?** Not automatically for an already-running JVM with fixed max heap.
11. **Why can HPA and VPA conflict?** VPA modifies request denominators used by utilization-based HPA, affecting replica decisions.
12. **Does vertical scaling guarantee HA?** No; use redundant instances and independent failure domains.
13. **Does a larger PostgreSQL VM eliminate hot row locks?** No; serialized business operations require design changes.
14. **Is work_mem per connection?** Not a fixed per-connection allocation; individual operations and parallel workers can each consume it.
15. **Is effective_cache_size allocated memory?** No, a planner estimate.
16. **When should vertical scaling be preferred?** Large single-operation memory needs, stateful components, or proven resource constraints where simplicity justifies the cost.
17. **How do you compare cost effectiveness?** Measured successful throughput and SLOs under equivalent availability, security and workload requirements.
18. **Can scaling up solve memory leaks?** It delays exhaustion, not the root cause.

## 16. Interview-ready answer

Vertical scaling increases per-instance resources to address measured compute, memory or I/O constraints. I first establish the bottleneck through profiling, load tests and end-to-end SLOs. For Java workloads, I coordinate JVM heap/native memory, GC, processor count and executor sizing; for Kubernetes I begin with VPA recommendations and explicitly assess resize behavior and interaction with HPA. I evaluate database and HSM capacity, hardware ceilings, NUMA, cost per successful request, and post-failure availability. I combine vertical and horizontal scaling where the workload requires both larger execution environments and independent replicas. I never use larger instances as a substitute for correcting architectural contention or memory leaks.

## References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Kubernetes — Vertical Pod Autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/vertical-pod-autoscale/)
- [Oracle — Java 21 command options](https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html)
- [Oracle — G1 tuning](https://docs.oracle.com/en/java/javase/21/gctuning/garbage-first-garbage-collector-tuning.html)
- [PostgreSQL — Resource Consumption](https://www.postgresql.org/docs/current/runtime-config-resource.html)
- [AWS — Change EC2 instance type](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/change-instance-type-of-ebs-backed-instance.html)

Examples are instructional and have not been integration-tested. All benchmark and cost numbers are illustrative. Next: Pattern 18 — Auto-Scaling.
