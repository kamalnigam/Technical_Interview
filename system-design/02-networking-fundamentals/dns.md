# DNS cutovers when clients keep using the old region

[Handbook](../README.md) · [← IP addressing](ip-addressing.md) · [Cutover experiment](dns_cutover.py) · [Proxies →](proxies.md)

**Interviewer** — We changed the checkout endpoint at noon. The DNS record has a 60-second TTL. At 12:01:15, the old region is still handling orders. The team wants to shut it down because the authoritative answer is correct. Would you approve?

> I would keep the old endpoint capable of handling late arrivals safely. First I would separate fresh DNS answers from reused connections. A client can open a connection with a still-valid old answer just before expiry and reuse it long afterward. I would inspect new connections and active sessions by region, confirm that only the authorized writer can mutate inventory, and drain the old path against measured client behavior.

This is a planned migration with both endpoints reachable. A hard regional outage has different behavior because connections fail, requests may be retried and some resolvers may serve stale records. The [failover chapter](../01-core-concepts/failover.md) explains how the database determines who may write.

## 1. Draw two paths on the board

```mermaid
flowchart LR
    A[Checkout client] --> P{Reusable connection?}
    P -->|Yes| O[Previously selected endpoint]
    P -->|No| J[Runtime or OS lookup]
    J --> R[Recursive resolver]
    R -->|Cache miss| D[Delegation chain]
    D --> Z[Authoritative server]
    Z --> R
    R --> J
    J --> N[Select address and connect]
```

On a cold lookup, the client typically asks a recursive resolver. If the resolver lacks the necessary cached data, it follows referrals from the root through the top-level domain to the authoritative zone. Much of that delegation information may already be cached. The authority publishes records. The recursive resolver performs the work of answering on behalf of the client. An existing connection can bypass resolution entirely. See [RFC 1034](https://www.rfc-editor.org/rfc/rfc1034.html).

Use the fictional name `checkout.shop.example`. Suppose it aliases `edge.shop.example`, which has IPv4 and IPv6 addresses. Before diagnosing “DNS propagation,” identify which link changed.

| Record | Decision it influences | Operational consequence |
| --- | --- | --- |
| NS | Which servers are authoritative for a delegated zone | Moving DNS providers also involves parent delegation caches |
| SOA | Zone metadata including fields used for negative caching | A recently missing name can remain absent to some clients |
| CNAME | Which canonical name to resolve next | A cached alias can continue pointing at the old target |
| A | IPv4 destination candidates | IPv4 traffic can move while IPv6 stays behind |
| AAAA | IPv6 destination candidates | A stale IPv6 path can affect only dual-stack callers |

The alias and target records can have separate TTLs. Changing the target’s A record and changing the alias itself are different operations. Follow the actual cached chain. Adding every TTL together as a universal cutover delay produces a misleading answer.

## 2. Reconstruct the 90-second migration

The authority changes at second 0. A recursive resolver cached the old answer at second −5 with a 60-second TTL, so it can answer with the old address until second 55. The example application independently caches a lookup for 30 seconds. It has continuous demand and opens a replacement connection every 45 seconds. Existing connections remain healthy.

| Time | Authority | Resolver | Client action |
| ---: | --- | --- | --- |
| −5 | Old | Stores old answer through its 60-second lifetime | No client connection yet |
| 0 | New | Old answer has 55 seconds remaining | Resolves old and connects |
| 30 | New | Old answer still valid | Application cache expires. Existing connection stays open |
| 45 | New | Old answer has 10 seconds remaining | Opens another old connection. Application cache now lasts to 75 |
| 55 | New | Old record expires | No lookup occurs |
| 75 | New | Would fetch new on a miss | Client continues sending over its established connection |
| 90 | New | Fetches new | First connection to the new endpoint |

The decisive fact is the connection at second 45. Even an application with no local cache can reuse that connection until second 90. A recursive cache normally returns the remaining TTL. The independent 30-second runtime policy is an explicit assumption in this model. Clients that respect the remaining lifetime, refresh ahead or drain on discovery updates will behave differently.

Run `python3 system-design/02-networking-fundamentals/dns_cutover.py` from the repository root. The [offline experiment](dns_cutover.py) emits lookup and connection events. It uses no live resolver.

| Change to the baseline | First connection to new endpoint | Interpretation |
| --- | ---: | --- |
| No change | 90 s | Resolver and connection refresh are out of phase |
| Disable application caching | 90 s | Connection reuse still dominates |
| Replace connections every 15 seconds | 60 s | More opportunities to observe a new answer, at higher setup cost |
| Resolver has only 5 seconds left at cutover | 45 s | The next connection can use the new address |
| Connection lives 300 seconds | None within 180 s | A healthy long-lived connection can outlast the observation window |

These are first-use times for one modeled client. They say nothing about when the final client in a heterogeneous fleet will move. Track first new traffic, last new connection to the old endpoint, last old request and last active stream as separate milestones.

## 3. Challenge the Java-specific assumptions

**Interviewer — We lowered DNS TTL to five seconds. Why do only some JVMs move?** Identify the exact resolution path for each client population. An application using the platform resolver can behave differently from a networking library using its own asynchronous DNS cache. Inspect runtime version, effective security properties, operating-system caches, proxy resolution and pool lifetime. Inspect the actual socket peer as well as the hostname.

For Java 21, the [InetAddress documentation](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/net/InetAddress.html) describes positive, negative and stale caching policies. Check the deployed settings for `networkaddress.cache.ttl`, `networkaddress.cache.negative.ttl` and `networkaddress.cache.stale.ttl`. These are security properties. A library that does its own lookup may bypass them. Avoid declaring a single TTL for all Java deployments.

A gateway can be the only component resolving the upstream name. In that case, restarting application JVMs may reconnect to the same gateway while its upstream pool still targets the old region. Identify both connection legs using the [OSI investigation](README.md).

### The endpoint that did not exist yesterday

A deployment probes a new name before its record exists. The resolver caches a negative answer. Creating the record does not invalidate that cached result. Distinguish NXDOMAIN, where the queried name does not exist, from NODATA, where the name exists but has no requested record type. A missing AAAA record does not imply there is no A record.

For authoritative negative responses with the relevant SOA, [RFC 2308](https://www.rfc-editor.org/rfc/rfc2308.html#section-5) derives the negative TTL from the smaller of the SOA record TTL and the SOA MINIMUM field. A runtime can also cache failures independently. In the lab, a resolver retains absence until second 40. The application checks at seconds 0, 15 and 30 and keeps each negative result for 15 seconds. Its first successful lookup occurs at second 45. A transient resolver failure is different from authoritative absence. Record the response code before changing the zone.

## 4. Design global routing without assuming request-level control

| Policy | Appropriate use | What to verify |
| --- | --- | --- |
| Weighted answers | Gradual migration across resolver populations | Actual request volume per region and per large client cohort |
| Latency-based answers | Select a plausible nearby endpoint | End-user latency, routing asymmetry and resolver location |
| Geographic answers | Select an endpoint based on inferred source geography | Data residency enforced in the application and storage layers |
| Health-based failover | Withdraw an impaired destination from future answers | Health signal quality, surviving capacity and treatment of cached destinations |

A 10% DNS weight does not cap requests at 10%. Suppose ten recursive resolvers each refresh once. One represents 60% of checkout traffic. If only that resolver receives the new endpoint, 10% of the answers move 60% of the requests. At 1,200 orders/s, prepare for 720/s in this example, six times the nominal 120/s. The distribution changes as caches renew. See [Route 53 weighted routing](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy-weighted.html).

If the new region can safely accept only 200 orders/s, enforce a measured traffic limit at a layer that sees requests. Route a stable cohort at a gateway when session affinity matters. Maintain one authoritative decision per operation key. DNS cannot prevent a retry from reaching another region.

**What if the authority becomes unreachable?** Some resolvers can serve expired data under defined conditions to improve availability, as described by [RFC 8767](https://www.rfc-editor.org/rfc/rfc8767.html). Plan for stale addresses beyond the nominal TTL. Ensure a retired endpoint cannot resume uncoordinated writes if callers continue reaching it.

## 5. Prepare a defensible cutover and rollback

1. **Inventory the path.** Identify public and private views, alias targets, A and AAAA records, recursive resolvers, service discovery libraries, proxies and connection lifetimes. Record baseline traffic and the actual destination selected by each cohort.
2. **Prepare the destination.** Confirm certificate coverage for the original hostname, host-based routing, capacity, data readiness, partner connectivity and the [outbound connection budget](ip-addressing.md). Exercise a synthetic transaction through both address families.
3. **Lower TTL early if useful.** For an existing 3,600-second record, publish the lower value ahead of the event and allow the previous positive cache lifetime to elapse after authoritative convergence. Lowering it at cutover cannot shorten copies already cached. Measure the increase in resolver traffic.
4. **Move a bounded cohort.** Compare fresh connections with reused ones. Check deadline success, duplicate outcomes, TLS failures, old-region requests and destination saturation. Pause if either side cannot safely resolve an existing order.
5. **Drain deliberately.** Stop assigning new work to old connections where the protocol permits. Bound the lifetime of long-running streams with client-compatible reconnect behavior. Stagger pool retirement to prevent a burst of handshakes and NAT allocations.
6. **Keep rollback safe.** Restoring a DNS record affects future lookups. Continue serving both paths safely while caches converge. If write authority has moved, keep the former region forwarding to the current owner or explicitly refusing unsafe operations. Never restore an obsolete writer merely by restoring its address.

## 6. Close the interview with an incident decision

**It is 12:01:15. Can we shut down the old endpoint?** No. In the example, a client is still using a valid connection until 12:01:30. I would first determine whether old traffic represents existing sessions or fresh lookups still selecting the old address. The first calls for a drain strategy. The second calls for resolver, record-chain and address-family investigation.

**What if the business requires a hard 30-second traffic shift?** Put steering behind a stable entry point that can stop assigning new requests to the old backend, with tested capacity and a separate strategy for in-flight calls. Keep the data ownership protocol independent of endpoint selection. Prove the deadline with representative long-lived clients, failed connections and retries. A TTL alone cannot establish that guarantee.
