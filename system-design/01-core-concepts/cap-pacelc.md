# CAP and PACELC when two regions sell the last unit

[Handbook](../README.md) · [← Consistent hashing](consistent-hashing.md) · [Failover →](failover.md) · [History checker](history.py)

**Interviewer** — The retailer wants Mumbai and Frankfurt to accept orders independently during a network partition. Every buyer must see the latest global stock count. We cannot oversell. Which database would you choose?

> I would ask whether each region must be able to sell the last globally available unit while isolated. If yes, the contract is impossible under an unbounded partition. We can agree on one owner and pause some sales, divide the stock into regional allocations before the failure, or accept requests for later confirmation. Each option changes what a buyer can rely on. I would settle that question before selecting a database.

The exercise uses one product, one remaining unit, two regions and no cancellations or replenishment. A reservation must succeed if stock is available at its place in the operation order. This last rule matters. A service that always says “sold out” would avoid overselling by failing its business contract.

## 1. State the theorem precisely enough to use it

For a replicated register in an asynchronous network, [Gilbert and Lynch](https://users.ece.cmu.edu/~adrian/731-sp04/readings/GL-cap.pdf) show why the following guarantees cannot both hold in every execution when communication can be lost indefinitely.

- **Consistency** means linearizability here. Each completed operation appears to take effect at one instant between invocation and response. If a write finishes before a read starts, the read must respect that write. Concurrent operations may admit several legal orders.
- **Availability** means every request received by a non-failing node eventually completes with a valid result for the operation. There is no one-second bound in this definition. An immediate error cannot count as a successful read of the current stock.
- **Partition tolerance** asks what the system can guarantee in executions where messages between participants can disappear. A long delay can look identical to a broken path to a caller with a deadline.

The theorem concerns a guarantee across possible executions. A brief outage that heals before a retry succeeds does not refute it. The [checkout availability objective](availability.md) measures a different quantity, the fraction of operations meeting a customer deadline.

## 2. Give the two-history argument on a whiteboard

Start with a stock register containing 1 in both regions. Cut communication. West receives a request to read the latest global quantity. Compare two possible histories.

| Event | History A | History B |
| --- | --- | --- |
| Before the partition | Both regions know 1 | Both regions know 1 |
| While isolated | East does nothing | East commits 0 and acknowledges the buyer |
| After that acknowledgment would have occurred | West receives a read | West receives the same read |
| What West can observe | Local value 1, no messages | Local value 1, no messages |
| Required linearizable response | 1 | 0 |

West has the same evidence in both histories. Returning 1 violates B. Returning 0 violates A. Waiting for East can violate termination if communication never resumes. Refusing the read preserves safety while giving up availability for this operation. A timeout supplies a point to make that choice. It cannot reveal which history occurred.

**Interviewer — What if we merge later with last-write-wins?** Both regions might confirm different buyers before reconciliation. Picking one final record leaves an external promise to the other buyer. Convergence can restore a single stored value. Compensation, customer contact and inventory sourcing remain business obligations.

## 3. Inspect an actual operation history

Run `python3 system-design/01-core-concepts/history.py` from the repository root. The [checker](history.py) enumerates sequential orders for up to eight completed operations, discards orders that violate real-time precedence and executes the rest against a one-counter specification. The numbers below are event positions in a controlled trace, not clock readings from different machines.

East reserves the last unit between events 2 and 5 and returns success. Change only West’s operation.

| West operation | Legal order | Explanation |
| --- | --- | --- |
| Read between 1 and 6 returns 1 | West, East | The operations overlap. The read can take effect first |
| Read between 6 and 7 returns 1 | None | East already returned success before West began |
| Read between 6 and 7 returns 0 | East, West | The read observes the completed update |
| Reserve between 3 and 4 succeeds | None | No ordering allows two successful claims |
| Reserve between 3 and 4 reports empty | East, West | East can take effect before West even though East replies later |

The last result is a useful interview test. Sorting by response timestamps alone would put West first and falsely report an anomaly. For a real trace, use causal evidence such as a client receiving a confirmation and then initiating a read. Clock skew can fabricate precedence across machines. Preserve unresolved operations separately. A timed-out call may have committed, so deleting it can invalidate the analysis.

This finite checker can disprove a particular recorded history. Passing examples cannot establish that an implementation is linearizable under all schedules or that it always terminates.

## 4. Negotiate a different contract per operation

| Operation | During isolation | After communication resumes |
| --- | --- | --- |
| Browse a product | Serve a versioned catalogue entry while its age is permitted. Suppress stale quantity claims | Refresh by version and ignore older events |
| Reserve the last globally shared unit | Require the authorized side to confirm. Other callers get an explicit unavailable outcome | Resolve uncertain tokens against the authoritative ledger |
| Reserve regional inventory | Spend only previously assigned local rights | Reconcile consumption and outstanding transfers before rebalancing |
| Add to a wish list | Accept local edits if product agrees to a merge rule for concurrent add and remove | Merge by operation identity and expose the agreed conflict behavior |

**Why regional rights change the problem.** Give East 60 units and West 40 out of 100. During isolation, demand is 80 in East and 10 in West. East sells 60, West sells 10, 20 requests go unfilled and 30 units remain in West. An omniscient allocator could have fulfilled all 90. In exchange for local decisions, the business accepts stranded inventory. “No local allocation” is accurate. “Globally sold out” is false.

A transfer needs its own invariant. If West transfers 10 rights, durably remove those rights from West’s spendable balance, record one transfer identity, and credit East at most once. A lost acknowledgment must not cause West to refund itself while East can still spend the credit. Keep uncertain transfers unavailable until reconciled. Track the sum of spent, spendable and in-transit rights using a consistent accounting cut. Regional ownership does not by itself guarantee that the same buyer retrying across regions cannot place two orders. Route each intent to a stable authority or explicitly constrain cross-region retries.

## 5. Explain PACELC with a latency budget

[Daniel Abadi’s PACELC formulation](https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf) adds a second design question. During a **partition**, where do we sacrifice availability or consistency? **Else**, while communication works, what latency do we pay for the consistency guarantee? It is a design lens. It does not predict the latency of a deployed product from a four-letter label.

Consider an illustrative leader in East. A local read takes 4 ms. A West-to-East round trip takes 85 ms. Ignore queueing and connection setup for this single example.

| Healthy path | Illustrative elapsed time | Guarantee to examine |
| --- | ---: | --- |
| Read a West projection | 4 ms | Can lag a completed East write |
| West forwards a read to East | 85 + 4 = 89 ms | The serving leader must establish current authority and observe completed writes |
| Read locally after a session version arrives in 30 ms | 30 + 4 = 34 ms | Observes that session’s required version. A newer update from another session may be absent |

With a 75 ms read objective, forwarding every request misses the budget under these assumptions. For order status, a version carried from checkout can support read-your-writes. Verify that the token refers to the right stream and history. If the version is absent at the deadline, decide whether to wait, route remotely or show a pending state. If the business needs the latest global value regardless of session, a personal version floor is insufficient.

**Interviewer — Does synchronous replication solve this?** Durable receipt and query visibility are different milestones. A standby can have flushed a log record without replaying it. Waiting for a specific standby to apply a commit can help reads there. It gives no blanket guarantee about other replicas or old snapshots. See [the ACID acknowledgment table](../04-database-fundamentals/acid.md).

## 6. Challenge the quorum shortcut

Suppose there are three fixed replicas, writes require two acknowledgments and reads consult two replicas. Every read set intersects every successful write set. That intersection is useful evidence. It does not specify how to identify the newest valid value, handle concurrent writers or resolve a partial write.

Consider a coordinator that sends version 8 only to A before failing. B and C still store 7. A naive read of A and B returns the largest version, 8. A later read of B and C returns 7. Without another write, no linearization explains both completed reads. A protocol needs more than counting replies, for example a correctly ordered version protocol with quorum write-back before exposing the observed value, or a leader protocol with a safe read barrier.

During a 2–1 split, a majority-based protocol can make progress on the majority side under suitable leadership and timing assumptions. The isolated replica cannot unilaterally promise the same global guarantee. For a **two-node deployment**, requiring both votes leaves neither side with a majority after a split. A third voter may arbitrate leadership, but a voter without the data cannot restore missing orders.

## 7. Close the interview

I would record the decision as follows. Product browsing tolerates bounded staleness. Checkout confirms only against an authorized inventory owner. We will measure refused reservations, inventory stranded by region, cross-region latency and unresolved retries. If commercial demand justifies regional rights, we will first demonstrate conservation under interrupted transfers and repeated delivery.

The next question is operational. If the old writer goes silent, [what proof lets the team promote a replacement and reopen checkout?](failover.md)
