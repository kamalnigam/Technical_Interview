# Strong vs eventual consistency when a settled refund moves backward

[Handbook](../README.md) · [← Stateful vs stateless design](state.md) · [Replica exercise](consistency_lab.py) · [Read-through vs write-through cache →](cache-policies.md)

**Interviewer** — A buyer submits a return, sees “approved,” then sees “settled.” Ten milliseconds later a refresh shows “approved” again. Both replicas are healthy and less than a second behind. Engineering says the system guarantees read-your-writes. Has it broken that guarantee?

> The buyer wrote the approval request. A payment worker recorded settlement later. Both screens can satisfy a minimum of the buyer’s own approved version while the second screen violates monotonic reads. I would carry forward the highest version the client has actually displayed. Before routing every request to a distant writer, I would ask which actions must also see changes the caller has never observed.

## 1. Turn “strong” into a testable contract

For this discussion, a strong single-object read means a **linearizable** read. Each operation appears to take effect at some point between invocation and completion, respecting the real-time order of non-overlapping operations. If a settlement completes before a read starts, that read must reflect settlement or a later write. A concurrent read overlapping settlement may legally observe either side of it. See [Jepsen’s definition of linearizability](https://jepsen.io/consistency/models/linearizable).

Eventual consistency means that, if writes stop and propagation and repair continue successfully, replicas converge. The definition alone supplies no five-second freshness guarantee, no assurance that a particular caller sees its latest write and no guarantee that switching replicas preserves observations.

| Contract | Concrete test on one order | What remains possible |
| --- | --- | --- |
| Eventual convergence | Stop writes, restore connectivity and verify equal final versions | A reader temporarily observes an older value |
| Read-your-writes | After the buyer receives v42, reject any earlier version in that session | Another actor has already committed v43 |
| Monotonic reads | After displaying v43, never show v42 in the same session | An unseen v44 exists elsewhere |
| Bounded staleness | Prove source coverage within the agreed time or version lag | A newer update inside the permitted interval is missing |
| Linearizable read | Respect every write completed before invocation | A concurrent update can finish after the read’s decision point |

A session may combine read-your-writes and monotonic reads. An API needs to define whether “session” follows the browser tab, authenticated device or account. A phone and laptop with independent local cursors cannot guarantee account-wide monotonicity without transferring that knowledge. [Azure Cosmos DB’s consistency documentation](https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels) illustrates how one implementation scopes its guarantees. Verify the actual database and client contract before relying on a label.

## 2. Make the interviewer predict five reads

The [exercise](consistency_lab.py) starts at v41, a draft. The authoritative writer completes approval v42 at 100 ms and settlement v43 at 200 ms. Replica East applies those changes at 110 and 350 ms. West applies them at 260 and 410 ms. The model assumes one ordered history, instantaneous reads and a writer that has established its authority.

Run `python3 system-design/09-system-design-trade-offs/consistency_lab.py`.

| Read starts | Preferred replica | Local result | Fixed minimum v42 | Authoritative read |
| --- | --- | --- | --- | --- |
| 150 ms | West | v41 | v42 from writer | v42 |
| 230 ms | East | v42 | v42 locally | v43 |
| 370 ms | East | v43 | v43 locally | v43 |
| 380 ms | West | v42 | v42 locally | v43 |
| 450 ms | West | v43 | v43 locally | v43 |

**At 150 ms**, the local replica contradicts the acknowledgment. A fixed v42 minimum repairs the buyer’s immediate confirmation.

**At 230 ms**, the fixed minimum passes but the response omits a settlement completed 30 ms before invocation. That distinguishes a session guarantee from a linearizable read even when the caller has never seen v43.

**At 380 ms**, the fixed minimum again passes while the screen regresses. Carrying the observed v43 forward forces the client to seek another source. West needs another 30 ms to catch up. If only West is reachable and the deadline permits ten milliseconds, a truthful response can retain the already displayed v43 with a refresh warning or return a retryable error. Claiming that v42 is current breaks the promised behavior.

The final row shows convergence in this trace. A passing example cannot prove that a deployed system is linearizable. Production testing needs overlapping operations, real failover, cache hits, retries and histories collected across independent clients. The [CAP and PACELC exercise](../01-core-concepts/cap-pacelc.md) explores the partition case.

## 3. Enforce a minimum version end to end

1. **Commit.** In the same transaction that changes order state, advance a durable per-order revision. Include that revision in the response and in the outbox event.
2. **Remember.** The caller keeps the maximum of the last acknowledged write and last applied read for that order. If an earlier HTTP response arrives late, compare versions again before rendering. Correct server routing alone cannot stop an old browser callback.
3. **Read.** Authorize the caller, then retrieve the payload and its revision together. Accept a cached or replicated answer only if it meets the requested minimum and any independent age constraint. An absent row on a lagging reader may mean creation has not arrived.
4. **Escalate.** Try a qualifying replica within the remaining deadline, then use a bounded authoritative path. Limit fallback concurrency so lag cannot turn into writer exhaustion. Return an explicit delay if no eligible copy exists.
5. **Survive movement.** Preserve the revision across migration and bind tokens to the correct object incarnation. Deleting and recreating an order with a reset counter can otherwise make an old minimum meaningless. Treat caller-provided versions as constraints, never as proof of authorization.

Suppose 8,000 reads/s normally use replicas. During lag, 15% fail the minimum check. That generates 1,200 potential writer reads/s. The writer has room for only 500. At least 700/s must find another eligible reader, wait within budget or receive a delayed result if all those failures persist. If clients retry twice without backoff the attempted fallback volume can be much higher. Measure unique successful reads separately from attempts.

## 4. Protect the invariant where it can break

**Interviewer** — We upgraded every balance read to linearizable. Can two refunds still overspend the account?

Yes. Two reads can both complete while the balance is still 3,000 cents. Each client then asks for 2,000. If approval is an unconditional write based on the earlier observation, both can issue a payment. No read returned a stale balance at the time it ran. The gap is between the check and the action.

Use a conditional reservation on the authoritative record and claim the refund identity in the same transaction. If the limit spans several rows, examine the actual isolation level and access pattern. Two transactions can each update a different row after observing the same cross-row predicate. Serializable execution can reject an unsafe combination, so callers must retry the complete transaction safely. See [PostgreSQL transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html).

Single-object linearizability, multi-object serializability and durable replication answer different questions. A serial order need not respect wall-clock order unless the contract includes that requirement. A durable remote log copy may still be behind for reads. Review [replication milestones](../04-database-fundamentals/replication.md) before equating acknowledgment with visibility.

## 5. Negotiate the contract by operation

| Operation | Initial decision | Evidence that changes it |
| --- | --- | --- |
| Confirm a just-submitted return | Read-your-writes plus monotonic display | Another actor can revoke eligibility and the next screen authorizes an action |
| Browse a support queue | Bounded staleness with a visible coverage time | Agents need a common, reproducible cutoff across all orders |
| Reserve remaining entitlement | Atomic conditional mutation under one owner | Disconnected regions need autonomous writes, requiring a safe allocation of independent rights |
| Export a financial report | Consistent snapshot plus an explicit publication cutoff | Late corrections require a revised version and adjustment history |

One order revision cannot certify that a list contains every recently created order. A query that returns ten rows at individually valid versions can still omit the eleventh. For an export, bind the result to a common snapshot or a documented vector of source positions. For a live queue, monitor progress through capture, projection and caching. See [the late-data reconciliation exercise](processing.md).

## 6. Decide what to fund

Measure regressions per session, minimum-version misses, time waiting for freshness, authoritative fallback load and user-visible unavailable responses. Split results by region and by operation. Inject a delayed replica, a lost invalidation, a browser receiving responses out of order and a region cut off from the writer.

**Recommendation.** Preserve atomic authority for money movement, make buyer confirmations monotonic and let support browse a bounded-age projection. Tighten the read path when a stale answer changes an irreversible decision. Where a versioned cache participates, the next question is [who loads it and who updates it after a commit](cache-policies.md).
