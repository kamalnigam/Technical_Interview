# 200 AWS Services Interview Questions & Answers
## (Excluding Networking & IAM — covered separately)

## Table of Contents
- [Section 1: EC2 & Compute — Q1–Q30](#section-1-ec2--compute)
- [Section 2: S3 & Storage — Q31–Q55](#section-2-s3--storage)
- [Section 3: Lambda & Serverless — Q56–Q80](#section-3-lambda--serverless)
- [Section 4: RDS, Aurora & Databases — Q81–Q110](#section-4-rds-aurora--databases)
- [Section 5: ECS, EKS & Containers — Q111–Q130](#section-5-ecs-eks--containers)
- [Section 6: SQS, SNS, EventBridge & Messaging — Q131–Q150](#section-6-sqs-sns-eventbridge--messaging)
- [Section 7: CloudFormation, CDK & IaC — Q151–Q165](#section-7-cloudformation-cdk--iac)
- [Section 8: CloudWatch, X-Ray & Monitoring — Q166–Q180](#section-8-cloudwatch-x-ray--monitoring)
- [Section 9: Route 53, CloudFront & Content Delivery — Q181–Q190](#section-9-route-53-cloudfront--content-delivery)
- [Section 10: Miscellaneous AWS Services — Q191–Q200](#section-10-miscellaneous-aws-services)

---

## Section 1: EC2 & Compute

### Q1. What is Amazon EC2 and what are its key features?
**Answer:**
Amazon Elastic Compute Cloud (EC2) provides resizable virtual servers (instances) in the cloud. It is the backbone of AWS compute services.

**Key features:**
- **Elasticity**: Scale up/down in minutes
- **Instance types**: Optimized for compute, memory, storage, GPU, etc.
- **Pricing models**: On-Demand, Reserved, Spot, Savings Plans, Dedicated
- **AMI (Amazon Machine Image)**: Pre-configured OS + software templates
- **Security Groups**: Instance-level firewall
- **EBS (Elastic Block Store)**: Persistent block storage
- **Placement Groups**: Control physical placement for performance
- **User Data**: Bootstrap scripts that run at launch
- **Instance Metadata**: Self-discovery endpoint at `169.254.169.254`

---

### Q2. Explain EC2 instance types and their use cases.
**Answer:**

| Family | Type | Optimized For | Use Cases |
|--------|------|---------------|-----------|
| **T** | t3, t4g | Burstable CPU | Dev/test, small web apps, microservices |
| **M** | m5, m6i, m7g | General purpose (balanced) | Web servers, app servers, enterprise apps |
| **C** | c5, c6g, c7g | Compute | Batch processing, HPC, ML inference, gaming |
| **R** | r5, r6g, r7g | Memory | In-memory caches, real-time analytics, databases |
| **X** | x1, x2idn | Extreme memory | SAP HANA, in-memory databases |
| **I** | i3, i4i | Storage (NVMe SSD) | NoSQL databases, data warehousing |
| **D** | d2, d3 | Dense HDD storage | MapReduce, HDFS, distributed file systems |
| **P** | p3, p4d, p5 | GPU (compute) | ML training, deep learning |
| **G** | g4dn, g5 | GPU (graphics) | Video encoding, 3D rendering, game streaming |
| **Inf** | inf1, inf2 | ML inference | Low-cost inference (AWS Inferentia chips) |
| **Trn** | trn1 | ML training | High-performance training (AWS Trainium chips) |

**Naming convention**: `m5.xlarge`
- `m` = family, `5` = generation, `xlarge` = size

**Graviton (g suffix)**: ARM-based processors (e.g., m7g, c7g) — up to 40% better price-performance than x86.

---

### Q3. Explain EC2 pricing models in detail.
**Answer:**

| Model | Discount | Commitment | Use Case |
|-------|----------|------------|----------|
| **On-Demand** | None (full price) | None | Unpredictable workloads, testing |
| **Reserved Instances (RI)** | Up to 72% | 1 or 3 years | Steady-state production workloads |
| **Savings Plans** | Up to 72% | 1 or 3 years ($/hr commitment) | Flexible across instance types/regions |
| **Spot Instances** | Up to 90% | None (can be interrupted) | Batch jobs, fault-tolerant workloads, CI/CD |
| **Dedicated Instances** | Premium | None | Compliance, licensing requirements |
| **Dedicated Hosts** | Premium | Optional 1/3 yr | BYOL (Bring Your Own License), compliance |
| **Capacity Reservations** | On-Demand price | None | Guaranteed capacity in an AZ |

**Reserved Instance types:**
- **Standard RI**: Highest discount, cannot change instance family
- **Convertible RI**: Lower discount, can change instance family/OS/tenancy
- **Scheduled RI**: Reserved for specific time windows (deprecated)

**Savings Plans types:**
- **Compute Savings Plan**: Flexible across EC2, Fargate, Lambda
- **EC2 Instance Savings Plan**: Specific instance family in a region

---

### Q4. What are EC2 placement groups and their types?
**Answer:**
Placement groups control how EC2 instances are physically placed on underlying hardware.

| Type | Behavior | Use Case | Limitations |
|------|----------|----------|-------------|
| **Cluster** | Instances packed closely in same AZ, same rack | HPC, low-latency networking (10 Gbps) | Single AZ, limited instance types |
| **Spread** | Each instance on separate hardware (max 7 per AZ) | Critical instances that must be isolated | Max 7 instances per AZ per group |
| **Partition** | Instances grouped in partitions on separate racks | HDFS, HBase, Cassandra (rack-aware) | Max 7 partitions per AZ |

```
Cluster:     [Rack 1: i1, i2, i3, i4, i5]  ← All together

Spread:      [Rack 1: i1] [Rack 2: i2] [Rack 3: i3]  ← All separate

Partition:   [Rack 1: i1, i2] [Rack 2: i3, i4] [Rack 3: i5, i6]  ← Groups separated
```

---

### Q5. What is an AMI (Amazon Machine Image)?
**Answer:**
An AMI is a template that contains the software configuration (OS, application server, applications) needed to launch an EC2 instance.

**Components:**
- Root volume template (EBS snapshot or instance store)
- Launch permissions (who can use the AMI)
- Block device mapping (attached volumes)

**Types:**
- **Public AMIs**: Provided by AWS or community (e.g., Amazon Linux, Ubuntu)
- **AWS Marketplace AMIs**: Third-party vendor images (may have licensing costs)
- **Custom AMIs**: Created from your own instances

**Creating a custom AMI:**
1. Launch and configure an instance
2. Install required software
3. Create AMI: `aws ec2 create-image --instance-id i-xxx --name "My AMI"`
4. AMI creates EBS snapshots → stored in S3 (behind the scenes)

**AMI sharing:**
- Private (default): Only your account
- Shared: Specific AWS accounts
- Public: Available to all AWS users

**Cross-region:** AMIs are region-specific. Use `aws ec2 copy-image` to copy across regions.

---

### Q6. What is the difference between EBS, Instance Store, and EFS?
**Answer:**

| Feature | EBS | Instance Store | EFS |
|---------|-----|---------------|-----|
| **Type** | Network-attached block storage | Physically attached SSD/HDD | Network file system (NFS) |
| **Persistence** | Persists independently of instance | Lost when instance stops/terminates | Persists independently |
| **Attachment** | One instance at a time (io1/io2: multi-attach) | Fixed to specific instance | Multiple instances simultaneously |
| **Performance** | Moderate to high (depends on type) | Very high (local NVMe) | Moderate |
| **Use case** | Boot volumes, databases | Caches, temp data, buffers | Shared files, CMS, home dirs |
| **Availability** | Single AZ (replicated within AZ) | Single instance | Multi-AZ |
| **Backup** | EBS Snapshots | Manual copy | AWS Backup |
| **Max size** | 64 TiB per volume | Depends on instance type | Petabytes (elastic) |

**EBS Volume types:**

| Type | IOPS | Throughput | Use Case |
|------|------|------------|----------|
| gp3 (General Purpose SSD) | 3,000–16,000 | 125–1,000 MB/s | Default, boot volumes |
| gp2 (General Purpose SSD) | 100–16,000 (burst) | 250 MB/s | Legacy default |
| io2 Block Express | Up to 256,000 | 4,000 MB/s | Critical databases |
| io1 (Provisioned IOPS SSD) | Up to 64,000 | 1,000 MB/s | High-perf databases |
| st1 (Throughput HDD) | 500 | 500 MB/s | Big data, data warehouses |
| sc1 (Cold HDD) | 250 | 250 MB/s | Infrequent access, archives |

---

### Q7. What are EBS Snapshots and how do they work?
**Answer:**
EBS Snapshots are point-in-time copies of EBS volumes stored in S3 (managed by AWS).

**Key characteristics:**
- **Incremental**: Only changed blocks since last snapshot are stored
- **Region-specific**: Stored in S3 within the same region
- **Cross-region copy**: Can copy snapshots to other regions for DR
- **Cross-account sharing**: Share with specific AWS accounts
- **Encryption**: Encrypted volumes → encrypted snapshots (and vice versa)

**Snapshot lifecycle:**
```
Volume (us-east-1a) → Snapshot (us-east-1, S3) → New Volume (any AZ in region)
                                                → Copy to another region
                                                → Share with another account
```

**EBS Snapshot features:**
- **Fast Snapshot Restore (FSR)**: Eliminates initialization latency
- **Snapshot Archive**: Move infrequently accessed snapshots (75% cheaper, 24-72hr restore)
- **Recycle Bin**: Protect against accidental deletion (retention rules)
- **DLM (Data Lifecycle Manager)**: Automate snapshot creation/retention

```bash
# Create snapshot
aws ec2 create-snapshot --volume-id vol-xxx --description "Daily backup"

# Create volume from snapshot
aws ec2 create-volume --snapshot-id snap-xxx --availability-zone us-east-1a
```

---

### Q8. What is an Elastic IP and when should you use it?
**Answer:**
An Elastic IP (EIP) is a static, public IPv4 address that you can allocate and associate with EC2 instances or network interfaces.

**Key points:**
- Static: Doesn't change when instance is stopped/started
- Free when associated with a running instance
- **Charged when**: Not associated with any instance, or associated with a stopped instance
- Limit: 5 per region (can request increase)
- Can be remapped quickly to another instance (failover)

**When to use:**
- ✅ Instance needs a fixed public IP (e.g., DNS A record)
- ✅ Failover: Remap EIP to standby instance
- ✅ Whitelist IP for partner systems

**When NOT to use:**
- ❌ Use a Load Balancer instead for scalable applications
- ❌ Use Route 53 with health checks for DNS-based failover
- ❌ General web apps should use ALB/NLB, not direct EIP

---

### Q9. What is EC2 Auto Scaling and how does it work?
**Answer:**
EC2 Auto Scaling automatically adjusts the number of EC2 instances based on demand or schedule.

**Components:**

1. **Launch Template/Configuration**: Defines instance settings (AMI, type, SG, key pair, user data)
2. **Auto Scaling Group (ASG)**: Manages a fleet of instances
   - Minimum, desired, maximum capacity
   - Health checks (EC2 or ELB)
   - AZ distribution
3. **Scaling Policies**: Rules for when to scale

**Scaling policy types:**

| Policy | Trigger | Example |
|--------|---------|---------|
| **Target Tracking** | Maintain metric at target value | Keep average CPU at 50% |
| **Step Scaling** | Scale in steps based on alarm thresholds | +2 instances if CPU > 70%, +4 if CPU > 90% |
| **Simple Scaling** | Single adjustment per alarm | Add 1 instance when CPU > 80% |
| **Scheduled** | Time-based | Scale up to 10 at 9 AM, down to 2 at 6 PM |
| **Predictive** | ML-based forecast | Predict traffic patterns from history |

**Key features:**
- **Cooldown period**: Prevents rapid scale in/out oscillation
- **Warm pool**: Pre-initialized instances for faster scale-out
- **Instance refresh**: Rolling update of instances with new launch template
- **Lifecycle hooks**: Run custom actions during launch/termination
- **Mixed instances**: Combine On-Demand + Spot across multiple instance types

---

### Q10. What is an Elastic Load Balancer (ELB) and what are its types?
**Answer:**

| Feature | ALB | NLB | GWLB | CLB (Legacy) |
|---------|-----|-----|------|-------------|
| **Layer** | 7 (HTTP/HTTPS) | 4 (TCP/UDP/TLS) | 3 (IP packets) | 4 & 7 |
| **Performance** | Good | Ultra-high (millions of req/s) | High | Moderate |
| **Static IP** | No (use Global Accelerator) | Yes | Yes | No |
| **SSL Termination** | Yes | Yes | No | Yes |
| **WebSocket** | Yes | Yes | N/A | No |
| **Path-based routing** | Yes | No | No | No |
| **Host-based routing** | Yes | No | No | No |
| **gRPC** | Yes | Yes (passthrough) | No | No |
| **Use case** | Web apps, microservices | Gaming, IoT, extreme perf | Security appliances | Legacy apps |

**ALB routing features:**
- Path-based: `/api/*` → API target group, `/web/*` → Web target group
- Host-based: `api.example.com` → API, `web.example.com` → Web
- Query string: `?platform=mobile` → Mobile target group
- HTTP header: Based on custom headers
- Source IP: Based on client IP range

**Target types:**
- **Instance**: EC2 instance ID
- **IP**: Private IP address (including on-premises via Direct Connect)
- **Lambda**: Lambda function (ALB only)
- **Application Load Balancer**: NLB can target ALB

---

### Q11. What are EC2 security best practices?
**Answer:**

1. **Security Groups**: Least privilege — only open required ports
2. **Key Pairs**: Use SSH keys, not passwords; rotate regularly
3. **IAM Roles**: Attach instance profiles — never embed credentials
4. **Patch management**: Use SSM Patch Manager for automated patching
5. **IMDSv2**: Require Instance Metadata Service v2 (token-based)
   ```bash
   # Enforce IMDSv2
   aws ec2 modify-instance-metadata-options \
     --instance-id i-xxx \
     --http-tokens required \
     --http-endpoint enabled
   ```
6. **Encryption**: Encrypt EBS volumes (default encryption setting)
7. **Private subnets**: Place instances in private subnets; use bastion/SSM
8. **VPC Flow Logs**: Monitor network traffic
9. **Inspector**: Automated vulnerability scanning
10. **Systems Manager**: Manage and patch instances without SSH

---

### Q12. What is EC2 Instance Connect and AWS Systems Manager Session Manager?
**Answer:**

**EC2 Instance Connect:**
- SSH access via AWS Console or CLI without managing SSH keys
- Pushes a temporary SSH public key to instance metadata
- Works on Amazon Linux 2 and Ubuntu
- Requires port 22 open in security group

**Systems Manager Session Manager:**
- Shell access **without** SSH, port 22, or bastion hosts
- Works through SSM Agent (pre-installed on Amazon Linux, Windows)
- Logs all session activity (to S3 or CloudWatch)
- Supports port forwarding
- Requires IAM permissions, not security group rules

```bash
# SSM Session Manager
aws ssm start-session --target i-0abc123def456

# Port forwarding
aws ssm start-session --target i-0abc123def456 \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["8080"],"localPortNumber":["8080"]}'
```

**When to use which:**
- **Session Manager**: Production (no open ports, full audit logging)
- **Instance Connect**: Development (quick SSH access)

---

### Q13. What is EC2 Hibernate?
**Answer:**
EC2 Hibernate saves the contents of instance RAM to the root EBS volume before stopping, then restores it on start — like closing and reopening a laptop lid.

**How it works:**
1. Instance receives hibernate signal
2. RAM contents written to encrypted root EBS volume
3. Instance enters `stopped` state (you stop paying for compute)
4. On start: RAM contents restored from EBS, processes resume

**Requirements:**
- Root volume must be EBS (encrypted), large enough for RAM
- Supported instance families: M, C, R, T (not all types)
- RAM ≤ 150 GB
- Instance must have been running for < 60 days
- On-Demand or Reserved instances (not Spot)

**Use cases:**
- Long-initialization services
- Preserving in-memory caches
- Save/restore development environments

---

### Q14. What is EC2 User Data and how does it work?
**Answer:**
User Data is a script or cloud-init directive that runs automatically when an EC2 instance first launches (boot time).

```bash
#!/bin/bash
# User data script — runs as root on first boot
yum update -y
yum install -y httpd
systemctl start httpd
systemctl enable httpd
echo "<h1>Hello from $(hostname)</h1>" > /var/www/html/index.html
```

**Key points:**
- Runs only on **first launch** by default (can configure for every boot)
- Runs as **root** user
- Max size: 16 KB (raw), larger with base64 encoding
- Accessible via metadata: `http://169.254.169.254/latest/user-data`
- Can be shell script or cloud-init directives
- Logs: `/var/log/cloud-init-output.log`

**Cloud-init example:**
```yaml
#cloud-config
packages:
  - httpd
  - php
runcmd:
  - systemctl start httpd
write_files:
  - path: /var/www/html/index.html
    content: "Hello World"
```

---

### Q15. What is AWS Nitro System?
**Answer:**
The Nitro System is AWS's custom hardware and software platform that underpins modern EC2 instances, providing improved security, performance, and cost efficiency.

**Components:**
1. **Nitro Cards**: Offload networking, storage, and management I/O from the main CPU
2. **Nitro Security Chip**: Hardware root of trust, monitors firmware
3. **Nitro Hypervisor**: Lightweight hypervisor — near bare-metal performance
4. **Nitro Enclaves**: Isolated compute environments for sensitive data processing

**Benefits:**
- **Performance**: Nearly 100% of host CPU/memory available to instances
- **Security**: Hardware-based security, no operator access to underlying host
- **Innovation**: Enables new instance types (Graviton, Trainium, Inferentia)
- **Cost**: More efficient → lower prices

**Nitro Enclaves:**
- Isolated VMs with no persistent storage, no network access
- Connected to parent instance only via local vsock
- Use case: Processing sensitive data (PII, financial, healthcare)
- Cryptographic attestation ensures enclave integrity

---

### Q16. What are EC2 Dedicated Hosts vs. Dedicated Instances?
**Answer:**

| Feature | Dedicated Host | Dedicated Instance |
|---------|---------------|-------------------|
| **Hardware** | Entire physical server for you | Your instance on dedicated hardware |
| **Visibility** | See sockets, cores, instance placement | No visibility into host |
| **BYOL** | ✅ Yes (per-socket/per-core licensing) | ❌ No |
| **Control** | Can place instances on specific hosts | AWS places automatically |
| **Pricing** | Per-host (On-Demand or Reserved) | Per-instance premium |
| **Use case** | Windows Server, Oracle, SQL Server licensing | Compliance requiring hardware isolation |

---

### Q17. What is the difference between stopping, terminating, and hibernating an EC2 instance?
**Answer:**

| Action | Instance State | EBS Root | Instance Store | Public IP | EIP | RAM | Billing |
|--------|---------------|----------|----------------|-----------|-----|-----|---------|
| **Stop** | Stopped | Preserved | Lost | Released | Kept | Lost | No compute (EBS charged) |
| **Terminate** | Terminated | Deleted (default) | Lost | Released | Released | Lost | Nothing |
| **Hibernate** | Stopped | Preserved + RAM dump | Lost | Released | Kept | Preserved (on EBS) | No compute (EBS charged) |

**Note:** Root EBS behavior on termination is configurable:
- `DeleteOnTermination: true` (default) → deleted
- `DeleteOnTermination: false` → preserved

---

### Q18. Explain EC2 instance lifecycle hooks in Auto Scaling.
**Answer:**
Lifecycle hooks pause an instance during launch or termination so you can perform custom actions.

```
Launch:
Pending → Pending:Wait (HOOK) → Pending:Proceed → InService

Termination:
InService → Terminating → Terminating:Wait (HOOK) → Terminating:Proceed → Terminated
```

**Use cases:**
- **Launch hook**: Install software, register with service discovery, warm up caches
- **Termination hook**: Deregister from load balancer, drain connections, save logs to S3

```bash
# Create lifecycle hook
aws autoscaling put-lifecycle-hook \
  --lifecycle-hook-name my-launch-hook \
  --auto-scaling-group-name my-asg \
  --lifecycle-transition autoscaling:EC2_INSTANCE_LAUNCHING \
  --heartbeat-timeout 300 \
  --default-result CONTINUE

# Complete lifecycle action (from the instance)
aws autoscaling complete-lifecycle-action \
  --lifecycle-hook-name my-launch-hook \
  --auto-scaling-group-name my-asg \
  --instance-id i-xxx \
  --lifecycle-action-result CONTINUE
```

---

### Q19. What is AWS Compute Optimizer?
**Answer:**
AWS Compute Optimizer uses ML to analyze historical utilization metrics and recommend optimal AWS resources.

**Analyzes:**
- EC2 instances (right-sizing)
- Auto Scaling groups
- EBS volumes (type and size)
- Lambda functions (memory)
- ECS on Fargate

**Example recommendations:**
```
Current: m5.2xlarge (8 vCPU, 32 GB) — Avg CPU: 10%, Avg Mem: 15%
Recommended: m5.large (2 vCPU, 8 GB) — Savings: ~$200/month
Risk: Low (based on 14-day analysis)
```

**Requirements:**
- CloudWatch metrics (at least 30 hours of data, ideally 14 days)
- Enhanced recommendations available with CloudWatch Agent (memory metrics)

---

### Q20. What is EC2 Fleet and how does it work?
**Answer:**
EC2 Fleet lets you launch a group of instances across multiple instance types, AZs, and purchase models (On-Demand + Spot) in a single API call.

```json
{
  "LaunchTemplateConfigs": [{
    "LaunchTemplateSpecification": {"LaunchTemplateId": "lt-xxx"},
    "Overrides": [
      {"InstanceType": "m5.large"},
      {"InstanceType": "m5.xlarge"},
      {"InstanceType": "m4.large"},
      {"InstanceType": "c5.large"}
    ]
  }],
  "TargetCapacitySpecification": {
    "TotalTargetCapacity": 20,
    "OnDemandTargetCapacity": 5,
    "SpotTargetCapacity": 15,
    "DefaultTargetCapacityType": "spot"
  },
  "SpotOptions": {
    "AllocationStrategy": "capacity-optimized"
  }
}
```

**Spot allocation strategies:**
- **capacity-optimized**: Choose pools with most available capacity (recommended)
- **lowest-price**: Choose cheapest pools
- **diversified**: Spread across all pools
- **price-capacity-optimized**: Balance price and capacity

---

### Q21. What are Spot Instances and how do you handle interruptions?
**Answer:**
Spot Instances use spare EC2 capacity at up to 90% discount. AWS can reclaim them with a 2-minute warning.

**Handling interruptions:**
1. **2-minute warning**: Check instance metadata for termination notice
   ```bash
   curl http://169.254.169.254/latest/meta-data/spot/instance-action
   # Returns: {"action": "terminate", "time": "2026-04-13T12:00:00Z"}
   ```
2. **EventBridge rule**: Trigger Lambda on Spot interruption event
3. **Checkpointing**: Save work state periodically
4. **Diversify**: Use multiple instance types and AZs
5. **Spot Fleet**: Automatically replace interrupted instances

**Best practices for Spot:**
- Use for fault-tolerant, stateless workloads
- Mix with On-Demand in Auto Scaling groups
- Use capacity-optimized allocation strategy
- Set up Spot instance draining in ECS
- Use Spot placement score API to find best regions/AZs

---

### Q22. What is AWS Graviton and when should you use it?
**Answer:**
AWS Graviton processors are ARM-based chips designed by AWS, offering better price-performance than x86 (Intel/AMD) instances.

| Generation | Instances | Improvement |
|-----------|-----------|-------------|
| Graviton2 | m6g, c6g, r6g, t4g | 40% better price-perf vs. m5/c5/r5 |
| Graviton3 | m7g, c7g, r7g | 25% better than Graviton2 |
| Graviton4 | m8g, c8g, r8g | Best price-perf |

**When to use:**
- ✅ Linux workloads
- ✅ Java, Python, Node.js, .NET Core, Go, Rust apps
- ✅ Containerized applications (Docker, ECS, EKS)
- ✅ Open-source databases (PostgreSQL, MySQL, Redis)
- ✅ Web servers (Nginx, Apache)

**When NOT to use:**
- ❌ Windows workloads (not supported)
- ❌ x86-specific compiled binaries (without recompilation)
- ❌ Legacy 32-bit applications

---

### Q23. What is Elastic Beanstalk?
**Answer:**
AWS Elastic Beanstalk is a PaaS (Platform as a Service) that deploys and manages applications without managing infrastructure.

**Features:**
- Supports Java, .NET, Python, Node.js, Ruby, Go, Docker
- Automatically provisions EC2, ALB, ASG, RDS, etc.
- Zero-downtime deployments
- Environment management (dev, staging, prod)
- Monitoring with CloudWatch

**Deployment policies:**

| Policy | Downtime | Speed | Rollback |
|--------|----------|-------|----------|
| All at once | Yes | Fast | Manual redeploy |
| Rolling | No | Moderate | Manual redeploy |
| Rolling with additional batch | No | Moderate | Manual redeploy |
| Immutable | No | Slow | Quick (terminate new ASG) |
| Traffic splitting (Canary) | No | Slow | Quick (reroute traffic) |
| Blue/Green | No | Moderate | Swap URLs |

**When to use:**
- Quick deployment of web applications
- Developers who don't want to manage infrastructure
- Standard architectures (web server + database)
- When you still want access to underlying resources

---

### Q24. What is AWS Outposts?
**Answer:**
AWS Outposts brings AWS infrastructure, services, and APIs to your on-premises data center.

**Types:**
- **Outposts Rack**: Full 42U rack of AWS hardware in your DC
- **Outposts Server**: 1U or 2U server for smaller locations

**Services available on Outposts:**
- EC2, EBS, ECS, EKS, RDS, S3, EMR, ElastiCache

**Use cases:**
- Low-latency requirements (must be near on-prem systems)
- Data residency requirements
- Local data processing before sending to cloud
- Migration stepping stone

---

### Q25. What is AWS Batch?
**Answer:**
AWS Batch is a fully managed service for running batch computing workloads at any scale.

**How it works:**
1. Submit batch jobs (Docker containers)
2. Batch determines optimal compute resources
3. Provisions EC2/Spot/Fargate instances
4. Runs jobs, scales down when complete

**Components:**
- **Job Definition**: Docker image, vCPU, memory, IAM role
- **Job Queue**: Where jobs wait to be scheduled
- **Compute Environment**: EC2 instances (managed or unmanaged)

**Comparison with alternatives:**

| Feature | AWS Batch | Lambda | Step Functions |
|---------|-----------|--------|----------------|
| Runtime | Unlimited | 15 min max | Orchestration |
| Compute | EC2/Fargate | Serverless | Coordinates services |
| Use case | Large batch jobs | Event-driven | Workflow orchestration |
| Scaling | Batch manages | Automatic | N/A |

---

### Q26. What is AWS Wavelength?
**Answer:**
AWS Wavelength embeds AWS compute and storage at the edge of 5G networks (telecom providers' data centers).

**Key points:**
- Ultra-low latency: <10ms to end users on 5G
- Runs EC2, EBS, VPC in Wavelength Zones
- Connected to parent AWS Region via VPC

**Use cases:**
- Real-time gaming
- AR/VR applications
- Autonomous vehicle data processing
- Live video streaming
- IoT data processing at edge

---

### Q27. What is AWS Local Zones?
**Answer:**
Local Zones are AWS infrastructure deployments that place compute, storage, and database services closer to end users in major metropolitan areas.

**Key points:**
- Extension of an AWS Region
- Runs EC2, EBS, ECS, EKS, RDS, ElastiCache
- Single-digit millisecond latency to local users
- Connected to parent Region via AWS private network

**Use cases:**
- Media content creation and streaming
- Real-time gaming
- Machine learning inference at the edge
- Applications requiring local data processing

**Difference from Outposts:**
- **Local Zones**: AWS-managed facility near a city
- **Outposts**: AWS hardware in YOUR data center

---

### Q28. What is EC2 Image Builder?
**Answer:**
EC2 Image Builder automates the creation, testing, and distribution of AMIs (and container images).

**Pipeline:**
```
Source Image → Build Components → Test Components → Distribute
(Base AMI)     (Install SW,       (Run tests,      (Copy to regions,
                configure)         validate)         share accounts)
```

**Features:**
- Scheduled or event-driven pipeline execution
- Built-in security hardening (CIS, STIG benchmarks)
- Version tracking
- Cross-region and cross-account distribution
- Supports both AMIs and Docker container images

---

### Q29. What is the difference between horizontal and vertical scaling in EC2?
**Answer:**

| Aspect | Vertical Scaling (Scale Up) | Horizontal Scaling (Scale Out) |
|--------|----------------------------|-------------------------------|
| **Method** | Increase instance size (t3.small → t3.2xlarge) | Add more instances |
| **Downtime** | Yes (stop → resize → start) | No |
| **Limits** | Max instance size cap | Practically unlimited |
| **Complexity** | Simple | Requires load balancer, stateless design |
| **Cost** | Linear increase | Can use Spot/Savings Plans |
| **Availability** | Single point of failure | Built-in redundancy |
| **Best for** | Databases, legacy apps | Web servers, microservices |

**Horizontal scaling requirements:**
- Stateless application design
- Session management externalized (ElastiCache, DynamoDB)
- Shared storage (EFS, S3)
- Load balancer (ALB/NLB)

---

### Q30. What is AWS App Runner?
**Answer:**
AWS App Runner is a fully managed service for deploying containerized web applications and APIs with minimal configuration.

**Features:**
- Deploy from source code (GitHub) or container image (ECR)
- Automatic scaling (including scale to zero)
- Built-in load balancing
- Automatic TLS/SSL
- Custom domains

**Comparison:**

| Feature | App Runner | ECS Fargate | Elastic Beanstalk | Lambda |
|---------|-----------|-------------|-------------------|--------|
| **Complexity** | Very low | Medium | Low-Medium | Low |
| **Container support** | Yes | Yes | Yes | Container images |
| **Auto-scaling** | Built-in | Configure ASG | Configure | Automatic |
| **Scale to zero** | Yes | No | No | Yes |
| **Best for** | Simple web apps/APIs | Complex microservices | Traditional web apps | Event-driven |

---

## Section 2: S3 & Storage

### Q31. What is Amazon S3 and what are its key features?
**Answer:**
Amazon Simple Storage Service (S3) is an object storage service offering virtually unlimited storage with 99.999999999% (11 nines) durability.

**Key features:**
- **Object storage**: Store any file (up to 5 TB per object)
- **Buckets**: Globally unique containers for objects
- **Versioning**: Keep multiple versions of objects
- **Lifecycle policies**: Automatically transition/expire objects
- **Replication**: Cross-region (CRR) or same-region (SRR)
- **Event notifications**: Trigger Lambda, SQS, SNS, EventBridge
- **Static website hosting**: Host static websites
- **Presigned URLs**: Temporary access to private objects
- **Multipart upload**: Upload large files in parts (recommended > 100 MB)
- **S3 Transfer Acceleration**: Fast long-distance transfers via CloudFront

---

### Q32. Explain S3 Storage Classes.
**Answer:**

| Storage Class | Durability | Availability | Min Duration | Retrieval | Use Case |
|--------------|------------|-------------|-------------|-----------|----------|
| **S3 Standard** | 11 nines | 99.99% | None | Instant | Frequently accessed data |
| **S3 Intelligent-Tiering** | 11 nines | 99.9% | None | Instant | Unknown access patterns |
| **S3 Standard-IA** | 11 nines | 99.9% | 30 days | Instant | Infrequent access (monthly) |
| **S3 One Zone-IA** | 11 nines | 99.5% | 30 days | Instant | Reproducible infrequent data |
| **S3 Glacier Instant Retrieval** | 11 nines | 99.9% | 90 days | Instant | Archive with immediate access |
| **S3 Glacier Flexible Retrieval** | 11 nines | 99.99% | 90 days | Min–hours | Archive (quarterly access) |
| **S3 Glacier Deep Archive** | 11 nines | 99.99% | 180 days | 12–48 hours | Long-term archive, compliance |

**S3 Intelligent-Tiering tiers:**
- Frequent Access (default)
- Infrequent Access (after 30 days no access)
- Archive Instant Access (after 90 days)
- Archive Access (optional, after 90+ days)
- Deep Archive Access (optional, after 180+ days)

**Cost savings progression:**
Standard → Standard-IA (45% cheaper) → Glacier Instant (68% cheaper) → Glacier Flexible (78% cheaper) → Deep Archive (95% cheaper)

---

### Q33. What are S3 Lifecycle Policies?
**Answer:**
Lifecycle policies automate transitioning objects between storage classes or expiring (deleting) them.

```json
{
  "Rules": [{
    "ID": "ArchiveOldLogs",
    "Status": "Enabled",
    "Filter": {"Prefix": "logs/"},
    "Transitions": [
      {"Days": 30, "StorageClass": "STANDARD_IA"},
      {"Days": 90, "StorageClass": "GLACIER"},
      {"Days": 365, "StorageClass": "DEEP_ARCHIVE"}
    ],
    "Expiration": {"Days": 2555},
    "NoncurrentVersionTransitions": [
      {"NoncurrentDays": 30, "StorageClass": "GLACIER"}
    ],
    "NoncurrentVersionExpiration": {"NoncurrentDays": 90}
  }]
}
```

**Transition constraints:**
- Cannot transition FROM Glacier back to Standard (must restore then copy)
- Minimum 30 days in Standard before transitioning to IA
- Minimum 30 days in IA before transitioning to Glacier
- Waterfall: Standard → Standard-IA → Intelligent-Tiering → One Zone-IA → Glacier → Deep Archive

---

### Q34. How does S3 Versioning work?
**Answer:**
S3 Versioning keeps multiple variants of an object in the same bucket, protecting against accidental deletions and overwrites.

**States:**
- **Unversioned** (default): No versioning
- **Enabled**: All objects get version IDs; cannot be disabled, only suspended
- **Suspended**: New objects get `null` version ID; existing versions preserved

**Key behaviors:**
- **PUT**: Creates new version with unique version ID
- **GET**: Returns latest version (unless version ID specified)
- **DELETE**: Adds a "delete marker" (object appears deleted but versions remain)
- **Permanent delete**: DELETE with specific version ID

```
PUT file.txt (v1: "Hello")
PUT file.txt (v2: "Hello World")
DELETE file.txt → Delete marker (latest)
GET file.txt → 404 (delete marker)
GET file.txt?versionId=v1 → "Hello" (still exists!)
```

**MFA Delete**: Requires MFA to permanently delete versions (extra protection).

---

### Q35. Explain S3 Replication (CRR and SRR).
**Answer:**

| Feature | Cross-Region Replication (CRR) | Same-Region Replication (SRR) |
|---------|-------------------------------|------------------------------|
| **Purpose** | DR, compliance, latency | Log aggregation, dev/prod sync |
| **Source & Dest** | Different regions | Same region |
| **Requirements** | Versioning enabled on both | Versioning enabled on both |
| **IAM** | Replication role needed | Replication role needed |

**Replication rules:**
- Can replicate entire bucket or by prefix/tags
- Can change storage class in destination
- Can change ownership to destination account
- **Replication Time Control (RTC)**: SLA for 99.99% within 15 minutes

**What IS replicated:**
- New objects after replication is enabled
- Unencrypted and SSE-S3 encrypted objects
- SSE-KMS encrypted objects (if configured)
- Object metadata and tags

**What is NOT replicated:**
- Objects before replication was enabled (use S3 Batch Replication)
- Delete markers (optional — can enable)
- Deletes of specific version IDs
- Objects encrypted with SSE-C
- Objects in Glacier/Deep Archive class

---

### Q36. What are S3 Access Control mechanisms?
**Answer:**

1. **Bucket Policies** (resource-based, JSON):
   ```json
   {
     "Statement": [{
       "Effect": "Allow",
       "Principal": {"AWS": "arn:aws:iam::123456789012:root"},
       "Action": "s3:GetObject",
       "Resource": "arn:aws:s3:::my-bucket/*"
     }]
   }
   ```

2. **IAM Policies** (identity-based): Attached to users/roles/groups

3. **Access Control Lists (ACLs)**: Legacy, not recommended
   - Bucket ACL and Object ACL
   - AWS recommends disabling ACLs (S3 Object Ownership: BucketOwnerEnforced)

4. **S3 Access Points**: Simplified access management for shared buckets
   - Each access point has its own policy, DNS name
   - Can restrict to specific VPC

5. **S3 Block Public Access**: Account or bucket-level setting
   - Block public ACLs
   - Block public bucket policies
   - Block public access granted through any mechanism

6. **Pre-signed URLs**: Temporary, time-limited access
   ```bash
   aws s3 presign s3://bucket/key --expires-in 3600
   ```

---

### Q37. What is S3 encryption and what are the options?
**Answer:**

**Server-Side Encryption (at rest):**

| Type | Key Management | Encryption | Use Case |
|------|---------------|------------|----------|
| **SSE-S3** | AWS managed keys | AES-256 | Default, simplest |
| **SSE-KMS** | AWS KMS keys (CMK) | AES-256 | Audit trail, key rotation control |
| **SSE-C** | Customer-provided keys | AES-256 | You manage keys entirely |
| **DSSE-KMS** | KMS, dual-layer | Two layers of AES-256 | Compliance (CNSSP 15) |

**S3 Default Encryption:**
- Since Jan 2023, all new objects are automatically encrypted with SSE-S3
- Can override default to SSE-KMS

**Encryption in transit:**
- HTTPS (TLS) — enforce with bucket policy:
```json
{
  "Condition": {"Bool": {"aws:SecureTransport": "false"}},
  "Effect": "Deny",
  "Action": "s3:*"
}
```

**Client-Side Encryption:**
- Encrypt before uploading
- AWS provides encryption SDK
- You manage keys

---

### Q38. What is S3 Select and S3 Glacier Select?
**Answer:**
S3 Select lets you retrieve only a subset of data from an object using SQL expressions, reducing data transfer and processing time.

```sql
-- S3 Select query
SELECT s.name, s.age FROM S3Object s WHERE s.age > 30
```

**Supported formats:** CSV, JSON, Parquet

```python
import boto3

s3 = boto3.client('s3')
response = s3.select_object_content(
    Bucket='my-bucket',
    Key='data.csv',
    Expression="SELECT * FROM S3Object s WHERE s.city = 'New York'",
    ExpressionType='SQL',
    InputSerialization={'CSV': {'FileHeaderInfo': 'USE'}},
    OutputSerialization={'JSON': {}}
)
for event in response['Payload']:
    if 'Records' in event:
        print(event['Records']['Payload'].decode())
```

**Benefits:**
- Up to 400% faster than downloading entire object
- Up to 80% cheaper (less data transfer)
- Works with gzip/bzip2 compressed files

---

### Q39. What is S3 Transfer Acceleration?
**Answer:**
S3 Transfer Acceleration uses CloudFront's global edge network to speed up long-distance S3 transfers.

**How it works:**
```
Client → Nearest CloudFront Edge Location → Optimized AWS backbone → S3 Bucket
```

**When to use:**
- Uploading from geographically distant locations
- Large file uploads over the internet
- Regular transfers across continents

**Enabling:**
```bash
aws s3api put-bucket-accelerate-configuration \
  --bucket my-bucket \
  --accelerate-configuration Status=Enabled

# Use accelerated endpoint
aws s3 cp large-file.zip s3://my-bucket/ --endpoint-url https://my-bucket.s3-accelerate.amazonaws.com
```

**Comparison:**
- Normal S3: `https://my-bucket.s3.us-east-1.amazonaws.com`
- Accelerated: `https://my-bucket.s3-accelerate.amazonaws.com`
- Only pay extra when acceleration improves transfer speed

---

### Q40. What is S3 Object Lock and how is it used for compliance?
**Answer:**
S3 Object Lock prevents objects from being deleted or overwritten for a specified period (WORM: Write Once Read Many).

**Modes:**

| Mode | Behavior | Override |
|------|----------|---------|
| **Governance** | Prevents deletion by most users | Users with `s3:BypassGovernanceRetention` permission can override |
| **Compliance** | Prevents deletion by ALL users, including root | Cannot be overridden or shortened by anyone |

**Retention:**
- **Retention period**: Protect for specific duration (days/years)
- **Legal hold**: Protect indefinitely until hold is removed (no expiry)

**Use cases:**
- Financial records (SEC Rule 17a-4)
- Healthcare records (HIPAA)
- Legal discovery holds
- Regulatory compliance

```bash
# Enable Object Lock (must be set at bucket creation)
aws s3api create-bucket --bucket compliance-bucket --object-lock-enabled-for-bucket

# Set retention on an object
aws s3api put-object-retention --bucket compliance-bucket --key doc.pdf \
  --retention '{"Mode":"COMPLIANCE","RetainUntilDate":"2030-01-01T00:00:00Z"}'
```

---

### Q41. What is Amazon S3 Event Notifications?
**Answer:**
S3 can send notifications when specific events occur in a bucket.

**Supported events:**
- `s3:ObjectCreated:*` (Put, Post, Copy, CompleteMultipartUpload)
- `s3:ObjectRemoved:*` (Delete, DeleteMarkerCreated)
- `s3:ObjectRestore:*` (from Glacier)
- `s3:Replication:*`
- `s3:ObjectTagging:*`

**Destinations:**
- **SNS**: Fan-out to multiple subscribers
- **SQS**: Queue for async processing
- **Lambda**: Direct function invocation
- **EventBridge**: Most flexible (advanced filtering, multiple targets)

```json
{
  "LambdaFunctionConfigurations": [{
    "LambdaFunctionArn": "arn:aws:lambda:us-east-1:123456789012:function:ProcessImage",
    "Events": ["s3:ObjectCreated:*"],
    "Filter": {
      "Key": {
        "FilterRules": [
          {"Name": "prefix", "Value": "uploads/"},
          {"Name": "suffix", "Value": ".jpg"}
        ]
      }
    }
  }]
}
```

**EventBridge advantage:** Supports advanced filtering, archive/replay, 18+ AWS service targets.

---

### Q42. What are S3 Access Points?
**Answer:**
S3 Access Points are named network endpoints attached to a bucket, each with its own permissions and network controls.

**Why use them:**
- Simplify access management for shared buckets
- Each access point has a unique hostname and policy
- Can restrict to specific VPC (VPC Access Point)

```bash
# Create access point
aws s3control create-access-point \
  --name finance-ap \
  --account-id 123456789012 \
  --bucket my-shared-bucket

# Access point ARN
arn:aws:s3:us-east-1:123456789012:accesspoint/finance-ap

# Access via access point
aws s3 cp file.csv s3://arn:aws:s3:us-east-1:123456789012:accesspoint/finance-ap/data/
```

**Multi-Region Access Points:**
- Single global endpoint
- Routes requests to the closest bucket
- Active-active replication across regions
- Automatic failover

---

### Q43. What are other AWS storage services?
**Answer:**

| Service | Type | Use Case |
|---------|------|----------|
| **EBS** | Block (EC2) | Databases, boot volumes |
| **EFS** | File (NFS) | Shared files, CMS, containers |
| **FSx for Lustre** | File (HPC) | ML training, HPC, video processing |
| **FSx for Windows** | File (SMB) | Windows workloads, Active Directory |
| **FSx for NetApp ONTAP** | File (Multi-protocol) | Hybrid cloud, multi-OS |
| **FSx for OpenZFS** | File (NFS) | Linux workloads needing ZFS |
| **S3** | Object | Any files, data lake, backups |
| **S3 Glacier** | Archive | Long-term archive |
| **Storage Gateway** | Hybrid | On-prem to cloud bridge |
| **Snow Family** | Offline transfer | Large-scale migration, edge computing |
| **AWS Backup** | Backup service | Centralized backup management |

---

### Q44. What is AWS Storage Gateway?
**Answer:**
Storage Gateway connects on-premises environments with AWS cloud storage.

**Types:**

| Gateway Type | Protocol | Storage Backend | Use Case |
|-------------|----------|-----------------|----------|
| **S3 File Gateway** | NFS/SMB | S3 | File shares backed by S3 |
| **FSx File Gateway** | SMB | FSx for Windows | Windows file shares |
| **Volume Gateway (Cached)** | iSCSI | S3 + local cache | Primary data in S3, cache locally |
| **Volume Gateway (Stored)** | iSCSI | Local + S3 snapshots | Primary data local, async backup to S3 |
| **Tape Gateway** | iSCSI (VTL) | S3 Glacier | Replace physical tape backup |

**How File Gateway works:**
```
On-premises NFS/SMB mount → Storage Gateway VM → S3 Bucket
                                (local cache)
```

---

### Q45. What is the AWS Snow Family?
**Answer:**

| Device | Storage | Compute | Use Case |
|--------|---------|---------|----------|
| **Snowcone** | 8 TB HDD / 14 TB SSD | 2 vCPU, 4 GB | Edge computing, small migrations |
| **Snowball Edge Storage Optimized** | 80 TB | 40 vCPU, 80 GB | Large data migrations |
| **Snowball Edge Compute Optimized** | 42 TB | 52 vCPU, 208 GB, GPU | Edge ML, processing |
| **Snowmobile** | 100 PB | N/A | Exabyte-scale migration |

**Migration workflow:**
1. Request device from AWS Console
2. AWS ships device to you
3. Load data using Snowball client/OpsHub
4. Ship device back to AWS
5. AWS uploads data to S3

**When to use Snow vs. DataSync/internet:**
- <10 TB: Use internet transfer
- 10 TB–10 PB: Snowball Edge
- >10 PB: Snowmobile
- Rule of thumb: If transfer takes >1 week over network, use Snow

---

### Q46–Q55: Additional S3 & Storage Questions

### Q46. What is S3 Batch Operations?
**Answer:**
S3 Batch Operations performs large-scale operations on billions of S3 objects with a single request.

**Supported operations:**
- Copy objects (across buckets/accounts)
- Replace object tags or ACLs
- Restore from Glacier
- Invoke Lambda function per object
- Apply S3 Object Lock retention
- Replicate existing objects

**How it works:**
1. Create a manifest (list of objects) — CSV or S3 Inventory report
2. Choose operation
3. S3 Batch creates a job and processes all objects
4. Completion report generated

---

### Q47. What is S3 Inventory?
**Answer:**
S3 Inventory provides a scheduled report of objects and their metadata in a bucket.

**Output formats:** CSV, ORC, Parquet
**Frequency:** Daily or Weekly
**Includes:** Object name, size, last modified, storage class, encryption status, replication status, object lock status

**Use case:** Feed into S3 Batch Operations, data auditing, compliance reporting.

---

### Q48. How does S3 Multipart Upload work?
**Answer:**
Multipart upload breaks large files into parts, uploads them in parallel, then combines.

**When to use:**
- Files > 100 MB (recommended)
- Files > 5 GB (required)
- Max object size: 5 TB
- Part size: 5 MB to 5 GB
- Max parts: 10,000

```bash
# AWS CLI handles multipart automatically
aws s3 cp large-file.zip s3://bucket/ --expected-size 10737418240

# Manual multipart
aws s3api create-multipart-upload --bucket b --key file.zip
aws s3api upload-part --bucket b --key file.zip --part-number 1 --upload-id xxx --body part1
aws s3api complete-multipart-upload --bucket b --key file.zip --upload-id xxx --multipart-upload '...'
```

**Lifecycle policy for incomplete uploads:**
```json
{
  "Rules": [{
    "ID": "CleanupIncomplete",
    "Status": "Enabled",
    "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7}
  }]
}
```

---

### Q49. What is S3 Object Lambda?
**Answer:**
S3 Object Lambda allows you to transform objects on-the-fly as they are retrieved, without maintaining separate copies.

**Use cases:**
- Redact PII from documents
- Resize images dynamically
- Convert formats (XML to JSON)
- Add watermarks
- Decompress files on the fly
- Filter data based on caller identity

```
Client → S3 Object Lambda Access Point → Lambda Function → S3 Bucket
                                          (transforms data)
```

---

### Q50. What is S3 Storage Lens?
**Answer:**
S3 Storage Lens provides organization-wide visibility into S3 usage, activity, and cost optimization trends.

**Features:**
- 28+ usage and activity metrics
- Dashboard with trends (14-day free, 15-month with Advanced)
- Organization-level, account-level, bucket-level, prefix-level
- Cost optimization recommendations

**Key metrics:**
- Total storage, object count
- Average object size
- Retrieval rates per storage class
- Encryption coverage
- Replication rule coverage
- Incomplete multipart upload bytes

---

### Q51. What is the difference between S3 and EFS?
**Answer:**

| Feature | S3 | EFS |
|---------|-----|-----|
| **Type** | Object storage | File system (NFS) |
| **Access** | HTTP/HTTPS API | POSIX file system mount |
| **Structure** | Flat (buckets/keys) | Hierarchical (dirs/files) |
| **Concurrency** | Unlimited readers | Thousands of concurrent mounts |
| **Performance** | High throughput (3,500 PUT, 5,500 GET per prefix/s) | Elastic, scales with file count |
| **Durability** | 11 nines | 11 nines |
| **Availability** | 99.99% | 99.99% (Regional) |
| **Cost** | Cheaper per GB | More expensive per GB |
| **Use case** | Data lake, backups, static content | Shared app files, CMS, ML training data |

---

### Q52. What is Amazon S3 Express One Zone?
**Answer:**
S3 Express One Zone is a single-AZ storage class designed for low-latency access (single-digit milliseconds).

**Key features:**
- 10x faster than S3 Standard
- Backed by SSD
- Single AZ (lower durability than multi-AZ)
- Uses "Directory Buckets" (different from general purpose buckets)
- Supports `CreateSession` for session-based auth (faster than per-request auth)

**Use cases:**
- ML training data
- Interactive analytics
- Financial modeling
- Real-time data processing

---

### Q53. What is Amazon S3 Glacier and its retrieval options?
**Answer:**

**S3 Glacier Flexible Retrieval options:**

| Retrieval Tier | Time | Cost |
|---------------|------|------|
| Expedited | 1–5 minutes | Most expensive |
| Standard | 3–5 hours | Moderate |
| Bulk | 5–12 hours | Cheapest |

**S3 Glacier Deep Archive retrieval options:**

| Retrieval Tier | Time | Cost |
|---------------|------|------|
| Standard | 12 hours | Moderate |
| Bulk | 48 hours | Cheapest |

**Provisioned capacity:** Purchase guaranteed Expedited retrieval capacity ($100/month per unit).

**Vault Lock:** Compliance feature for Glacier vaults (WORM policy). Once locked, policy cannot be changed.

---

### Q54. How do you optimize S3 performance?
**Answer:**

**Throughput limits per prefix:**
- 3,500 PUT/COPY/POST/DELETE requests per second per prefix
- 5,500 GET/HEAD requests per second per prefix
- No limit on number of prefixes

**Optimization strategies:**

1. **Prefix distribution**: Spread objects across multiple prefixes
   ```
   s3://bucket/2026/04/13/file1.csv   (prefix: 2026/04/13/)
   s3://bucket/images/a/file2.jpg     (prefix: images/a/)
   ```

2. **Multipart upload**: Parallel upload for large files

3. **S3 Transfer Acceleration**: For long-distance transfers

4. **Byte-range fetches**: Download specific byte ranges in parallel

5. **S3 Select**: Query subset of data without downloading entire object

6. **CloudFront**: Cache frequently accessed objects at the edge

7. **S3 Express One Zone**: For latency-sensitive workloads

---

### Q55. What is S3 Cross-Account Access?
**Answer:**

**Methods:**

1. **Bucket Policy** (resource-based):
```json
{
  "Effect": "Allow",
  "Principal": {"AWS": "arn:aws:iam::ACCOUNT-B:root"},
  "Action": ["s3:GetObject", "s3:PutObject"],
  "Resource": "arn:aws:s3:::my-bucket/*"
}
```

2. **IAM Role** (preferred for programmatic access):
- Account B creates role that trusts Account A
- Account A users assume the role to access S3

3. **Access Points**: Create per-account access points with specific policies

4. **S3 Access Grants**: Map IAM identities or directory users to S3 data permissions

---

## Section 3: Lambda & Serverless

### Q56. What is AWS Lambda?
**Answer:**
AWS Lambda is a serverless compute service that runs code in response to events, automatically managing the compute resources.

**Key characteristics:**
- **No servers to manage**
- **Pay per invocation** (request count + duration)
- **Auto-scaling**: 0 to thousands of concurrent executions
- **Event-driven**: Triggered by 200+ AWS services
- **Runtimes**: Python, Node.js, Java, .NET, Go, Ruby, custom (via layers)
- **Execution**: Max 15 minutes, max 10 GB memory, max 512 MB `/tmp` (10 GB ephemeral)

**Pricing:**
- $0.20 per 1M requests
- $0.0000166667 per GB-second of compute
- Free tier: 1M requests + 400,000 GB-seconds per month

---

### Q57. Explain the Lambda execution model and lifecycle.
**Answer:**

**Cold start vs. Warm start:**
```
Cold Start:
Download code → Create container → Initialize runtime → 
Initialize handler (init code) → Execute handler (invoke)
[~~~~~~ COLD START LATENCY ~~~~~~][~~ INVOCATION ~~]

Warm Start:
Execute handler (container reused)
[~~ INVOCATION ~~]
```

**Lifecycle phases:**
1. **INIT**: Downloads code, creates execution environment, runs init code
   - Billed as part of first invocation (or SnapStart)
   - Global scope code runs here (DB connections, SDK clients)
2. **INVOKE**: Runs the handler function
3. **SHUTDOWN**: After idle period (~5-15 min), environment destroyed

**Best practices:**
- Initialize SDK clients and DB connections outside the handler
- Keep handler function lean
- Minimize deployment package size
- Use Lambda Layers for shared dependencies

```python
import boto3

# INIT phase — runs once per cold start
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('my-table')

def handler(event, context):
    # INVOKE phase — runs every invocation
    item = table.get_item(Key={'id': event['id']})
    return {'statusCode': 200, 'body': item}
```

---

### Q58. What is Lambda concurrency and how do you manage it?
**Answer:**

**Concurrency types:**

| Type | Description | Default |
|------|-------------|---------|
| **Unreserved** | Shared pool for all functions | 1,000 per region (adjustable) |
| **Reserved** | Guaranteed for a specific function | Configured per function |
| **Provisioned** | Pre-initialized environments (no cold starts) | Configured per function/alias |

**Reserved vs. Provisioned:**
- **Reserved**: Limits max concurrency (also prevents other functions from using it)
- **Provisioned**: Pre-warms environments for consistent latency

```bash
# Set reserved concurrency
aws lambda put-function-concurrency \
  --function-name my-function \
  --reserved-concurrent-executions 100

# Set provisioned concurrency
aws lambda put-provisioned-concurrency-config \
  --function-name my-function \
  --qualifier prod \
  --provisioned-concurrent-executions 50
```

**Throttling:** When concurrency limit is reached:
- Synchronous invocations: Return 429 (throttled)
- Asynchronous invocations: Retry automatically (up to 6 hours)
- Event source mapping (SQS, Kinesis): Retry with backoff

---

### Q59. What are Lambda Layers?
**Answer:**
Lambda Layers are ZIP archives containing libraries, custom runtimes, or other dependencies that you can share across multiple functions.

**Benefits:**
- Reduce deployment package size
- Share common code across functions
- Separate business logic from dependencies
- Up to 5 layers per function

```bash
# Create a layer
zip -r my-layer.zip python/  # Must follow expected path structure

aws lambda publish-layer-version \
  --layer-name my-shared-libs \
  --zip-file fileb://my-layer.zip \
  --compatible-runtimes python3.11 python3.12

# Attach to function
aws lambda update-function-configuration \
  --function-name my-function \
  --layers arn:aws:lambda:us-east-1:123456789012:layer:my-shared-libs:1
```

**Layer path structure:**
- Python: `python/` or `python/lib/python3.x/site-packages/`
- Node.js: `nodejs/node_modules/`
- Java: `java/lib/`

---

### Q60. What are Lambda event sources and invocation types?
**Answer:**

**Invocation types:**

| Type | Behavior | Retry | Examples |
|------|----------|-------|---------|
| **Synchronous** | Caller waits for response | No auto-retry | API Gateway, ALB, CloudFront |
| **Asynchronous** | Fire and forget | 2 retries | S3, SNS, EventBridge, CloudWatch Events |
| **Event Source Mapping** | Lambda polls source | Depends on source | SQS, Kinesis, DynamoDB Streams, Kafka |

**Common event sources:**
- **API Gateway**: REST/HTTP API → Lambda
- **S3**: Object created/deleted
- **DynamoDB Streams**: Table changes
- **SQS**: Message queue processing
- **Kinesis**: Stream processing
- **EventBridge**: Scheduled or event-driven
- **SNS**: Pub/sub notifications
- **CloudWatch Logs**: Log processing
- **ALB**: HTTP traffic
- **Cognito**: User auth events

---

### Q61. How do you handle errors in Lambda?
**Answer:**

**Synchronous invocations:**
- Error returned directly to caller
- Caller responsible for retry logic

**Asynchronous invocations:**
- Lambda retries twice (configurable 0-2)
- **Dead Letter Queue (DLQ)**: Failed events sent to SQS or SNS
- **Destinations**: Route success/failure to Lambda, SQS, SNS, EventBridge

```python
# Lambda destinations configuration
{
    "OnSuccess": {"Destination": "arn:aws:sqs:us-east-1:123:success-queue"},
    "OnFailure": {"Destination": "arn:aws:sqs:us-east-1:123:failure-queue"}
}
```

**Event Source Mapping (SQS):**
- Failed messages stay in queue and are retried
- After maxReceiveCount → Dead Letter Queue
- **Partial batch failure**: Report only failed items (batchItemFailures)

```python
def handler(event, context):
    batch_item_failures = []
    for record in event['Records']:
        try:
            process(record)
        except Exception:
            batch_item_failures.append({
                "itemIdentifier": record['messageId']
            })
    return {"batchItemFailures": batch_item_failures}
```

---

### Q62. What is AWS Lambda SnapStart?
**Answer:**
Lambda SnapStart reduces cold start latency for Java functions by caching a snapshot of the initialized execution environment.

**How it works:**
1. On publish: Lambda initializes the function and takes a Firecracker microVM snapshot
2. On invoke: Restores from snapshot instead of full initialization
3. Cold start reduction: From seconds to <200ms for Java

**Supported:** Java 11+ (Corretto)

**Considerations:**
- Uniqueness: Cached state is shared — regenerate unique IDs, connections in handler
- Network connections: Re-establish in handler (snapshot doesn't preserve connections)
- Enable `CRaC` (Coordinated Restore at Checkpoint) hooks for custom restore logic

```java
// Register CRaC callback for resource restoration
public class MyHandler implements RequestHandler<APIGatewayProxyRequestEvent, APIGatewayProxyResponseEvent>,
                                   CRaCResource {
    @Override
    public void beforeCheckpoint(Context<? extends Resource> context) {
        // Called before snapshot — cleanup connections
    }
    
    @Override
    public void afterRestore(Context<? extends Resource> context) {
        // Called after restore — re-establish connections
    }
}
```

---

### Q63. What is the difference between Lambda@Edge and CloudFront Functions?
**Answer:**

| Feature | Lambda@Edge | CloudFront Functions |
|---------|-------------|---------------------|
| **Runtime** | Node.js, Python | JavaScript (lightweight) |
| **Execution location** | Regional edge caches | 400+ CloudFront PoPs |
| **Max execution time** | 5s (viewer) / 30s (origin) | <1ms |
| **Max memory** | 128-10,240 MB | 2 MB |
| **Network access** | Yes | No |
| **File system** | /tmp (512 MB) | No |
| **Triggers** | Viewer request/response, Origin request/response | Viewer request/response only |
| **Cost** | Higher | 1/6th of Lambda@Edge |
| **Use cases** | Complex logic, external calls | Simple transforms, headers, redirects |

**Use CloudFront Functions for:**
- URL rewrite/redirect
- Header manipulation
- Cache key normalization
- Simple A/B testing

**Use Lambda@Edge for:**
- Authentication/authorization
- Dynamic content generation
- Image resizing
- API calls at edge

---

### Q64. What is API Gateway and its types?
**Answer:**

| Feature | REST API | HTTP API | WebSocket API |
|---------|----------|----------|---------------|
| **Protocol** | REST | HTTP | WebSocket |
| **Auth** | IAM, Cognito, Lambda Auth, API Keys | IAM, Cognito, JWT, Lambda | IAM, Lambda |
| **Throttling** | Yes | Yes | Yes |
| **Caching** | Yes | No | No |
| **Request validation** | Yes | No | No |
| **WAF integration** | Yes | No | Yes |
| **Cost** | Higher | ~70% cheaper | Per-message |
| **Use case** | Full-featured APIs | Simple proxy, low-cost | Real-time (chat, streaming) |

**API Gateway + Lambda pattern:**
```
Client → API Gateway → Lambda → DynamoDB/RDS
                    ↓
              Throttling
              Authentication
              Request validation
              Caching
              CORS
```

**Stage variables:** Deploy to dev/staging/prod with different backends.

---

### Q65. What is AWS Step Functions?
**Answer:**
AWS Step Functions is a serverless orchestration service for coordinating multiple AWS services into workflows (state machines).

**State types:**

| State | Purpose | Example |
|-------|---------|---------|
| **Task** | Execute work (Lambda, ECS, API call) | Call Lambda function |
| **Choice** | Branching logic | If-else conditions |
| **Parallel** | Execute branches concurrently | Run multiple tasks simultaneously |
| **Map** | Iterate over array items | Process each item in a list |
| **Wait** | Pause execution | Wait 30 seconds |
| **Succeed/Fail** | End execution | Mark success or failure |
| **Pass** | Transform input/output | Modify data without task |

**Workflow types:**

| Type | Execution | Duration | Throughput | Cost |
|------|-----------|----------|------------|------|
| **Standard** | Exactly-once | Up to 1 year | 2,000/sec | Per state transition |
| **Express** | At-least-once | Up to 5 min | 100,000/sec | Per execution + duration |

**Example (ASL - Amazon States Language):**
```json
{
  "StartAt": "ProcessOrder",
  "States": {
    "ProcessOrder": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:...:ProcessOrder",
      "Next": "CheckInventory"
    },
    "CheckInventory": {
      "Type": "Choice",
      "Choices": [{
        "Variable": "$.inStock",
        "BooleanEquals": true,
        "Next": "ShipOrder"
      }],
      "Default": "BackOrder"
    },
    "ShipOrder": {"Type": "Task", "Resource": "...", "End": true},
    "BackOrder": {"Type": "Task", "Resource": "...", "End": true}
  }
}
```

---

### Q66. What is Amazon EventBridge?
**Answer:**
EventBridge is a serverless event bus that connects applications using events from AWS services, SaaS applications, and custom sources.

**Key concepts:**
- **Event Bus**: Receives events (default, partner, or custom)
- **Rules**: Match events and route to targets
- **Targets**: Services that process events (Lambda, SQS, Step Functions, etc.)
- **Schema Registry**: Discover and track event schemas
- **Pipes**: Point-to-point integration with filtering and transformation
- **Scheduler**: Cron/rate-based scheduling (replacing CloudWatch Events)

**Event pattern matching:**
```json
{
  "source": ["aws.ec2"],
  "detail-type": ["EC2 Instance State-change Notification"],
  "detail": {
    "state": ["terminated", "stopped"]
  }
}
```

**EventBridge vs. SNS vs. SQS:**

| Feature | EventBridge | SNS | SQS |
|---------|------------|-----|-----|
| **Pattern** | Event bus | Pub/Sub | Queue |
| **Filtering** | Content-based (rich) | Message attributes | None |
| **Targets** | 20+ AWS services | SQS, Lambda, HTTP, Email, SMS | Consumer pulls |
| **Schema** | Schema registry | No | No |
| **Replay** | Archive & replay | No | DLQ only |
| **SaaS integration** | Yes (Stripe, Zendesk, etc.) | No | No |

---

### Q67. What is AWS SAM (Serverless Application Model)?
**Answer:**
AWS SAM is an open-source framework for building serverless applications on AWS. It extends CloudFormation with simplified syntax.

**Key features:**
- Simplified template syntax for Lambda, API Gateway, DynamoDB
- Local testing and debugging (`sam local invoke`)
- Built-in best practices (tracing, canary deployments)
- CI/CD integration

**SAM template example:**
```yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Globals:
  Function:
    Timeout: 30
    Runtime: python3.12
    Tracing: Active

Resources:
  MyApi:
    Type: AWS::Serverless::Api
    Properties:
      StageName: prod

  ProcessOrderFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      MemorySize: 256
      Policies:
        - DynamoDBCrudPolicy:
            TableName: !Ref OrdersTable
      Events:
        ApiEvent:
          Type: Api
          Properties:
            Path: /orders
            Method: POST
            RestApiId: !Ref MyApi

  OrdersTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: orderId
        Type: String
```

**SAM CLI commands:**
```bash
sam init                  # Create new project
sam build                 # Build application
sam local invoke          # Test locally
sam local start-api       # Start local API Gateway
sam deploy --guided       # Deploy to AWS
sam logs --tail           # View CloudWatch logs
```

---

### Q68. What is Amazon Cognito?
**Answer:**
Amazon Cognito provides authentication, authorization, and user management for web and mobile applications.

**Two components:**

**1. User Pools (Authentication):**
- Sign up/sign in with email, phone, or username
- Social sign-in (Google, Facebook, Apple, Amazon)
- SAML and OIDC federation
- MFA support
- Password policies
- Email/SMS verification
- Custom auth flows (Lambda triggers)
- Returns JWT tokens (ID, Access, Refresh)

**2. Identity Pools (Authorization):**
- Exchange tokens for temporary AWS credentials
- Federated identities (User Pool, social, SAML)
- Define IAM roles for authenticated and unauthenticated users
- Fine-grained access control

**Flow:**
```
User → Sign in → User Pool → JWT tokens → 
Exchange JWT → Identity Pool → Temporary AWS credentials → 
Access AWS services (S3, DynamoDB, etc.)
```

---

### Q69. How do you optimize Lambda cold starts?
**Answer:**

1. **Provisioned Concurrency**: Pre-warm execution environments
2. **SnapStart** (Java): Snapshot-based initialization
3. **Smaller deployment package**: Remove unused dependencies
4. **Lambda Layers**: Share common dependencies
5. **Choose efficient runtime**: Python/Node.js start faster than Java/.NET
6. **Minimize init code**: Defer non-critical initialization
7. **Keep handler lean**: Import only what's needed
8. **ARM/Graviton**: `arm64` architecture — faster start, cheaper
9. **VPC optimization**: Use VPC-attached Lambda (improved in 2019+ — no extra cold start)
10. **Connection pooling**: Reuse connections across invocations

```python
# ✅ Good: Initialize outside handler (reused on warm starts)
import boto3
client = boto3.client('dynamodb')

def handler(event, context):
    return client.get_item(...)

# ❌ Bad: Initialize inside handler (every invocation)
def handler(event, context):
    client = boto3.client('dynamodb')  # Creates new client every time
    return client.get_item(...)
```

---

### Q70. What is AWS AppSync?
**Answer:**
AWS AppSync is a fully managed GraphQL API service.

**Features:**
- Real-time subscriptions (WebSocket)
- Offline data synchronization
- Fine-grained authorization (Cognito, IAM, API Key, OIDC, Lambda)
- Multiple data sources: DynamoDB, Lambda, RDS, HTTP, OpenSearch
- Caching (server-side)
- Conflict resolution for offline scenarios

**Comparison with API Gateway:**

| Feature | AppSync | API Gateway |
|---------|---------|-------------|
| **API style** | GraphQL | REST / HTTP / WebSocket |
| **Real-time** | Built-in subscriptions | WebSocket API needed |
| **Offline** | Built-in sync | Manual implementation |
| **Data sources** | Direct DynamoDB/RDS integration | Lambda integration |
| **Use case** | Mobile apps, real-time, complex data | Traditional REST APIs |

---

### Q71–Q80: Additional Serverless Questions

### Q71. What is AWS Lambda Powertools?
**Answer:**
Lambda Powertools is a developer toolkit for implementing best practices in Lambda (available for Python, Java, TypeScript, .NET).

**Features:**
- **Logger**: Structured JSON logging with correlation IDs
- **Tracer**: Simplified X-Ray tracing
- **Metrics**: Custom CloudWatch metrics
- **Event Handler**: API Gateway/ALB event routing
- **Idempotency**: Prevent duplicate processing
- **Batch Processing**: Handle SQS/Kinesis batch failures
- **Parameters**: SSM/Secrets Manager parameter caching
- **Validation**: Event schema validation

```python
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.event_handler import APIGatewayRestResolver
from aws_lambda_powertools.utilities.idempotency import idempotent

logger = Logger()
tracer = Tracer()
metrics = Metrics()
app = APIGatewayRestResolver()

@app.post("/orders")
@tracer.capture_method
@idempotent(persistence_store=dynamodb_store)
def create_order(order_data):
    logger.info("Creating order", extra={"order": order_data})
    metrics.add_metric(name="OrderCreated", unit="Count", value=1)
    return {"orderId": "123"}

@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics
def handler(event, context):
    return app.resolve(event, context)
```

---

### Q72. What is Amazon DynamoDB Streams with Lambda?
**Answer:**
DynamoDB Streams captures item-level changes and triggers Lambda functions for each change.

**Stream record contains:**
- `KEYS_ONLY`: Only the key attributes
- `NEW_IMAGE`: The entire item after modification
- `OLD_IMAGE`: The entire item before modification
- `NEW_AND_OLD_IMAGES`: Both before and after

**Common patterns:**
- Replicate data to another table/service
- Send notifications on data changes
- Maintain materialized views
- Aggregate/analytics pipeline
- Cross-region replication

```python
def handler(event, context):
    for record in event['Records']:
        if record['eventName'] == 'INSERT':
            new_item = record['dynamodb']['NewImage']
            # Process new item
        elif record['eventName'] == 'MODIFY':
            old_item = record['dynamodb']['OldImage']
            new_item = record['dynamodb']['NewImage']
            # Process change
        elif record['eventName'] == 'REMOVE':
            old_item = record['dynamodb']['OldImage']
            # Handle deletion
```

---

### Q73. What is Amazon SQS and how does it integrate with Lambda?
**Answer:**
Lambda can poll SQS queues via event source mapping.

**Configuration:**
```bash
aws lambda create-event-source-mapping \
  --function-name my-processor \
  --event-source-arn arn:aws:sqs:us-east-1:123456789012:my-queue \
  --batch-size 10 \
  --maximum-batching-window-in-seconds 5 \
  --function-response-types ReportBatchItemFailures
```

**Key settings:**
- **Batch size**: 1-10,000 messages per invocation
- **Batch window**: Wait up to 5 minutes to fill batch
- **Concurrency**: Standard queue: up to 1,000 Lambda instances. FIFO: one per message group.
- **Partial batch failure**: Report only failed message IDs

---

### Q74. What is AWS Fargate?
**Answer:**
AWS Fargate is a serverless compute engine for containers — runs ECS and EKS tasks without managing EC2 instances.

**Comparison with EC2 launch type:**

| Feature | Fargate | EC2 Launch Type |
|---------|---------|----------------|
| **Server management** | None | You manage EC2 fleet |
| **Scaling** | Per-task | Per-instance + per-task |
| **Pricing** | Per vCPU/memory/sec | Per EC2 instance |
| **Cost for steady workloads** | Higher | Lower (with RIs) |
| **Cost for variable workloads** | Lower | Higher |
| **GPU support** | No | Yes |
| **Startup speed** | ~30 seconds | Depends on instance launch |
| **Storage** | Ephemeral (20-200 GB) | EBS + instance store |

---

### Q75. What are Lambda function URLs?
**Answer:**
Lambda function URLs provide a dedicated HTTPS endpoint for your function without needing API Gateway.

```bash
aws lambda create-function-url-config \
  --function-name my-function \
  --auth-type NONE  # or AWS_IAM

# Returns: https://abc123.lambda-url.us-east-1.on.aws/
```

**When to use:**
- ✅ Simple webhooks
- ✅ Single-function microservices
- ✅ Quick prototyping

**When to use API Gateway instead:**
- ❌ Multiple Lambda functions behind one API
- ❌ Request validation, caching, throttling
- ❌ API keys and usage plans
- ❌ WAF integration

---

### Q76. What is Amazon SES (Simple Email Service)?
**Answer:**
SES is a cost-effective email service for sending and receiving emails.

**Features:**
- Send transactional, marketing, and notification emails
- Receive and process incoming emails
- High deliverability with reputation management
- Dedicated IPs
- Email templates
- Integration with Lambda for processing

**Pricing:** ~$0.10 per 1,000 emails

---

### Q77. What is AWS X-Ray integration with Lambda?
**Answer:**
X-Ray provides distributed tracing for Lambda functions.

**Enable:** Set `Tracing: Active` in function configuration

**Traces include:**
- Cold start duration
- Handler execution time
- Downstream calls (DynamoDB, S3, HTTP)
- Error/fault segments

```python
from aws_xray_sdk.core import patch_all
patch_all()  # Automatically trace boto3, requests, etc.

def handler(event, context):
    # X-Ray automatically traces this handler
    # and any AWS SDK calls made within
    table.get_item(Key={'id': '123'})  # Traced!
```

---

### Q78. What are Lambda Extensions?
**Answer:**
Lambda Extensions run alongside your function in the same execution environment. They can hook into the Lambda lifecycle for monitoring, security, and governance.

**Types:**
- **Internal extensions**: Run as threads within the function process
- **External extensions**: Run as separate processes in the execution environment

**Use cases:**
- Send logs to third-party services (Datadog, New Relic)
- Security agents
- Configuration management
- Secrets caching

**Lifecycle:** INIT → INVOKE (repeated) → SHUTDOWN

---

### Q79. What are Lambda environment variables and how are they secured?
**Answer:**
Environment variables pass configuration to Lambda functions without code changes.

```bash
aws lambda update-function-configuration \
  --function-name my-function \
  --environment Variables={DB_HOST=mydb.rds.amazonaws.com,DB_PORT=5432}
```

**Security:**
- Encrypted at rest using KMS (default service key or custom CMK)
- Decrypted automatically at function initialization
- Sensitive values: Use AWS Secrets Manager or SSM Parameter Store
- Never log environment variables containing secrets

```python
import os
db_host = os.environ['DB_HOST']
# For secrets, use Secrets Manager:
secret = boto3.client('secretsmanager').get_secret_value(SecretId='my-secret')
```

---

### Q80. What is the Lambda execution environment and resource limits?
**Answer:**

| Resource | Limit |
|----------|-------|
| Memory | 128 MB – 10,240 MB (1 MB increments) |
| vCPU | Proportional to memory (1,769 MB = 1 vCPU) |
| Timeout | 1 sec – 15 minutes |
| Deployment package (zipped) | 50 MB (direct) / 250 MB (unzipped from S3) |
| Container image | 10 GB |
| /tmp storage | 512 MB (default) – 10,240 MB |
| Environment variables | 4 KB total |
| Layers | 5 per function |
| Concurrent executions | 1,000 per region (adjustable) |
| Burst concurrency | 500-3,000 (varies by region) |
| Payload (synchronous) | 6 MB |
| Payload (asynchronous) | 256 KB |

---

## Section 4: RDS, Aurora & Databases

### Q81. What is Amazon RDS?
**Answer:**
Amazon Relational Database Service (RDS) is a managed database service for relational databases.

**Supported engines:**
- Amazon Aurora (MySQL/PostgreSQL compatible)
- MySQL
- PostgreSQL
- MariaDB
- Oracle
- Microsoft SQL Server

**Managed features:**
- Automated backups (35-day retention)
- Software patching
- Multi-AZ for high availability
- Read Replicas for read scaling
- Monitoring (CloudWatch, Enhanced Monitoring, Performance Insights)
- Encryption at rest and in transit
- Security Groups and IAM authentication

---

### Q82. What is Amazon Aurora?
**Answer:**
Amazon Aurora is AWS's cloud-native relational database, compatible with MySQL and PostgreSQL, offering up to 5x throughput of MySQL and 3x of PostgreSQL.

**Architecture:**
```
              Write                      Read
Client → Primary Instance ─── Aurora Storage (shared) ─── Read Replicas (up to 15)
              │                    (6 copies across 3 AZs)
              │                    Auto-healing, self-replicating
              ▼
        Failover to Replica (30 seconds)
```

**Key features:**
- **Storage**: Auto-scales from 10 GB to 128 TB
- **Replication**: 6 copies across 3 AZs (4/6 quorum writes, 3/6 quorum reads)
- **Failover**: Automatic, typically <30 seconds
- **Read Replicas**: Up to 15 (in-region), up to 5 cross-region
- **Backtrack**: Rewind database to a point in time without restore
- **Clone**: Create a full copy in minutes (copy-on-write)
- **Global Database**: Cross-region with <1 second replication lag
- **Serverless v2**: Auto-scales compute capacity

---

### Q83. What is the difference between RDS Multi-AZ and Read Replicas?
**Answer:**

| Feature | Multi-AZ | Read Replicas |
|---------|---------|---------------|
| **Purpose** | High availability | Read scalability |
| **Sync** | Synchronous replication | Asynchronous replication |
| **Failover** | Automatic (DNS update) | Manual promotion |
| **Read traffic** | No (standby only) | Yes (serve reads) |
| **Cross-region** | No (same region) | Yes |
| **Number** | 1 standby | Up to 5 (RDS) / 15 (Aurora) |
| **Cost** | 2x (running standby) | Per replica |
| **Endpoint** | Same DNS endpoint | Separate endpoint per replica |
| **Engine support** | All RDS engines | MySQL, PostgreSQL, MariaDB, Aurora |

**Aurora difference:**
- Aurora Read Replicas also serve as failover targets (priority-based)
- Aurora has Reader endpoint that load-balances across replicas

---

### Q84. How does RDS backup and restore work?
**Answer:**

**Automated backups:**
- Daily full snapshot + transaction logs (every 5 minutes)
- Point-in-time recovery (PITR) to any second within retention period
- Retention: 0-35 days (0 = disabled)
- Stored in S3 (managed by AWS)
- Taken during backup window (brief I/O pause for single-AZ)

**Manual snapshots:**
- User-initiated, kept until explicitly deleted
- Can be shared across accounts or regions
- Used for long-term retention beyond 35 days

**Restore:**
- Restores to a NEW RDS instance (new endpoint)
- PITR restores to any second within retention window
- Snapshot restore creates instance from specific snapshot

**Aurora-specific:**
- **Backtrack**: Rewind in-place (no new instance needed)
  ```bash
  aws rds backtrack-db-cluster --db-cluster-identifier my-cluster \
    --backtrack-to 2026-04-13T10:00:00Z
  ```
- **Clone**: Create a full copy using copy-on-write (fast, space-efficient)

---

### Q85. What is Amazon Aurora Serverless v2?
**Answer:**
Aurora Serverless v2 automatically scales compute capacity in fine-grained increments based on application demand.

**Key features:**
- Scales in increments of 0.5 ACU (Aurora Capacity Units)
- Minimum: 0.5 ACU, Maximum: 128 ACU
- Scales in seconds (not minutes like v1)
- Can mix with provisioned instances
- Supports all Aurora features (Global Database, Read Replicas, etc.)

**1 ACU ≈ 2 GB of memory + corresponding CPU and networking**

**When to use:**
- ✅ Variable/unpredictable workloads
- ✅ Development/test environments
- ✅ Multi-tenant applications
- ✅ Applications with idle periods

**When NOT to use:**
- ❌ Steady-state high-utilization workloads (provisioned is cheaper)
- ❌ Workloads requiring exact capacity planning

---

### Q86. What is Amazon DynamoDB?
**Answer:**
DynamoDB is a fully managed NoSQL database offering single-digit millisecond performance at any scale.

**Key features:**
- **Key-value and document data model**
- **Automatic scaling** (on-demand or provisioned capacity)
- **Global Tables**: Multi-region, multi-master replication
- **DynamoDB Streams**: Change data capture
- **DAX**: In-memory caching (microsecond latency)
- **TTL**: Automatic item expiration
- **Transactions**: ACID transactions across multiple items/tables
- **Point-in-Time Recovery**: 35-day continuous backups
- **On-Demand Backup**: Manual backups retained until deleted

**Capacity modes:**
| Mode | Pricing | Use Case |
|------|---------|----------|
| **On-Demand** | Pay per request | Unpredictable traffic, new tables |
| **Provisioned** | Pay for reserved RCU/WCU | Predictable traffic, cost optimization |

**RCU/WCU:**
- 1 WCU = 1 write per second for items up to 1 KB
- 1 RCU = 1 strongly consistent read per second for items up to 4 KB
- 1 RCU = 2 eventually consistent reads per second for items up to 4 KB

---

### Q87. What is Amazon ElastiCache?
**Answer:**
ElastiCache is a managed in-memory caching service supporting Redis and Memcached.

**Redis vs. Memcached:**

| Feature | Redis | Memcached |
|---------|-------|-----------|
| **Data structures** | Strings, lists, sets, hashes, sorted sets, streams | Simple key-value |
| **Persistence** | Yes (RDB + AOF) | No |
| **Replication** | Yes (Multi-AZ with auto-failover) | No |
| **Clustering** | Yes (sharding) | Yes (auto-discovery) |
| **Pub/Sub** | Yes | No |
| **Transactions** | Yes | No |
| **Lua scripting** | Yes | No |
| **Backup/Restore** | Yes | No |
| **Use case** | Complex caching, session store, real-time analytics | Simple caching, multi-threaded |

**Caching strategies:**
1. **Lazy Loading**: Load into cache on cache miss
2. **Write-Through**: Write to cache when writing to DB
3. **Write-Behind**: Write to cache, async write to DB
4. **TTL**: Set expiration to prevent stale data

---

### Q88. What is Amazon MemoryDB for Redis?
**Answer:**
MemoryDB is a durable, Redis-compatible, in-memory database service (not just a cache).

**MemoryDB vs. ElastiCache for Redis:**

| Feature | MemoryDB | ElastiCache |
|---------|----------|-------------|
| **Purpose** | Primary database | Cache layer |
| **Durability** | Durable (Multi-AZ transaction log) | Data loss possible on failure |
| **Consistency** | Strong consistency within AZ | Eventual consistency for replicas |
| **Use case** | Replace Redis + database combo | Caching in front of a database |
| **Performance** | Microsecond reads, single-digit ms writes | Microsecond reads and writes |

---

### Q89. What is Amazon Redshift?
**Answer:**
Amazon Redshift is a fully managed data warehouse for analytics (OLAP) using columnar storage and massively parallel processing (MPP).

**Key features:**
- Columnar storage (efficient for analytics queries)
- MPP architecture (queries distributed across nodes)
- Spectrum: Query data in S3 without loading
- Concurrency Scaling: Handle burst read traffic
- Materialized Views: Pre-computed query results
- ML: Run ML models using SQL (PREDICT)
- Data Sharing: Share data across Redshift clusters
- Serverless: Auto-scaling, pay per query

**Redshift vs. RDS/Aurora:**

| Feature | Redshift | RDS/Aurora |
|---------|----------|-----------|
| **Workload** | OLAP (analytics) | OLTP (transactions) |
| **Storage** | Columnar | Row-based |
| **Scale** | Petabytes | Terabytes |
| **Query pattern** | Complex aggregations | Simple CRUD |
| **Loading** | Batch loads (COPY) | Real-time inserts |

---

### Q90. What is Amazon DocumentDB?
**Answer:**
Amazon DocumentDB is a MongoDB-compatible document database.

**Key features:**
- MongoDB API compatible (3.6, 4.0, 5.0)
- Separated storage and compute (like Aurora)
- Storage auto-scales to 128 TB
- 6 copies across 3 AZs
- Up to 15 read replicas
- Continuous backup to S3 with PITR

**When to use DocumentDB vs. MongoDB on EC2:**
- ✅ DocumentDB: Managed, auto-scaling, integrated with AWS
- ✅ MongoDB on EC2: Full MongoDB feature set, community edition, more control

---

### Q91. What is Amazon Keyspaces?
**Answer:**
Amazon Keyspaces is a managed Apache Cassandra-compatible database.

**Key features:**
- Cassandra Query Language (CQL) compatible
- Serverless (pay per read/write)
- Automatic scaling
- Multi-region replication
- Encryption at rest with KMS
- Point-in-time recovery

---

### Q92. What is Amazon Neptune?
**Answer:**
Amazon Neptune is a managed graph database supporting property graph (Gremlin) and RDF (SPARQL).

**Use cases:**
- Social networking (friend recommendations)
- Fraud detection (transaction patterns)
- Knowledge graphs
- Network management
- Identity graphs

---

### Q93. What is Amazon Timestream?
**Answer:**
Amazon Timestream is a managed time-series database.

**Use cases:**
- IoT sensor data
- DevOps metrics
- Application telemetry
- Industrial telemetry
- Click-stream analytics

**Features:**
- Automatic data tiering (in-memory → magnetic)
- Built-in time-series analytics functions
- 1,000x faster, 1/10th cost of relational databases for time-series

---

### Q94. What is Amazon QLDB (Quantum Ledger Database)?
**Answer:**
QLDB is a fully managed ledger database providing a transparent, immutable, and cryptographically verifiable transaction log.

**Key features:**
- Immutable journal (append-only)
- Cryptographic verification (hash chain)
- SQL-like API (PartiQL)
- Serverless (auto-scaling)

**Use cases:**
- Financial transactions (audit trail)
- Supply chain tracking
- Registration/licensing systems
- Any system requiring verifiable history

**QLDB vs. DynamoDB:**
- QLDB: When you need immutable, verifiable history
- DynamoDB: General-purpose NoSQL

---

### Q95. What is RDS Proxy?
**Answer:**
RDS Proxy is a fully managed database proxy for RDS and Aurora that pools and shares database connections.

**Key benefits:**
- **Connection pooling**: Reduces database connections (Lambda → RDS pattern)
- **Failover**: Faster failover (60% reduction)
- **Security**: IAM authentication, Secrets Manager integration
- **Resilience**: Handles connection draining during failover

**When to use:**
- Lambda functions connecting to RDS/Aurora (Lambda creates many connections)
- Applications with many short-lived connections
- When you want faster failover

```
Lambda functions (hundreds of instances)
    ↓
RDS Proxy (pools connections: hundreds → few dozen)
    ↓
RDS/Aurora (handles fewer, longer-lived connections)
```

---

### Q96. What is Amazon Aurora Global Database?
**Answer:**
Aurora Global Database provides cross-region replication with sub-second data replication.

**Features:**
- Primary region: Read/write
- Up to 5 secondary regions: Read-only
- Replication lag: <1 second
- Managed planned failover: Switch primary region
- Unplanned failover: Promote secondary (RPO < 1s, RTO < 1 min)
- Write forwarding: Secondary regions can forward writes to primary

**Use cases:**
- Global applications requiring low-latency reads
- Disaster recovery across regions
- Data sovereignty (read replicas in specific regions)

---

### Q97. How do you choose the right AWS database service?
**Answer:**

| Requirement | Service |
|-------------|---------|
| Relational, SQL, OLTP | RDS (MySQL, PostgreSQL) or Aurora |
| High-performance relational | Aurora |
| NoSQL key-value/document | DynamoDB |
| In-memory caching | ElastiCache (Redis/Memcached) |
| In-memory durable database | MemoryDB for Redis |
| Data warehouse (OLAP) | Redshift |
| Document DB (MongoDB compat.) | DocumentDB |
| Graph database | Neptune |
| Time-series | Timestream |
| Ledger/immutable | QLDB |
| Wide-column (Cassandra) | Keyspaces |
| Search/analytics | OpenSearch |
| Petabyte-scale NoSQL | DynamoDB or Keyspaces |

---

### Q98. What is DynamoDB Global Tables?
**Answer:**
Global Tables provide multi-region, multi-active replication for DynamoDB.

**Features:**
- Writes in any region propagated to all regions
- Replication lag: Typically <1 second
- Conflict resolution: Last writer wins (based on timestamp)
- No application changes needed
- Automatic failover

**Requirements:**
- DynamoDB Streams must be enabled
- Same table name and key schema in all regions
- On-demand or provisioned capacity (independent per region)

---

### Q99. What is DynamoDB DAX (DynamoDB Accelerator)?
**Answer:**
DAX is a fully managed, in-memory cache for DynamoDB providing microsecond read latency.

**Key features:**
- Microsecond latency (vs. single-digit millisecond for DynamoDB)
- Compatible with DynamoDB API (drop-in replacement)
- Write-through cache
- Cluster-based (1 primary + up to 10 read replicas)
- Item and query/scan result caching

**When to use:**
- ✅ Read-heavy workloads
- ✅ Repeated reads of same items
- ✅ Latency-sensitive applications
- ❌ Write-heavy workloads (DAX doesn't help)
- ❌ Strongly consistent reads (DAX returns eventually consistent)

---

### Q100–Q110: Additional Database Questions

### Q100. What is Amazon RDS Blue/Green Deployments?
**Answer:**
Blue/Green Deployments create a staging environment (green) that mirrors your production database (blue) for testing changes.

**Process:**
1. Create Blue/Green Deployment (clones production)
2. Make changes to green environment (engine upgrade, parameter changes, schema changes)
3. Test green environment
4. Switch over: Promotes green to production (typically <1 minute downtime)
5. Rollback: Switch back if issues

**Benefits:**
- Safer database upgrades
- Minimal downtime (<1 minute)
- Easy rollback
- Test changes before production

---

### Q101. What is Amazon OpenSearch Service (formerly Elasticsearch)?
**Answer:**
Managed service for search, log analytics, and real-time application monitoring using OpenSearch/Elasticsearch.

**Use cases:**
- Full-text search
- Log analytics (with Logstash/Fluentd)
- Application performance monitoring
- Security analytics (SIEM)
- Business analytics dashboards (OpenSearch Dashboards)

**Features:**
- UltraWarm: Warm storage tier (3x cheaper)
- Cold storage: S3-backed (cheapest)
- Cross-cluster search and replication
- Serverless option available

---

### Q102. What are DynamoDB Single-Table Design best practices?
**Answer:**
Single-table design stores multiple entity types in one DynamoDB table, leveraging GSIs for different access patterns.

**Key concepts:**
- Use generic key names: `PK` (partition key), `SK` (sort key)
- Prefix keys with entity type: `USER#123`, `ORDER#456`
- Use GSIs to support additional access patterns
- Overload GSI keys for different entities

```
PK              | SK             | GSI1PK          | GSI1SK
USER#123        | PROFILE        | EMAIL#a@b.com   | USER#123
USER#123        | ORDER#001      | ORDER#001       | 2026-04-13
USER#123        | ORDER#002      | ORDER#002       | 2026-04-12
PRODUCT#456     | DETAILS        | CAT#Electronics | PRODUCT#456
```

---

### Q103. What is Amazon RDS Custom?
**Answer:**
RDS Custom gives you full admin access to the underlying OS and database, while still providing RDS automation.

**Available for:** Oracle and SQL Server

**Use cases:**
- Install custom patches/software
- Modify database configuration files
- Access OS-level logs
- Run custom scripts
- BYOL (Bring Your Own License) scenarios

**Difference from regular RDS:** You can SSH into the instance and customize the OS, but AWS still manages backups, patching automation, and high availability.

---

### Q104. What is Amazon ElastiCache Serverless?
**Answer:**
ElastiCache Serverless automatically creates and manages a cache that scales elastically without capacity planning.

**Features:**
- No nodes to manage
- Scales automatically based on demand
- Pay for data stored and compute used
- Multi-AZ by default
- Available for Redis and Memcached

---

### Q105. How do you encrypt data in RDS?
**Answer:**

**At rest:**
- Enable encryption at creation (cannot enable on existing unencrypted DB)
- Uses AWS KMS (AES-256)
- Encrypts: storage, snapshots, backups, read replicas, logs
- To encrypt existing DB: create encrypted snapshot → restore from snapshot

**In transit:**
- SSL/TLS connections
- Download RDS certificate bundle
- Enforce SSL via parameter group: `rds.force_ssl = 1`

```bash
# Connect with SSL
psql "host=mydb.xxx.rds.amazonaws.com dbname=mydb user=admin sslmode=verify-full sslrootcert=rds-ca-bundle.pem"
```

---

### Q106. What is Performance Insights for RDS?
**Answer:**
Performance Insights is a database performance monitoring tool that visualizes database load.

**Features:**
- **Database load**: Visualize active sessions over time
- **Top SQL**: Identify most resource-consuming queries
- **Wait events**: See what queries are waiting for (CPU, I/O, lock, etc.)
- **Dimensions**: Slice by SQL, host, user, wait event
- **Retention**: 7 days (free) or 2 years (paid)

**Interpreting the dashboard:**
```
Load above max vCPU line → Database is overloaded
Dominant wait event = CPU → Need more compute
Dominant wait event = I/O → Need faster storage
Dominant wait event = Lock → Contention issues
```

---

### Q107. What is Amazon Aurora Machine Learning?
**Answer:**
Aurora ML allows you to invoke ML models directly from SQL queries.

**Integrations:**
- Amazon SageMaker: Custom ML models
- Amazon Comprehend: Sentiment analysis, entity recognition
- Amazon Bedrock: Foundation models

```sql
-- Sentiment analysis using Comprehend
SELECT review_text,
       aws_comprehend.detect_sentiment(review_text, 'en') as sentiment
FROM product_reviews;

-- Custom SageMaker model
SELECT aws_sagemaker.invoke_endpoint(
    'my-model-endpoint',
    feature1, feature2, feature3
) as prediction
FROM customer_data;
```

---

### Q108. What is Database Migration Service (DMS)?
**Answer:**
AWS DMS migrates databases to AWS with minimal downtime.

**Features:**
- Supports homogeneous (MySQL→MySQL) and heterogeneous (Oracle→PostgreSQL) migrations
- Continuous replication (CDC — Change Data Capture)
- Schema Conversion Tool (SCT) for heterogeneous migrations
- Supports: Oracle, SQL Server, MySQL, PostgreSQL, MongoDB, SAP, DynamoDB, S3, and more

**Migration process:**
```
Source DB → Replication Instance (DMS) → Target DB
    └─── Full load ──────────────────────→
    └─── Ongoing replication (CDC) ───────→
```

---

### Q109. What are DynamoDB Transactions?
**Answer:**
DynamoDB transactions provide ACID guarantees across multiple items and tables.

**Operations:**
- `TransactWriteItems`: Up to 100 write actions atomically
- `TransactGetItems`: Up to 100 read actions atomically

```python
dynamodb.transact_write_items(
    TransactItems=[
        {
            'Put': {
                'TableName': 'Orders',
                'Item': {'orderId': {'S': 'ORD-001'}, ...}
            }
        },
        {
            'Update': {
                'TableName': 'Inventory',
                'Key': {'productId': {'S': 'PROD-123'}},
                'UpdateExpression': 'SET quantity = quantity - :qty',
                'ConditionExpression': 'quantity >= :qty',
                'ExpressionAttributeValues': {':qty': {'N': '1'}}
            }
        }
    ]
)
```

**Cost:** 2x the WCU/RCU of non-transactional operations.

---

### Q110. What is Amazon Aurora I/O-Optimized?
**Answer:**
Aurora I/O-Optimized is a pricing configuration that eliminates I/O charges for I/O-intensive workloads.

**Comparison:**

| Feature | Aurora Standard | Aurora I/O-Optimized |
|---------|----------------|---------------------|
| I/O charges | Pay per I/O request | No I/O charges |
| Compute cost | Standard | ~30% higher |
| Storage cost | Standard | Standard |
| Best for | Low-moderate I/O | I/O-intensive (>25% of DB cost is I/O) |

**When to choose I/O-Optimized:**
- When I/O costs are >25% of your total Aurora bill
- Write-heavy workloads
- Predictable pricing preferred

---

## Section 5: ECS, EKS & Containers

### Q111. What is Amazon ECS (Elastic Container Service)?
**Answer:**
ECS is AWS's managed container orchestration service.

**Components:**
- **Cluster**: Logical grouping of tasks/services
- **Task Definition**: Blueprint (Docker image, CPU, memory, ports, env vars)
- **Task**: Running instance of a Task Definition
- **Service**: Maintains desired count of tasks, integrates with ALB
- **Container Instance**: EC2 instance with ECS agent (EC2 launch type only)

**Launch types:**

| Feature | EC2 Launch Type | Fargate |
|---------|----------------|---------|
| Infrastructure | You manage EC2 instances | AWS managed |
| Pricing | Per EC2 instance | Per vCPU + memory |
| GPU | Yes | No |
| Control | Full OS access | No OS access |
| Best for | Steady-state, GPU, cost-optimized | Variable, serverless |

---

### Q112. What is Amazon EKS (Elastic Kubernetes Service)?
**Answer:**
EKS is AWS's managed Kubernetes service.

**Key features:**
- Managed control plane (highly available across 3 AZs)
- Supports EC2 and Fargate node types
- Compatible with standard Kubernetes tools (kubectl, Helm)
- Add-ons: CoreDNS, kube-proxy, VPC CNI, EBS CSI driver
- Integration with ALB (Ingress Controller), IAM, CloudWatch

**ECS vs. EKS:**

| Feature | ECS | EKS |
|---------|-----|-----|
| Orchestrator | AWS proprietary | Kubernetes |
| Learning curve | Lower | Higher |
| Portability | AWS only | Multi-cloud |
| Ecosystem | AWS-native | Kubernetes ecosystem |
| Cost (control plane) | Free | $0.10/hour (~$73/month) |
| Best for | AWS-centric teams | Kubernetes-experienced teams, multi-cloud |

---

### Q113. What is Amazon ECR (Elastic Container Registry)?
**Answer:**
ECR is AWS's managed Docker container registry.

**Features:**
- Private and public repositories
- Image scanning (vulnerability detection)
- Image lifecycle policies (auto-delete old images)
- Cross-region and cross-account replication
- OCI artifact support (Helm charts, etc.)
- Encryption at rest with KMS

```bash
# Authenticate Docker to ECR
aws ecr get-login-password | docker login --username AWS --password-stdin 123456789012.dkr.ecr.us-east-1.amazonaws.com

# Build, tag, push
docker build -t my-app .
docker tag my-app:latest 123456789012.dkr.ecr.us-east-1.amazonaws.com/my-app:latest
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/my-app:latest
```

---

### Q114. How does ECS Service Auto Scaling work?
**Answer:**

**Scaling dimensions:**
- Target Tracking: Maintain metric at target (e.g., CPU at 50%)
- Step Scaling: Scale based on CloudWatch alarm thresholds
- Scheduled Scaling: Time-based

**Common metrics:**
- `ECSServiceAverageCPUUtilization`
- `ECSServiceAverageMemoryUtilization`
- `ALBRequestCountPerTarget`
- Custom CloudWatch metrics

```bash
# Register scalable target
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --resource-id service/my-cluster/my-service \
  --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 2 --max-capacity 20

# Target tracking policy
aws application-autoscaling put-scaling-policy \
  --service-namespace ecs \
  --resource-id service/my-cluster/my-service \
  --scalable-dimension ecs:service:DesiredCount \
  --policy-name cpu-tracking \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration '{
    "TargetValue": 50.0,
    "PredefinedMetricSpecification": {
      "PredefinedMetricType": "ECSServiceAverageCPUUtilization"
    }
  }'
```

---

### Q115. What is ECS Anywhere and EKS Anywhere?
**Answer:**

**ECS Anywhere:**
- Run ECS tasks on your on-premises servers
- Install ECS agent on external instances
- Managed from AWS Console/CLI
- Use case: Hybrid deployments, data sovereignty

**EKS Anywhere:**
- Run Kubernetes on your own infrastructure
- Based on EKS Distro (same Kubernetes distribution)
- Supports VMware vSphere, bare metal, CloudStack, Nutanix
- Optional EKS Connector for unified management

---

### Q116. What is AWS Copilot CLI?
**Answer:**
AWS Copilot is a CLI tool that simplifies building, deploying, and managing containerized applications on ECS and Fargate.

```bash
# Initialize application
copilot init --app my-app --name api --type "Load Balanced Web Service" \
  --dockerfile ./Dockerfile --deploy

# Common commands
copilot svc deploy          # Deploy service
copilot svc status          # Check service health
copilot svc logs --follow   # View logs
copilot env init            # Create environment (dev, staging, prod)
copilot pipeline init       # Set up CI/CD pipeline
```

**Service types:**
- Load Balanced Web Service (ALB + Fargate)
- Backend Service (internal, service discovery)
- Request-Driven Web Service (App Runner)
- Worker Service (SQS queue processor)
- Scheduled Job (cron-like tasks)

---

### Q117–Q130: Additional Container Questions

### Q117. What is ECS Service Connect?
**Answer:**
Service Connect provides service mesh capabilities for ECS services using AWS Cloud Map for service discovery.

**Features:**
- Service-to-service communication
- Client-side load balancing
- Automatic retries
- Connection draining
- Observability (metrics to CloudWatch)

**Advantage over App Mesh:** Simpler setup, no sidecar proxy configuration needed.

---

### Q118. What is AWS App Mesh?
**Answer:**
App Mesh is a service mesh that provides application-level networking using Envoy proxy.

**Features:**
- Traffic management (routing, retries, timeouts)
- Observability (metrics, logs, traces)
- mTLS encryption
- Works with ECS, EKS, EC2

**When to use App Mesh vs. Service Connect:**
- **Service Connect**: Simple ECS-to-ECS communication
- **App Mesh**: Complex routing rules, multi-platform (ECS + EKS + EC2), advanced traffic management

---

### Q119. How do you implement Blue/Green deployments for ECS?
**Answer:**

**Using CodeDeploy:**
1. Create two target groups (blue and green)
2. ALB initially routes to blue target group
3. Deploy new version to green target group
4. CodeDeploy shifts traffic: all-at-once, linear, or canary
5. Rollback if health checks fail

```yaml
# appspec.yml
version: 0.0
Resources:
  - TargetService:
      Type: AWS::ECS::Service
      Properties:
        TaskDefinition: "arn:aws:ecs:us-east-1:123456789012:task-definition/my-task:2"
        LoadBalancerInfo:
          ContainerName: "my-app"
          ContainerPort: 8080
Hooks:
  - AfterAllowTestTraffic: "arn:aws:lambda:...:function:RunTests"
```

---

### Q120. What is EKS Pod Identity?
**Answer:**
EKS Pod Identity simplifies giving Kubernetes pods access to AWS services (replacing IRSA — IAM Roles for Service Accounts).

**Advantages over IRSA:**
- No OIDC provider setup needed
- Simpler configuration
- Cross-account support without trust policy changes
- AWS manages the credential injection

```bash
# Create pod identity association
aws eks create-pod-identity-association \
  --cluster-name my-cluster \
  --namespace default \
  --service-account my-sa \
  --role-arn arn:aws:iam::123456789012:role/my-pod-role
```

---

### Q121–Q130: Quick Container Questions

### Q121. What is the difference between ECS tasks and services?
**Answer:**
- **Task**: A single running instance of a task definition (like `docker run`)
- **Service**: Manages multiple tasks, maintains desired count, integrates with load balancer (like `docker-compose` with scaling)

### Q122. What is ECS Exec?
**Answer:** Provides interactive shell access to running containers (like `kubectl exec`) using SSM Session Manager. No SSH or bastion needed.

### Q123. What is ECS task placement strategy?
**Answer:** Controls how tasks are placed on EC2 instances:
- **binpack**: Fill one instance before using another (cost savings)
- **spread**: Distribute across instances/AZs (availability)
- **random**: Random placement

### Q124. What is Bottlerocket?
**Answer:** AWS's purpose-built Linux OS for running containers. Minimal OS footprint, auto-updates, immutable infrastructure. Used with ECS and EKS.

### Q125. What is AWS Proton?
**Answer:** Managed service for platform teams to define, deploy, and manage container/serverless infrastructure templates that developers can self-service deploy.

### Q126. What is Amazon ECS task networking?
**Answer:**
- **awsvpc**: Each task gets its own ENI (own IP in VPC). Default for Fargate.
- **bridge**: Docker bridge networking (EC2 only)
- **host**: Host networking (EC2 only)
- **none**: No networking

### Q127. What is EKS Karpenter?
**Answer:** Open-source node provisioner for Kubernetes. Automatically provisions right-sized EC2 instances (or Fargate) for unschedulable pods. More flexible and faster than Cluster Autoscaler.

### Q128. What is AWS App2Container?
**Answer:** Tool that automatically containerizes existing Java and .NET applications running on-premises or on EC2, generating Dockerfiles and deployment artifacts.

### Q129. What are ECS capacity providers?
**Answer:** Define how tasks get capacity — can use Fargate, Fargate Spot, EC2 ASG, or a mix. Define capacity provider strategies with weights and base counts.

### Q130. How do you implement secrets in ECS/EKS?
**Answer:**
- **ECS**: Reference Secrets Manager or SSM Parameter Store in task definition
- **EKS**: Kubernetes Secrets, AWS Secrets Manager CSI driver, External Secrets Operator

---

## Section 6: SQS, SNS, EventBridge & Messaging

### Q131. What is Amazon SQS?
**Answer:**
SQS is a fully managed message queuing service for decoupling application components.

**Queue types:**

| Feature | Standard Queue | FIFO Queue |
|---------|---------------|------------|
| **Throughput** | Unlimited | 3,000 msg/s (with batching) / 300 msg/s (without) |
| **Ordering** | Best-effort | Guaranteed FIFO |
| **Delivery** | At-least-once (may duplicate) | Exactly-once (deduplication) |
| **Use case** | High throughput, order not critical | Order-critical, no duplicates |

**Key features:**
- **Visibility timeout**: Message hidden while processing (0s-12hr, default 30s)
- **Long polling**: Reduce empty responses (WaitTimeSeconds: 1-20s)
- **Dead Letter Queue**: Capture failed messages after max receive count
- **Delay queue**: Delay message delivery (0-15 min)
- **Max message size**: 256 KB (use SQS Extended for up to 2 GB via S3)
- **Retention**: 1 minute to 14 days (default 4 days)

---

### Q132. What is Amazon SNS?
**Answer:**
SNS is a fully managed pub/sub messaging service.

**Components:**
- **Topic**: Communication channel
- **Publisher**: Sends messages to a topic
- **Subscriber**: Receives messages from a topic

**Subscriber types:**
- SQS, Lambda, HTTP/S, Email, SMS, Kinesis Firehose, Mobile Push

**SNS topic types:**
- **Standard**: High throughput, at-least-once delivery
- **FIFO**: Ordered, exactly-once delivery (SQS FIFO subscribers only)

**Common pattern — Fan-out:**
```
S3 Event → SNS Topic → SQS Queue 1 (processing)
                     → SQS Queue 2 (analytics)
                     → Lambda (notification)
```

---

### Q133. What is the SQS + SNS fan-out pattern?
**Answer:**
Fan-out sends a single message to multiple consumers using SNS with SQS subscribers.

```
                  ┌→ SQS Queue A → Consumer A (Order Processing)
Publisher → SNS ──┼→ SQS Queue B → Consumer B (Analytics)
                  └→ SQS Queue C → Consumer C (Notification)
```

**Benefits:**
- Decouple publishers from consumers
- Add/remove consumers without changing publisher
- Each consumer processes independently at its own pace
- Dead Letter Queues per consumer for fault isolation

**Message filtering:**
```json
// SQS subscription filter: Only receive orders > $100
{
  "FilterPolicy": {
    "order_type": ["premium"],
    "amount": [{"numeric": [">", 100]}]
  }
}
```

---

### Q134. What is Amazon EventBridge Pipes?
**Answer:**
EventBridge Pipes provides point-to-point integrations between event producers and consumers with filtering, enrichment, and transformation.

```
Source → Filter → Enrichment → Target
(SQS)   (Event    (Lambda/     (Step Functions)
         pattern)   API call)
```

**Supported sources:** SQS, DynamoDB Streams, Kinesis, Kafka, MQ
**Supported targets:** Lambda, Step Functions, SQS, SNS, EventBridge, API Gateway, and more

**Difference from EventBridge Rules:**
- **Rules**: Event bus → multiple targets (fan-out)
- **Pipes**: Source → single target (point-to-point with enrichment)

---

### Q135. What is Amazon Kinesis?
**Answer:**
Kinesis is a platform for real-time streaming data.

**Services:**

| Service | Purpose | Use Case |
|---------|---------|----------|
| **Kinesis Data Streams** | Real-time data streaming | Custom processing, real-time analytics |
| **Kinesis Data Firehose** | Load streaming data to destinations | ETL to S3, Redshift, OpenSearch |
| **Kinesis Data Analytics** | SQL/Flink on streaming data | Real-time dashboards, anomaly detection |
| **Kinesis Video Streams** | Video stream processing | Security cameras, ML on video |

**Kinesis Data Streams vs. SQS:**

| Feature | Kinesis | SQS |
|---------|---------|-----|
| **Message retention** | 24hr–365 days | 1 min–14 days |
| **Ordering** | Per-shard | FIFO queues only |
| **Consumers** | Multiple (fan-out) | Single consumer per message |
| **Replay** | Yes (reprocess data) | No |
| **Throughput** | Provisioned (per shard) or on-demand | Unlimited |
| **Use case** | Real-time analytics, log aggregation | Decoupling, task queues |

---

### Q136. What is Amazon MQ?
**Answer:**
Amazon MQ is a managed message broker for Apache ActiveMQ and RabbitMQ.

**When to use Amazon MQ vs. SQS/SNS:**
- **Amazon MQ**: Migrating from on-premises using JMS, AMQP, MQTT, STOMP, OpenWire
- **SQS/SNS**: New cloud-native applications (simpler, more scalable)

**Amazon MQ is for:** Applications that need specific messaging protocols or are migrating existing message brokers.

---

### Q137. What is Amazon MSK (Managed Streaming for Apache Kafka)?
**Answer:**
MSK is a fully managed Apache Kafka service.

**Features:**
- Apache Kafka compatible
- Automatic broker replacement on failure
- Encryption at rest and in transit
- VPC-native networking
- Integration with Lambda, Kinesis Data Analytics, S3

**MSK vs. Kinesis Data Streams:**

| Feature | MSK (Kafka) | Kinesis |
|---------|-------------|---------|
| **Protocol** | Kafka native | AWS proprietary |
| **Portability** | Multi-cloud (Kafka compatible) | AWS only |
| **Management** | More operational overhead | Fully serverless option |
| **Ecosystem** | Rich Kafka ecosystem | AWS integrations |
| **Best for** | Kafka-experienced teams | AWS-native teams |

**MSK Serverless:** No capacity planning, pay per throughput.

---

### Q138–Q150: Additional Messaging Questions

### Q138. What is SQS message deduplication?
**Answer:**
- **FIFO queues**: Content-based deduplication (SHA-256 hash) or message deduplication ID
- **Deduplication interval**: 5 minutes
- **Standard queues**: No built-in deduplication — handle in application

### Q139. What is SQS message grouping?
**Answer:** FIFO queues use `MessageGroupId` to ensure messages within a group are processed in order. Different groups can be processed in parallel.

### Q140. What is SNS message filtering?
**Answer:** Subscribers can define filter policies to receive only relevant messages:
```json
{"event_type": ["order_placed"], "amount": [{"numeric": [">", 50]}]}
```
Reduces processing and cost by filtering at SNS level.

### Q141. What is the EventBridge Scheduler?
**Answer:** Serverless scheduler for creating, running, and managing scheduled tasks. Supports one-time and recurring schedules with precise timing (1-minute granularity). Replaces CloudWatch Events for scheduling.

### Q142. What is EventBridge Archive and Replay?
**Answer:** Archive events for retention (indefinite or specified period). Replay archived events to an event bus for reprocessing. Use case: Debugging, recovering from failures, testing.

### Q143. What is Kinesis Data Firehose?
**Answer:** Fully managed service for loading streaming data into destinations:
- S3, Redshift, OpenSearch, Splunk, HTTP endpoints
- Built-in transformation with Lambda
- Near real-time (60-second buffer minimum)
- No administration — auto-scales

### Q144. What are Kinesis enhanced fan-out consumers?
**Answer:** Dedicated 2 MB/s throughput per consumer per shard (vs. shared 2 MB/s for standard consumers). Use `SubscribeToShard` API. Cost: Additional per-consumer charge.

### Q145. How do you handle poison messages in SQS?
**Answer:**
1. Set `maxReceiveCount` on the queue (e.g., 3)
2. Configure a Dead Letter Queue (DLQ)
3. After 3 failed processing attempts, message moves to DLQ
4. Monitor DLQ for messages
5. Investigate and reprocess or discard

### Q146. What is the difference between push and pull delivery in AWS messaging?
**Answer:**
- **Push**: SNS pushes to subscribers (Lambda, HTTP, SQS)
- **Pull**: SQS consumers poll the queue (Lambda event source mapping polls on your behalf)
- **Push (streaming)**: Kinesis enhanced fan-out pushes to consumers

### Q147. What is Amazon AppFlow?
**Answer:** Managed integration service for transferring data between SaaS apps (Salesforce, SAP, Slack, etc.) and AWS services (S3, Redshift) — no code.

### Q148. What is Amazon EventBridge Schema Registry?
**Answer:** Automatically discovers and stores event schemas. Generates code bindings (Java, Python, TypeScript) for type-safe event handling.

### Q149. How do you implement exactly-once processing with SQS?
**Answer:**
- Use FIFO queue (exactly-once delivery)
- For Standard queues: Implement idempotency in consumer (track processed message IDs in DynamoDB)
- Use Lambda's built-in deduplication with `ReportBatchItemFailures`

### Q150. What is SQS Long Polling vs. Short Polling?
**Answer:**
- **Short polling** (default): Returns immediately, may return empty response
- **Long polling**: Waits up to 20 seconds for messages (reduces API calls, saves cost)
- Enable: Set `WaitTimeSeconds` to 1-20 on `ReceiveMessage` or queue attribute

---

## Section 7: CloudFormation, CDK & IaC

### Q151. What is AWS CloudFormation?
**Answer:**
CloudFormation is AWS's Infrastructure as Code (IaC) service that provisions resources using declarative JSON/YAML templates.

**Template structure:**
```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: My Stack
Parameters:         # Input values
  InstanceType:
    Type: String
    Default: t3.micro
Mappings:           # Static key-value lookup
  RegionMap:
    us-east-1:
      AMI: ami-12345678
Conditions:         # Conditional resource creation
  IsProd: !Equals [!Ref Env, prod]
Resources:          # AWS resources (REQUIRED)
  MyInstance:
    Type: AWS::EC2::Instance
    Properties:
      InstanceType: !Ref InstanceType
      ImageId: !FindInMap [RegionMap, !Ref 'AWS::Region', AMI]
Outputs:            # Return values
  InstanceId:
    Value: !Ref MyInstance
    Export:
      Name: MyInstanceId
```

**Key features:**
- **Stacks**: Unit of deployment
- **Change sets**: Preview changes before execution
- **Drift detection**: Detect out-of-band changes
- **Stack sets**: Deploy across multiple accounts/regions
- **Nested stacks**: Reuse common template components

---

### Q152. What is AWS CDK (Cloud Development Kit)?
**Answer:**
CDK lets you define cloud infrastructure using programming languages (TypeScript, Python, Java, C#, Go) that synthesize to CloudFormation templates.

```typescript
import * as cdk from 'aws-cdk-lib';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import * as rds from 'aws-cdk-lib/aws-rds';

export class MyStack extends cdk.Stack {
  constructor(scope: cdk.App, id: string) {
    super(scope, id);

    const vpc = new ec2.Vpc(this, 'VPC', {
      maxAzs: 2
    });

    const db = new rds.DatabaseInstance(this, 'Database', {
      engine: rds.DatabaseInstanceEngine.postgres({
        version: rds.PostgresEngineVersion.VER_15
      }),
      vpc,
      instanceType: ec2.InstanceType.of(ec2.InstanceClass.T3, ec2.InstanceSize.MICRO),
      multiAz: true,
      removalPolicy: cdk.RemovalPolicy.DESTROY
    });
  }
}
```

**CDK commands:**
```bash
cdk init app --language typescript  # Initialize project
cdk synth                           # Generate CloudFormation template
cdk diff                            # Compare changes
cdk deploy                          # Deploy stack
cdk destroy                         # Delete stack
```

**CDK vs. CloudFormation:**
- CDK: Higher-level, programming language, loops/conditionals, better abstraction
- CloudFormation: Declarative YAML/JSON, no build step, direct AWS service

---

### Q153. What are CloudFormation intrinsic functions?
**Answer:**

| Function | Purpose | Example |
|----------|---------|---------|
| `!Ref` | Reference parameter or resource | `!Ref MyBucket` |
| `!GetAtt` | Get resource attribute | `!GetAtt MyBucket.Arn` |
| `!Sub` | String substitution | `!Sub 'arn:aws:s3:::${BucketName}/*'` |
| `!Join` | Join strings | `!Join ['-', [!Ref Env, app]]` |
| `!Select` | Select from list | `!Select [0, !GetAZs '']` |
| `!Split` | Split string | `!Split [',', 'a,b,c']` |
| `!If` | Conditional value | `!If [IsProd, m5.large, t3.micro]` |
| `!Equals` | Equality test | `!Equals [!Ref Env, prod]` |
| `!FindInMap` | Lookup from mappings | `!FindInMap [RegionMap, !Ref Region, AMI]` |
| `!ImportValue` | Import from another stack | `!ImportValue SharedVPC` |
| `!GetAZs` | Get AZs for region | `!GetAZs ''` |
| `!Base64` | Base64 encode | `!Base64 !Sub '#!/bin/bash\nyum install -y httpd'` |

---

### Q154. What is Terraform and how does it compare to CloudFormation?
**Answer:**

| Feature | CloudFormation | Terraform |
|---------|---------------|-----------|
| **Provider** | AWS only | Multi-cloud (AWS, Azure, GCP, etc.) |
| **Language** | JSON/YAML | HCL (HashiCorp Configuration Language) |
| **State** | AWS-managed | Self-managed (S3 + DynamoDB recommended) |
| **Drift detection** | Built-in | `terraform plan` shows drift |
| **Rollback** | Automatic on failure | Manual |
| **Resource coverage** | All AWS resources (day-1 support) | Most resources (community + official providers) |
| **Cost** | Free | Free (OSS), paid (Terraform Cloud/Enterprise) |
| **Best for** | AWS-only, enterprise | Multi-cloud, team collaboration |

---

### Q155. What are CloudFormation StackSets?
**Answer:**
StackSets deploy CloudFormation stacks across multiple accounts and regions with a single operation.

**Use cases:**
- Deploy guardrails across all accounts in an organization
- Configure AWS Config rules in all accounts
- Deploy monitoring in all regions

**Permissions models:**
- **Self-managed**: You create admin and execution roles
- **Service-managed**: AWS Organizations manages permissions (recommended)

---

### Q156–Q165: Additional IaC Questions

### Q156. What is CloudFormation drift detection?
**Answer:** Detects when actual resource configuration differs from what CloudFormation expects (manual changes made outside CloudFormation). Run drift detection on stack → see modified/deleted/in-sync resources.

### Q157. What is CloudFormation custom resources?
**Answer:** Allow extending CloudFormation by invoking Lambda functions during stack operations. Used for: resources not natively supported, custom provisioning logic, third-party integrations.

### Q158. What is AWS CDK Constructs?
**Answer:** CDK building blocks at three levels:
- **L1 (CFN)**: Direct CloudFormation resources (CfnBucket)
- **L2 (Curated)**: Higher-level with sensible defaults (Bucket)
- **L3 (Patterns)**: Complete architectures (LambdaRestApi)

### Q159. What is AWS CloudFormation Guard?
**Answer:** Policy-as-code tool that validates CloudFormation templates against organizational rules. Write rules like: "All S3 buckets must have encryption enabled."

### Q160. What is SSM Parameter Store vs. Secrets Manager?
**Answer:**
| Feature | Parameter Store | Secrets Manager |
|---------|----------------|-----------------|
| Cost | Free (standard) | $0.40/secret/month |
| Rotation | Manual | Automatic (Lambda) |
| Cross-account | No | Yes |
| Max size | 8 KB (advanced: 64 KB) | 64 KB |
| Best for | Configuration values | Database credentials, API keys |

### Q161. What is AWS Service Catalog?
**Answer:** Allows organizations to create and manage catalogs of approved IT services (CloudFormation products). Enables self-service provisioning with governance.

### Q162. What is AWS Control Tower?
**Answer:** Service for setting up and governing a multi-account AWS environment. Provides: Landing Zone, guardrails (preventive and detective), Account Factory, dashboard.

### Q163. What is AWS Organizations?
**Answer:** Centrally manage multiple AWS accounts. Features: Consolidated billing, Service Control Policies (SCPs), Organizational Units (OUs), account creation API.

### Q164. What is Infrastructure Composer (formerly Application Composer)?
**Answer:** Visual tool for designing serverless application architectures that generates CloudFormation/SAM templates. Drag-and-drop interface for Lambda, API Gateway, DynamoDB, etc.

### Q165. What is AWS Config?
**Answer:** Service for auditing and evaluating AWS resource configurations. Records configuration changes, evaluates against rules, provides compliance dashboard. Can auto-remediate with SSM Automation.

---

## Section 8: CloudWatch, X-Ray & Monitoring

### Q166. What is Amazon CloudWatch?
**Answer:**
CloudWatch is AWS's monitoring and observability service.

**Components:**
- **Metrics**: Numerical data points (CPU, network, custom)
- **Alarms**: Notifications/actions based on metrics
- **Logs**: Log collection and analysis
- **Dashboards**: Visual monitoring
- **Events/EventBridge**: React to changes
- **Insights**: Log analytics queries
- **Synthetics**: Canary testing
- **RUM (Real User Monitoring)**: Client-side monitoring
- **Evidently**: Feature flags and A/B testing
- **Internet Monitor**: Internet connectivity monitoring

---

### Q167. What are CloudWatch Metrics and custom metrics?
**Answer:**

**Built-in metrics** (free, collected automatically):
- EC2: CPU, Network, Disk (5-minute intervals; detailed: 1-minute)
- RDS: CPU, connections, free storage, read/write IOPS
- Lambda: Invocations, duration, errors, throttles
- ALB: Request count, latency, HTTP error codes

**Custom metrics** (push your own):
```python
import boto3

cloudwatch = boto3.client('cloudwatch')
cloudwatch.put_metric_data(
    Namespace='MyApp',
    MetricData=[{
        'MetricName': 'OrdersProcessed',
        'Value': 42,
        'Unit': 'Count',
        'Dimensions': [
            {'Name': 'Environment', 'Value': 'production'},
            {'Name': 'Region', 'Value': 'us-east-1'}
        ]
    }]
)
```

**Note:** EC2 memory and disk usage require the CloudWatch Agent (not collected by default).

**Metric resolution:**
- Standard: 1-minute (some 5-minute)
- High-resolution: 1-second ($0.30/metric/month)

---

### Q168. What are CloudWatch Alarms?
**Answer:**

**Alarm states:** OK → ALARM → INSUFFICIENT_DATA

**Actions:**
- Send SNS notification
- Auto Scaling action
- EC2 action (stop, terminate, reboot, recover)
- Systems Manager action

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name HighCPU \
  --metric-name CPUUtilization \
  --namespace AWS/EC2 \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 \
  --alarm-actions arn:aws:sns:us-east-1:123456789012:alerts \
  --dimensions Name=InstanceId,Value=i-abc123
```

**Composite alarms:** Combine multiple alarms with AND/OR logic:
```
Alarm: HighCPU AND HighMemory → Only trigger if BOTH are in alarm
```

---

### Q169. What is CloudWatch Logs and Logs Insights?
**Answer:**

**CloudWatch Logs structure:**
- **Log Group**: Container for related log streams (e.g., `/aws/lambda/my-function`)
- **Log Stream**: Sequence of events from one source
- **Log Event**: Single log entry with timestamp

**Log Insights query language:**
```sql
-- Find top 10 most expensive Lambda invocations
fields @timestamp, @duration, @memorySize, @maxMemoryUsed
| filter @type = "REPORT"
| sort @duration desc
| limit 10

-- Error rate per hour
filter @message like /ERROR/
| stats count(*) as errors by bin(1h)

-- Parse JSON logs
parse @message /\"statusCode\":(?<code>\d+)/
| stats count(*) by code
```

**Log destinations:**
- S3 (export)
- Kinesis Data Streams/Firehose
- Lambda (subscription filter)
- OpenSearch

---

### Q170. What is AWS X-Ray?
**Answer:**
X-Ray provides distributed tracing for microservices applications.

**Concepts:**
- **Trace**: End-to-end request path
- **Segment**: Work done by a single service
- **Subsegment**: Downstream calls (DB, HTTP, AWS SDK)
- **Service Map**: Visual representation of application architecture
- **Sampling**: Control how many requests are traced

**Integration:**
```python
from aws_xray_sdk.core import xray_recorder, patch_all

# Automatically trace AWS SDK, HTTP, SQL calls
patch_all()

@xray_recorder.capture('process_order')
def process_order(order):
    # This function call is traced as a subsegment
    db.save(order)
    sns.publish(order_event)
```

**X-Ray vs. CloudWatch:**
- CloudWatch: Metrics, logs, alarms (individual service monitoring)
- X-Ray: Distributed tracing (request flow across services)
- Use both together for complete observability

---

### Q171. What is CloudWatch Synthetics?
**Answer:**
Synthetics runs canary scripts to monitor endpoints and APIs proactively.

**Features:**
- Script web page navigation and API calls
- Run on a schedule (every 1-60 minutes)
- Screenshots and HAR files for debugging
- Alarms on failure
- Uses headless Chrome browser

**Use cases:**
- Monitor website availability
- Check API response times
- Verify checkout flows
- Monitor SSL certificate expiry
- Test multi-step workflows

---

### Q172. What is AWS CloudTrail?
**Answer:**
CloudTrail records AWS API calls for auditing and compliance.

**Event types:**
- **Management events**: Control plane operations (CreateBucket, RunInstances)
- **Data events**: Data plane operations (GetObject, PutObject, Invoke)
- **Insights events**: Unusual API activity patterns

**Features:**
- 90-day event history (free, management events only)
- Trail: Deliver events to S3 and/or CloudWatch Logs
- Organization trail: All accounts in AWS Organizations
- CloudTrail Lake: SQL-based query and analysis

---

### Q173–Q180: Additional Monitoring Questions

### Q173. What is Amazon CloudWatch Container Insights?
**Answer:** Automated dashboards for containerized applications (ECS, EKS, Fargate). Collects metrics for clusters, nodes, tasks, pods. Provides: CPU, memory, disk, network at container level.

### Q174. What is CloudWatch Application Insights?
**Answer:** Automated monitoring for .NET and SQL Server applications. Automatically discovers and configures monitors, detects anomalies, creates dashboards.

### Q175. What is AWS Trusted Advisor?
**Answer:** Service providing real-time guidance across five pillars:
1. **Cost Optimization**: Unused resources, reserved instance optimization
2. **Performance**: Over/under-provisioned resources
3. **Security**: Open security groups, IAM issues, MFA
4. **Fault Tolerance**: Missing backups, single-AZ resources
5. **Service Limits**: Approaching account limits

### Q176. What is AWS Health Dashboard?
**Answer:** Two dashboards:
- **Service Health Dashboard**: Status of all AWS services globally
- **Personal Health Dashboard**: Events affecting YOUR resources specifically (with EventBridge integration for automation)

### Q177. What is CloudWatch Metric Math?
**Answer:** Perform calculations across metrics:
```
ErrorRate = errors / requests * 100
AverageDuration = SUM(duration) / SUM(invocations)
```

### Q178. What is the CloudWatch Agent?
**Answer:** Software installed on EC2/on-prem to collect:
- **System metrics**: Memory, disk, processes (not available by default)
- **Custom logs**: Application logs sent to CloudWatch Logs
- **StatsD/collectd**: Custom metrics from applications

### Q179. What is AWS Distro for OpenTelemetry (ADOT)?
**Answer:** AWS-supported distribution of OpenTelemetry for collecting traces, metrics, and logs. Vendor-agnostic — can send to X-Ray, CloudWatch, Prometheus, third-party services.

### Q180. What is Amazon Managed Grafana and Managed Prometheus?
**Answer:**
- **Managed Grafana**: Fully managed Grafana for dashboards and visualization. Integrates with CloudWatch, Prometheus, X-Ray, Timestream.
- **Managed Prometheus**: Fully managed Prometheus for container monitoring. Compatible with PromQL. Stores metrics durably.

---

## Section 9: Route 53, CloudFront & Content Delivery

### Q181. What is Amazon Route 53?
**Answer:**
Route 53 is AWS's managed DNS (Domain Name System) service.

**Features:**
- Domain registration
- DNS routing (authoritative DNS)
- Health checks and monitoring
- Traffic flow (visual routing policy editor)
- 100% availability SLA

**Record types:**
- A: IPv4 address
- AAAA: IPv6 address
- CNAME: Canonical name (alias to another domain)
- MX: Mail exchange
- NS: Name server
- TXT: Text records
- Alias: AWS-specific (maps to AWS resources like ALB, CloudFront, S3)

**Alias vs. CNAME:**
- **Alias**: Free, works at zone apex (example.com), AWS-native
- **CNAME**: Standard DNS, does NOT work at zone apex, charged per query

---

### Q182. What are Route 53 routing policies?
**Answer:**

| Policy | Description | Use Case |
|--------|-------------|----------|
| **Simple** | Single resource | Basic routing to one endpoint |
| **Weighted** | Distribute traffic by percentage | A/B testing, gradual migration |
| **Latency-based** | Route to lowest-latency region | Global applications |
| **Failover** | Active-passive failover | DR with health checks |
| **Geolocation** | Route by user's location | Content localization, compliance |
| **Geoproximity** | Route by distance (with bias) | Shift traffic between regions |
| **Multi-value** | Return multiple healthy IPs | Simple load balancing with health checks |
| **IP-based** | Route by client IP range | Specific ISP/enterprise routing |

---

### Q183. What is Amazon CloudFront?
**Answer:**
CloudFront is AWS's Content Delivery Network (CDN) with 400+ Points of Presence (PoPs).

**Key features:**
- Global edge caching
- HTTPS with custom SSL certificates (ACM)
- Origin types: S3, ALB, EC2, custom HTTP server
- Lambda@Edge and CloudFront Functions
- Origin Access Control (OAC) for S3
- Field-level encryption
- Real-time logs
- WebSocket support
- HTTP/3 (QUIC) support

**Caching behavior:**
- Cache based on: URL path, query strings, headers, cookies
- TTL: Default (24h), minimum, maximum
- Cache invalidation: Create invalidation request (free: 1,000/month)
- Origin Shield: Additional caching layer to reduce origin load

---

### Q184. What is CloudFront Origin Access Control (OAC)?
**Answer:**
OAC restricts S3 bucket access so content is only served through CloudFront (not directly from S3).

```json
// S3 Bucket Policy for OAC
{
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "cloudfront.amazonaws.com"},
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::my-bucket/*",
    "Condition": {
      "StringEquals": {
        "AWS:SourceArn": "arn:aws:cloudfront::123456789012:distribution/EXXXXX"
      }
    }
  }]
}
```

**OAC vs. OAI (Origin Access Identity):**
- OAI: Legacy method
- OAC: Recommended — supports all S3 features, SSE-KMS, PUT requests

---

### Q185. What is AWS Global Accelerator?
**Answer:**
Global Accelerator provides static anycast IP addresses that route traffic to optimal AWS endpoints through the AWS global network.

**CloudFront vs. Global Accelerator:**

| Feature | CloudFront | Global Accelerator |
|---------|------------|-------------------|
| **Content** | Cached at edge | Not cached, proxied |
| **Protocols** | HTTP/HTTPS | TCP/UDP (any protocol) |
| **Static IP** | No | Yes (2 anycast IPs) |
| **Use case** | Static/dynamic content delivery | Non-HTTP (gaming, IoT, VoIP), static IPs |
| **Health checks** | No | Yes (endpoint health) |
| **Failover** | No | Instant failover (<30 sec) |

---

### Q186. What is Route 53 health checks?
**Answer:**

**Health check types:**
1. **Endpoint**: Monitor an IP/domain (HTTP, HTTPS, TCP)
2. **Calculated**: Combine results of multiple health checks (AND/OR)
3. **CloudWatch Alarm**: Based on CloudWatch alarm state

**Configuration:**
- Interval: 30 seconds (standard) or 10 seconds (fast)
- Failure threshold: Number of consecutive failures (1-10)
- Regions: Choose checker regions
- String matching: Check response body for specific string

**Integration with failover:**
```
Primary record (health checked) → If unhealthy → Route to secondary
```

---

### Q187–Q190: Additional CDN Questions

### Q187. What is CloudFront signed URLs and signed cookies?
**Answer:**
- **Signed URL**: Restricts access to individual files (one URL per file)
- **Signed Cookies**: Restricts access to multiple files (one cookie for many files)

Use for: Paid content, time-limited access, user-specific content.

### Q188. What is AWS Certificate Manager (ACM)?
**Answer:**
Free SSL/TLS certificate provisioning and management. Auto-renewing. Used with CloudFront, ALB, API Gateway. Supports public and private certificates.

### Q189. What is CloudFront Functions vs. Lambda@Edge for A/B testing?
**Answer:**
- **CloudFront Functions**: Simple header/cookie manipulation for routing users to different origins (lightweight, fast)
- **Lambda@Edge**: Complex logic, external API calls, database lookups for user segmentation

### Q190. What is AWS WAF and how does it integrate with CloudFront?
**Answer:**
WAF (Web Application Firewall) protects against common web exploits. Rules: SQL injection, XSS, rate limiting, IP reputation, Bot Control, Account Takeover Prevention. Deploy on CloudFront, ALB, API Gateway, AppSync.

---

## Section 10: Miscellaneous AWS Services

### Q191. What is AWS KMS (Key Management Service)?
**Answer:**
Managed service for creating and controlling encryption keys.

**Key types:**
- **AWS managed keys**: Created by AWS services (free)
- **Customer managed keys (CMK)**: You create and manage ($1/month + API calls)
- **Custom key stores**: CloudHSM-backed keys

**Features:**
- Automatic key rotation (annual for CMKs)
- Key policies for access control
- Audit via CloudTrail
- Multi-region keys
- Envelope encryption pattern

---

### Q192. What is AWS Secrets Manager?
**Answer:**
Service for managing, rotating, and retrieving secrets (database credentials, API keys).

**Features:**
- Automatic rotation (Lambda-based)
- Built-in rotation for RDS, Redshift, DocumentDB
- Cross-account access
- Versioning
- Integration with CloudFormation, ECS, Lambda

```python
import boto3

client = boto3.client('secretsmanager')
secret = client.get_secret_value(SecretId='my-database-creds')
credentials = json.loads(secret['SecretString'])
```

---

### Q193. What is Amazon SageMaker?
**Answer:**
Fully managed service for building, training, and deploying ML models.

**Components:**
- **Studio**: Web IDE for ML
- **Notebooks**: Jupyter notebooks
- **Training**: Managed training infrastructure
- **Endpoints**: Model hosting and inference
- **Feature Store**: ML feature management
- **Pipelines**: ML workflow automation
- **Ground Truth**: Data labeling
- **Autopilot**: AutoML
- **JumpStart**: Pre-trained models and solutions

---

### Q194. What is Amazon Bedrock?
**Answer:**
Managed service for building AI applications using foundation models (LLMs).

**Models:** Claude (Anthropic), Llama (Meta), Mistral, Titan (Amazon), Stable Diffusion, Cohere

**Features:**
- Serverless API access to foundation models
- Custom model training (fine-tuning)
- Knowledge Bases (RAG)
- Agents (tool use, multi-step tasks)
- Guardrails (safety filters)
- Model evaluation

---

### Q195. What is AWS DataSync?
**Answer:**
Online data transfer service for moving data between on-premises and AWS, or between AWS services.

**Features:**
- Automated, accelerated transfer (up to 10 Gbps)
- Incremental transfers (only changed data)
- Data integrity verification
- Encryption in transit

**Sources:** NFS, SMB, HDFS, S3-compatible, S3, EFS, FSx
**Destinations:** S3, EFS, FSx

---

### Q196. What is AWS Glue?
**Answer:**
Managed ETL (Extract, Transform, Load) and data catalog service.

**Components:**
- **Data Catalog**: Central metadata repository
- **Crawlers**: Auto-discover data schemas
- **ETL Jobs**: Spark-based data transformation
- **DataBrew**: Visual data preparation (no code)
- **Studio**: Visual ETL authoring

**Use case:** Prepare and transform data for analytics (S3 → transform → Redshift/Athena).

---

### Q197. What is Amazon Athena?
**Answer:**
Serverless query service for analyzing data in S3 using standard SQL.

**Features:**
- No infrastructure to manage
- Pay per query ($5 per TB scanned)
- Supports CSV, JSON, Parquet, ORC, Avro
- Integrates with Glue Data Catalog
- Federated queries (RDS, DynamoDB, etc.)

**Performance optimization:**
- Use columnar formats (Parquet, ORC) — up to 90% savings
- Partition data by date/category
- Compress data (gzip, snappy, zstd)

---

### Q198. What is Amazon Macie?
**Answer:**
ML-powered service for discovering, classifying, and protecting sensitive data in S3.

**Detects:**
- PII (names, addresses, SSNs, credit cards)
- API keys and credentials
- Custom data identifiers (regex-based)

**Use case:** Data privacy compliance (GDPR, HIPAA, PCI DSS).

---

### Q199. What is AWS Well-Architected Framework?
**Answer:**
Framework for evaluating architectures against AWS best practices across six pillars:

1. **Operational Excellence**: Automate operations, prepare for failure
2. **Security**: Protect data and systems, least privilege
3. **Reliability**: Recover from failures, scale dynamically
4. **Performance Efficiency**: Right-size resources, use managed services
5. **Cost Optimization**: Eliminate waste, reserved capacity
6. **Sustainability**: Minimize environmental impact

**AWS Well-Architected Tool:** Free service to review workloads against these pillars.

---

### Q200. Summarize how to choose the right AWS service for common scenarios.
**Answer:**

| Scenario | Recommended Service(s) |
|----------|----------------------|
| Host a website | S3 + CloudFront (static) / EC2 + ALB (dynamic) |
| Run containers | ECS Fargate (simple) / EKS (Kubernetes) |
| Serverless API | API Gateway + Lambda + DynamoDB |
| Relational database | Aurora (performance) / RDS (standard) |
| NoSQL database | DynamoDB (key-value) / DocumentDB (MongoDB) |
| Caching | ElastiCache Redis (features) / Memcached (simple) |
| Message queue | SQS (decoupling) / Kinesis (streaming) |
| Pub/Sub | SNS (push) / EventBridge (event-driven) |
| File storage | S3 (objects) / EFS (shared files) / EBS (block) |
| Data warehouse | Redshift |
| Search | OpenSearch |
| ML/AI | SageMaker (custom) / Bedrock (foundation models) |
| IaC | CloudFormation (AWS) / CDK (code) / Terraform (multi-cloud) |
| Monitoring | CloudWatch (metrics/logs) + X-Ray (tracing) |
| CI/CD | CodePipeline + CodeBuild + CodeDeploy |
| DNS | Route 53 |
| CDN | CloudFront |
| Data migration | DMS (database) / DataSync (files) / Snow (offline) |
| Secrets | Secrets Manager (rotation) / SSM Parameter Store (config) |
| Compliance audit | Config + CloudTrail + Macie |

---
**Created:** April 13, 2026
**Total Questions:** 200
**Topics:** EC2 & Compute (30) + S3 & Storage (25) + Lambda & Serverless (25) + RDS & Databases (30) + ECS/EKS & Containers (20) + Messaging (20) + IaC (15) + Monitoring (15) + CDN (10) + Misc (10)
**Excludes:** AWS Networking (covered in 05_AWS_Networking_QA.md) and IAM (covered in 06_AWS_IAM_QA.md)
