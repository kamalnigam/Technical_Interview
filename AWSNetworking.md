# AWS Networking Expert Q&A (100 Questions)

## VPC Fundamentals

### 1. What is a VPC?
**Answer:** Virtual Private Cloud — logically isolated section of AWS cloud. You control IP ranges (CIDR), subnets, route tables, gateways. Default VPC per region. Supports IPv4 and IPv6. Foundation for all AWS networking. Max 5 VPCs per region (soft limit).

### 2. What is a CIDR block?
**Answer:** Classless Inter-Domain Routing notation (e.g., 10.0.0.0/16). Defines IP address range. VPC primary CIDR: /16 to /28. Can add secondary CIDRs. Plan carefully — can't change primary CIDR. RFC 1918 private ranges recommended.

### 3. What is a subnet?
**Answer:** Subdivision of VPC CIDR within single Availability Zone. Public subnet: route to IGW. Private subnet: no direct internet route. AWS reserves 5 IPs per subnet (network, gateway, DNS, future, broadcast). Subnet CIDR must be within VPC CIDR.

### 4. What is an Availability Zone?
**Answer:** Isolated data center(s) within a region. Each AZ has independent power, networking, cooling. Subnets map to single AZ. Deploy across multiple AZs for HA. AZ IDs (use1-az1) consistent across accounts for placement.

### 5. What is a public subnet?
**Answer:** Subnet with route table entry pointing 0.0.0.0/0 to Internet Gateway. Instances need public/Elastic IP for internet access. Used for: load balancers, bastion hosts, NAT gateways. Not inherently "public" — route table makes it so.

### 6. What is a private subnet?
**Answer:** Subnet without direct internet route. Internet access via NAT Gateway/Instance in public subnet. Used for: application servers, databases, internal services. Best practice: place most resources in private subnets.

### 7. What is the default VPC?
**Answer:** Auto-created VPC in each region. CIDR 172.31.0.0/16. Default subnets (one per AZ) are public. Internet Gateway attached. Default route table, NACL, security group. Convenient but not recommended for production.

### 8. How to plan VPC CIDR ranges?
**Answer:** Consider: no overlap with on-premises or other VPCs (for peering/Transit Gateway). Use RFC 1918 ranges. /16 gives 65,536 IPs. Leave room for growth. Document IP allocation. Example: 10.0.0.0/16 for prod, 10.1.0.0/16 for dev.

### 9. What is VPC secondary CIDR?
**Answer:** Additional CIDR blocks added to existing VPC. Up to 5 IPv4 CIDRs. Must not overlap with primary or peered VPC CIDRs. Useful when original range exhausted. Subnets created from any CIDR.

### 10. What is IPv6 in VPC?
**Answer:** Dual-stack support. AWS assigns /56 IPv6 CIDR to VPC. Subnets get /64. All IPv6 addresses are globally unique (no NAT needed). Egress-only Internet Gateway for outbound-only IPv6. Growing adoption.

## Gateways & Connectivity

### 11. What is an Internet Gateway (IGW)?
**Answer:** Horizontally scaled, redundant VPC component for internet communication. One IGW per VPC. Performs NAT for instances with public IPs. No bandwidth constraints. Must add route 0.0.0.0/0 → IGW in route table.

### 12. What is a NAT Gateway?
**Answer:** Managed service for outbound internet from private subnets. Placed in public subnet. Supports up to 45 Gbps. AZ-specific — deploy one per AZ for HA. Elastic IP required. Charges: hourly + per GB processed. Replaces NAT Instance.

### 13. What is a NAT Instance?
**Answer:** EC2 instance performing NAT. Legacy approach. Requires: public subnet, disable source/dest check, configure route. Limited by instance type bandwidth. No auto-scaling or HA. Use NAT Gateway instead.

### 14. What is an Egress-Only Internet Gateway?
**Answer:** IPv6 equivalent of NAT Gateway. Allows outbound IPv6 traffic, blocks inbound initiated connections. Stateful. Free (no hourly charge). Used for private subnet IPv6 internet access.

### 15. What is VPC Peering?
**Answer:** Network connection between two VPCs (same/different account/region). Non-transitive: A↔B and B↔C doesn't mean A↔C. No overlapping CIDRs. No single point of failure. No bandwidth limits. Route table entries required both sides.

### 16. What is Transit Gateway (TGW)?
**Answer:** Hub-and-spoke network transit hub. Connect VPCs, VPN, Direct Connect. Transitive routing (unlike peering). Route tables for segmentation. Supports multicast. Cross-region peering. Scales to thousands of VPCs. Simplifies complex networking.

### 17. What is AWS Direct Connect?
**Answer:** Dedicated private network connection from on-premises to AWS. 1 Gbps or 10 Gbps ports. Sub-1Gbps via partners. Lower latency than internet. Private VIF (VPC), Public VIF (AWS services), Transit VIF (Transit Gateway). Lead time for provisioning.

### 18. What is AWS Site-to-Site VPN?
**Answer:** Encrypted IPsec tunnel over internet between on-premises and VPC. Two tunnels per connection (HA). Attaches to VGW or Transit Gateway. Quick setup vs Direct Connect. Max ~1.25 Gbps per tunnel. Supports BGP and static routing.

### 19. What is a Virtual Private Gateway (VGW)?
**Answer:** VPN concentrator on AWS side. Attached to single VPC. Terminates VPN connections and Direct Connect private VIFs. Supports multiple VPN connections. Route propagation to route tables. Being replaced by Transit Gateway for complex setups.

### 20. What is AWS Client VPN?
**Answer:** Managed client-based VPN for remote user access to AWS/on-premises. OpenVPN-based. Supports Active Directory, SAML, mutual TLS authentication. Split-tunnel or full-tunnel. Per-connection pricing.

## Route Tables & Traffic Control

### 21. What is a route table?
**Answer:** Rules determining traffic direction. Each subnet associated with one route table. Routes: destination CIDR → target (IGW, NAT, peering, TGW, endpoint, instance). Most specific route wins. Local route (VPC CIDR) auto-added, can't be removed.

### 22. What is the main route table?
**Answer:** Default route table for VPC. Subnets without explicit association use main route table. Best practice: leave main route table minimal, create custom route tables. Don't add 0.0.0.0/0 to main (security risk).

### 23. What is route propagation?
**Answer:** Automatic route addition from VGW/Transit Gateway. Enable per route table. VPN/Direct Connect routes propagated. Useful for dynamic routing. Can conflict with static routes (static takes precedence for same CIDR).

### 24. What is longest prefix match?
**Answer:** Most specific route wins. Example: 10.0.1.0/24 beats 10.0.0.0/16 for traffic to 10.0.1.5. Local route for VPC CIDR always present. Enables precise traffic steering. Core routing principle.

### 25. What is prefix list?
**Answer:** Named set of CIDR blocks. Managed prefix lists: user-defined. AWS-managed prefix lists: S3, DynamoDB, CloudFront. Used in route tables, security groups. Simplifies management. max-entries configurable.

### 26. How does traffic flow between subnets?
**Answer:** Within VPC: automatic routing via local route. No additional configuration needed. NACLs evaluate traffic at subnet boundary. Security groups at instance level. Cross-AZ traffic has data transfer cost.

### 27. What is an ENI (Elastic Network Interface)?
**Answer:** Virtual network card. Primary ENI can't be detached. Secondary ENIs: attach/detach to instances. Multiple IPs, security groups. Use cases: management networks, dual-homed instances, HA failover (move ENI).

### 28. What is an Elastic IP?
**Answer:** Static public IPv4 address. Allocated to account, associated with ENI/instance. Persists across stop/start. Free when associated with running instance. Charged when idle. Limited to 5 per region (soft limit).

### 29. What is source/destination check?
**Answer:** ENI attribute verifying instance is source or destination. Enabled by default. Must DISABLE for: NAT instances, firewalls, routers, VPN instances. Allows instance to forward traffic it didn't originate.

### 30. What are ingress routing and middlebox?
**Answer:** VPC ingress routing: route table associated with IGW/VGW. Directs incoming traffic to appliances (firewall, IDS). Enables inspection of ingress traffic. Middlebox routing wizard simplifies configuration.

## Security Groups & NACLs

### 31. What is a Security Group?
**Answer:** Virtual stateful firewall at ENI level. Allow rules only (no deny). Default: deny all inbound, allow all outbound. Evaluate all rules before deciding. Can reference other security groups. Up to 5 per ENI (adjustable).

### 32. What is a Network ACL (NACL)?
**Answer:** Stateless firewall at subnet level. Allow AND deny rules. Rules evaluated in order (lowest number first). Default NACL allows all. Custom NACL denies all by default. Applied to all instances in subnet.

### 33. Security Group vs NACL?
**Answer:** SG: stateful, instance-level, allow only, all rules evaluated. NACL: stateless, subnet-level, allow+deny, ordered rules. Use SGs for instance security, NACLs for subnet-level defense-in-depth. Both needed for defense in depth.

### 34. What is a stateful vs stateless firewall?
**Answer:** Stateful (SG): return traffic automatically allowed. Outbound response to allowed inbound doesn't need explicit rule. Stateless (NACL): must explicitly allow both inbound AND outbound (including ephemeral ports).

### 35. What are ephemeral ports in NACLs?
**Answer:** Client-side random ports (1024-65535) for return traffic. NACLs are stateless — must allow ephemeral port range for responses. Outbound NACL rule: allow 1024-65535. Common NACL misconfiguration.

### 36. How to reference security groups?
**Answer:** Inbound rule source can be another SG ID (not CIDR). Example: ALB SG → App SG → DB SG chain. Only allows traffic from instances in referenced SG. Works across peered VPCs (same region). Clean, maintainable.

### 37. What is a default security group?
**Answer:** Auto-created per VPC. Allows all traffic from same SG (self-reference). Allows all outbound. Can't be deleted. Can modify rules. Best practice: don't use default SG — create purpose-specific SGs.

### 38. What is security group rule limit?
**Answer:** 60 inbound + 60 outbound rules per SG (default). 5 SGs per ENI. Total: 300 rules per ENI. Can increase limits. Use prefix lists to consolidate CIDR rules. Plan rule organization.

### 39. What is VPC Flow Logs?
**Answer:** Capture IP traffic metadata (not payload). Levels: VPC, subnet, or ENI. Publish to CloudWatch Logs, S3, or Kinesis Firehose. Fields: source/dest IP, ports, protocol, action (ACCEPT/REJECT), bytes. Essential for troubleshooting and auditing.

### 40. How to troubleshoot connectivity with flow logs?
**Answer:** Check both ACCEPT and REJECT entries. SG reject: no REJECT entry (silent drop). NACL reject: REJECT entry visible. Both sides (source and destination) flow logs. Filter by source/dest IP, port. Common issues: SG rules, NACL rules, route table.

## Load Balancing

### 41. What is Elastic Load Balancing (ELB)?
**Answer:** Managed load balancing service. Types: ALB (Layer 7), NLB (Layer 4), GLB (Layer 3), CLB (legacy). Distributes traffic across targets. Health checks. Cross-AZ. Integration with Auto Scaling, ECS, EKS.

### 42. What is Application Load Balancer (ALB)?
**Answer:** Layer 7 (HTTP/HTTPS) load balancer. Content-based routing: path, host header, query string, HTTP method. Target types: instances, IPs, Lambda. WebSocket, HTTP/2 support. WAF integration. Ideal for microservices.

### 43. What is Network Load Balancer (NLB)?
**Answer:** Layer 4 (TCP/UDP/TLS) load balancer. Ultra-high performance: millions of requests/sec, ultra-low latency. Static IPs per AZ. Preserves source IP. Direct response from targets. Ideal for: TCP traffic, extreme performance, static IPs.

### 44. What is Gateway Load Balancer (GWLB)?
**Answer:** Layer 3 load balancer for network appliances. Transparent inspection of all traffic. GENEVE protocol encapsulation. Deploy third-party firewalls, IDS/IPS at scale. Gateway Load Balancer Endpoints for routing.

### 45. What are target groups?
**Answer:** Logical grouping of targets for load balancer. Types: instances, IPs, Lambda, ALB (for NLB). Health check configuration per group. Routing rules direct to target groups. Deregistration delay for graceful shutdown.

### 46. What is cross-zone load balancing?
**Answer:** Distributes traffic evenly across all registered targets in all AZs. ALB: always on (free). NLB: optional (charges for cross-AZ data). Without it: each AZ node distributes only to local AZ targets.

### 47. What is sticky sessions?
**Answer:** Route requests from same client to same target. ALB: application cookie or duration-based cookie. NLB: source IP affinity. Use cases: stateful applications. Better approach: externalize state (Redis/ElastiCache).

### 48. What is connection draining?
**Answer:** Deregistration delay: time to complete in-flight requests before target removed. Default 300 seconds. Set lower for quick deployments. Prevents request failures during scaling/deployment events.

### 49. What is SSL/TLS termination?
**Answer:** Load balancer decrypts HTTPS, forwards HTTP to targets. Reduces target compute overhead. ACM certificates (free). ALB: HTTPS listener. NLB: TLS listener. Can also do end-to-end encryption (re-encrypt to targets).

### 50. What is ALB path-based routing?
**Answer:** Route based on URL path. Rules: /api/* → API target group, /images/* → static target group. Priority-ordered rules. Default rule as fallback. Enables microservice routing on single ALB. Cost-effective.

## DNS & Content Delivery

### 51. What is Amazon Route 53?
**Answer:** Managed DNS service. Domain registration, DNS routing, health checks. Routing policies: simple, weighted, latency, failover, geolocation, geoproximity, multivalue. 100% SLA. Supports public and private hosted zones.

### 52. What are Route 53 routing policies?
**Answer:** Simple: single resource. Weighted: percentage-based distribution. Latency: lowest latency region. Failover: active-passive with health checks. Geolocation: by user location. Geoproximity: by proximity with bias. Multi-value: multiple healthy records.

### 53. What is Route 53 health check?
**Answer:** Monitors endpoint health. HTTP, HTTPS, TCP checks. Configurable interval (10s or 30s), failure threshold. Can monitor: endpoints, other health checks (calculated), CloudWatch alarms. Triggers failover routing.

### 54. What is a private hosted zone?
**Answer:** DNS resolution within VPC(s). Not accessible from internet. Associate with VPCs (same/different accounts). Split-horizon DNS: same domain name resolves differently internally vs externally.

### 55. What is Route 53 Resolver?
**Answer:** DNS resolution between VPC and on-premises. Inbound endpoints: on-premises resolves AWS private DNS. Outbound endpoints: VPC resolves on-premises DNS. Resolver rules forward queries. Replaces custom DNS forwarders.

### 56. What is Amazon CloudFront?
**Answer:** Global CDN. Edge locations cache content close to users. Origins: S3, ALB, EC2, custom HTTP. HTTPS, HTTP/2, HTTP/3. Lambda@Edge for compute. Cache behaviors by path pattern. Reduces latency, offloads origin.

### 57. What are CloudFront edge locations?
**Answer:** 400+ Points of Presence globally. Cache content near users. Regional edge caches as intermediate tier. Request flow: edge → regional edge cache → origin. Automatic routing to nearest edge location.

### 58. What is CloudFront Origin Access Control?
**Answer:** Restricts S3 access to CloudFront only. Replaces Origin Access Identity (OAI). Supports SSE-KMS, all S3 features. S3 bucket policy grants access to CloudFront service principal. Prevents direct S3 access.

### 59. What is CloudFront signed URL/cookies?
**Answer:** Restrict access to private content. Signed URLs: individual files, RTMP. Signed cookies: multiple files, maintain existing URLs. Key pairs for signing. Expiration time, IP restrictions. Canned or custom policies.

### 60. What is AWS Global Accelerator?
**Answer:** Routes traffic through AWS global network (not internet). Static anycast IPs. Improves availability and performance. TCP/UDP traffic. Health checks with failover. Different from CloudFront (not caching — network optimization).

## VPC Endpoints & PrivateLink

### 61. What is a VPC Endpoint?
**Answer:** Private connection to AWS services without internet. No IGW, NAT, VPN needed. Types: Gateway endpoints (S3, DynamoDB — free) and Interface endpoints (most other services — ENI-based, charged). Keeps traffic within AWS network.

### 62. What is a Gateway Endpoint?
**Answer:** Route table entry for S3 or DynamoDB. Free. Route table target: vpce-xxx. Prefix list in security groups. Region-specific. Add to route table of private subnets. No DNS changes needed.

### 63. What is an Interface Endpoint?
**Answer:** ENI with private IP in subnet. Powered by AWS PrivateLink. Per-AZ deployment. Private DNS resolves service to endpoint IP. Security group attached. Hourly + per GB charges. Supports ~100+ AWS services.

### 64. What is AWS PrivateLink?
**Answer:** Private connectivity between VPCs and services. No VPC peering, internet, NAT, Direct Connect needed. Provider creates NLB + endpoint service. Consumer creates interface endpoint. Unidirectional. Scalable, secure.

### 65. What is endpoint policy?
**Answer:** IAM policy on VPC endpoint restricting access. Example: allow only specific S3 buckets via gateway endpoint. Default: full access. Combine with bucket/service policies. Additional layer of control.

### 66. What is PrivateLink for third-party services?
**Answer:** SaaS providers expose services via PrivateLink. Consumer creates interface endpoint in their VPC. Traffic stays on AWS network. No public internet exposure. Marketplace integration. Secure B2B connectivity.

### 67. What is VPC endpoint service?
**Answer:** Your service exposed to other VPCs via PrivateLink. Requires NLB (or GWLB). Acceptance required (whitelist). Cross-account, cross-region support. Service consumers create interface endpoints. Scalable service exposure.

### 68. When Gateway vs Interface endpoint?
**Answer:** Gateway: only S3/DynamoDB, free, route table based, no DNS. Interface: 100+ services, per-hour cost, ENI-based, private DNS. For S3: Gateway (free, sufficient). For other services: Interface (only option). Can use both for S3.

### 69. What is private DNS for endpoints?
**Answer:** Interface endpoint: enable private DNS. Service hostname (e.g., sqs.us-east-1.amazonaws.com) resolves to endpoint private IP. No application code changes. Requires enableDnsSupport and enableDnsHostnames in VPC.

### 70. What is VPC endpoint with Transit Gateway?
**Answer:** Interface endpoints accessible from connected VPCs via Transit Gateway. Centralize endpoints in shared services VPC. Reduces endpoint count and cost. Route to endpoint VPC via TGW. DNS resolution critical.

## Network Security & Monitoring

### 71. What is AWS Network Firewall?
**Answer:** Managed network firewall for VPC. Stateful inspection, IDS/IPS. Suricata-compatible rules. Domain filtering (FQDN). Deployed in firewall subnet. Route traffic through firewall endpoints. Scales automatically.

### 72. What is AWS WAF?
**Answer:** Web Application Firewall for ALB, CloudFront, API Gateway. Rules: IP match, geo match, SQL injection, XSS, rate-based, custom regex. Managed rule groups (AWS, marketplace). Web ACLs with rule priority.

### 73. What is AWS Shield?
**Answer:** DDoS protection. Shield Standard: automatic, free, all customers (L3/L4). Shield Advanced: paid, L7 protection, DRT support, cost protection, enhanced monitoring. Protects: CloudFront, Route 53, ALB, NLB, EIP.

### 74. What is traffic mirroring?
**Answer:** Copy network traffic from ENI to monitoring tools. No agent needed. Filter by protocol, port, direction. Target: NLB or ENI. Use for: content inspection, threat monitoring, troubleshooting. Similar to port mirroring.

### 75. What is VPC Network Access Analyzer?
**Answer:** Identifies unintended network access. Analyzes security groups, NACLs, route tables. Network access scope defines expected access. Findings show unintended paths. No traffic sent — static analysis.

### 76. What is Reachability Analyzer?
**Answer:** Diagnose connectivity between two resources. No packets sent — path analysis. Checks: route tables, SGs, NACLs, peering, VPN. Shows where path is blocked. Cost per analysis. Great for troubleshooting.

### 77. What is VPC Flow Logs v5?
**Answer:** Enhanced flow log fields: vpc-id, subnet-id, instance-id, pkt-src/dst-addr (original IPs behind NAT), region, az-id, sublocation-type, flow-direction. Custom format selection. Parquet format support.

### 78. What is AWS Firewall Manager?
**Answer:** Central security management across accounts. Manage: WAF rules, Shield Advanced, Security Groups, Network Firewall, Route 53 Resolver DNS Firewall. Organization-wide policies. Auto-applies to new resources.

### 79. What is DNS Firewall?
**Answer:** Route 53 Resolver DNS Firewall. Block/allow DNS queries to domains. Managed domain lists (malware, botnets). Custom domain lists. VPC-level. Block C&C communication, data exfiltration via DNS.

### 80. What is Network Access Control for SSM?
**Answer:** VPC endpoints for Systems Manager. No public internet needed for SSM agent. Interface endpoints: ssm, ssmmessages, ec2messages. Private instances managed without bastion hosts. Secure management plane.

## Advanced Networking

### 81. What is Transit Gateway route table?
**Answer:** Controls routing between TGW attachments. Default: all attachments in single route table. Segmentation: multiple route tables. Associate attachments with route tables. Propagate routes from attachments. Enables network isolation.

### 82. What is Transit Gateway peering?
**Answer:** Connect Transit Gateways across regions. Static routes between TGWs. Global network via TGW mesh. Data encrypted in transit. Inter-region traffic stays on AWS backbone. Simplifies multi-region networking.

### 83. What is Transit Gateway multicast?
**Answer:** Native multicast support in AWS. Multicast domain on TGW. Group sources and members. IGMP support. Use cases: financial data distribution, media streaming, cluster communication.

### 84. What is Direct Connect Gateway?
**Answer:** Connect Direct Connect to multiple VPCs across regions. Single DX connection → multiple VPCs. Associated with VGWs or Transit Gateway. Global reach without multiple physical connections.

### 85. What is Direct Connect LAG?
**Answer:** Link Aggregation Group bundles multiple DX connections. Increased bandwidth and redundancy. All connections same speed, same location. Active-active. Max 4 connections. Treated as single logical connection.

### 86. What is Direct Connect resiliency?
**Answer:** Models: Development (single connection), Critical (2 connections at 1 location), High (2 connections at 2 locations), Maximum (4 connections at 2 locations). BFD for fast failure detection. VPN as backup.

### 87. What is Accelerated Site-to-Site VPN?
**Answer:** VPN traffic routed through AWS Global Accelerator. Uses AWS backbone instead of internet. Better performance, less jitter. Additional cost. Attached to Transit Gateway. Combines VPN encryption with AWS network.

### 88. What are VPC sharing?
**Answer:** AWS RAM shares subnets across accounts in Organization. Owner manages VPC, participants deploy resources. Reduces VPC count. Centralized networking. Participants manage own resources. Cost: owner pays for VPC resources.

### 89. What is IP Address Manager (IPAM)?
**Answer:** Plan, track, monitor IP addresses. Pools for CIDR allocation. Automatic VPC CIDR provisioning. Compliance monitoring. Cross-region, cross-account. Prevents CIDR conflicts. Integrates with Organizations.

### 90. What is Lattice?
**Answer:** Amazon VPC Lattice: application networking service. Service-to-service connectivity across VPCs and accounts. No VPC peering/TGW needed. Service network concept. Auth policies. Load balancing built-in. Simplifies service mesh.

## Hybrid & Multi-Region

### 91. What is hybrid DNS resolution?
**Answer:** Route 53 Resolver inbound/outbound endpoints. On-premises resolves AWS private zones (inbound). VPC resolves on-premises domains (outbound rules). Conditional forwarding. Centralize with RAM-shared resolver rules.

### 92. What is Network Manager?
**Answer:** Centrally manage AWS and on-premises networks. Global network view. Transit Gateway, VPN, Direct Connect monitoring. Route Analyzer for path validation. CloudWatch integration. Events and topology visualization.

### 93. What is Cloud WAN?
**Answer:** Managed WAN service. Core network with segments. Attachments: VPCs, VPN, Direct Connect, SD-WAN. Policy-based routing. Global network. Replaces manual TGW mesh. Network segmentation via policies.

### 94. What is multi-region VPC design?
**Answer:** Separate VPCs per region. Connect via TGW peering, Direct Connect Gateway, or VPN. Non-overlapping CIDRs essential. Consider data residency requirements. Latency-aware service placement. DNS routing for failover.

### 95. What is PrivateLink cross-region?
**Answer:** Not natively supported. Workaround: VPC peering or TGW peering between regions, then access endpoint. Or deploy interface endpoint in each region. Consider latency implications. Evaluate vs public endpoint with TLS.

### 96. What is AWS Network Bandwidth?
**Answer:** Instance-dependent. Enhanced Networking (ENA) for high bandwidth. Placement groups for maximum network performance. 5-100+ Gbps depending on instance type. Aggregate bandwidth shared across flows. Single flow: ~5-10 Gbps.

### 97. What is enhanced networking?
**Answer:** SR-IOV for high PPS, low latency. ENA (Elastic Network Adapter): up to 100 Gbps. Required for modern instance types. No additional cost. Check with aws ec2 describe-instances. Enabled by default on most modern instances.

### 98. What is Placement Groups networking?
**Answer:** Cluster placement group: lowest latency, highest throughput between instances. Single AZ, single rack. Spread: across hardware (HA). Partition: separate failure domains. Cluster for HPC, spread for HA.

### 99. What is jumbo frames?
**Answer:** 9001 MTU (vs standard 1500). Supported within VPC. Reduces overhead for large transfers. Check path MTU: tracepath. Direct Connect: up to 9001. VPN/Internet Gateway: 1500 MTU. Some instance types only.

### 100. What is VPC design best practices?
**Answer:** Multi-AZ subnets. Separate public/private tiers. Non-overlapping CIDRs across VPCs. Use Transit Gateway for complex topologies. VPC endpoints for AWS services. Flow logs for monitoring. Defense in depth (SG + NACL). Plan CIDR for growth. Tag everything. Automate with IaC (CloudFormation/Terraform).

---
**Total: 100 AWS Networking Q&As**
