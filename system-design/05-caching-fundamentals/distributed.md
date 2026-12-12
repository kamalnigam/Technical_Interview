# Distributed caching when one node carries a sale

[Handbook](../README.md) · [← Eviction policies](eviction.md) · [Node loss lab](distributed_lab.py) · [Roadmap](../ROADMAP.md)

**Interviewer** — Eight cache nodes serve the returns dashboard. Each holds about one eighth of the keys. We lose one node and the database overloads. The team wants to add two more nodes and enable consistent hashing. What do you approve?

> I would first identify the traffic and miss cost attached to the failed keys. Stable placement limits which keys move. It cannot guarantee that their new owners have a warm copy or that one popular order fits on a single node. I would protect database admission immediately, prefer a healthy warm replica when available and size the surviving owners using the busiest key’s traffic.

## 1. Draw the request path and ownership boundary

The order service owns the approval decision. The cache stores reconstructible summaries. A local process can hold a very short-lived copy of a popular summary. Shared cache nodes divide the larger working set among themselves. The service checks authorization, caller version and the original freshness deadline at every layer.

```mermaid
flowchart LR
    U[Authorized summary request] --> L[Local cache]
    L -->|Miss| R[Client routing table]
    R --> A[Cache owner A]
    R --> B[Cache owner B]
    A -.->|Copy| P[Replica in another zone]
    A -->|Miss| F[Bounded fill path]
    B -->|Miss| F
    F --> D[(Order read store)]
    C[Approval command] --> W[(Order writer)]
    W --> I[Versioned invalidation]
    I --> R
```

The diagram shows two owners for clarity. The fill path belongs to the application in this cache-aside design. A shared cache failure never changes who can approve a return. The invalidation consumer routes updates to the relevant cache owner. Local entries still need their own deadline and version checks.

**Why distribute at all?** Replicating the entire data set into each process offers fast reads but multiplies memory and invalidation work. Partitioning lets each node store a fraction. Replication within a partition adds redundant copies for availability. With 80 GB of payload across eight primary owners, each holds 10 GB on average. One replica per owner raises fleet payload to 160 GB. At 75% target occupancy the arithmetic floor is about 213.3 GB before per-process overhead, skew and migration buffers.

## 2. Choose how a client finds the owner

| Placement | What happens when membership changes? | Operating cost |
| --- | --- | --- |
| Hash modulo node count | Many keys receive different owners even when their old owners survive | Very cheap lookup, disruptive resizing |
| Consistent hash ring | Affected ranges shift to neighboring owners | Virtual nodes improve balance, membership and weights need coordination |
| Rendezvous hashing | Highest-scoring live node wins for each key | Simple removal behavior, one score per candidate in the basic implementation |
| Stable slots with an ownership map | Operators or a controller move selected slots | Clients must handle stale maps and in-progress moves |

Rendezvous hashing assigns a deterministic score to each key and node pair. If A wins and disappears, the second-highest score wins. If A did not win, removing it leaves the winner unchanged. The [exercise](distributed_lab.py) uses stable BLAKE2b scores, equal node weights and a shared view of membership. Reordering the candidates does not change distinct scores. Real clients must agree on key encoding, node identity and the membership generation.

**Client routing or a proxy?** Client routing avoids an extra hop and can spread requests across connections efficiently. Multiple language clients must converge on compatible behavior. A proxy centralizes topology and retry policy but adds network work and another tier to scale. With either design, monitor stale-route retries, connection churn and topology refresh latency.

## 3. Measure traffic movement separately from key movement

Run `python3 system-design/05-caching-fundamentals/distributed_lab.py`. The model assigns 21,000 ordinary keys at one request/s each and a single popular key at 3,000/s. All 21,001 keys map across eight owners. For comparison with [Caching 101](README.md), assume warm traffic has a 96% usable hit rate and the source can absorb 1,800 reads/s. Each uncombined miss costs one source read.

| Finding from the deterministic placement | Result |
| --- | ---: |
| Keys on A | 2,558 of 21,001, about 12.2% |
| Requests routed to A | 5,557 of 24,000/s, about 23.2% |
| Keys moved when A disappears | 2,558 |
| Keys moved from surviving owners | 0 |
| B’s traffic before and after inheriting the hot key and other keys | 2,570 → 5,918/s |

A node provisioned for 5,700 requests/s would survive the initial peak on A but fail on B after redistribution. The seven-node average is only about 3,429/s. Adding capacity somewhere else may leave that specific bottleneck unchanged.

### The first second of recovery

Assume the routing map has converged, no replica is available and the moved keys have no warm copies. Let C be the rate of requests that now miss unconditionally. The other requests retain a 4% miss rate.

```text
expected source reads/s = C + 0.04 × (24,000 − C)
                        = 960 + 0.96 × C
largest affordable C    = (1,800 − 960) / 0.96 = 875 requests/s
```

Losing A exposes 5,557 requests/s. If every affected request independently fetches, the expected demand reaches **6,294.72 reads/s**. This is a stress scenario in which successful fills do not reduce demand during the interval.

Now allow one shared fetch for the hot key and serve its other 2,999 requests from that result. The 2,557 ordinary moved keys still need a read each. Warm traffic contributes 18,443 × 0.04 = 737.72 reads. Total demand is **3,295.72 reads in the first second**, still about 1,496 over budget. The hot key was only part of the failure.

The lab computes expected counts. It does not model elapsed time, partial warm-up, retries, network partitions or a real cluster. Use a trace with measured fetch durations to estimate how quickly the system returns to steady state.

## 4. Design the degraded path

1. **Bound work before retrying.** Reserve database connections for commands. Allocate a fleet-wide fill rate and concurrency budget. Forty instances each configured for 1,800/s would permit 72,000/s. Divide ownership of the budget or enforce it at a shared boundary. Include background refresh and retries.
2. **Distinguish a miss from an unreachable node.** A healthy miss is a candidate for population. A connection timeout consumes the request deadline and can affect thousands of keys together. Stop repeated probes to the failing owner, refresh topology with jitter and admit limited recovery probes.
3. **Use a warm copy when safe.** A replica in another failure domain can retain much of the working set. Check the order version and deadline before serving it. An older replica might still contain a draft after an approval invalidation. Treat an unacceptable copy as a miss.
4. **Share the expensive work.** Coalesce identical fills, allow only a bounded number of waiters and reject stale publication tokens. Apply the [version rules](strategies.md) if a paused owner finishes after another loader.
5. **Choose who waits.** Give confirmation reads a separate protected path. Reduce support polling, pause speculative refresh and serve only eligible snapshots. If the freshness deadline passes, show a delayed state. Restore normal traffic gradually as measured source demand falls.

**What if even one key exceeds a node’s limit?** Moving a slot merely relocates that demand. A small local cache can collapse repeated reads within each process. A second option is to replicate a read-heavy value under several physical keys and select one per read. Then account for invalidating all copies, publishing versions consistently and paying for extra memory. Splitting one logical result into pieces only helps when consumers can request a subset.

## 5. Explain the Redis Cluster variant

Redis Cluster uses 16,384 hash slots. The rendezvous exercise illustrates the placement problem with a different algorithm. In Redis Cluster a client can cache a slot map and route directly. A `MOVED` reply points to the slot owner and should prompt a routing update. An `ASK` reply during migration redirects the current operation temporarily. Send `ASKING` on the destination connection before the redirected command and keep the ordinary mapping until ownership changes. Bound redirections within the original deadline. See the [Redis Cluster specification](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/).

For a summary and its publication guard, keys such as `summary:{t17:o981}:value` and `summary:{t17:o981}:guard` share a hash tag. That permits a same-slot atomic operation. Tagging all orders with just the merchant ID can place an entire large merchant on one slot. Co-locate the smallest set that actually needs atomicity.

Asynchronous cache replication can lose a recent invalidation on failover. Where the application cannot tolerate that uncertainty, validate against a caller-supplied version or read the order owner. An empty replacement and an outdated replacement fail differently. Test both.

## 6. Run the architecture review

| Fault to inject | Evidence to capture | Decision |
| --- | --- | --- |
| Lose the busiest owner with a healthy replica | Promotion time, usable hits, stale-version rejections | Can the replica handle the peak independently? |
| Lose both copies of a partition | Admitted fills, delayed responses and checkout p99 | Does the source stay inside its protected envelope? |
| Return a node with an obsolete local routing map | Redirect counts, duplicate fills and convergence time | Can recovery complete without retry amplification? |
| Move a hot slot during an approval | Versions actually returned to the buyer and agent | Does the user-visible contract survive migration? |
| Start an export while one node is down | Per-node evictions, bytes and source CPU | Does the [admission policy](eviction.md) protect the reduced fleet? |

**Decision.** Fund independent warm copies and bounded fallback first if a cold partition breaches the source budget. Expand the fleet when the surviving owners lack measured throughput or memory. For this workload, I would also isolate the popular order’s read traffic and repeat the failure test before approving the sale.
