# Gossip protocols when half the fleet cannot see the other half

[Handbook](../README.md) · [← Distributed locking](locking.md) · [Dissemination lab](gossip_lab.py) · [Circuit breaker →](circuit-breaker.md)

**Interviewer** — We run 256 refund workers. A network fault separates them into two groups of 128. Both groups are processing requests and both report that the other group has failed. Can we rely on gossip to remove unhealthy nodes, replace the missing workers and keep refunds moving?

> I would use the observations to steer new requests away from unreachable paths, with checks on remaining capacity. I would keep refund assignment under a separate authority. Both halves can observe real communication failures while every worker remains alive. A membership report cannot establish that the other half has stopped executing.

## 1. Separate detection, dissemination and action

A gossip protocol spreads information through repeated exchanges among a subset of peers. Each participant maintains a local view. Different participants can hold different views during ordinary propagation, and that disagreement can persist through a network partition.

| Stage | Question | Evidence or control |
| --- | --- | --- |
| Detection | Can this observer reach worker B? | A direct probe, an indirect path or a missed deadline |
| Dissemination | Which peers have heard the observation? | Versioned updates, retransmission and periodic reconciliation |
| Interpretation | Does this update supersede the record I hold? | Member identity, incarnation and state-transition rules |
| Action | What may change because of this observation? | Routing policy, capacity guard or an authoritative transfer decision |

A fully connected design in which each of 256 members sends one message to every other member per interval generates 65,280 directed sends. Selecting three distinct peers per member generates 768 sends in a fully active interval. The second number excludes acknowledgments, indirect probes and state reconciliation. If every message carries the entire membership table, bytes can still grow quadratically even when the message count grows linearly.

**Why use gossip if a registry already exists?** Local observations help identify a bad path before an authoritative registration changes. A registry provides a common place to obtain configured destinations and policy. A small deployment with reliable registry watches may gain little from another protocol. I would add gossip only for a specific need such as large-scale membership dissemination or operating through intermittent control-plane connectivity.

## 2. Walk through a SWIM-style suspicion

The original [SWIM paper](https://www.cs.cornell.edu/projects/Quicksilver/public_pdfs/SWIM.pdf) separates randomized failure detection from membership propagation. The following example uses illustrative timers and a simplified state model.

1. A selects B and sends a direct probe. No acknowledgment arrives within the direct deadline.
2. A asks C, D and E to probe B on its behalf. If C reaches B and returns the acknowledgment, A has evidence of an alternative path. Direct traffic from A to B may still fail.
3. If no acknowledgment arrives, A records suspicion about B at incarnation 12. Peers spread this information alongside ordinary protocol traffic.
4. B learns about the suspicion, advances its own incarnation to 13 and announces that it is alive. Recipients prefer this newer evidence over the earlier suspicion.
5. A member that does not receive a refutation before its suspicion deadline may mark B failed locally. That conclusion can be mistaken during delay or partition.

Indirect probes help when the failures are independent enough to provide alternative paths. Three helpers all using the same failing gateway may add traffic with little benefit. A CPU-starved observer can also miss every reply. Monitor scheduling delay and the observer’s own health before interpreting a sudden surge of suspicions. Compare [Consul’s use of gossip](https://developer.hashicorp.com/consul/docs/concept/gossip) with the [heartbeat timing exercise](README.md).

**Can we promise detection in one probe interval?** In a simplified system with one failed member, each of 255 healthy members independently chooses one of 255 peers per round. The chance that nobody chooses the failed member is (254/255) raised to 255, about 36.7%. The chance of at least one selection is about 63.3%. After three independent rounds the chance of no selection is still about 5%. Selection is only the start. Probe timeouts, suspicion and dissemination add delay. Real implementations may cycle through shuffled members or adapt probe timing.

## 3. Choose how updates spread

| Exchange | Useful behavior | Cost or weakness |
| --- | --- | --- |
| Push | A newly informed member sends the change to selected peers | Near convergence, many sends reach peers that already know |
| Pull | A member asks peers for missing state | Efficient near the end when most peers have the update, slower when few do |
| Push-pull | Peers compare knowledge and exchange missing changes in both directions | More coordination and metadata per exchange |
| Periodic anti-entropy | Peers compare digests or state and repair omissions | Large repairs can compete with live traffic after a partition |

A practical design often spreads small changes quickly, limits their retransmission and periodically repairs differences. Reserve space for important membership updates and bound message size. Once a rumor’s retransmission budget is exhausted, a peer returning from a long outage needs another way to discover what it missed.

## 4. Measure propagation and network cost

Run `python3 system-design/07-distributed-systems-and-microservices/gossip_lab.py`. The [simulation](gossip_lab.py) starts with one informed node. Each informed node selects distinct random peers each round. Recipients can forward only in the next round. Messages attempted across the simulated partition are dropped. The partition heals after round ten in the final scenario.

Each row summarizes 100 deterministic seeds on Python 3.9.6. Percentiles use nearest ranks. Sends include duplicates and dropped messages. The median sends and median rounds are calculated independently.

| Peers per sender | Random loss | Partition | Median rounds | p95 rounds | Median attempted sends |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 0% | None | 15 | 17 | 1,715 |
| 3 | 0% | None | 7 | 7 | 2,148 |
| 3 | 20% | None | 8 | 9 | 2,277 |
| 3 | 20% | First 10 rounds | 13 | 14 | 3,450 |

Increasing fanout from one to three reduced median rounds from 15 to seven under zero loss. Median sends rose about 25%. With a hypothetical 500 ms round, the partitioned case’s p95 of 14 rounds corresponds to seven seconds from the first announcement. Five seconds of that interval were spent separated. Detection time before the announcement is additional.

**Why did a ten-round split add only five median rounds compared with ordinary loss?** The first half kept exchanging information during isolation. At healing, many potential senders could reach the second half. The two phases overlap. The lab asserts that the isolated half learns nothing during the partition. A separate all-packets-lost control fails to converge within 200 rounds.

This is a push-only experiment for one update with unlimited retransmission until global completion. The simulator can see when every node has learned the update. An individual participant generally cannot. The model omits probe traffic, gossip queues, finite retransmission budgets and processing delays. Treat its results as a comparison of mechanisms rather than production timing guarantees.

## 5. Repair disagreement after a partition

Suppose the west group holds “B suspected, incarnation 12” and the east group holds “B alive, incarnation 13.” A delayed suspicion for 12 must not override 13. Within an incarnation, define deterministic precedence for competing states and authorize who can issue a refutation. Do not use wall-clock arrival order as the only evidence of recency.

**What if B restarts and reuses its IP?** Treat the process identity and network address separately. Either persist a monotonic incarnation with the logical identity or issue a distinct identity and retire the previous member. A stale packet from an old process must not revive an unrelated replacement. Keep removal records long enough to suppress delayed information. If disconnected peers can return after that retention window, require a full state refresh or explicit rejoin protocol before accepting their old membership claims.

When connectivity returns, rate-limit full synchronization and spread reconnects over time. Probe recovered endpoints before sending a full traffic share. Compare views across zones, measure time from refutation to routing recovery and track how often members oscillate between healthy and suspect. A fleet that converges on an incorrect view still has an incident.

## 6. Make the decision during the split

Assume each half normally handles 6,000 requests/s and has tested capacity for 7,500/s. If a global traffic manager moves all 12,000 requests/s into one half because it heard only that half’s suspicions, the destination is short by 4,500/s. Prefer local routing evidence and reserve capacity for critical work. Limit retries and shed optional reads before redirecting the entire workload.

For a refund worker, use [service discovery](discovery.md) to find reachable endpoints, [consensus](consensus.md) to authorize an assignment change and [a guarded write](locking.md) to reject the previous owner. If the ownership service cannot establish a quorum, do not appoint a replacement based on how many gossip messages arrived. Repeated copies of one rumor are still one observation.

**Sign-off drill.** Isolate one zone, stall an observer, restart a member with a reused address and replay a delayed suspicion after recovery. Measure false removals, probe traffic, convergence by zone, stale routing attempts and rejected obsolete writes. The release criterion is that disagreement may delay work or change routing while the same refund remains protected from competing owners.
