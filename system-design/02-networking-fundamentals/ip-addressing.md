# IP addressing when one zone disappears

[Handbook](../README.md) · [← OSI model](README.md) · [DNS cutover →](dns.md) · [Capacity exercise](addressing.py)

**Interviewer** — Our 3,600 checkout workers run across three zones. A zone fails during a rolling deployment. The compute team has enough machines, but some workers cannot start. Others start and then time out contacting a payment provider. Would you enlarge the subnets?

> I would investigate two independent pools. New workers need assignable private addresses in the surviving zones. Running workers need enough outbound connection mappings to reach the provider. A larger subnet can fix the first constraint while leaving the second untouched. I would size both for the overlap between failure recovery and deployment.

The exercise assumes an AWS VPC, IPv4 workers with one address each, equal placement and one public NAT gateway per zone with one assigned IPv4 address each. All numbers describe a design review. Actual allocations depend on the runtime, network plugin, provider quotas and observed connection reuse.

## 1. Begin with one connection

```mermaid
flowchart LR
    W[Worker in private subnet] --> R[Subnet route table]
    R -->|Private prefix| I[Internal service]
    R -->|Default IPv4 route| N[Zonal NAT gateway]
    N --> G[Internet gateway]
    G --> P[Provider HTTPS endpoint]
```

For an outbound HTTPS call, the worker selects an address from DNS and opens a TCP connection. A source address and ephemeral source port identify its end. The peer address, destination port and protocol complete the flow identity. Translation maintains state so return traffic reaches the original connection.

| Observation point | Illustrative source | Destination |
| --- | --- | --- |
| Worker socket | 10.64.17.9 port 49152 | 192.0.2.10 port 443 |
| Provider view after public egress | 198.51.100.7 port 61001 | 192.0.2.10 port 443 |

These are example addresses and ports. The public examples use documentation ranges. Port preservation is not assumed. If the provider records only the public source, correlate time, translated port, destination and application request ID where available. A single source IP can represent thousands of workers.

**What does an address tell you?** IPv4 has 32 bits. Private ranges 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16 can be reused across isolated networks. They carry no universal identity. A public address also needs working routes and applicable access policies. NAT provides translation. Specify authorization independently. See [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918.html).

## 2. Derive the subnet rather than memorize a table

A CIDR prefix fixes the leading bits. An IPv4 /20 leaves 12 variable bits, yielding 4,096 total addresses. Its mask is 255.255.240.0. The third octet advances in blocks of 16. Address 10.64.17.9 lies in 10.64.16.0/20, covering 10.64.16.0 through 10.64.31.255. Writing 10.64.17.0/20 as the network would leave host bits set.

For a conventional AWS IPv4 subnet in this example, the first four and last address are reserved. A /20 therefore provides 4,091 assignable addresses. Do not apply the traditional subtract-two shortcut to this platform. See [AWS subnet sizing](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html).

**Interviewer — Show the failure envelope.** Keep the total serving fleet at 3,600. Assume the deployment needs 25% extra workers during overlap, and each application subnet needs another 100 assignable addresses for endpoints, interfaces and operational headroom. Those 100 are separate from provider reservations.

| State | Workers per active zone | Required addresses per active zone | Free in a /21 with 2,043 assignable |
| --- | ---: | ---: | ---: |
| Three zones, stable | 1,200 | 1,300 | 743 |
| Two zones, stable | 1,800 | 1,900 | 143 |
| Two zones, 25% surge | 2,250 | 2,350 | **−307** |

The failed zone’s free addresses do not move to another zone. A dashboard summing free addresses across the VPC can remain green while a surviving subnet is full. The deficit also explains why a normal deployment rehearsal passed before the incident.

For a new deployment, split 10.64.0.0/18 into four equal /20 blocks. Allocate 10.64.0.0/20, 10.64.16.0/20 and 10.64.32.0/20 to application workers in zones A, B and C. Reserve 10.64.48.0/20 for growth. This is the worker allocation, not the full network plan. Public egress and other subnet tiers need their own coordinated address space. Each active /20 leaves 1,741 addresses at the assumed peak.

**Could we keep the /21?** Only 143 surge addresses remain for 1,800 workers, or 7.94% before any further reservations. An 8% surge needs 144 and already fails by one. A temporary option is to pause rollout during evacuation or restrict surge with a tested capacity floor. For a durable change, provision non-overlapping replacement subnets and migrate in waves. Budget for old and new workers to coexist. The /20 and /21 layouts in the lab are alternatives and overlap.

## 3. Test route selection in both directions

Consider an abstract routing table with three destinations. The model illustrates [longest-prefix selection](https://docs.aws.amazon.com/vpc/latest/userguide/route-tables-priority.html). It omits provider-specific ties, policy routing and managed local-route constraints.

| Destination prefix | Logical target | Example match |
| --- | --- | --- |
| 0.0.0.0/0 | Egress | 192.0.2.10 |
| 10.64.0.0/18 | Regional network | 10.64.32.1 |
| 10.64.16.0/20 | Zone B path | 10.64.17.9 |

For 10.64.17.9 all three prefixes match. The /20 fixes the most leading bits and wins. A more specific route can therefore redirect just one cohort while neighboring subnets remain healthy. Trace the reply separately. With stateful translation, the return path must reach the relevant mapping.

**Acquisition scenario.** A new business unit already uses 10.64.16.0/20. Advertising both copies into one routing domain cannot identify which 10.64.17.9 a caller intends. Inventory overlaps before joining networks. Prefer renumbering when feasible. Where it is too disruptive, expose a specific service behind a private endpoint or use an explicitly translated boundary. Document what address each side sees and how operators correlate both identities. DNS aliases alone cannot disambiguate two identical destination addresses in the same routing context.

## 4. Explain why a healthy worker still times out

Assume each worker can hold 30 simultaneous TCP connections to the same provider IP on port 443. The [AWS NAT gateway documentation](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-basics.html) gives a limit of up to 55,000 simultaneous connections per assigned gateway IPv4 address per unique destination IP, destination port and protocol combination.

| State | Potential connections per zonal gateway | Margin against 55,000 |
| --- | ---: | ---: |
| Three zones | 36,000 | 19,000 |
| Two zones | 54,000 | 1,000 |
| Two zones during rollout | 67,500 | **−12,500** |

This is an upper bound on demand, not evidence of exhaustion. Measure actual concurrent connections by destination, port allocation errors, connection churn and pending pool acquisition. Requests per second cannot substitute for the number of simultaneous mappings. A gateway can have available bandwidth while this particular destination encounters allocation failures.

Two gateway IPv4 addresses give a nominal combined ceiling of 110,000 for the destination under these assumptions. Verify permitted address counts, traffic distribution, public egress identity changes and partner allowlists before relying on the change. Additional addresses do not raise the partner’s own capacity.

**A software alternative.** At 2,250 workers, 24 connections each imply 54,000 mappings. That leaves only 1,000 spare. With a planning cap of 80% of 55,000, the per-worker maximum is floor(44,000 / 2,250) = 19. Before imposing that cap, load-test pool wait, connection reuse and HTTP/2 stream limits. A smaller pool can move the bottleneck into the client. Preserve the [checkout deadline](../01-core-concepts/fault-tolerance.md).

**Connection to DNS.** Two names resolving to the same IP and port still share that destination budget. Conversely, multiple addresses do not guarantee equal use. A DNS cutover consolidating two upstream IPs onto one can increase translation pressure even at constant traffic.

## 5. Would IPv6 remove the bottleneck?

IPv6 uses 128-bit addresses. A /64 leaves 64 bits for interface addressing. For a planning example, a /56 contains 256 /64 prefixes. Allocate prefixes by region and zone with room for growth. A large address space still leaves interface quotas, connection state and operational ownership to manage.

A dual-stack rollout needs working A and AAAA answers, routes, appropriate egress, application listeners, telemetry and partner support for each family. An IPv4-only provider still needs an IPv4 path or translation such as DNS64 with NAT64. Translation can preserve a shared IPv4 bottleneck at that boundary. Native end-to-end IPv6 can remove that translation requirement when both sides support it.

A client using [Happy Eyeballs](https://www.rfc-editor.org/rfc/rfc8305.html) can establish IPv4 connectivity while IPv6 is impaired. Aggregate success may look normal even as connection setup slows. Record selected address family, attempted alternatives and time to first usable connection. Evaluate canaries for both families before expanding.

## 6. Defend the launch decision

Run `python3 system-design/02-networking-fundamentals/addressing.py` from the repository root. The [offline model](addressing.py) prints the three demand scenarios, subnet alternatives and route choices. Change the fleet size or surge percentage and identify the first exhausted resource.

**Interviewer — What can we do in the next fifteen minutes?** Pause deployment overlap, retain healthy workers, compare subnet headroom with pending allocations, and check destination-specific NAT pressure. Avoid recycling all clients together. A synchronized reconnect can consume the remaining margin. Do not declare success until new workers acquire addresses and complete the payment path under representative load.

**What would change the long-term recommendation?** If actual concurrent connections are modest, I would investigate routing and upstream limits before buying more egress addresses. If the platform reserves address blocks in advance, I would replace the one-IP-per-worker model with observed block allocation and fragmentation. The proof is a rehearsal combining evacuation, deployment and the [DNS endpoint transition](dns.md).
