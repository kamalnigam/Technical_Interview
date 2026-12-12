# Database scaling when support traffic competes with checkout

[Handbook](../README.md) · [← SQL vs NoSQL](sql-vs-nosql.md) · [Database indexes →](indexes.md) · [Capacity calculator](scaling.py)

**Interviewer** — The returns dashboard is slow during a sale. The writer reaches its CPU limit, connection acquisition times out and support wants three more replicas. Traffic is expected to double. Which investment do you approve?

> I would separate the operations that must reach the writer from reads that can tolerate delay. Then I would estimate the resource demand of each class and test the most expensive query. In this example, a cheaper list query could halve the dedicated reader count at today’s peak. At twice the load, the writer still exceeds its operating budget even if every list goes elsewhere. Those are two separate decisions.

The [returns design](sql-vs-nosql.md) keeps the entitlement balance authoritative. The workload below is a hypothetical sizing exercise. The companion [index lab](indexes.md) demonstrates a change in access path. It does not measure the CPU assumptions used here.

## 1. Decide what can move

| Operation | Illustrative peak | Contract | Initial placement |
| --- | ---: | --- | --- |
| Submit, cancel or inspect a return | 900 transactions/s | No double allocation or invalid transition | Writer |
| Read a just-submitted decision | 800 queries/s | At least the version acknowledged to the caller | Writer until a suitable reader can prove freshness |
| Browse the support queue | 3,600 queries/s | At most five seconds behind the source | Eligible read replicas |
| Export a month of history | Scheduled | Explicit reporting cutoff | Isolated reporting pipeline |

A query can be syntactically read-only and still require the writer’s current view. Conversely, an expensive report may be perfectly correct against last night’s cutoff. Ask which decision the user will make from the result. A support agent can browse a slightly delayed list but must revalidate the order when approving a refund.

At 20 rows per support page, 3,600 queries/s returns up to 72,000 rows/s. That says nothing about rows examined. A query that scans 5,000 candidates per page may use more CPU than hundreds of short transactions. Capture the query fingerprint, cardinality by tenant, rows examined, rows returned, buffer activity, CPU time, lock waits and end-to-end latency separately.

## 2. Diagnose the saturated resource

| Symptom | Evidence to collect | First intervention to test |
| --- | --- | --- |
| High CPU and repeated scans | CPU by query class and actual execution plans | Change the access path or reduce repeated work |
| High latency with idle CPU | Blocking chains, transaction age and connection checkout duration | Shorten the critical section and remove remote calls from transactions |
| Busy storage and unstable p99 | Read and write latency, working-set size, temporary spills and checkpoint activity | Reduce unnecessary I/O, then benchmark memory or storage upgrades |
| Rising commit time | WAL flush latency, synchronous acknowledgment waits and transaction size | Isolate local storage from remote replica delay |
| Replicas fall behind while writer stays healthy | Receive, flush and replay positions plus competing queries | Reserve replay capacity or isolate reporting |
| Pool waits rise after an application rollout | Requests in flight, aggregate pool limits and sessions idle in transaction | Bound concurrency before adding connections |

**Interview trap.** A query took six milliseconds according to a trace. Is that six milliseconds of CPU? It might have spent five milliseconds waiting for a lock. For the CPU model, use measured CPU consumption over a representative interval divided by completed operations of that class. An execution plan’s elapsed time is not a CPU measurement. Validate the sum against host CPU, accounting for background work and instrumentation overhead.

## 3. Build a budget that survives losing one reader

Assume a 16-core writer and 8-core readers of equivalent per-core performance. The planning target is 65% CPU, leaving 10.4 core-equivalents on the writer and 5.2 per reader for the modeled work. Assume the remaining margin covers agreed variability and background activity. Revisit that assumption under replay and maintenance load.

| Workload | Rate | Assumed CPU per operation | CPU seconds per wall-clock second |
| --- | ---: | ---: | ---: |
| Write transactions | 900/s | 6 ms | 5.40 |
| Current status reads | 800/s | 1 ms | 0.80 |
| Original list query | 3,600/s | 4 ms | 14.40 |
| Alternative indexed list query | 3,600/s | 0.8 ms | 2.88 |

The two list rows are alternatives. Original combined demand is 20.6 core-equivalents on a 16-core machine. The offered work cannot finish at that rate indefinitely. Sending lists elsewhere leaves 6.2 on the writer. The original lists require ceiling(14.4 / 5.2) = 3 healthy readers. Provision four if one reader can disappear and the remaining three can share work equally.

Run `python3 system-design/04-database-fundamentals/scaling.py` from the repository root. The [calculator](scaling.py) models a dedicated read tier. The fallback column asks whether the writer could also absorb **all** list work if that tier became unavailable.

| Scenario | Writer demand | List demand | Dedicated readers including one spare | Writer margin if all lists return |
| --- | ---: | ---: | ---: | ---: |
| Original peak | 6.20 | 14.40 | 4 | −10.20 |
| Indexed peak | 6.20 | 2.88 | 2 | +1.32 |
| Indexed at 1.5× | 9.30 | 4.32 | 2 | −3.22 |
| Indexed at 2× | 12.40 | 5.76 | 3 | −7.76 |

**Why buy two readers if the writer can handle 9.08 cores today?** I might defer them if the optimized query meets peak and maintenance objectives on the writer. A dedicated tier buys workload isolation and growth margin. The table sizes that option. It does not prescribe a minimum number of database servers for durability. A standby reserved for failover must have capacity to become the writer. An eight-core read node is not automatically a replacement for a 16-core primary.

**What changes at twice the load?** With lists fully offloaded, the writer requires 12.4 cores against 10.4 budgeted. At the same target, ceiling(12.4 / 0.65) = 20 equivalent cores is the arithmetic lower bound. The 1,800 writes/s alone require 10.8 cores. Moving every status read to replicas still leaves the writer above target. To keep the current writer with status reads, average write CPU must fall to at most (10.4 − 1.6) × 1,000 / 1,800 ≈ 4.89 ms. Test that option against a larger instance.

The sensitivity to indexes runs both ways. If maintaining a new index adds 0.5 ms to each write, the doubled workload adds another 0.9 core-equivalents. That changes the lower bound to ceiling(13.3 / 0.65) = 21. Measure the update mix before signing off.

## 4. Choose the scaling mechanism

| Option | What it buys | What remains constrained |
| --- | --- | --- |
| Vertical scaling | More CPU, memory or I/O capacity while retaining one transactional authority | One hot record, maintenance impact, hardware ceiling and standby sizing |
| Read replicas | Additional read throughput and isolation for eligible traffic | Write ownership, replay capacity and freshness |
| Cache or materialized view | Less repeated query work | Invalidation, rebuild cost and consistency requirements |
| Table partitioning | Pruning and cheaper lifecycle operations for suitable predicates | A single instance can still own all writes |
| Sharding | Independent storage and write capacity across ownership boundaries | Cross-shard transactions, skew, movement and operational overhead |

For this retailer I would first test the index, then compare vertical writer growth against transaction optimization at twice peak. I would delay sharding until a measured constraint requires splitting ownership. A 20-core estimate by itself is a weak justification for introducing distributed transactions.

**Hot-key counterexample.** Suppose a shared promotion balance must be locked for 8 ms per transaction. A single serial owner can complete at most about 125 such critical sections/s before overhead. At 180 attempts/s, spare CPU elsewhere is irrelevant. Shorten the operation, split truly independent rights or enforce admission at that boundary. See [scalability under contention](../01-core-concepts/README.md).

## 5. Route reads without causing a second outage

```mermaid
flowchart LR
    U[Returns API] -->|Commands and current decisions| W[(Writer)]
    U -->|Support list| R[Freshness and capacity check]
    W -->|WAL| A[(Reader A)]
    W -->|WAL| B[(Reader B)]
    R --> A
    R --> B
    R -->|No eligible reader| F[Bounded fallback or explicit delay]
```

For a read following a write, return a domain version with the command result. If the reader cannot demonstrate that version on the correct object, wait within a short bound or use a reserved writer path. A committed version proves a minimum observed state for that object. It does not prove that an entire support list contains all intervening updates.

For a five-second list objective, measure source progress and replay against a meaningful reference such as a replicated heartbeat with monitored clock uncertainty. A quiet database can show an old last-transaction timestamp while fully caught up. A byte gap is also not a duration. Include projection and application cache delays in the same freshness budget.

**What if all readers fall behind?** At 1.5×, the writer has 1.1 spare CPU cores. At 0.8 ms per list, that supports at most 1,375 extra lists/s before consuming the entire planning margin. Demand is 5,400/s. A blanket fallback would overload the writer. Reserve less than the arithmetic ceiling, prioritize individual customer decisions and tell support when the list is delayed. Showing older data requires an explicit product exception to the five-second promise.

PostgreSQL standby replay can conflict with long-running reads. Delaying replay protects the query at a cost to freshness. Cancelling the query protects replay at a cost to the caller. Feedback from a standby can also postpone cleanup on the primary. Review [PostgreSQL hot standby conflicts](https://www.postgresql.org/docs/18/hot-standby.html) before combining reporting with an availability replica.

## 6. Include connection and recovery capacity

Thirty application instances with a maximum of 40 writer connections each can request 1,200 sessions. A rolling deployment that temporarily doubles the instance count can request 2,400. If the workload completes 1,700 writer-bound operations/s and each holds a connection for 25 ms on average, mean checkout occupancy is 42.5 connections. Neither 43 nor 2,400 is a justified pool setting. Measure tail wait, peak overlap and database saturation under increasing concurrency. Preserve separate administrative and recovery capacity. See [PostgreSQL process and shared-memory architecture](../../postgresql/000-process-architecture.md).

If the writer produces 30 MiB of WAL per second and a reader stops replay for ten minutes, the backlog is 18,000 MiB. With sustained replay of 45 MiB/s and continuing input of 30 MiB/s, catch-up takes 1,200 seconds. If new WAL reaches 45 MiB/s, that reader never closes the gap. Monitor retained WAL and storage runway wherever lagging consumers can hold log retention.

## 7. Present a decision the board can revisit

1. **Baseline.** Record peak and quiet intervals, tenant skew, status consistency, useful completions and cost per thousand completed returns. Keep a representative query and write mix.
2. **Change one variable.** Test the [candidate indexes](indexes.md) and compare CPU per list, writes, WAL volume, replica delay and checkout p99. Reject an index that improves the dashboard while violating the command objective.
3. **Rehearse failure.** Remove one reader, delay replay on another, double application pools during a rollout and test bounded fallback. Include the cost of restoring redundancy after promotion.
4. **Choose by measured headroom.** Compare the monthly cost of writer and standby upgrades with read-tier costs, cross-zone traffic, backups and operator effort. Do not count the same standby as both spare writer and full-time reporting capacity during the same fault.
5. **Define the next decision.** Reopen the architecture when the writer-only demand approaches its tested limit, replica lag exceeds the product budget or the lock on a shared hot key dominates latency. Document how to reverse routing without redirecting all reads to an unprepared writer.

**Closing answer.** At the current peak I would fund the query experiment before ordering replicas. At twice peak I would plan writer capacity even if the query experiment succeeds. The costliest mistake would be to buy a read tier for a write-path constraint.
