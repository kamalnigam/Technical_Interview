# Distributed locking when the same worker acquires a job twice

[Handbook](../README.md) · [← Consensus algorithms](consensus.md) · [SQLite exercise](locking_lab.py) · [Gossip protocol →](gossip.md)

**Interviewer** — Two workers select the same refund job. We give the first worker a ten-second distributed lock. Its call to the payment provider takes twelve seconds. The second worker acquires the lock and submits the refund again. Should we extend the lock to a minute?

> A longer lease might reduce overlap. It cannot establish whether the first provider call succeeded. I would separate the right to update the job from the identity of the refund. The database can reject a worker whose grant expired. The provider needs a stable refund ID across both attempts, or we need a reconciliation step before submitting again.

## 1. Identify the invariant before selecting the lock

Ask which outcome must be impossible even when a process pauses, its connection drops or an acknowledgment disappears. Different answers produce different designs.

| Requirement | Smallest useful coordination boundary | Failure to examine |
| --- | --- | --- |
| Suppress duplicate dashboard refreshes | Short per-key lease and bounded waiting | Duplicate computation under a pause |
| Prevent an order from refunding more than its paid amount | Conditional update and refund record in one order transaction | Two different refund IDs spending the same balance |
| Assign a long-running reconciliation job | Durable claim with expiry and a generation checked at publication | A former owner resumes after reassignment |
| Issue one economic refund | Stable business identity and provider-side deduplication or reconciliation | Provider accepted a request whose reply never arrived |

Suppose 3,000 cents remain refundable and two requests each ask for 2,000. A single conditional update can arbitrate the balance.

```sql
UPDATE order_balance
SET refundable_cents = refundable_cents - :amount
WHERE order_id = :order_id
  AND :amount > 0
  AND refundable_cents >= :amount;
```

Claim a unique refund ID and verify its amount, currency and destination in the same transaction. A duplicate returns the original outcome. For a fresh request, check the affected row count before recording approval and adding the dispatch job. Persist a rejection if retries must return the same decision. A lock around a read followed by a separate unconditional write introduces more failure boundaries than this operation needs.

**What if a transaction touches several balances?** Lock them in a consistent order, keep the transaction short and retry the entire aborted transaction under a bounded policy. Calls to other services while holding row locks turn their tail latency into local contention. See [PostgreSQL lock modes and deadlocks](https://www.postgresql.org/docs/18/explicit-locking.html).

## 2. Distinguish four identities

| Identity | Example | Lifetime and purpose |
| --- | --- | --- |
| Business operation | refund-981 | Stable across retries and workers, identifies the requested effect |
| Worker instance | East-4 | Operational identity, useful in logs and scheduling |
| Grant generation | 17, then 18 | Changes on acquisition, allows the protected store to reject obsolete authority |
| Record revision | 51, then 52 | Changes on mutation, prevents delayed work under the same grant from overwriting newer data |

A unique random grant token can support conditional unlock. An ordered fencing token additionally lets a resource remember which authority is newer. A worker name cannot serve either role reliably because the same worker can return. Never use a new grant generation as the provider’s refund ID. That would turn every takeover into a distinct payment request.

## 3. Put the decision where the write commits

For one job in one database, keep owner, generation, expiration, revision and state together. A conditional claim increments the generation when the row is unowned or eligible for takeover. Obtain the granted generation from the successful mutation. Keep the generation across releases. Deleting and recreating the row with a reset counter can make an old token meaningful again.

```sql
UPDATE refund_job
SET state = :next_state, revision = revision + 1
WHERE job_id = :job
  AND owner = :worker
  AND generation = :grant
  AND revision = :expected_revision
  AND state = :expected_state
  AND expires_at > :authority_now;
```

This is the guarded publication step. The application must also enforce legal state transitions. In production, evaluate time at the authority using a clock and transaction model whose semantics you have verified, including time spent waiting for a row lock. A timestamp captured by a paused worker is unsafe. Serialize takeover and publication on the same record. Treat a zero-row result as lost authority or changed state and re-read before deciding what to do.

**Renewal.** Renew conditionally on the current generation, owner and a still-live grant. A renewal timeout leaves the result uncertain. Stop initiating new work unless authority can be verified. An old renewal must never reopen an expired grant after takeover.

**Release.** Clear ownership only if the current grant matches. An unconditional delete can release another worker’s lock. A late release that matches no rows is harmless. Conditional release alone cannot stop the previous worker’s delayed write to a separate database.

## 4. Reproduce expiry, takeover and reacquisition

Run `python3 system-design/07-distributed-systems-and-microservices/locking_lab.py`. The [exercise](locking_lab.py) uses two SQLite connections to one temporary file. Time is scripted in seconds. Each SQL mutation commits independently, and the final unsafe comparison is rolled back.

| Time | Attempt | Verified result |
| ---: | --- | --- |
| 0 | A acquires generation 1 | Eligible until second 10, exclusive of the deadline |
| 9 | B tries to acquire | Rejected while A owns the job |
| 10 | A attempts publication, then B claims | A has expired and B obtains generation 2 |
| 11 | A's old release and delayed update have both been attempted | B retains the claim even before its first write |
| 12–14 | B settles, then a stale revision and an old owner attempt updates | Settlement remains at revision 1 |
| 15 | A acquires generation 3 for inspection and its original release arrives again | A keeps the new grant because generation 1 no longer matches |

The fixture allows a settled record to be claimed for inspection to exercise grant reuse. A refund dispatcher should select only eligible nonterminal jobs. The unguarded control overwrites settled with retry. That comparison isolates the responsibility of the destination. The exercise does not simulate network partitions, clock skew or distributed database failover.

## 5. What changes with a separate lock service?

Redis documents acquisition with a unique value and expiry plus release conditional on that value. Review the [Redis distributed lock guidance](https://redis.io/docs/latest/develop/clients/patterns/distributed-locks/) when using it to coalesce work. If an asynchronous replica is promoted before receiving a grant, a second client may acquire the same resource. Decide whether that outcome costs an extra computation or violates an irreversible business rule.

A [consensus-backed coordinator](consensus.md) can order grants. Now consider a separate object store receiving writes directly from the workers. A delayed request carrying generation 17 can arrive after the coordinator grants 18 but before the store has ever seen 18. A store that remembers only its largest observed write token can still accept 17 in that interval. For strict handoff, advance the destination’s accepted generation before enabling the replacement, or couple ownership and mutation in one transactional authority. See the [discussion of fencing tokens](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html).

If the destination offers only unconditional writes, consider immutable per-generation output plus a guarded pointer to the published result. Readers must follow that pointer. This works for a report file. It cannot retrieve an already dispatched payment. Use the [unknown-outcome workflow](../06-asynchronous-communication/queues.md) for the latter.

## 6. Size the critical section and prove recovery

A merchant-wide lock held for 250 ms allows at most four serialized completions per second before overhead. At 40 arrivals/s the backlog grows by at least 36/s. Reducing the protected operation to a 5 ms database mutation raises the ideal bound to 200/s. Moving to per-order coordination helps only if independent orders truly share no merchant-wide invariant.

For a ten-second lease renewed every three seconds, a healthy schedule leaves about seven seconds after the first planned renewal point before expiry. Measure scheduler pauses, authority response time, retry delay and clock uncertainty against that margin. Extending the lease to sixty seconds can also leave abandoned work waiting almost a minute after a crash. Select the recovery objective and test the worst timing.

**Sign-off drill.** Pause the owner before publication, expire it, grant another worker and resume the old owner both before and after the replacement writes. Delay release until the original worker reacquires the same job. Lose a provider response and reconcile the original ID. Monitor acquisition wait, hold time, renewal failures, rejected stale writes and unresolved economic outcomes.

**Decision.** Use a guarded database claim for this job, preserve a stable refund identity and treat expired work as potentially still executing. The next chapter asks whether [membership gossip](gossip.md) can help detect a struggling worker and where its authority ends.
