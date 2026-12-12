# 12. Service Instance per Host Pattern

[Back to index](README.md) | [Previous](11-Multiple-Service-Instances-per-Host.md) | [Next](13-Service-Instance-per-Container.md)

**Deployment patterns — 2 of 5 | Principal Architect interview preparation**

## 1. Definition and motivation

Deploy one independently running business service instance per host environment. A host can be a physical server or VM; the container refinement is covered separately in Chapter 13. Three replicas of Order Service require three host environments, not one host dedicated to all Order replicas. OS, monitoring and management agents may still run alongside the application. This is a placement decision rather than a business decomposition or database ownership rule.

```mermaid
flowchart TD
    LB[Load balancer] --> O1[Host A - Order instance 1]
    LB --> O2[Host B - Order instance 2]
    LB --> O3[Host C - Order instance 3]
    O1 --> DB[(Order database)]
    O2 --> DB
    O3 --> DB
```

The main benefit is predictable resource allocation, independent configuration and a narrower host-level blast radius. It does not eliminate failures in shared storage, network, database, hypervisor or downstream dependencies.

## 2. Comparison with multiple service instances per host

```mermaid
flowchart LR
    subgraph S[Shared host - 8 vCPU]
        R[Reporting - 7 CPU]
        P[Payment - 0.5 CPU]
        O[Order - 0.5 CPU]
    end
    subgraph A[Dedicated host A]
        R2[Reporting]
    end
    subgraph B[Dedicated host B]
        P2[Payment]
    end
    subgraph C[Dedicated host C]
        O2[Order]
    end
```

| Dimension | Multiple instances per host | Single instance per host |
|---|---|---|
| Utilization | Higher potential | May be lower |
| Workload isolation | Shared OS and resources | Stronger at chosen boundary |
| Port allocation | Conflicts possible | Same port can be reused on separate hosts |
| Host loss | Multiple colocated instances | One business instance per logical host |
| Deployment | Coordinate shared resources | Independent host replacement |
| Cost attribution | Requires allocation | Simpler |
| Operational overhead | Fewer OS installations | More OS images and hosts |

Reporting can exhaust its own VM's CPU without directly taking all CPU from Payment's guest OS. Physical hypervisor contention may remain. This is a deployment-level application of Bulkhead (Chapter 9).

## 3. Physical, VM and container isolation

```mermaid
flowchart TD
    subgraph BareA[Physical server A]
        S1[Payment 1] --> OS1[OS 1] --> HW1[Hardware A]
    end
    subgraph BareB[Physical server B]
        S2[Payment 2] --> OS2[OS 2] --> HW2[Hardware B]
    end
    subgraph HV[Virtualized physical server]
        subgraph VM1[VM 1]
            V1[Payment 1] --> G1[Guest OS 1]
        end
        subgraph VM2[VM 2]
            V2[Payment 2] --> G2[Guest OS 2]
        end
        G1 --> H[Hypervisor]
        G2 --> H
        H --> HW[Shared hardware]
    end
    subgraph Node[Container host]
        C1[Container 1] --> K[Shared kernel]
        C2[Container 2] --> K
        K --> N[Hardware]
    end
```

| Dimension | Physical server | VM | Container |
|---|---|---|---|
| Independent OS kernel | Yes | Yes | Usually no |
| Physical sharing | No at server boundary | Possible | Yes |
| Startup overhead | Higher | Moderate | Generally lower |
| Resource density | Lower | Medium | Higher |
| Isolation mechanism | Hardware | Hypervisor | Namespaces and cgroups |

A Type 1 hypervisor (e.g. ESXi, Hyper-V) operates at the virtualization layer; a Type 2 hypervisor (e.g. VirtualBox) runs through a host OS. Four vCPUs are not necessarily four exclusive physical cores. Understand CPU scheduling, memory overcommitment, virtual disk performance and placement. Separate VMs are not automatically separate physical failure domains.

## 4. Spring Boot deployment on separate VMs

Example: Order 10.0.1.10, Payment 10.0.1.20, Inventory 10.0.1.30. All may listen on port 8080. Do not hardcode these IPs in business code.

```yaml
spring:
  application:
    name: payment-service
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

For an 8 GiB VM:

```bash
java -Xms2g -Xmx4g -XX:+UseG1GC \
  -XX:+ExitOnOutOfMemoryError -jar payment-service.jar
# Alternative sizing: evaluate MaxRAMPercentage instead of explicit Xmx
java -XX:MaxRAMPercentage=50.0 -jar payment-service.jar
```

Heap is only one portion of process memory; allow for native memory, GC, threads, direct buffers, agents and OS overhead. A dedicated VM still benefits from explicit budgets.

`/etc/systemd/system/payment-service.service`:

```ini
[Unit]
Description=Payment Microservice
After=network-online.target
Wants=network-online.target
[Service]
Type=simple
User=payment
Group=payment
WorkingDirectory=/opt/payment
ExecStart=/usr/bin/java -Xms2g -Xmx4g -XX:+ExitOnOutOfMemoryError -jar payment-service.jar
Restart=on-failure
RestartSec=5s
TimeoutStopSec=45s
NoNewPrivileges=true
PrivateTmp=true
[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now payment-service
sudo systemctl status payment-service
curl http://localhost:8080/actuator/health/readiness
```

Assumes service account, artifact, compatible Java runtime and Actuator are installed. Prometheus metrics need the relevant registry dependency and secure endpoint exposure. systemd recovers process failures, not host failures.

## 5. AWS EC2 architecture and tenancy distinctions

```mermaid
flowchart TD
    C[Clients] --> ALB[Application Load Balancer]
    subgraph AZA[Availability Zone A]
        A1[Payment VM 1]
        A2[Payment VM 2]
    end
    subgraph AZB[Availability Zone B]
        B1[Payment VM 3]
        B2[Payment VM 4]
    end
    ALB --> A1
    ALB --> A2
    ALB --> B1
    ALB --> B2
    ASG[Auto Scaling group - Launch template] -. manages .-> A1
    ASG -. manages .-> A2
    ASG -. manages .-> B1
    ASG -. manages .-> B2
    A1 --> D[(HA Payment DB)]
    A2 --> D
    B1 --> D
    B2 --> D
```

One service instance per EC2 VM does not imply AWS Dedicated Host tenancy.

| EC2 tenancy | Meaning | Typical reason |
|---|---|---|
| Default | VMs may share hardware with other accounts | General-purpose deployments |
| Dedicated Instances | Hardware isolated from other AWS accounts, limited placement visibility | Account-level physical isolation |
| Dedicated Hosts | Physical server allocated for customer use, host visibility and placement control | Licensing or explicit physical-placement requirements |

Dedicated Instances and Dedicated Hosts can still run multiple VMs belonging to your account. If one business instance per physical server is required, enforce that placement separately. A dedicated host is not automatically a dedicated AZ or HA solution.

## 6. Immutable deployment pipeline

```mermaid
flowchart LR
    A[Git commit] --> B[Build and test JAR]
    B --> S[Security scan and sign]
    S --> I[Build versioned VM image - AMI]
    I --> T[Launch template version]
    T --> R[ASG instance refresh]
    R --> H[Readiness and business validation]
    H --> C[Drain and replace old VMs]
```

Prefer immutable VM images over SSH-based changes on running hosts. Separate environment configuration and secrets from the image. Use instance roles, external secret management, encrypted disks and health checks. Use versioned launch templates and instance refresh with adequate minimum healthy capacity; rollout batches must allow startup and warm-up. Roll back to the previous compatible image/template, but database schema changes may need forward recovery. Never bake live credentials into an AMI.

## 7. High availability and failure capacity

```mermaid
flowchart TD
    LB[Load balancer] --> A[AZ A - VM 1]
    LB --> B[AZ B - VM 2]
    LB --> C[AZ C - VM 3]
    A --> DB[(Database with independent HA)]
    B --> DB
    C --> DB
```

Three VMs each support 250 RPS at full measured capacity. Target utilization is 70%, required demand 400 RPS.

- Normal capacity = 750 RPS, utilization = 53.3%.
- After one VM failure = 500 RPS, utilization = 80%, exceeding the target.
- Required replicas with one failure and 70% utilization: ceil(400 / (250 x 0.7)) + 1 = 4.
- Four replicas after one failure provide 750 RPS; 400 / 750 = 53.3%.

General formula: N = f + ceil(traffic / (per-instance capacity x target utilization)), assuming f independent instance losses. For an AZ failure, f is the number of replicas lost in the largest modeled zone; solve for placement and capacity together. Account for startup delay, downstream bottlenecks, deployment surge, unequal traffic distribution and peak demand. Separate hosts do not guarantee independent physical hardware; place replicas across verified failure domains.

## 8. Cost and utilization worked example

Hypothetical rates only, not live cloud prices. Four workloads require 2 CPU each and 3 GiB each. Each dedicated 4 CPU/8 GiB VM costs $0.20/hour, while one 8 CPU/16 GiB shared VM costs $0.45/hour. Assume 730 hours/month.

| Model | Hourly | Monthly | Allocated CPU utilization |
|---|---:|---:|---:|
| Four dedicated VMs | $0.80 | $584.00 | 50% |
| One shared VM | $0.45 | $328.50 | 100% |

The latter is NOT an equivalent production design: it has no CPU headroom and a wider failure domain. Compare equivalent SLOs, redundancy, capacity and peak performance. Cost per successful request, licenses, disk, network, OS operations, and recovery costs matter. Independently right-size VMs, select appropriate instance families, use autoscaling for variable workloads and purchase commitments only against predictable demand.

## 9. Deployment lifecycle and discovery

```mermaid
sequenceDiagram
    participant ASG as Deployment controller
    participant V as New VM
    participant LB as Load balancer
    participant O as Old VM
    ASG->>V: Launch versioned image
    V->>V: Initialize and warm up JVM
    V-->>LB: Register and pass readiness
    LB->>V: Start serving requests
    ASG->>LB: Deregister old VM
    LB->>O: Drain existing connections
    ASG->>O: Graceful shutdown and terminate
```

Use health checks that reflect ability to serve; avoid endless replacement loops caused by shared dependencies. Service discovery or load balancers maintain dynamic endpoints. Avoid using local disk or memory as the only durable state; persistent business state belongs in separately protected stores. Manage shutdown of requests and background jobs with deadlines, checkpoints and idempotency. Separate VM replicas may share a service identity but should not share private keys unnecessarily.

## 10. Security and enterprise use case

Illustrative CipherTrust-like platform: separate hosts for low-latency REST tokenization and CPU-intensive batch transformation. Key Management may run on a more tightly controlled host environment, with HSM access, restricted network policies and managed identity. Dedicated hosts may be justified when contractual or licensing requirements explicitly require hardware separation; do not claim FIPS compliance based solely on physical isolation or TLS. Verify the validated cryptographic module and its operational boundary. Use independently provisioned credentials, OS hardening, patch automation, least privilege, controlled outbound network access, encrypted volumes and monitoring. HSM, database, network and CA remain potential shared dependencies; reserve capacity by business criticality.

## 11. Monitoring and failure tests

| Metric | Purpose |
|---|---|
| CPU utilization and steal time | Guest/host contention |
| Memory RSS and native memory | JVM and process sizing |
| GC pause and heap pressure | Latency and memory stability |
| Disk latency and network errors | Underlying shared bottlenecks |
| Target health and healthy replicas | Availability |
| P95/P99 latency, error rate | Service SLO |
| Instance replacement/warm-up time | Recovery time |
| Replica distribution by AZ | Correlated failure risk |
| DB/HSM connection/session usage | Shared downstream budget |
| Cost per successful operation | Cost efficiency |

Test instance termination, AZ loss where practical, rolling image updates, traffic surges and degraded database connections. A healthy VM is not evidence that business transactions work. Track request success and validated business outcomes.

## 12. When to use and when not to use

Use when stronger guest OS isolation, predictable latency, independent OS/runtime stacks, licensing, simple VM-based on-prem operations or explicit hardware boundaries justify it. Avoid defaulting to bare metal for small low-utilization services or assuming one VM per instance automatically solves HA or security. Containers may be more efficient when large numbers of small services are deployed and their threat model permits shared kernels. Prefer independent data ownership regardless of deployment topology. For one VM per service instance, additional infrastructure costs, OS patching, slower image provisioning, and potential fragmentation of unused capacity must be justified by SLO and security benefits.

## 13. Interview questions and answers

**Q1. Does one service per host mean one host per service type?** No; one host per running instance. Three replicas mean three host environments.

**Q2. Are all three replicas necessarily on different physical servers?** No; separate VMs can share a hypervisor. Explicit placement or fault-domain policies are needed.

**Q3. Does this pattern require AWS Dedicated Hosts?** No. Standard EC2 VMs can implement the logical pattern. Dedicated Host tenancy is a distinct physical allocation choice.

**Q4. Dedicated Instance vs Dedicated Host?** Both isolate hardware from other AWS accounts; Dedicated Hosts additionally offer physical-host visibility and placement control.

**Q5. Can two services listen on port 8080?** Yes, when they are in different hosts/network namespaces.

**Q6. Does a dedicated VM guarantee a latency SLO?** No. Hypervisor, network, storage and downstream bottlenecks remain.

**Q7. Does a dedicated host guarantee HA?** No. Deploy replicas across independent failure domains with sufficient post-failure capacity.

**Q8. How do you calculate capacity for N+1?** Compute the healthy replicas required at target utilization, then add enough replicas to absorb one modeled instance loss.

**Q9. How do you deploy without downtime?** Build a versioned image, launch replacement capacity, warm up, pass readiness, drain old traffic and terminate gracefully.

**Q10. Does systemd recover VM failure?** No. A service supervisor restarts processes; external orchestration must replace failed hosts.

**Q11. Can the VM store session state locally?** Only if losing it is acceptable or appropriately replicated; external durable stores usually improve replaceability.

**Q12. How does one service per VM differ from one service per container?** VMs have independent guest kernels; conventional containers share a kernel with namespace/cgroup isolation.

**Q13. Does Xmx limit all JVM process memory?** No. Account for native memory, GC, thread stacks and buffers.

**Q14. Is a dedicated host sufficient for FIPS 140-3 compliance?** No. The applicable validated module, configuration and cryptographic boundary must be evaluated.

**Q15. What is the most important trade-off?** Workload isolation and predictability versus cost, resource density and operational overhead.

## 14. Principal Architect interview answer

The pattern assigns each service instance an independent host boundary. For VM deployments, I prefer immutable images, independent JVM tuning, supervised startup, health-based load balancing and automated replacement. I distinguish logical VM isolation from physical placement and design replica distribution and post-failure capacity explicitly. Shared downstream dependencies still require bulkheads, timeouts and independent HA. I select this architecture when latency predictability, security boundaries, operational simplicity or licensing justify the infrastructure footprint, rather than mandating dedicated hardware for every microservice.

## References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [Microservices.io — Single Service Instance per Host](https://microservices.io/patterns/deployment/single-service-per-host.html)
- [Microservices.io — Service Instance per VM](https://microservices.io/patterns/deployment/service-per-vm.html)
- [AWS EC2 Dedicated Hosts](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/dedicated-hosts-overview.html)
- [AWS EC2 Dedicated Instances](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/dedicated-instance.html)
- [AWS EC2 Auto Scaling launch template advanced settings](https://docs.aws.amazon.com/autoscaling/ec2/userguide/advanced-settings-for-your-launch-template.html)

All metrics, cost figures and architectures are illustrative, not measurements or actual cloud pricing. Configuration snippets are instructional and have not been integration-tested.

Next: 13. Service Instance per Container.
