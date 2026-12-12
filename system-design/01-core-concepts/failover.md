# Failover and recovery when the fastest replica is behind

[Handbook](../README.md) · [← CAP and PACELC](cap-pacelc.md) · [Recovery exercise](recovery.py) · [Availability budget](availability.md) · [Fault tolerance →](fault-tolerance.md)

**Interviewer** — Our primary stopped responding. Replica C is reachable after five seconds. Replica B is still unreachable. Operations wants to promote C immediately to meet a 30-second recovery target. Would you authorize it?

> I would withhold approval until we establish exclusive write ownership and prove the candidate preserves acknowledged reservations. In this case C lacks three required commit positions. I would keep product browsing available, stop issuing new confirmations and escalate the likely recovery-time breach. A faster promotion could turn an outage into an inventory and payments incident.

This is a tabletop exercise for an illustrative PostgreSQL deployment. The [earlier availability chapter](availability.md) measured how many customers missed a deadline. Here the incident commander must choose a survivor, determine which evidence is trustworthy and decide when to restore traffic.

## 1. Define what the recovery promise covers

| Commitment | Definition for this exercise | Evidence required |
| --- | --- | --- |
| Recovery point objective (RPO) | Zero lost acknowledged reservations after a single writer failure | Compare acknowledged keys and outcomes with the surviving authoritative history |
| Recovery time objective (RTO) | Restore sustained peak checkout within 30 seconds of customer impact | Client outcomes, useful throughput and latency at the original load |
| Exclusive ownership | At most one authorized writer can change inventory | Verified fencing of the old path and a valid promotion decision |
| Continued protection | New confirmations retain the agreed durability policy | Required standby state and a successful end-to-end transaction |

A replica can be current enough to preserve history while the system is still unable to protect the **next** order. Treat those as separate decisions. Likewise, a promoted database that accepts an administrative connection tells us little about stale application pools, exhausted retries or checkout throughput.

**Terminology matters.** A switchover is a planned transfer where the old writer can cooperate. Failover responds to an impaired or uncertain primary. Failback is a later deliberate transfer to a preferred location. Restoring from backup and replaying archived logs solves a different problem, particularly when accidental changes have already replicated everywhere.

## 2. Establish the topology and the trust boundary

```mermaid
flowchart LR
    G[Checkout traffic] --> A[(A primary)]
    A -->|Required durable acknowledgment| B[(B synchronous)]
    A -.->|Asynchronous WAL| C[(C asynchronous)]
    F[Independent controller] -->|Fence| A
    F -->|Validate and promote| B
    B -.->|Rebuild protection| C
```

Assume B was the designated synchronous standby throughout the relevant period. Every protected reservation required durable local and B acknowledgments. C could trail the primary. After A becomes unreachable, C is the first surviving node visible to the incident team. B’s temporary unreachability does not prove it failed.

The exercise uses **fictional consecutive log positions** on one verified history. Position 105 is a proven upper bound covering all acknowledged commits in this scenario. C has durably received and applied through 102. B has durably received through 105 but applied only through 103 when it reconnects. A position is not an order ID, and the difference between two real PostgreSQL log sequence numbers is a byte distance, not a transaction count.

**Where does 105 come from?** It is supplied by the exercise. Real systems rarely have a perfect external list of the final acknowledged commits during a partition. Establish safety from the enforced replication policy, membership changes, candidate identity, history and durable evidence. Check for any period when the required standby was changed, sessions weakened commit settings or operators enabled asynchronous fallback. A monitoring sample at 105 does not prove 106 was never acknowledged. If a trustworthy bound or equivalent protocol evidence is unavailable, record that uncertainty and withhold the zero-loss claim.

## 3. Separate detection, fencing and promotion

### Detection

Compare failed application transactions, observer locations, network paths and database state. If one zone cannot connect while another still writes, the symptom is asymmetric reachability. A health-check timeout is evidence to investigate. It grants no exclusive write authority.

### Fencing

The incident lead must establish that the former primary cannot mutate the protected state after ownership changes. Examples include independently verified isolation of the former writer or a storage mechanism that rejects stale ownership. A lease held by a coordinator works only if expired owners cannot continue to write. A DNS update changes future name resolution while old connections, background jobs and direct endpoints may remain usable.

Require evidence from the enforcement mechanism. In rehearsal, deliberately retain an old pooled connection and attempt a controlled mutation against synthetic stock after transfer. Verify that the old path cannot commit. [PostgreSQL’s failover guidance](https://www.postgresql.org/docs/18/warm-standby-failover.html) discusses preventing a former primary from returning as a competing writer.

### Candidate selection

Identify the cluster and compare timeline ancestry before comparing log positions. Two branches may have the same numeric position and different data. Obtain the candidate’s durable and replay state. While the original primary is available, the following read-only query summarizes what its directly connected standbys reported.

```sql
SELECT application_name, state, sync_state,
       sent_lsn, write_lsn, flush_lsn, replay_lsn
FROM pg_stat_replication
ORDER BY application_name;
```

On a physical standby, inspect its own recovery state.

```sql
SELECT pg_is_in_recovery() AS recovering,
       pg_last_wal_receive_lsn() AS streamed_and_synced,
       pg_last_wal_replay_lsn() AS replayed;
```

A streamed receive position and replay position describe different stages. Archive recovery can also supply log records. A missing value is unknown, never a substitute for proof of zero lag. Neither query establishes fencing, complete timeline ancestry or the last acknowledgment by itself. See [replication statistics](https://www.postgresql.org/docs/18/monitoring-stats.html) and [recovery information functions](https://www.postgresql.org/docs/18/functions-admin.html#FUNCTIONS-RECOVERY-INFO).

## 4. Walk the decision clock

Run `python3 system-design/01-core-concepts/recovery.py` from the repository root. The [exercise](recovery.py) evaluates evidence supplied at each checkpoint. It has no database connections or promotion commands. The gates govern reopening the application. The database team can perform isolated recovery work while public traffic remains closed.

| Seconds from impact | Evidence | Decision |
| ---: | --- | --- |
| 5 | C responds at 102. A is silent | Hold. Former writer still potentially active |
| 12 | A is fenced. C remains at 102 | Hold. Required history through 105 is absent |
| 18 | B returns with verified lineage, durable 105, replay 103 | Select B for isolated recovery. Wait for replay |
| 22 | B has applied 105 | Complete authorized promotion in isolation. C must catch up before protecting new commits |
| 35 | C follows B on the correct history and the required synchronous policy is effective | Exercise the application path with synthetic stock |
| 39 | A keyed write, read and duplicate submission produce one durable outcome | Admit limited traffic and verify customer outcomes |

**Did we meet the RTO?** No. We missed the 30-second target by at least nine seconds. Time to full recovery remains unknown. If all 1,200 new reservation attempts/s missed their deadline for 39 seconds, that would be 46,800 bad operations before ramp-up. With 50,000 remaining in the [worked budget](availability.md), only 3,200 would remain. Another 20 seconds at 20% failure adds 4,800 and takes the window 1,600 over budget. Replace assumptions with measured operation cohorts during an incident.

**Change one fact.** Set the required history to `None` in the model. Even a candidate reporting position 999 cannot satisfy an unknown requirement. Then mark the timeline unverified. The same numerical comparison remains unsafe. Finally remove protection for new writes and observe why a healthy probe alone cannot authorize traffic.

## 5. Restore the application without creating a second outage

1. **Contain ambiguous work.** Preserve buyer keys and payment references. Stop unbounded retry loops. Route uncertain operations to status resolution instead of issuing fresh payment instructions.
2. **Replace stale sessions.** Move the writer endpoint, invalidate old pools and establish new sessions in bounded batches with jitter. Check actual database identity and writable state through the same connection path used by checkout.
3. **Exercise the contract.** Reserve synthetic stock, read the decision from the authoritative path and submit the same key again. Verify one decrement, one decision and one outbox intent. Keep synthetic events away from real fulfillment.
4. **Admit cohorts progressively.** Start with a small representative share, including the busiest items. Measure completed unique reservations, lock waits, pool acquisition, replication protection and the age of unresolved requests. Pause on a missing acknowledgment or a new duplicate effect.
5. **Reconcile and declare recovery.** Compare the durable release ledger with allocations and provider records. Record the time at which sustained full throughput and the customer deadline returned. Track remaining repairs separately from service restoration.

**Interviewer — Why not route straight back to A if B slows down?** Once B commits new writes, A represents an older or divergent history. A routing rollback can discard orders. Keep B authoritative, reduce admission, restore protection and investigate the bottleneck. Returning ownership to A requires another controlled transfer.

## 6. Rebuild redundancy and plan failback

Keep the former primary isolated and preserve evidence before modifying its data. Compare timelines, inspect possible divergent work and reconcile business effects before discarding any branch. Decide whether to rebuild from a fresh base backup or use a supported rewind procedure. PostgreSQL’s [pg_rewind documentation](https://www.postgresql.org/docs/18/app-pgrewind.html) describes log, checksum or hint logging requirements and the risk of an interrupted rewind. Rewind aligns a former primary to the chosen history. It cannot merge conflicting orders.

Reintroduce A as a follower. Verify replay, replication slots, archive continuity, backup coverage, credentials and read-routing policy. Restore the desired failure-domain separation before declaring the infrastructure resilient again. Schedule failback only when there is a concrete reason such as latency, placement policy or an expiring temporary deployment. Drain writes, verify catch-up, transfer ownership and rerun the same application checks.

## 7. Defend the next investment

**The business insists on 30 seconds and zero loss. What changes?** The sample timeline spends 13 seconds between replay completion and restored protection. If all other stages remain unchanged and we still need four seconds for the probe, only four seconds remain after second 22 for protection, with no time for ramp-up. Pre-position an additional eligible replica and rehearse survivor selection, connection replacement and traffic restoration together. Budget for full recovery, then measure it at peak. Another replica alone does not guarantee this target.

**What if all copies contain a bad schema change?** Promotion reproduces the damage. Stop the offending writer, preserve evidence, restore a separate environment to a verified recovery point and determine which later valid business changes must be replayed. Test the reconciliation path before redirecting traffic. A high-availability drill and a backup restoration drill need separate success criteria.

**What belongs in the incident review?** Record the first customer impact and when the team established exclusive ownership, recovered a safe history, verified the first application transaction and restored sustained service. Report missing or ambiguous commitments, the duration of reduced redundancy, the business cost of rejected orders and who will verify each corrective action.

Related exercises · [ACID and uncertain commits](../04-database-fundamentals/acid.md) · [Reconciliation](reliability.md) · [Single points of failure](spof.md)
