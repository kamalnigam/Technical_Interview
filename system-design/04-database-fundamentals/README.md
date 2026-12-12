# Database types and the last unit of inventory

[Handbook](../README.md) · Database fundamentals 01 · [Scalability case](../01-core-concepts/README.md) · [SQL lab](reservation.sql) · [ACID transactions](acid.md) · [SQL vs NoSQL](sql-vs-nosql.md) · [Scaling](scaling.md) · [Indexes](indexes.md) · [Partitioning](partitioning.md) · [Sharding](sharding.md) · [Replication](replication.md) · [Bloom filters](bloom-filters.md)

**Interviewer** — You have a product catalogue, search, inventory, order history, recommendations and a dashboard. The team wants a different database for each. You have one quarter and six engineers. What do you authorize?

**My opening answer**

> I would start with one authoritative transaction boundary for reservation decisions. A buyer must be able to retry an uncertain request without consuming another unit. The catalogue can change shape and search can trail the writer. I would begin with PostgreSQL for the transactional state and ordinary catalogue queries, then add a rebuildable search index only when relevance or query cost justifies it. Every additional store needs an owner, a recovery procedure and a way to detect divergence.

Assume an existing PostgreSQL operations team, a single write region and the [flash-sale workload](../01-core-concepts/README.md). The design below is a proposal to validate. A team already operating a suitable transactional key-value service could reasonably choose differently.

## 1. Start with the operations that cannot be wrong

| Operation | Required guarantee | Failure the customer would see |
| --- | --- | --- |
| Reserve one unit | Only one buyer may claim the last unit | A paid order has no stock |
| Retry a timed-out request | Same buyer, key and payload return the same outcome | Double reservation or a confusing rejection |
| View a just-confirmed order | Read the committed decision, even if a projection is delayed | A successful checkout appears to vanish |
| Search products | Ranking and facets may lag within an agreed window | A stale listing is visible |
| Produce sales reports | Explain the data cutoff and include late corrections | Finance and operations disagree |

Ask who can authorize each transition. A search hit is evidence a product was indexed. It grants no right to allocate inventory. The checkout service must revalidate the authoritative stock and price before it commits. For order status, route recent reads to the writer or wait for the projection to reach a known version within a bounded deadline.

## 2. Compare database families by their expensive operation

These categories overlap. A relational engine can store documents and a key-value service can support transactions. Compare the exact access pattern, atomicity boundary and failure semantics of the candidate configuration.

| Family | Natural access pattern | Interview test that exposes a weakness |
| --- | --- | --- |
| Relational | Enforce uniqueness, join entities and update related rows in one transaction | What happens when every transaction updates the same row? |
| Key-value | Fetch a session or cart by a known key | Which secondary access paths must be maintained on writes? |
| Document | Read a product and its variable attributes as one aggregate | Does embedding cause unbounded growth or repeated updates to shared facts? |
| Wide-column | Read a bounded range of events within a chosen partition | What bounds the largest tenant partition and hottest write key? |
| Graph | Traverse several relationships with changing depth | How do you bound expansion through a high-degree node? |
| Time-series | Aggregate measurements by time window and dimensions | How do late samples, retention and high-cardinality labels affect cost? |
| Columnar analytical | Scan selected columns across a large history | How fresh must the result be, and how are corrections applied? |
| Search index | Rank text, filter facets and support spelling variants | Can you rebuild the index while continuing to ingest changes? |
| Vector index | Retrieve similar items using embeddings | What recall is acceptable after filtering by tenant and stock status? |
| Distributed SQL | Coordinate relational transactions across placements | Which writes require remote coordination and what does that cost at p99? |

**A useful distinction.** Wide-column systems often organize data for partition-key lookups and ordered ranges. Analytical column stores organize values to scan and aggregate selected columns efficiently. The word “column” alone is a poor basis for choosing a sales-reporting platform.

## 3. Defend the transactional choice

Consider three viable proposals.

**A. Relational writer with derived views.** A unique request key, conditional stock update and event record fit in one transaction. The team can investigate a disputed checkout using SQL. The main risk is contention on a popular product. The launch decision depends on a skewed load test and failover rehearsal.

**B. Transactional key-value storage.** Model stock, request outcome and event as keyed items. A conditional transactional write can coordinate the success path. When the stock condition fails, a cancelled transaction has not recorded a durable rejection. If the business promises stable failed outcomes too, design a separate conditional decision path that rechecks stock and claims the same key. Estimate the cost of failed conditions and retries. See [DynamoDB transaction semantics](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html).

**C. Distributed SQL.** Reconsider this when write placement, regional recovery requirements or operational scale justify distributed coordination. Benchmark a single-region order and a basket spanning partitions under both normal and degraded placement. Replicating a single contested counter across regions does not create independent rights to spend it.

**Decision record.** Adopt A for the first release, contingent on meeting the rehearsal gates. Reopen the decision if orders must commit locally in multiple regions during isolation, if measured throughput remains inadequate after shortening the transaction, or if recovery regularly misses the business objective. Persist the benchmark, rejected options and next review date with the decision.

## 4. Walk the interviewer through a race

Two buyers see one remaining unit. A separate read followed by an unconditional decrement leaves a window in which both callers can decide to proceed. Put the condition and mutation into the same statement.

```sql
UPDATE inventory
SET available = available - $2
WHERE sku = $1 AND available >= $2
RETURNING available;
```

Require a positive quantity and a nonnegative balance constraint. At PostgreSQL Read Committed, a concurrent updater waits for the first transaction to finish. If it commits, PostgreSQL checks the predicate against the updated row. With zero remaining, the second update affects no rows. If the first transaction rolls back, the waiting buyer may succeed. This applies to the single-row condition here. Cross-row rules need separate analysis. See [PostgreSQL transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html).

```mermaid
sequenceDiagram
    participant A as Buyer A
    participant DB as Inventory writer
    participant B as Buyer B
    A->>DB: Claim key A and decrement last unit
    B->>DB: Claim key B and attempt decrement
    Note over DB,B: B waits on the stock row
    DB->>DB: Commit A and its outbox event
    DB--xA: Reply lost after commit
    DB->>DB: Recheck B and persist unavailable
    DB-->>B: Unavailable
    A->>DB: Retry with the original key
    DB-->>A: Return stored confirmation
```

The difficult part is the lost reply. A timeout does not tell the caller whether the commit occurred. Retrying the stock update alone could reserve twice when stock is plentiful, or tell a successful buyer the item is unavailable when stock is exhausted.

## 5. Run the reservation lab

Run [reservation.sql](reservation.sql) with a fresh PostgreSQL session at Read Committed. From the repository root, use a disposable database and run the following command.

```sh
psql -X -v ON_ERROR_STOP=1 -d practice -f system-design/04-database-fundamentals/reservation.sql
```

The script uses session-local temporary tables and a temporary function. It returns **confirmed, confirmed, unavailable**, then checks the balance, outcome counts and outbox count. It is a sequential demonstration. The diagram above is a concurrency walkthrough. Separate sessions cannot share these temporary tables.

1. Claim the buyer-scoped token with [INSERT ON CONFLICT](https://www.postgresql.org/docs/18/sql-insert.html). A duplicate reads the saved decision in a subsequent statement. Reject a changed SKU or quantity under the same token.
2. Only the claimant executes the conditional decrement. In this exercise a missing SKU and insufficient inventory both produce an unavailable response.
3. Record the successful event and final outcome in the same transaction. Commit before returning a definitive response. A rollback removes the claim too.
4. Treat a recorded rejection as final for that request. If stock returns, a deliberate new attempt needs a fresh key.

**Production gaps to discuss.** Derive buyer and tenant from authenticated context. Bind all material inputs, including price quote and currency, to the key. Store the response identity, reservation expiry and immutable order reference. Retain deduplication records beyond the supported retry horizon. An old retry after deletion of its record may look new. The outbox needs a publisher, replay policy and idempotent consumers. A database transaction does not cover an external payment provider.

### What would you test before trusting it?

| Experiment in a shared staging database | Expected evidence |
| --- | --- |
| Two buyers race for one unit, first commits | One confirmation, one rejection, one event |
| First buyer pauses after decrement, then aborts | Second buyer can proceed and no event survives for the first |
| Two sessions submit the same buyer and key concurrently | One decision and one stock change, even if the second caller waits |
| Same key with a changed quantity | Explicit conflict and unchanged inventory |
| Response lost after commit, followed by failover | Recover the decision if the promoted copy contains the commit. Otherwise fence uncertain work and reconcile |
| Inventory expires while payment confirmation arrives | Exactly one valid state transition wins. Late payment enters reconciliation |

## 6. Challenge the design beyond a single row

**Interviewer — A basket contains five products. How do you avoid partial success?**

Within one writer, claim the basket token and acquire stock rows in a deterministic order. Check all quantities before applying decrements. If a line fails, preserve a consistent rejected basket outcome without committing partial changes. Keep a deadline and retry the whole transaction on a retryable conflict. Deterministic ordering reduces deadlocks but cannot eliminate cycles involving other resources. Across owners, define an expiring hold per line and a saga that releases earlier holds if a later step fails. The customer must see a pending state during coordination.

**Interviewer — What if the region disappears just after confirmation?**

With asynchronous replication a promoted standby may lack both the stock decrement and the deduplication entry. The retry can then appear brand new. Ask what loss is tolerable for acknowledged orders. If none is acceptable for the stated failure, require durable acknowledgment in a surviving failure domain, a promotion policy that preserves those commits and fencing of the former writer. Measure the added latency and what happens when the required replica is unreachable. See [PostgreSQL standby and synchronous replication](https://www.postgresql.org/docs/18/warm-standby.html).

**Interviewer — Can both regions sell during a partition?**

Either give each region a disjoint allocation before isolation or stop selling stock whose ownership cannot be verified. If east owns 60 units and west owns 40, east cannot spend the remaining western units when coordination fails. Explain the commercial cost of a regional stockout. Include in-flight transfers and expired holds when reconciling the total.

**Interviewer — Search has become slow. Would you approve another store?**

First isolate the slow operation. If full-text ranking and facets dominate after query tuning, build a versioned projection from a consistent snapshot plus a change stream. Capture the stream position with the snapshot, replay later changes including deletes, and compare representative ranked results. Run shadow queries before switching traffic. Keep the old reader available until lag, relevance and cost are acceptable. Measure how long a clean rebuild takes. A system that cannot rebuild within its recovery target has acquired a second operational dependency.

## 7. Close the interview

> I would keep one authority for the reservation decision and introduce a second store only for a measured access pattern with a defined staleness budget. The release gates are a concurrent last-unit test, a retry after a lost reply, recovery after failover and a costed procedure to rebuild derived views. The assumption most likely to change the design is whether isolated regions must continue selling the same inventory.

Continue with [PostgreSQL internals](../../postgresql/01_PostgreSQL_QA_Principal_Architect.md), [NoSQL](../../NoSQL.md), [database per service](../../microservices/02-Database-Per-Service.md) and [saga coordination](../../microservices/07-Saga.md).
