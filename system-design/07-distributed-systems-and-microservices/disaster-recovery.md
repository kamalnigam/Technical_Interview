# Disaster recovery when the backup says pending and the provider says paid

[Handbook](../README.md) · [← Circuit breaker](circuit-breaker.md) · [SQLite restore lab](recovery_lab.py) · [Distributed tracing →](tracing.md)

**Interviewer** — A region disappears at noon. The standby is 90 seconds behind, our last verified backup is four hours old and the payment provider continued processing outstanding refunds. The business wants service restored in fifteen minutes with no lost approvals. Can you authorize promotion?

> I would start recovery immediately and hold outbound settlement until we can establish one writer and reconcile the uncertain interval. A 90-second gap may contain acknowledged obligations. I need a surviving record of those approvals and evidence of which provider requests succeeded. Without the first, I cannot promise zero loss. Without the second, replay can pay customers twice.

## 1. Turn the recovery target into acceptance tests

Recovery time objective (RTO) is the target elapsed time to restore an agreed capability after disruption. Recovery point objective (RPO) expresses the tolerated loss of recent data, usually as a time interval. State the failure scope and the measured customer outcome. For this interview, start the clock at the first loss of service, including detection and declaration.

| Capability | Illustrative objective for loss of one region | Evidence before reopening |
| --- | --- | --- |
| Accept new refund approvals | 15 min RTO, zero lost acknowledged approvals | One fenced writer, complete prior balances and receipts, surviving durability path |
| Resume provider dispatch | 30 min RTO for verified jobs | Original refund identities, reconciled provider outcomes, unresolved jobs isolated |
| Browse support history | 10 min RTO, up to five minutes of missing recent history in declared degraded mode | Read-only snapshot with visible cutoff, unavailable actions disabled |
| Rebuild analytics | 24 h RTO, one-hour RPO | Reproducible input boundary and checked aggregates |

The support target relaxes the normal five-second freshness promise. That requires business agreement in advance. A reachable page displaying an unlabeled old balance is a failed recovery. Specify separately when all historical exceptions must be reconciled.

At 600 approvals/s, a 90-second gap exposes up to 54,000 approvals at that assumed constant rate. It does not establish that 54,000 were lost. Check whether the reported lag measures replay, durable log receipt or the last observed heartbeat. A standby may have the required log on disk without having applied it yet. See [replication milestones](../04-database-fundamentals/replication.md).

## 2. Choose an architecture for the failure you can afford

| Strategy | Prepared before failure | What usually consumes recovery time |
| --- | --- | --- |
| Backup and restore | Protected backups, archived logs, tested infrastructure definitions | Provisioning, transfer, replay and validation |
| Pilot light | Core data services and minimal infrastructure | Starting dependent services and scaling capacity |
| Warm standby | Functional secondary environment at reduced scale | Capacity ramp, authoritative promotion and traffic shift |
| Active in multiple regions | Live capacity and routing across sites | Ownership transfer, conflict handling and surviving load |

The [AWS recovery strategy guide](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html) describes these deployment choices. A topology label cannot establish the recovery objective. A warm standby receiving only asynchronous writes can lose approvals. An active deployment can replicate a destructive application change to every site.

For this service, I would test a warm secondary for the command path, coupled with a durable cross-region acknowledgment protocol for the approval ledger. The surviving record must contain enough to reconstruct decisions, remaining entitlements and replay identities. A list of order IDs cannot restore the invariant. Keep a single writer per order and an independent mechanism for authorizing transfer. If synchronous protection disappears, decide whether to stop accepting approvals or explicitly change the contract. A silent downgrade defeats the zero-loss objective.

**What if the primary data is logically corrupt?** A current replica can contain the same error. Preserve independently protected backups and a tested log archive. Restore into an isolated environment immediately before the bad change, identify valid subsequent transactions and reconcile them before traffic moves. PostgreSQL [continuous archiving and point-in-time recovery](https://www.postgresql.org/docs/18/continuous-archiving.html) require an appropriate base backup and an unbroken sequence of required WAL records. A successful backup job alone does not verify restorability.

## 3. Calculate the critical path

Suppose we must restore 2 TiB at a sustained effective rate of 400 MiB/s. Transfer alone takes about 5,243 seconds, or 87 minutes. Meeting fifteen minutes would require over 2,330 MiB/s for transfer even if every other step were free. That rules out this particular cold restore for the approval path. Keep it for corruption recovery under a separately agreed objective.

For a warm standby, rehearse this hypothetical schedule. All times are elapsed from the outage.

| Window | Work | Required exit condition |
| --- | --- | --- |
| 0–2 min | Detect impact, declare incident, freeze automation that could restart dispatch | One incident owner and a recorded recovery boundary |
| 2–5 min | Revoke old write authority and isolate old dispatchers | Evidence that obsolete owners cannot commit |
| 2–8 min | In parallel, expand standby capacity and verify dependencies | Working secrets, keys, database pools, network routes and provider access |
| 5–9 min | Recover through the durable approval boundary and promote | Verified history, ownership generation and protection for new writes |
| 9–12 min | Validate balances, receipts and a controlled end-to-end transaction | Invariants pass and dispatcher remains gated |
| 12–14 min | Move traffic in steps and verify customer success | Accepted requests meet the stated service objective |

Parallel work makes this a fourteen-minute plan with one minute of margin. If expansion shares an unavailable management dependency or recovery takes two minutes longer, the target fails. Time the entire drill. Starting the clock at promotion would omit most of the incident.

**Capacity challenge.** The secondary currently supports 250 approvals/s and can scale to 800/s. If intake reaches 600/s before expansion, the deficit is 350/s. After expansion, spare throughput is 200/s. A durable backlog of 120,000 approvals would need ten additional minutes to drain at that margin. A service can be accepting new traffic while older customers still wait. Track both cohorts.

## 4. Reconcile the external boundary before dispatch

Run `python3 system-design/07-distributed-systems-and-microservices/recovery_lab.py`. The [exercise](recovery_lab.py) creates a real SQLite backup, changes the original database, closes it and restores the older copy into another file. It models independent authorization receipts and provider evidence with fixed inputs. It makes no financial requests.

| Refund | Restored database | Surviving evidence | Recovery action |
| --- | --- | --- | --- |
| R1 · 1,200 cents | Settled with P1 | Provider confirms P1 | Preserve settlement |
| R2 · 2,500 cents | Pending | Provider confirms P2 | Record P2 and suppress replay |
| R3 · 700 cents | Missing | Durable approval and definitive proof of no submission | Recreate as eligible under the original ID |
| R4 · 900 cents | Missing | Durable approval, external outcome unknown | Recreate in review and block automatic payment |

The four approvals total 5,300 cents. Two confirmed settlements account for 3,700 cents, eligible work for 700 and unresolved work for 900. The lab injects an inconsistent provider amount for R3 and checks that the whole reconciliation transaction rolls back. Running with consistent evidence twice yields the same rows.

**Why is R3 safe to retry while R4 is held?** The exercise explicitly supplies proof that R3 was never submitted. In production, a provider search can be delayed or incomplete. A missing result alone is insufficient. Establish the provider’s lookup guarantees, check the retention window of its idempotency keys and account for requests already in flight from the old region. If the outcome remains ambiguous, isolate the job. Before releasing real work, also match currency, account, destination and authorization scope.

A production reconciliation must examine the union of provider records, restored jobs and independent approvals. The small fixture assumes complete authorization receipts and iterates only those IDs. A provider-only settlement, duplicate reference or conflicting authorization should become an exception with an assigned owner. The exercise demonstrates local recovery logic and cannot establish a regional RPO.

## 5. Restore the system in dependency order

1. **Establish authority.** Verify that the old region cannot still mutate records or start provider calls. A DNS change leaves existing connections alive. Use the [fencing protocol](locking.md) and inspect outstanding requests independently.
2. **Recover durable state.** Restore or promote the job store, receipts and outbox to compatible boundaries. Keep consumers and dispatch disabled until the recovery point is known. Retain old-region evidence for investigation.
3. **Align replay positions.** A broker checkpoint ahead of a restored projection can skip work. A checkpoint behind it causes repeats. Resume from a recoverable boundary, deduplicate and validate deletes. See [CDC recovery](../06-asynchronous-communication/cdc.md).
4. **Rebuild derived data.** Invalidate stale service routes and use a fresh cache generation. Rate-limit cold fills. A restored dashboard cannot authorize settlement.
5. **Reopen selectively.** Validate customer reads and guarded commands, then allow reconciled dispatch under provider limits. Keep the [circuit breaker](circuit-breaker.md) and independent backlog controls active. Monitor payment totals and exception age.

## 6. Make failback a separate change

Once the original region returns, keep it fenced. Rebuild from the new authority or establish a verified reverse replication path. Compare transaction boundaries, balances and settlement references. Rehearse a controlled switch with a final catch-up point, advance ownership and drain old connections. Reversing DNS before state convergence can restore the very divergence the recovery resolved.

**Evidence for the next review.** Record actual outage start, last acknowledged decision recovered, first successful read, first durable approval, first verified settlement and time to clear exceptions. Run separate drills for regional isolation, accidental deletion and an unusable backup dependency. State which target each drill demonstrated and which promises remain untested.

**Recommendation.** Approve the fifteen-minute objective only after a timed rehearsal meets the write-authority, data and capacity gates. If evidence of acknowledged approvals is missing, report the gap explicitly and keep affected financial actions paused while restoring independent evidence.
