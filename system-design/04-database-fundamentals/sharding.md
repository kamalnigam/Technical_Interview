# Database sharding without approving a return twice

[Handbook](../README.md) · [← Partitioning](partitioning.md) · [Shard migration exercise](shard_move.py) · [Replication →](replication.md)

**Interviewer** — Our largest merchant generates 40% of all submissions. The writer is running out of capacity. We can move merchants between clusters, but that merchant alone exceeds the safe throughput of one cluster. How do you split its writes and still guarantee that three purchased units cannot produce four approved returns?

> Start with the records that must agree at commit. I would route an order, its line balances, return decisions, replay receipts and pending events to one writer. That lets different orders progress independently while keeping the last-unit decision local. I would use a separate view for the merchant dashboard. The difficult part is proving which writer can accept a retry during a move.

## 1. Decide whether a shard boundary is warranted

[Monthly partitions](partitioning.md) make old history easier to remove. [Read replicas](scaling.md) absorb eligible queries. Neither creates another independent writer for a saturated order service. First confirm that the remaining load comes from many independent orders. Moving one heavily contested balance to a new machine simply moves the queue.

Assume the following hypothetical measurements after query tuning. One shard group consists of a writer and its recovery replicas. Its tested limit is 3,000 submissions/s with the required durability and latency. Plan for 70% of that limit, or 2,100/s, to leave operating margin.

| Calculation | Result | Consequence |
| --- | ---: | --- |
| Peak across merchants | 12,000/s | At least six groups under perfect balance |
| Largest merchant | 4,800/s | A single merchant assignment exceeds even the tested limit |
| Largest merchant alone divided by 2,100 | 2.29 | At least three groups must serve its orders |
| Eight groups with equal load | 1,500/s each | 600/s of planning margin per group |
| Hottest group at 1.6 times average | 2,400/s | Eight groups still miss the target under this skew |

If the same skew persists, the arithmetic minimum becomes ceiling(12,000 × 1.6 / 2,100) = 10 groups. Before buying them, inspect the busiest routing buckets. Moving 400 submissions/s from the 2,400 group to a 1,500 group leaves 2,000 and 1,900 respectively. That works only if movable buckets of suitable size exist and the destination also has storage and replay capacity.

**Is spare throughput enough to survive losing a group?** The remaining writers do not automatically possess its data. Promote an eligible replica of the affected group under a protocol that excludes the former writer. Test capacity after promotion and while rebuilding redundancy. State the acknowledged-write loss objective separately.

## 2. Choose the transaction boundary before the hash

| Route by | What stays local | What gets harder |
| --- | --- | --- |
| Merchant | Dashboard and merchant totals | A large merchant cannot spread writes |
| Customer | Customer timeline | Guest orders, identity merges and shared orders |
| Merchant and order together | Every line and return against one order | Merchant-wide reports and cross-order limits |
| Return ID | Looking up a single return | Two returns can consume the same order balance on different writers |

I would use immutable merchant and order identifiers, encode them unambiguously and apply the same versioned hash in every client. Map the hash to one of 4,096 logical buckets, then look up the bucket’s owner and **epoch**, a monotonically increasing ownership generation. Keep the bucket count stable when adding a machine. Changing a direct hash modulus from eight to nine would move roughly eight ninths of uniformly hashed keys. A directory lets us move only selected buckets.

At eight groups there are 512 buckets per group on average. Equal bucket counts say little about CPU. Track peak submissions, bytes, lock waits and replication lag per bucket. A single oversized order still needs serialized decisions. Splitting its rights requires a new business rule, such as independent per-line quotas, and proof that the original guarantee survives.

## 3. Trace the command and the dashboard

```mermaid
flowchart LR
    C[Returns API] --> R[Bucket directory]
    C -->|Order and epoch| W[Owning writer]
    W --> T[(Balance, receipts and outbox)]
    T --> P[Projection consumer]
    P --> Q[(Merchant queue)]
    S[Support] --> Q
    S -->|Approve against current balance| C
```

The API authorizes the merchant and resolves the order. The writer validates its ownership generation inside the same serialization boundary as the mutation. Look up the request ID scoped to the order. A matching replay returns the stored decision. Different content under the same key fails. For a fresh command, conditionally decrement the line balance, persist the outcome and record any outgoing event in one transaction. Serialize competing receipt claims so a duplicate cannot spend twice. See [the original returns model](sql-vs-nosql.md).

A support list compiled by querying eight groups must merge up to 160 candidates for a 20-row page. If each group independently meets a deadline 99% of the time, all eight meet it only about 92.3% of the time. Real failures can be correlated. For a frequent dashboard, project changes into a merchant-oriented read store. Deduplicate event IDs, detect missing order versions and measure lag. On approval, return to the owning writer.

**What if finance adds a hard daily merchant cap?** Two orders on different shards can both observe the final available allowance. A dashboard total is unsafe for admission. One option is a central reservation authority with idempotent grants and explicit settlement. Another is to allocate disjoint allowances whose sum never exceeds the cap. That reduces coordination at the expense of stranded capacity. Before reclaiming a grant, prove its old owner can no longer spend it. If atomic acceptance across both stores is mandatory, evaluate a coordinated transaction or change the ownership boundary.

## 4. Move a bucket while clients keep old routes

Assume bucket 317 moves from East at generation 7 to West at generation 8. A directory update alone cannot revoke an old connection. The following protocol accepts a short write pause for this bucket.

| Phase | Permitted writer | Evidence required before advancing |
| --- | --- | --- |
| Copy | East, 7 | Consistent snapshot paired with a retained change position |
| Catch up | East, 7 | Ordered, replayable changes including deletions, receipts and pending events |
| Fence and drain | Neither after drain | East durably rejects further commits for the bucket and all prior transactions have resolved |
| Verify | Neither | West applied the final committed position and balances, decisions and event identities reconcile |
| Activate | West, 8 | Coordinator grants exclusive ownership, then publishes the route |
| Observe | West, 8 | Old clients refresh on rejection, replication back to East is healthy if reversal is required |

A practical fence can use a bucket ownership record. Commands hold a shared lock on the active generation through commit. The mover takes a conflicting lock, waits for existing commands and commits the disabled state. All write paths, including background jobs, must obey the fence. Recovery and promotion must preserve it. If an old replica can be promoted with stale ownership, the guarantee is broken.

Persist migration phases in a strongly consistent coordinator. If it crashes after fencing East, resume from the durable checkpoint. If activation acknowledgment is lost, establish West’s actual authority before granting another lease. When exclusivity cannot be established, pause the bucket. Avoid replaying external refunds from both copies of the outbox. Carry stable effect IDs through the move and reconcile uncertain outcomes with the downstream provider.

**How long will this take?** A 120 GiB snapshot copied at 80 MiB/s takes 1,536 seconds. At 12 MiB/s of changes, 18,432 MiB accumulate if replay starts after copying. Applying 36 MiB/s while writes continue drains that backlog in 768 seconds. The total is 38.4 minutes before validation. Only the final drain, verification and handoff need block commands if earlier checks run online. If apply throughput falls to 12 MiB/s, catch-up stalls. Throttle, add capacity or reschedule before fencing.

For a concrete implementation to compare, read the [Vitess Reshard workflow](https://vitess.io/docs/23.0/reference/vreplication/reshard/). The protocol above is an interview design with explicit assumptions.

## 5. Reproduce the lost response

Run `python3 system-design/04-database-fundamentals/shard_move.py` from the repository root. The [exercise](shard_move.py) models atomic steps in memory. It tests decision histories and stale routes. It cannot establish crash safety, database locking or consensus behavior.

1. East accepts request A for one unit. West copies the remaining two.
2. East accepts B for one unit, but the caller loses the response. West still believes two remain.
3. In an isolated unsafe branch, West immediately accepts C for two. The business has now promised four units against three.
4. In the protected branch, East stops accepting commands. West applies B and its receipt before opening. Retrying B returns the saved response. C fails and D consumes the final unit.
5. West is fenced, East receives the newer decisions and reopens at generation 9. A delayed generation-7 request is rejected even though it reached the correct machine again.

**Why copy rejected decisions?** A caller could lose the response to C. If a later cancellation restores capacity, replaying C as a fresh request changes the original outcome. Preserve both successful and rejected business decisions for the agreed retry window.

**Rollback decision.** Before West accepts writes, a verified abort can restore East under a fresh generation. After West accepts even one write, reversal requires another synchronized move. Pointing the directory back to an old snapshot can resurrect spent units. In a production rehearsal, interrupt each phase, retry through a stale router and reconcile approved quantities, request outcomes and downstream effects before releasing the next bucket.
