# 11. Multiple Service Instances per Host Pattern

[Back to index](README.md) | [Previous](10-Sidecar.md) | [Next](12-Service-Instance-per-Host.md)

**Deployment patterns — 1 of 5 | Principal Architect interview preparation**

## 1. Definition and motivation

Run several independently deployed microservice instances on a physical server or VM. Instances may represent different services or replicas of the same service. Sharing the host OS and hardware can improve resource utilization and reduce overhead. The trade-off is shared CPU, memory, network, disk and host failure domains. This is a placement decision; it does not require a shared business model, database or release cycle.

```mermaid
flowchart TD
    subgraph VM[VM - Linux - 16 vCPU and 32 GiB]
        O[Order JVM :8081] --> OS[Shared Linux OS]
        P[Payment JVM :8082] --> OS
        I[Inventory JVM :8083] --> OS
        N[Notification JVM :8084] --> OS
        OS --> HW[CPU - RAM - disk - network]
    end
```

### Worked infrastructure example

| Workload | vCPU requirement | Memory requirement |
|---|---:|---:|
| Order | 2 | 3 GiB |
| Payment | 2 | 4 GiB |
| Inventory | 1 | 2 GiB |
| Notification | 1 | 1 GiB |
| Total | 6 | 10 GiB |

Four dedicated 4-vCPU/8-GiB VMs provision 16 vCPU and 32 GiB; a shared 8-vCPU/16-GiB VM provisions 8 vCPU and 16 GiB. Allocated CPU is 37.5% vs 75%, respectively. Provisioned resources halve in this illustration, not necessarily real cost. OS overhead, burst capacity, HA and different VM pricing must be included. One shared VM is not equivalent in availability to four independent VMs.

## 2. Deployment models

```mermaid
flowchart TD
    subgraph A[Shared JVM]
        T[Tomcat JVM] --> W1[order.war]
        T --> W2[payment.war]
    end
    subgraph B[Separate JVMs on same host]
        L[Linux OS] --> J1[Order JVM]
        L --> J2[Payment JVM]
    end
    subgraph C[Containers on same host]
        R[Container runtime] --> C1[Order container]
        R --> C2[Payment container]
    end
```

| Dimension | Shared JVM | Separate JVMs | Separate containers |
|---|---|---|---|
| Heap/GC isolation | No | Yes | Yes, with one JVM each |
| Dependency isolation | Limited | Separate runtime | Image encapsulates dependencies |
| OS resources | Shared | cgroups possible | cgroups and namespaces |
| Filesystem isolation | Limited | Permissions | Container filesystem, configured mounts |
| Host failure isolation | No | No | No |

Prefer separate JVMs over a shared application server if independent deployment and heap isolation matter. Container-per-service can coexist with physical host sharing; a Kubernetes node commonly runs many Pods. The unit of deployment and physical placement are distinct dimensions.

## 3. Spring Boot implementation

Each executable JAR runs independently. Use explicit port allocation, separate service users/configuration, instance identity and health endpoints. Example Order configuration:

```yaml
spring:
  application:
    name: order-service
  lifecycle:
    timeout-per-shutdown-phase: 30s
server:
  port: ${SERVER_PORT:8081}
  shutdown: graceful
management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus
  endpoint:
    health:
      probes:
        enabled: true
```

Actuator and the relevant metrics registry must be installed; protect management endpoints. Example commands (run separately):

```bash
java -Xms512m -Xmx2g -XX:ActiveProcessorCount=2 -jar order-service.jar --server.port=8081
java -Xms512m -Xmx2g -XX:ActiveProcessorCount=2 -jar payment-service.jar --server.port=8082
java -Xms256m -Xmx1g -XX:ActiveProcessorCount=1 -jar inventory-service.jar --server.port=8083
# Another order instance on the same VM:
java -Xmx2g -jar order-service.jar --server.port=8085
```

`-Xmx` caps heap, not process memory. `ActiveProcessorCount` adjusts JVM ergonomics, not OS CPU enforcement. Multiple processes cannot ordinarily bind the same address/protocol/port simultaneously. `server.port=0` asks the OS for a free port; a discovery mechanism must publish the actual assigned port.

## 4. Production process management and cgroups

Example `/etc/systemd/system/order-service.service`, assuming the user/group and JAR directory already exist on a modern Linux host:

```ini
[Unit]
Description=Order Microservice
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=order-service
Group=order-service
WorkingDirectory=/opt/microservices/order-service
Environment=SERVER_PORT=8081
ExecStart=/usr/bin/java -Xms512m -Xmx2g -XX:ActiveProcessorCount=2 -XX:+ExitOnOutOfMemoryError -jar order-service.jar
Restart=on-failure
RestartSec=5s
MemoryHigh=3G
MemoryMax=4G
CPUQuota=200%
TasksMax=512
NoNewPrivileges=true
PrivateTmp=true
TimeoutStopSec=45s

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now order-service
sudo systemctl status order-service
journalctl -u order-service -f
```

| Setting | Meaning |
|---|---|
| MemoryHigh | Memory pressure/throttling threshold |
| MemoryMax | Hard cgroup memory boundary; OOM possible |
| CPUQuota=200% | CPU time equivalent to two logical CPUs, not exclusive cores |
| CPUWeight | Relative share under contention |
| TasksMax | Limits tasks including OS threads |
| Restart | Eligible process failure recovery, not host recovery |

CPU affinity/cpuset is a different control from CPU quota. Use cgroup budgets for disk I/O where supported, separate users and directory permissions, restricted secrets and network policies/firewall rules. Configure restart budgets and avoid synchronized restart storms. A process supervisor cannot repair a failed machine.

## 5. JVM memory sizing and the noisy-neighbor problem

A 2-GiB heap JVM could consume much more than 2 GiB. Native memory includes metaspace, code cache, platform-thread stacks, direct buffers, GC/JIT structures, JNI and native libraries. Resident memory differs from virtual reservations; cgroup memory may include charged file cache and other processes.

| Illustrative budget | GiB |
|---|---:|
| Maximum heap | 2.00 |
| Metaspace/class metadata | 0.20 |
| Code cache | 0.15 |
| Thread stacks (budget) | 0.25 |
| Direct buffers | 0.40 |
| Other native memory and margin | 0.50 |
| Total planning budget | 3.50 |

These are budget assumptions, not measured allocations. A 4-GiB cgroup limit would leave 0.5 GiB additional margin in this example. Validate peak cgroup memory and process RSS under representative load; NMT tracks HotSpot internal memory, not all third-party native memory. Enable with `-XX:NativeMemoryTracking=summary` and run `jcmd <pid> VM.native_memory summary` as an authorized user. Check `jcmd <pid> GC.heap_info`, `ps`, `free`, `vmstat`, `pidstat`, and cgroup memory/CPU metrics. In Java 21 use explicit limits or validated container-aware ergonomics (`MaxRAMPercentage`); avoid relying on default heap sizing when several unrestricted JVMs each see the same host memory.

```mermaid
flowchart LR
    B[Batch JVM - high CPU and memory] --> S[Shared host resources]
    A[Payment JVM - latency sensitive] --> S
    S --> C[Contention - P99 rises]
    B -. Limit with cgroups .-> L[Bounded batch capacity]
    A -. Reserve headroom .-> P[Critical capacity]
```

A stop-the-world GC in one independent JVM does not directly pause other JVMs; it can nevertheless consume shared CPU and memory bandwidth. Host OOM can kill a process. Cgroup-local OOM limits the affected allocation domain but cannot eliminate all shared resource effects. Different ports do not constitute resource isolation. Use CPU quota/weight, memory budgets, bounded threads/connections, IO limits and workload placement. Dedicated hosts may be justified when latency predictability or security boundaries dominate.

## 6. Capacity planning and placement

For a homogeneous workload, estimate maximum instances per host as the minimum of CPU, memory and other capacity limits. Example host: 16 vCPU, 32 GiB RAM; reserve 4 vCPU and 8 GiB for system overhead and operational headroom. Instance budget: 2 vCPU and 3.5 GiB.

```
CPU bound = floor((16 - 4) / 2) = 6
RAM bound = floor((32 - 8) / 3.5) = 6
Initial capacity = min(6, 6) = 6 instances
```

This is an upper planning estimate under the assumed budgets, not a benchmark. Validate shared disk, network, HSM sessions, connection counts, CPU steal/throttle and latency. For heterogeneous services, placement is multi-dimensional bin packing, accounting for correlated peaks and affinity constraints. Scaling replicas without scaling physical capacity may worsen latency.

### Fleet database connection budget

Six replicas each with a 20-connection pool can open up to 120 connections. If DB has 100 connections available for this application, a static per-instance cap of 16 gives at most 96 (still account for rollout surge and other clients). CPU and RAM availability alone do not imply downstream capacity.

## 7. High availability: replicas vs failure domains

```mermaid
flowchart TD
    LB[Load balancer / discovery]
    subgraph A[Host A]
        O1[Order replica 1]
        P1[Payment replica 1]
        I1[Inventory replica 1]
    end
    subgraph B[Host B]
        O2[Order replica 2]
        P2[Payment replica 2]
        I2[Inventory replica 2]
    end
    LB --> O1
    LB --> O2
    LB --> P1
    LB --> P2
    LB --> I1
    LB --> I2
```

Three Order replicas on one host protect against some process failures, not loss of that host. Spread replicas across hosts and, where required, availability zones. In the diagram Host A failure removes one replica of every service. Ensure surviving capacity can handle failover traffic at target SLO; otherwise redundancy exists but overload still occurs. E.g. three 100-RPS hosts support a 200-RPS workload after loss of one (no headroom); at a 70% utilization target, three hosts tolerate only 140 RPS after one fails. Plan N+1 capacity, health-based routing, rolling maintenance and recovery tests. Anti-affinity/topology spread in Kubernetes or explicit scheduler constraints on VMs help placement. Failure domains include racks, power, storage, zones and shared upstreams. Independent VM hosts can still share a physical hypervisor unless placement guarantees apply.

## 8. Networking, discovery and deployment

```mermaid
flowchart LR
    C[API Gateway] --> D[Service discovery / load balancer]
    D --> O1[Host A :8081]
    D --> O2[Host A :8085]
    D --> O3[Host B :8081]
```

Register logical service name plus unique instance ID and routable host:port; don't register localhost for remote consumers. Eureka/Consul or infrastructure load balancers can discover multiple ports. Inside host, localhost is possible but hardcoding it creates colocation dependency; prefer logical service endpoints. Same port can be reused on different hosts or distinct network namespaces. Firewall internal ports, enforce mTLS where needed, and prevent exposing management endpoints. Independent database credentials are still required: deployment colocation does not change data ownership.

### Rolling deploy sequence

```mermaid
sequenceDiagram
    participant LB as Load balancer
    participant S as Service instance
    participant M as Process manager
    LB->>S: Stop new traffic / mark draining
    S-->>LB: In-flight requests complete
    M->>S: SIGTERM and graceful stop
    M->>S: Start new artifact
    S-->>LB: Ready / healthy
    LB->>S: Resume traffic
```

Use backward-compatible APIs and expand/contract schema changes. Keep versioned immutable artifacts, retain rollback version, account for temporarily overlapping JVMs and capacity, and roll host by host to avoid taking all replicas down simultaneously. Do not route traffic until readiness is verified. Graceful termination needs bounded request and workflow deadlines; database rollback cannot undo externally committed effects.

## 9. Security and illustrative real-world use case

A hypothetical on-premises data-protection platform may deploy REST data protection, tokenization and job-management JVMs on one VM for small customer installations. Each process uses a distinct Linux user, secrets, port, independent heap and cgroup; batch transformation gets lower CPU weight and bounded IO/connection budgets. Critical low-latency online tokenization and key operations may need distinct hosts or dedicated HSM session budgets. Larger installations spread replicas across hosts. Shared OS remains a trust/failure domain; separate JVMs are not a hostile-tenant security boundary. Do not put private key material in command-line flags/logs. Use restricted credential delivery, permissions, certificate identities, audit and cryptographic boundary validation. FIPS compliance is not guaranteed by process separation. This is not a claim about any real product implementation.

## 10. Architectural decision matrix

| Requirement | Preferred action |
|---|---|
| Small/on-prem installation, limited resources | Multiple independently managed JVMs per VM can be reasonable |
| Independent release and runtime dependencies | Separate processes or containers |
| Strict performance or security boundary | Separate VM/host or stronger isolation |
| Dynamic scaling and scheduling | Container orchestration when operationally justified |
| Large batch and latency-sensitive API | Separate resource budgets; separate hosts if SLO requires |
| Host-level availability | Spread same-service replicas across failure domains |
| High utilization | Pack compatible workloads with headroom; measure correlated peaks |

Advantages: reduced host overhead, flexible co-location, potentially lower cost and independent process lifecycle. Disadvantages: noisy neighbors, shared failure domain, manual port/runtime management, patching coordination, security limitations, complicated bin packing and scaling. Compare actual TCO, operational effort and SLOs, not VM count alone.

## 11. Production monitoring and fault injection

| Metric | Purpose |
|---|---|
| Per-process RSS / cgroup memory | Identify host pressure and leaks |
| JVM heap, GC pause, allocation rate | Diagnose Java memory and GC |
| CPU utilization, throttling, steal | Identify CPU contention |
| Host free/available memory and PSI | Detect memory pressure |
| Disk latency/IOPS and network throughput | Find shared I/O bottlenecks |
| Thread count and open descriptors | Detect resource exhaustion |
| DB/HSM connection utilization | Protect downstream capacity |
| Service P95/P99 latency, errors, readiness | Validate user-visible SLO |
| Restart rate and failed host count | Validate stability |
| Replicas by host/zone | Detect poor placement |

Test in staging: saturate batch capacity and observe payment latency, stop one JVM and verify other processes stay healthy, simulate host failure and verify remaining capacity, roll releases under representative traffic. Use node metrics (e.g., node_exporter) plus process/JVM Micrometer metrics and distributed tracing. Set alert thresholds from SLOs and baselines rather than arbitrary percentages.

## 12. Architect-level interview questions

**Q1. Is hosting several services on one VM a monolith?** No. Deployment placement is independent of service boundaries, contracts, data ownership and release autonomy.

**Q2. Can several JVMs use one port?** Generally not the same address/protocol/port in the same namespace. Use separate ports, addresses or namespaces.

**Q3. Does `-Xmx2g` bound process memory?** No. Heap is only one part of process and cgroup memory.

**Q4. What does `ActiveProcessorCount` do?** Changes JVM CPU-count ergonomics; does not enforce CPU quota or reserve cores.

**Q5. Can GC in one JVM pause another?** Not directly; shared CPU/memory contention can degrade other JVMs.

**Q6. Does multiple process deployment provide high availability?** Only against some process faults. Host failure removes all colocated instances.

**Q7. How do you handle noisy neighbors?** cgroup controls, bounded pools, I/O limits, host headroom, placement and dedicated capacity when necessary.

**Q8. Does systemd recover host failure?** No; use external orchestration, health-based routing and redundant hosts.

**Q9. How do you choose instance count?** Use measured resource budgets and multidimensional packing, validated against load, downstream capacities, rollout surge and N+1 failover.

**Q10. Can colocated services use different Java versions?** Yes with distinct JVM paths/runtime installations or containers; manage patches and compatibility separately.

**Q11. How do you maintain discovery?** Register unique instance ID and routable host:port under the logical service name, remove or drain unhealthy endpoints.

**Q12. Is a shared host a security boundary?** No; process/user isolation reduces exposure but shares kernel and host administration. Select stronger boundaries when required.

**Q13. Can microservices share a DB because they share a host?** Physical placement does not change data ownership; avoid unrestricted shared tables and credentials.

**Q14. How does this relate to Kubernetes?** Nodes commonly host multiple Pods, but container-level deployment provides a different isolation and scheduling abstraction.

**Q15. What happens if scaling from 3 to 10 JVMs on same host?** It may improve throughput only until shared resources or downstream limits are reached; measure contention rather than assume linear scaling.

**Q16. How do you roll out without downtime?** Drain one replica, replace versioned artifact, wait for readiness, restore routing and continue while preserving enough surviving capacity.

## 13. Interview summary

Multiple Service Instances per Host is an infrastructure placement pattern that runs independent microservice instances on a common VM or physical server to improve resource utilization. I prefer independent JVMs and supervised execution for VM-based deployments, with cgroup controls and resource-aware placement. I account for heap and native memory, downstream pools, host failure correlation and N+1 capacity. I use service discovery and graceful rolling deployments while preserving domain and data ownership. For stronger security or latency isolation, I consider separate hosts; for automated dynamic scheduling, containers may be a better operational choice. The decision is driven by measured TCO, SLOs and blast radius, not just instance density.

## References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microservices.io — Multiple service instances per host](https://microservices.io/patterns/deployment/multiple-services-per-host.html)
- [systemd resource control](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)
- [Java 21 JVM options](https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html)
- [Java 21 Native Memory Tracking](https://docs.oracle.com/en/java/javase/21/vm/native-memory-tracking.html)
- [Spring Boot Actuator endpoints](https://docs.spring.io/spring-boot/reference/actuator/endpoints.html)

Code/configuration examples are instructional and not integration-tested. Numerical resource allocations are illustrative. Validate host and JVM versions, privileges, process lifecycle, resource accounting, security and operational SLOs before adopting.

Next: 12. Service Instance per Host.
