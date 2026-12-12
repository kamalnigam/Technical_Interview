# Database indexes for a busy returns queue

[Handbook](../README.md) · [← Database scaling](scaling.md) · [PostgreSQL lab](index_lab.sql) · [Partitioning →](partitioning.md)

**Interviewer** — Support needs the newest 20 draft returns for one tenant. We already index the primary key. Why does a 20-row page slow checkout, and which index would you pay to maintain?

> I would ask how many records the database examines before it can stop. A primary key locates a known return. Here the database has to discover which returns qualify and which 20 come first. I would test a B-tree that puts one tenant’s drafts together in display order. Then I would use actual plans and the cost of changing a draft to decide whether to include the amount or specialize the index for drafts.

## 1. Start with the stopping condition

The [lab](index_lab.sql) uses an integer time bucket to force ties. A production timestamp can also repeat. Assume immutable, non-null ordering keys and a unique return ID.

```sql
SELECT return_id, created_at, amount_cents
FROM return_lab
WHERE tenant_id = 1 AND state = 'draft'
ORDER BY created_at DESC, return_id DESC
LIMIT 20;
```

An index on tenant alone finds 50,000 rows in this dataset. Filtering by state leaves 5,000. A top-N sort can keep a small set of winners in memory, yet it must see every candidate because the last candidate could be the newest. An ordered access path changes when execution can finish.

```sql
CREATE INDEX return_order ON return_lab
    (tenant_id, state, created_at DESC, return_id DESC);
```

The two equalities identify a contiguous interval. Inside that interval the newest rows come first, with the larger ID winning ties. The executor can stop once it has found 20 visible matches. Dead versions or additional filters may force it to inspect more entries.

**Why lead with tenant if state has fewer distinct values?** Both equality keys are fixed here. Either ordering can isolate the pair. Tenant first also groups a tenant’s records for other lookups. Ask about the second most important query before choosing. For the latest returns across **all** states, the state key separates each state’s timeline. A tenant-only prefix cannot produce one merged timeline directly. Consider a separate tenant/time/ID index if that query justifies the writes.

PostgreSQL can scan a B-tree backward, so ascending time and ID also work when both reverse together. Mixed directions require closer attention. PostgreSQL 18 can sometimes use repeated searches to skip over missing leading values when there are few distinct groups. That optimization still leaves the question of global ordering. See [multicolumn indexes](https://www.postgresql.org/docs/18/indexes-multicolumn.html) and [index ordering](https://www.postgresql.org/docs/18/indexes-ordering.html).

## 2. Trace one lookup through storage

Think of a B+ tree with routing keys on internal pages and ordered entries on linked leaf pages. PostgreSQL’s [B-tree implementation](https://www.postgresql.org/docs/18/btree.html) uses a root, intermediate levels and leaves. A leaf entry points to a tuple location in the heap, where the table stores row versions. Following neighboring leaf pages is cheaper than descending from the root for every result.

Suppose 100 million entries fit 200 per leaf and internal pages average 250 children. That gives 500,000 leaf pages, then 2,000 parent pages, eight upper pages and one root. Four page visits locate the first leaf. That does **not** predict four physical reads. Upper levels may already be cached, the result may span multiple leaves and twenty heap locations could be scattered across twenty pages. Wider entries can reduce density and increase cache pressure.

A bitmap scan can combine several indexes and visit heap locations in page order. That can help a large, scattered result, but loses the requested time order. A sequential scan may win for a broad export. The right test is the work needed to deliver the requested result under the expected data distribution.

## 3. Read the plan as evidence

Run in a fresh session against a disposable practice database with autocommit enabled. The script uses temporary relations and runs VACUUM outside a transaction block.

```sh
psql -X -v ON_ERROR_STOP=1 -d practice -f system-design/04-database-fundamentals/index_lab.sql
```

The fixture creates 100,000 returns. Tenant 1 owns half. Every tenth row is a draft. The script compares the partial-index result with the baseline and checks the expected IDs from 50,000 down to 49,810 in steps of ten.

| Stage | Observed in one PGlite run using PostgreSQL 19 | What to investigate |
| --- | --- | --- |
| A · Primary key only | Sequential scan discarded 95,000 rows, then top-N heapsort | How much work happened below LIMIT? |
| B · Ordered keys | Index Scan delivered 20 rows without a sort | Is retrieving the amount from the heap expensive? |
| C · Add amount as payload | Index Only Scan with 20 heap fetches, then zero after VACUUM | How often do these pages stay all-visible? |
| D · Draft-only covering index | Index Only Scan with zero heap fetches | Can the planner prove this request only needs drafts? |
| E · Edit one note | Same index-only plan with two heap fetches | Which heap pages became less attractive for index-only access? |

These observations are specific to this fixture. Temporary relations use local buffers. This exercise does not reproduce production cache contention, WAL traffic, latency or CPU savings. The [scaling calculation](scaling.md) uses hypothetical CPU costs.

Read [EXPLAIN ANALYZE](https://www.postgresql.org/docs/18/using-explain.html) from the scan upward. Distinguish an index condition that narrows access from a filter applied after finding candidates. Multiply per-loop row counts by loops when estimating repeated work. A child under LIMIT can stop early, so twenty actual rows against a full-scan estimate of five thousand can be perfectly reasonable. To investigate estimation error, compare a fully consumed equivalent predicate in a test environment. Check fresh statistics and tenant/state correlation before changing planner settings.

## 4. Price the two refinements

**Cover the projection.** Adding `INCLUDE (amount_cents)` makes the amount available in the leaf entry. It cannot guide the search. PostgreSQL still needs to establish that a row version is visible to the current snapshot. An all-visible bit on the corresponding heap page can let the executor skip that visit. Updating a note can clear the bit for a whole page, including neighboring results. That explains why even an unrelated edit can cause several visibility checks. See [index-only scans and the visibility map](https://www.postgresql.org/docs/18/indexes-index-only-scans.html).

The newest drafts may be the most frequently edited records. A benchmark immediately after VACUUM can therefore exaggerate the benefit precisely where support spends its time. In this run both full indexes occupied 4,079,616 bytes. Equal allocated sizes in one layout say little about future page splits or write costs.

**Restrict membership.** If support always requests drafts, test this alternative independently.

```sql
CREATE INDEX return_drafts ON return_lab
    (tenant_id, created_at DESC, return_id DESC)
    INCLUDE (amount_cents)
    WHERE state = 'draft';
```

Only 10,000 entries qualify across the table. This index occupied 335,872 bytes in the same run. Closing a draft removes it from future visible results, although old entries can persist until cleanup. Historical queries need another path.

**Interviewer** — The literal query is fast. Why does the application sometimes scan?

A generic prepared plan for `state = $2` must also work for closed returns. It cannot establish that every execution satisfies the [partial index predicate](https://www.postgresql.org/docs/18/indexes-partial.html). Compare the prepared execution with the literal plan under representative bindings. A dedicated query with a fixed draft predicate and a bound tenant can preserve eligibility. Keep the broader index if the product genuinely needs arbitrary states.

## 5. Defend the write path and the next page

Changing an included amount requires index maintenance. With the narrow index alone, an amount change may qualify for a [heap-only tuple update](https://www.postgresql.org/docs/18/storage-hot.html) if no other relevant index depends on the changed columns and the new version fits on the same heap page. Changing state affects partial-index membership. Measure the actual mix of note edits, amount edits and state transitions separately.

For page two, add the following condition to the original WHERE clause. Bind the last row’s time and ID from page one.

```sql
AND (created_at, return_id) < ($1, $2)
```

The strict comparison continues past the last pair. A timestamp alone can skip rows tied at the boundary. Keep tenant and state bound to the cursor’s scope and authorize every request. A draft can close between calls, and an older return can enter the queue. For a live queue that movement may be acceptable. For a reproducible export, materialize the selected versions or use a bounded consistent snapshot. See the [API contract](../03-api-fundamentals/api-design.md).

## 6. Make the production decision reversible

1. Replay large and small tenants, empty queues, deep pages and bursts of edits. Compare CPU per completed page, heap fetches, write p99, WAL per transaction and replica delay against the baseline.
2. On a busy permanent table, plan a [concurrent index build](https://www.postgresql.org/docs/18/sql-createindex.html) outside a transaction block. Budget disk, extra scans and waits for old transactions. Monitor progress and check validity after failure. An invalid index can still add write overhead.
3. Verify the actual prepared plans after deployment. Keep a tested route back to the earlier query. If the new index breaches checkout or replay objectives, switch back and remove the candidate after checking dependencies. Rolling back application code alone leaves index maintenance in place.

**My recommendation.** Start with the narrow ordered index if support regularly switches states. For a dedicated draft endpoint, test a partial index with and without the amount. I would fund the payload only if the benefit survives active edits. Take measured read and write CPU back to the capacity model before changing the replica count.
