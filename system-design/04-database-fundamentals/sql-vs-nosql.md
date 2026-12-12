# SQL versus NoSQL when two returns compete for three units

[Handbook](../README.md) · [← ACID transactions](acid.md) · [Returns API](../03-api-fundamentals/api-design.md) · [Storage exercise](return_models.py) · [Scaling →](scaling.md)

**Interviewer** — The retailer sells three units on order line L. A customer requests a return for two through the app. Support independently submits two more. Both requests pass API validation. The order history service also needs flexible product attributes and high read throughput. Do you choose SQL or NoSQL?

> I would first locate the decision that cannot be wrong. Both commands spend the same return entitlement. They must contend on one authoritative balance or participate in a transaction that enforces the same invariant. Product attributes and support search have different access patterns. Given an existing PostgreSQL team, I would start with a relational write model and measure the read workload before adding a projection store.

The [database types chapter](README.md) compares storage families. This review takes one business rule through a relational design, a conditional item design and an asynchronous read model. The recommendation depends on access patterns, not the number of rows alone.

## 1. Define the invariant and the unit of contention

Assume three purchased units, no previous returns and no partial acceptance. A request for two must either reserve two units or receive a rejection. Drafts do not spend the balance. Accepted returns count against entitlement until a permitted cancellation restores it. A completed return remains consumed.

```text
purchased quantity = remaining entitlement + active allocations + completed returns
remaining entitlement >= 0
```

This is a business balance, independent of physical warehouse inventory. Receiving a damaged product might reduce the customer’s remaining entitlement without increasing sellable stock.

| Time | Mobile request M | Support request S |
| --- | --- | --- |
| 1 | Reads remaining = 3 | Reads remaining = 3 |
| 2 | Checks that 2 fits | Checks that 2 fits |
| 3 | Writes remaining = 1 and records acceptance | Writes remaining = 1 and records acceptance |
| 4 | Two units promised | Two more units promised |

The stored balance is positive, yet the retailer promised four units. A nonnegative check alone cannot detect this lost update. A unique request key also fails because these are two different intents. Put the availability check and consumption into one conditional operation and couple the result to the recorded decision.

## 2. Model A · Relational transaction

Use an order-line row keyed by tenant, order and line. Store decisions in a separate table with a unique scoped request key, bound input and outcome. Record return allocations and their lifecycle independently. Give the current balance a nonnegative constraint and enforce a positive quantity before executing the change.

```sql
UPDATE order_line
SET remaining = remaining - $4, version = version + 1
WHERE tenant_id = $1 AND order_id = $2 AND line_id = $3
  AND $4 > 0 AND remaining >= $4
RETURNING remaining, version;
```

1. Claim the scoped request key in the same transaction. If the claim already exists, verify the input and return the recorded result.
2. Apply the conditional decrement. In PostgreSQL Read Committed, a conflicting updater that waits for a committed change checks the updated row against the predicate. If M consumed two units, S now sees only one available.
3. Persist the accepted allocation and event intent, or record the definitive rejection for this key. Treat an inaccessible order line separately from insufficient balance.
4. Commit before reporting success. If the connection fails around commit, resolve the existing operation key. See [PostgreSQL isolation semantics](https://www.postgresql.org/docs/18/transaction-iso.html) and [idempotency across systems](../03-api-fundamentals/idempotency.md).

**Where this design earns its cost.** A return may span multiple order lines, require a shared promotional refund cap and generate an accounting entry. Within one database, a transaction can couple those writes. Acquire relevant rows in a deterministic order, bound the transaction lifetime and retry eligible conflicts from the beginning. An external payment or courier call still requires a separate recovery protocol.

**Where it hurts.** All writers for one popular line serialize. More application replicas cannot accelerate that one decision. A wide transactional record also increases update cost. Separate rapidly changing workflow state from large documents when measurements justify it. A list filtered by tenant and state and sorted by creation time might benefit from an index on tenant, state, created time and return ID. Check workload selectivity and write cost against [PostgreSQL multicolumn index behavior](https://www.postgresql.org/docs/18/indexes-multicolumn.html).

## 3. Model B · Conditional item or document

For a single-line workflow, store the balance and a bounded set of recent decisions under one key. The following is a conceptual representation, not a vendor API.

```json
{
  "key": "tenant-7/order-42/line-3",
  "purchased": 3,
  "remaining": 1,
  "version": 1,
  "decisions": {
    "mobile": {"quantity": 2, "accepted": true}
  }
}
```

The atomic unit must check whether the token exists, validate the quantity, update the balance if possible and store the outcome. One implementation reads the item, constructs its proposed replacement, then writes only if the version is unchanged. A losing writer must reread and re-evaluate. A failed version condition means someone changed the item. It does not prove the business request is invalid.

**Interviewer — Can we just condition on remaining quantity?** A successful decrement alone leaves the caller uncertain after a lost reply. If the same token is retried while sufficient balance remains, a second decrement may succeed. Bind the decision to the same atomic boundary. If stable rejections are promised, record those too. A failed conditional write normally leaves no durable rejection record by itself.

**The hidden cost is growth.** Repeated rejected attempts can accumulate even when the product quantity is tiny. A decision map with 5,000 entries at an illustrative 120 bytes each consumes about 600 KB before other fields. Check the chosen engine’s item and transaction limits. As the record grows, reads, writes and conflicts can cost more. If decisions must outlive the bounded map, move them into separate records with a coordinated write, or explicitly revise the replay contract.

With an engine supporting multi-item transactions, keep the balance, request decision and event intent as separate items. [DynamoDB transactional APIs](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html) provide a concrete example. Design around the service’s transaction scope, conditions and retry semantics. A transaction API does not automatically solve hot keys, global ordering or external side effects.

## 4. Compare the designs against the same workload

| Review question | Relational write model | Keyed item model |
| --- | --- | --- |
| Where does a single-line race serialize? | Conditional update on the line row | Conditional mutation of the line item |
| What if the token is reused for another line? | A tenant-wide request constraint can catch it | Embedded state on one line cannot see another line. Add a scoped claim or narrow the key contract |
| How does a multi-line return work? | One local transaction when rows share a database | Fit within a supported transaction or model temporary holds and compensation |
| What happens when support adds a new filter? | Evaluate a query and index against production distributions | Supply an index, materialized view or separate search path |
| How do we add varying product metadata? | Typed invariant fields plus optional JSON attributes | Evolve the document shape and validate versioned readers |
| How do we recover from a timeout? | Retrieve the recorded decision on a sufficiently current path | Retrieve the same decision with the required read guarantee |
| What deserves a load test? | Lock waits, plans, connection limits, replication lag and write amplification | Key skew, condition conflicts, index cost, item growth and throttling |

**A flexible schema is a weak argument on its own.** PostgreSQL supports [JSON and JSONB](https://www.postgresql.org/docs/18/datatype-json.html). A retailer can keep quantity, currency and lifecycle state in typed columns while storing category-specific inspection answers in JSONB. Conversely, a document store still needs validation, versioning and migration plans for old records.

## 5. Split the read path only for a measured reason

```mermaid
flowchart LR
    M[Mobile and support] --> A[Returns API]
    A --> W[(Authoritative balance and decisions)]
    W --> O[Committed outbox]
    O --> P[Projection worker]
    P --> Q[(Support search and lists)]
    M --> H[Authorized support API]
    H --> Q
    A --> S[Direct operation status]
    S --> W
```

The diagram shows logical read paths. Access goes through authorized service endpoints. The write decision reads the authority. The support list can lag within an agreed freshness target. A customer who just received confirmation must be able to look up that decision directly. A missing list entry cannot authorize a second return.

Suppose projected balance version 2 with zero remaining arrives before version 1 with one remaining. A full-state projection can retain the largest version and ignore the older snapshot. A delta such as “subtract one” cannot safely skip its missing predecessor. Require a contiguous per-key sequence, fetch missing events or reload a consistent snapshot. Keep a versioned tombstone for deleted records so an old event cannot recreate them.

For a concrete product distinction, [DynamoDB read consistency](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html) allows strongly consistent reads on tables and local secondary indexes, while global secondary indexes use eventually consistent reads. A command lookup and a list query on the same service can therefore have different behavior. Document the guarantee per endpoint.

### Estimate the second store’s carrying cost

Assume 250 accepted changes/s sustained, a 2 KiB full-state event per change and a 24-hour replay buffer. That yields 21.6 million events and about **41.2 GiB** of raw event data each day before indexes, replicas and overhead. A 30-minute projection pause produces 450,000 pending events. At 1,000 applied events/s and 250 continuing arrivals/s, catch-up takes 600 seconds. If arrivals rise to 1,000/s, that worker fleet never catches up.

Measure the actual screen workload before adopting the second store. At 5,000 list requests/s with 20 rows per page, the read path may return 100,000 rows/s. Those numbers do not establish a relational bottleneck. Test the indexed query, payload size, cache hit rate and tenant skew. Compare the result with the operational cost of replay, drift detection and rebuilding the projection.

## 6. Run the same business rule twice

Run `python3 system-design/04-database-fundamentals/return_models.py` from the repository root. The [exercise](return_models.py) compares a SQLite transaction against an in-memory conditional item protected by one local lock. It verifies the decision and remaining balance after every command.

| Request | Quantity | Outcome | Remaining |
| --- | ---: | --- | ---: |
| mobile | 2 | Accepted | 1 |
| agent | 2 | Rejected | 1 |
| mobile, replay | 2 | Original acceptance | 1 |
| later | 1 | Accepted | 0 |

Both implementations also reject a changed quantity under a previously used key. The script demonstrates reordered full-state snapshots at the end. It models one tenant and one line. SQLite serializes write transactions, and the dictionary lock represents an ideal atomic operation. Neither simulates a distributed database, production contention or replica failover. Do not compare execution times from this example to select an engine.

## 7. Defend the migration plan

**The CTO wants the item store by next quarter. What evidence would justify it?** Stable key-based operations, measured relational capacity or operational constraints, useful isolation from other workloads and a team able to operate the target design. I would require a realistic distribution of basket sizes, hot lines, replay rates, reporting queries and recovery targets. Compare cost per completed return at the same correctness and latency objectives.

**How would you move without double approval?** Backfill from a known snapshot, preserve a change-stream position, apply later changes by version and compare decisions and balances at a common cutoff. Shadow reads first. Before transferring a tenant, stop or fence old writes for that tenant, drain in-flight requests, verify the final watermark and transfer the decision history as well as the balances. Switch one authority at a time. After new writes begin, rollback requires the old store to catch up before it can safely regain ownership.

**Final decision.** Use the existing relational authority for multi-line returns and accounting. Add a projection if list or search demand justifies it. Reconsider a keyed authority if the business boundary becomes narrow and stable enough to fit its atomic operations. Whichever engine wins, require the same proof under concurrency, retries and recovery.
