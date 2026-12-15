# Design a distributed job scheduler when a paused worker comes back

[Handbook](../README.md) · [← Notifications](notifications.md) · [Problem index](README.md) · [Scheduler exercise](scheduler_lab.py) · [Tinder-style matching →](tinder-matching.md)

**Interviewer** — At midnight a worker starts the daily merchant report. It pauses long enough for a second worker to take over. The original worker resumes and finishes first. Which report does the merchant see?

**Candidate** — I would let both workers finish computing if stopping them is expensive. Each writes a private artifact under its own attempt ID. The scheduler accepts one publication decision for that scheduled occurrence. The merchant sees the artifact selected by that decision. If the first worker has already emailed an attachment, we have placed the irreversible action too early.

## Minutes 0–5 · Agree on what runs once

Assume a multi-tenant service for one-time and recurring jobs. Customers submit schedules, inspect runs, request cancellation and replay selected failures. Use a daily report as the reference workload. Record the business date, input snapshot and report definition so a retry at 01:00 computes the same report as the original attempt.

| Object | Identity | Guarantee |
| --- | --- | --- |
| Schedule | Tenant and schedule ID | Updates require an expected revision |
| Occurrence | Schedule ID and intended UTC instant | One regular run for that slot, even after scheduler recovery |
| Attempt | Run ID and increasing generation | Several attempts may execute |
| Publication | Run ID | One committed artifact pointer and one publication intent |
| Explicit correction | New run ID linked to the original | Auditable replacement with a separate approval decision |

Agree on a start objective, for example 99% of admitted interactive jobs begin within 30 seconds of their due time. Measure completion and publication separately. A tenant running a two-hour export should not distort the start metric for a ten-second report.

Ask which actions can be retried. Rendering a private file is cheap to repeat. Submitting an instruction to a third party may require inquiry before another attempt. [Kubernetes CronJob documentation](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/#job-creation) gives a practical example of why scheduled workloads need to tolerate repeated execution.

## Minutes 5–10 · Size the top of the hour

Suppose 12 million schedules fire once per day. The average is about 139 starts/s. If 600,000 are due at midnight and the contract allows five minutes to start that batch, we need 2,000 starts/s for that cohort alone. At a mean runtime of 45 seconds, steady execution during the burst requires roughly 90,000 concurrent slots. At eight slots per worker, that is 11,250 workers before headroom.

A 60-second lease renewed every 20 seconds adds about 4,500 renewals/s at that concurrency. Batch renewal requests by shard while checking each run independently. A batch that updates 99 of 100 leases must identify the lost one. Measure the write cost of claims, renewals, completions and indexes under the same load.

If operations can supply only 30,000 slots, the approximate service rate is 667 jobs/s. Even an efficient queue cannot meet the five-minute target. Negotiate staggered windows with flexible tenants, reserve interactive capacity and reject infeasible schedules before promising a deadline.

## Minutes 10–16 · Separate calendar calculation from execution

```mermaid
flowchart LR
    API[Schedule API] --> S[(Schedule and run shards)]
    M[Occurrence planners] --> S
    S --> Q[Ready queues by tenant and class]
    Q --> W[Workers]
    W --> A[Private attempt artifacts]
    W --> S
    R[Expiry and due-run scanner] --> S
    S --> O[Publication outbox]
    O --> V[Merchant report index]
```

Shard by a hash of tenant and schedule ID. Keep the schedule, its occurrences and publication records together. An index on shard, state and due time handles nearby work. A second index identifies expired leases. The queue provides wake-ups. The run table provides the authoritative answer when a message is duplicated, delayed or lost.

Store the recurrence expression, named time zone, schedule revision, next unplanned slot and missed-run policy. Resolve each local occurrence to UTC and persist the result. For this report, skip a nonexistent spring-forward time and run once at the earlier occurrence of a repeated fall-back time. Other tenants might require both. Expose the next few instants in the schedule API so operators can verify the policy.

## Minutes 16–25 · Follow a run from calendar to publication

1. A planner locks the schedule, checks its revision and materializes a short horizon of slots. Insert each occurrence with a unique schedule-and-slot constraint. Advance the planning cursor in the same transaction. A crash cannot move the cursor past an unrecorded slot.
2. On schedule edits, lock the same schedule and reconcile unclaimed future slots. Preserve completed slots. Save the definition and input boundary for each admitted run. An edit that changes only the report title must never create a second midnight run.
3. At due time, enqueue a run reference through an outbox. A periodic scanner repairs missing wake-ups. Use small batches and service-class quotas. PostgreSQL's [SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE) can distribute queue work among scanners. A skipped row still needs a later pass.
4. A worker atomically claims a due, eligible run or takes over an expired one. Increment its generation and set a lease deadline using the store clock. A renewal must match the current generation and an unexpired lease. Stop new work if renewal fails, while assuming a paused process might still resume.
5. Write a complete artifact under an immutable attempt-specific name. Verify its checksum and readability. The public endpoint resolves only through the committed publication row. An unreferenced upload cannot appear in the merchant's report list.
6. In one short transaction, conditionally complete the run, store the artifact pointer and append a unique publication event. The downstream index deduplicates by run ID. Keep the email or webhook step outside this transaction with its own delivery policy.

For PostgreSQL, the essential completion statement can feed the outbox directly. The run row holds the committed pointer.

```sql
WITH winner AS (
    UPDATE runs
       SET state = 'published', artifact = $3
     WHERE run_id = $1 AND generation = $2
       AND state = 'running' AND lease_until > clock_timestamp()
    RETURNING run_id, artifact
)
INSERT INTO publication_outbox (run_id, artifact)
SELECT run_id, artifact FROM winner
RETURNING run_id;
```

A zero-row result requires reading the run. A prior successful commit may have lost its response. Return the existing result if it matches the same attempt. Otherwise leave the artifact private. Keep the publication transaction short and make takeover contend on the same run row.

## Minutes 25–33 · Pause the first worker

| Store time | Event | Durable outcome |
| --- | --- | --- |
| 00:00:00 | A claims generation 7 | Lease ends at 00:01:00 |
| 00:00:15 | A pauses before renewal | No further progress visible |
| 00:01:01 | B takes generation 8 | Generation 7 loses publication authority |
| 00:01:04 | A resumes and uploads its report | Its completion updates zero rows |
| 00:01:12 | B publishes, then loses the reply | A reread finds B's artifact and one outbox record |

**Interviewer** — B has not written anything to the object store yet. Why can't the store just reject generations lower than the highest one it has seen?

**Candidate** — At 00:01:04 the object store may have seen only generation 7. It cannot infer that generation 8 exists elsewhere. That is why I chose private immutable uploads and made the run store decide publication. If a target must be mutated directly, it needs an enforceable condition tied to the authoritative ownership decision. Otherwise I would change the effect contract.

## Minutes 33–39 · Cancel during takeover and recover a backlog

Cancellation updates the same run row. If cancellation wins, mark the run cancelled and invalidate its generation. If publication wins, report that the report has already been published. Retraction is a separate operation. A worker can continue consuming CPU after cancellation, so track execution waste independently of user-visible correctness.

After a two-hour outage, a one-minute schedule has 120 missed slots. A cache refresh may coalesce them into one current run. A financial report may require every interval in order. Cap catch-up concurrency per tenant and reserve capacity for newly due jobs. For non-overlapping schedules, enforce a schedule-level active-run guard in the claim transaction. A per-run lease alone cannot prevent two different slots running together.

## Minutes 39–45 · Prove the handoff

Run `python3 scheduler_lab.py`. The SQLite exercise tests a duplicate planning pass, an exact-expiry completion, takeover, rollback between completion and outbox insertion, a lost response and cancellation. Its logical clock makes the sequence reproducible. It does not reproduce PostgreSQL lock timing.

In staging, pause A after upload, force a database leader change and restart the queue consumer. Compare the immutable objects with the committed pointer, event count and report visible to the merchant. Track scheduling lag by class, expired leases, stale completion attempts, oldest due run and unreferenced bytes. Garbage-collect orphan artifacts only after checking publication and in-flight ownership.

**Closing recommendation** — Guarantee one publication decision for each admitted report. Price repeated computation into capacity planning and negotiate a separate contract for external effects.

Further practice · [Distributed locking](../07-distributed-systems-and-microservices/locking.md) · [Notification retries](notifications.md)
