# Database partitioning for a returns history that keeps growing

[Handbook](../README.md) · [← Indexes](indexes.md) · [SQL lab](partition_lab.sql) · [Sharding →](sharding.md)

**Interviewer** — We receive 12 million return events per day. Support usually searches the last seven days, auditors retrieve an order by ID and operations needs to retire old history every month. Checkout is slow during cleanup. Would you partition the returns database by month?

> I would partition the append-only history by month if expiration follows that same calendar. I would keep current entitlement balances and active returns separate. A three-year-old order can have an open dispute today. Its creation date tells me very little about whether I can discard its current state. Before approving the design I want one plan for the seven-day query, another for the undated lookup and a rehearsal of the first retirement.

## 1. Identify which work should disappear

Horizontal partitioning divides rows by a rule. Vertical partitioning separates columns, for example moving large supporting documents out of the frequently updated return record. PostgreSQL declarative partitions can live under one parent on the same server. They share the writer, log and recovery path. If that writer is CPU-bound on current submissions, revisit the [capacity model](scaling.md) before undertaking a historical migration.

Assume a 30-day month, 600 bytes per event including an estimated index allowance, and 24 such months online. These are planning inputs.

| Unit | Rows | Estimated decimal storage |
| --- | ---: | ---: |
| Day | 12 million | 7.2 GB |
| Month | 360 million | 216 GB |
| Online window | 8.64 billion | 5.184 TB |

A seven-day interval touches one or two monthly partitions. A boundary crossing can leave 720 million candidate rows before local filtering, even though only 84 million fall in the interval. For one order, the useful result may be seven rows. An index still matters. For a report aggregating all 84 million, test pre-aggregation against scanning the raw window.

**Why a month instead of a day?** Monthly retirement needs one detach and roughly 24 active children. Daily partitions narrow the scan but increase that count to roughly 720. An undated order lookup may probe every child. A daily expiration policy changes the decision because a monthly boundary could retain almost an extra month. I would also measure whether a 216 GB child can be restored, validated and reindexed within the maintenance window.

## 2. Pick a key by testing counterexamples

| Candidate | Strong fit | Failure to explain in the review |
| --- | --- | --- |
| Range by event date | Time filters and calendar expiration | Current writes concentrate in the newest child |
| List by jurisdiction | Small, stable groups with different operational policies | Placement alone cannot establish isolation across backups, replicas and operators |
| Hash by order | Equality lookups with many independent orders | Retiring a month touches every bucket |
| Month then hash by order | Large monthly children that need smaller maintenance units | Eight buckets per month means 192 leaves over 24 months and more work for time-only queries |

For this example, use an immutable UTC business date derived when accepting the event. Store the original timestamp too. If the product retains records from **ingestion**, an event arriving six months late should receive a full retention window. Partitioning by occurrence would retire it six months early. Resolve that ambiguity before selecting the key. The lab assumes occurrence-based retention.

## 3. Prove pruning and local access separately

Run the [temporary-table experiment](partition_lab.sql) in a fresh practice session with normal autocommit. The final transaction deliberately rolls back. Avoid a wrapper transaction around the entire file.

```sh
psql -X -v ON_ERROR_STOP=1 -d practice -f system-design/04-database-fundamentals/partition_lab.sql
```

The fixture records one event per order per day for 1,000 orders from January through March 2026. The first day of February belongs to February because the lower bound is inclusive and the upper bound exclusive.

```sql
SELECT * FROM return_events
WHERE order_id = 42
  AND occurred_on >= DATE '2026-02-01'
  AND occurred_on <  DATE '2026-03-01';
```

| Experiment | Observed in PGlite with PostgreSQL 19 | Interpretation |
| --- | --- | --- |
| A · Date range and order, primary key only | February sequential scan, 28 matches and 27,972 rows filtered | The bounds already excluded two children |
| B · Add index on (order_id, occurred_on) | February bitmap index and heap scans, 28 matches | Local access changed while partition selection stayed constant |
| C · Remove date bounds | Three local bitmap heap scans, 31 + 28 + 31 results | An index on each child cannot tell the parent which month owns the order |

The last query answers a broader question. Returning only February would be a correctness bug. For a frequent undated lookup, consider a compact order-to-month directory maintained in the event transaction. Account for orders spanning several months. A missing directory entry can hide history, so reconcile against source events and provide a repair path. If the lookup is rare, measure the cost of 24 probes before adding a second structure.

PostgreSQL can prune during planning or execution. For a prepared query, inspect the actual bound execution, removed subplans and per-child loops. A child marked never executed may also reflect an early LIMIT. Compare with an unrestricted control. Prefer direct bounds on the key over wrapping it in a formatting function. See [PostgreSQL partition pruning](https://www.postgresql.org/docs/18/ddl-partitioning.html#DDL-PARTITION-PRUNING).

## 4. Find the invariant the schema lost

**Interviewer** — Our old table rejected duplicate event IDs. We added the date to its primary key. Are retries still safe?

The lab inserts event 31,000 on February 1 and then reuses that ID on March 1. Both rows satisfy the new key. PostgreSQL requires the partition key columns in a parent unique or primary key constraint so child indexes can enforce it across the hierarchy. The database now guarantees uniqueness of the pair. A retry with a corrected date can slip through.

If an event ID must be globally unique, keep an authoritative receipt keyed by event ID. Claim the ID and persist its payload digest, original date and event in one transaction. A matching replay returns the original outcome. Conflicting content requires investigation. Keep receipts for the required deduplication horizon and size them independently. A permanent uniqueness promise means the receipt store grows even as history expires. A foreign key that previously referenced event ID alone also needs redesign.

## 5. Operate the calendar

1. **Provision ahead.** Create future partitions before the boundary. Alert on the last covered date and test routing at midnight. The lab catches an April insert that has no destination. Decide whether to reject for retry or accept into a monitored default partition. A default can accumulate misplaced records and require scanning when attaching a new range.
2. **Migrate with a checkpoint.** Establish a consistent snapshot and corresponding change position. Backfill closed months first, apply subsequent changes idempotently and compare counts and digests by day and order. Include late arrivals. Fence old writes and catch up to a final position before switching. Keep the old path read-only until parity is established.
3. **Retire deliberately.** Check disputes and holds before detaching. If one held row prevents retiring a month, keep that child until an approved preservation process succeeds. Verify archive retrieval and reroute historical lookups. Detachment removes rows from parent queries while preserving the child and its storage.
4. **Budget lock time.** Ordinary detach takes an exclusive parent lock. Check concurrent detach eligibility, including restrictions involving default partitions and transaction blocks. Test with long reports in flight. Use bounded lock waits and reschedule on contention. See [PostgreSQL partition maintenance](https://www.postgresql.org/docs/18/ddl-partitioning.html#DDL-PARTITIONING-DECLARATIVE-MAINTENANCE).
5. **Rehearse recovery.** The lab detaches January, checks its 31,000 rows separately and rolls back to 90,000. In production, reattachment after new overlapping writes requires reconciliation. Keep the original boundaries, schema and archive checksums with the recovery procedure.

**Decision to defend.** Accept monthly history partitions if the retirement rehearsal meets the lock budget and undated support queries stay within target. If current write throughput remains the constraint, inspect which orders can commit independently. That is the starting point for [sharding](sharding.md).
