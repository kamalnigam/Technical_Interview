# Consistent hashing when a ninth cache node joins

[Handbook](../README.md) · [← Latency and throughput](latency.md) · [Placement experiment](placement.py) · [CAP and PACELC →](cap-pacelc.md)

**Interviewer** — The egress issue is fixed. Our product cache now needs more memory. We can add a ninth node without restarting the existing eight. Would you let the platform autoscale this pool during the sale?

> I would approve adding the capacity and hold the routing change until we measure which traffic will move. With the same ring and key count, one workload in this exercise sends about 1,381 reads/s to the origin during a cold cutover. Moving the popular product instead produces about 3,433 reads/s. The origin limit is 2,000. The deciding evidence is the traffic weight and refill cost of the affected keys.

Assume a rebuildable product cache with one owner per key. It serves the [flash-sale read path](README.md). The database still decides whether stock can be reserved. A cache ownership decision never transfers the authority to sell inventory.

## 1. Why a small membership change can become an outage

Suppose every client computes `hash(key) % node_count` and indexes a stable list of nodes. With eight nodes, hash 80 maps to node 0. With nine it maps to node 8. Hash 81 moves from 1 to 0. Existing nodes are healthy, but a lookup now misses wherever its destination has changed.

For a uniform hash across the 72 possible residues modulo 72, the old and new indexes agree for residues 0 through 7. Only 8/72 = 1/9 stay put. About **88.9%** move. This calculation assumes the new node is appended and previous indexes retain their identities. Reordering the membership list introduces another source of churn.

Consistent hashing assigns stable positions to the owners and keys on a circular token space. The owner is the first token at or clockwise after a key. Searches beyond the largest token wrap to the smallest. Adding a token divides only one existing interval.

## 2. Work a ring on the whiteboard

Use an illustrative token space from 0 through 99. A owns token 10, B owns 40 and C owns 80. Add D at 25. An interval excludes the previous token and includes its own.

```mermaid
flowchart LR
    A[A at 10] -->|11 through 25| D[D at 25]
    D -->|26 through 40| B[B at 40]
    B -->|41 through 80| C[C at 80]
    C -->|81 through 99 and 0 through 10| A
```

| Key hash | Before | After | Explanation |
| ---: | --- | --- | --- |
| 10 | A | A | Exact token match |
| 11 | B | D | First position after A |
| 25 | B | D | D owns the inclusive boundary |
| 26 | B | B | Outside D’s interval |
| 97 | A | A | Clockwise wrap |

Only positions 11 through 25 move, all from B to D. D receives 15% of this space, not the ideal 25% for four equal machines. With equally weighted, independently placed tokens, the expected share of a new node in an eight-to-nine expansion is 1/9. An individual ring can differ substantially.

**Removal is the reverse operation** if all surviving tokens stay fixed. Removing D hands its interval to B. With just one token per node, B absorbs that entire load. A node can therefore fail under the added work even when the cluster has spare capacity elsewhere.

## 3. Virtual nodes and the limits of balancing

Assign each physical node multiple stable token positions, for example the first 64 bits of SHA-256 over `node/7/42` for virtual token 42 of node 7. With 128 tokens each and nine nodes, a client binary-searches 1,152 sorted entries. Ring construction costs O(T log T) for T tokens, storage O(T), and a lookup O(log T). Build a replacement map off the request path and swap snapshots atomically.

More tokens spread intervals across more neighbors. They also increase metadata, recovery coordination and the number of ranges involved in maintenance. A machine with twice the useful capacity might receive twice the tokens, but byte-heavy values and skewed request costs can defeat that approximation. [Amazon’s Dynamo paper](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf) and [Cassandra’s architecture guide](https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html) describe partition placement and replication in durable systems.

A virtual node changes placement granularity. It cannot split a single product key. If one product receives 20% of 10,800 reads/s, its owner handles at least **2,160 reads/s** before accounting for any other products. Consider short-lived local copies, request coalescing or multiple read replicas for that item. Every extra copy needs a freshness policy. Do not apply this technique to a mutable inventory counter without a separate ownership design.

## 4. Reproduce the placement decision

Run `python3 system-design/01-core-concepts/placement.py`. The [experiment](placement.py) hashes 100,000 deterministic SKU strings. For each row the same token generation rule is used before and after adding node 8. The code verifies that every key moved by the ring lands on the new node.

| Placement | Keys moved | Largest final key share | Origin reads/s at uniform demand |
| --- | ---: | ---: | ---: |
| Modulo | 88.791% | 11.315% | 9,650 |
| 1 token per node | 6.423% | 26.317% | 1,199 |
| 32 tokens | 7.674% | 14.128% | 1,327 |
| 128 tokens | 10.250% | 12.821% | 1,592 |
| 512 tokens | 10.711% | 11.949% | 1,639 |

One token looks attractive if the sole objective is minimizing movement. A node owning 26.3% of keys in a nine-node pool is a substantial imbalance. Conversely, a perfectly balanced modulo layout can cause a large cold-cache incident during expansion. Compare both steady state and transition cost.

**Do not read the table as a migration from 32 to 128 tokens.** Each row starts with a fresh eight-node configuration. Altering token counts on existing machines can move keys among old owners too. Evaluate the actual current and proposed maps.

### Convert movement into a dependency budget

Assume 10,800 cache lookups/s, a 95% hit rate on unchanged keys, one origin read per miss and no fallback or request coalescing. Let m be the fraction of **requests** sent to cold owners. In the first instant, assume every such request misses.

```text
origin reads/s = 10,800 × [m + (1 − m) × 0.05]
               = 540 + 10,260 × m
maximum m at 2,000 reads/s = (2,000 − 540) / 10,260 ≈ 14.23%
```

At a safer operating target of 1,600 reads/s, the allowance is about **10.33%**. The uniform 128-token case narrowly fits. A small change in hit rate, retries or unrelated database traffic could erase that margin.

| 128-token workload | Keys moved | Traffic moved | Estimated origin reads/s |
| --- | ---: | ---: | ---: |
| Uniform | 10.250% | 10.250% | 1,592 |
| SKU 0 takes 20% and stays on node 7 | 10.250% | 8.200% | 1,381 |
| SKU 9 takes 20% and moves from node 1 to 8 | 10.250% | 28.199% | 3,433 |

Only the identity of the popular item changes between the last two rows. These are initial rates under a pessimistic cold-miss model, not measured traffic over a minute. A coalesced fill for a popular key may complete quickly. Conversely, clients retrying a slow origin can push demand higher. Measure miss concurrency and refill duration as well as hit rate.

## 5. Design a rollout that survives mixed membership

1. **Freeze the protocol.** Agree on key normalization, tenant prefix, UTF-8 encoding, digest width, unsigned byte order, token collisions and boundary rules. Publish cross-language fixtures for Java and Python. A Java signed long sorted with signed comparison will not match this lab’s unsigned order.
2. **Shadow the proposed map.** Sample the production access log without duplicating origin queries. For each key, compare old and new owner, request rate, object size and refill cost. Keep a separate report for the busiest keys. Compare peak windows as well as daily totals.
3. **Prepare capacity.** Admit the new process only after memory, connectivity and eviction policy are verified. Preload selected hot values within an explicit read budget. If the origin is already at its ceiling, defer warmup or source validated copies from healthy old owners.
4. **Change routing by version.** Publish an immutable map with an increasing epoch. During a bounded overlap, a miss at the new owner can consult the old owner once. Prevent forwarding loops. Coalesce concurrent fills, reject stale versions and propagate invalidations to both maps while old clients remain.
5. **Limit exposure.** Move deterministic key ranges in waves. Track map-version adoption, origin rate, hottest owner, evictions, stale reads, p99 and timely completions. Stop expanding when the sustained refill rate exceeds budget. Roll back routing using a newer epoch referencing the former layout only if those values are still valid.
6. **Retire the old route.** Wait for client convergence and the maximum relevant in-flight lookup interval. Remove temporary fallback, confirm origin demand stays bounded and measure time to reach steady state.

## 6. Principal interview challenges

**What happens if clients build rings from their own health checks?** A slow node can disappear from some clients’ maps while others keep sending traffic. The next owner receives a miss surge, slows down and is removed in turn. Use a coordinated membership policy with explicit epochs, damp transient changes and distinguish temporary request routing from permanent range movement. An unavailable membership service needs a defined last-known-good policy.

**Can we apply the same rollout to a durable key-value store?** A cache miss can be reconstructed. A lost acknowledged write cannot. For a durable store, preserve authoritative ownership during transfer, copy a consistent baseline, catch up mutations and deletes, verify replicas, then fence old writers before the handover. Select distinct physical replicas across failure domains. Three consecutive virtual tokens can belong to the same machine. The ring alone establishes neither consensus nor a safe write protocol.

**When would you choose another placement method?** For a small fleet, rendezvous hashing scores each key against every stable node ID and chooses the highest score. It avoids a token map at the cost of scoring the fleet per lookup in the straightforward implementation. Fixed logical partitions with an explicit assignment table make deliberate moves and throttled rebalancing easier, at the cost of managing that table. Compare remapping, lookup CPU, failure placement and operator control with trace replay.

**Would you authorize the expansion?** I would admit the ninth node but gate traffic on the measured hot-key report. In the SKU 9 case I would prewarm or isolate that item, replay the expected cold-start mix and demonstrate the 1,600 reads/s operating target before proceeding. If the largest owner is overloaded by one key, increasing virtual tokens alone does not address the cause.
