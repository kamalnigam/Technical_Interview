# ACID transactions when the commit reply disappears

[Handbook](../README.md) · [← Database types](README.md) · [Availability exercise](../01-core-concepts/availability.md) · [SQL lab](acid-lab.sql) · [SQL vs NoSQL →](sql-vs-nosql.md)

**Interviewer** — A Java service reserves two units, asks PostgreSQL to commit and loses its connection. A standby becomes the writer. The buyer retries. The payment provider has already accepted an authorization. Does ACID prevent a duplicate order?

> I know the connection failed. I do not yet know the transaction outcome. I need the original request key, the guarantees of the promoted writer and the payment provider’s record. If the new writer preserves the committed history, I can recover the local decision or safely compete for the same unique key. If history may have been lost, a missing row proves very little. I would hold the disputed order for reconciliation before sending another payment instruction.

The scenario extends the [last-unit reservation](README.md). The lab models stock and the local event record only. Payment is an independent system that makes the interview harder.

## 1. Put the business rule ahead of the acronym

Start with three units of product B, no restocks and no expirations. Buyer 11 asks for two units under token `order-B`. After a committed success, one unit remains, exactly one decision exists for that buyer and token, and the outbox has one corresponding event. After an abort, all three units remain and that attempt leaves no decision or event.

| Property | Concrete obligation | What can still go wrong |
| --- | --- | --- |
| Atomicity | Stock, request outcome and event commit or abort together | A payment made over HTTP cannot be rolled back by the database |
| Consistency | Every committed transition preserves stock and request invariants | A valid SQL transaction can implement an incorrect business rule |
| Isolation | Concurrent buyers cannot both spend the same unit | A cross-row rule can fail under snapshot isolation even when each row is valid |
| Durability | Acknowledged changes survive the failures covered by the persistence policy | A surviving local commit can be absent on a promoted asynchronous copy |

Ask the interviewer to separate **ACID consistency**, meaning valid state transitions, from **replica consistency**, meaning which versions a reader can observe. A perfectly valid committed reservation can still be invisible to a lagging replica.

## 2. Atomicity and the boundary of a Java service

The service must use one database transaction and one participating connection for the request claim, stock change, outcome and outbox. A helper that silently opens an independent transaction can publish a confirmation for an order that later rolls back. Conversely, a successful SQL function return inside an open transaction is provisional.

```mermaid
sequenceDiagram
    participant C as Checkout
    participant W as Writer
    participant R as Required standby
    participant P as Publisher
    C->>W: Begin and claim buyer plus token
    C->>W: Decrement stock and record event and outcome
    C->>W: Commit
    W->>W: Flush commit record to durable WAL
    W->>R: Replicate WAL through commit
    R-->>W: Flush acknowledged
    W--xC: Commit response lost
    P->>W: Read committed outbox after recovery
    C->>W: Retry original token against current writer
    W-->>C: Return stored outcome
```

This is one possible history with synchronous acknowledgment. The client sees the same exception if the connection dies before the server receives COMMIT. The distinction is why a generic “catch exception and retry everything” policy can be dangerous.

PostgreSQL uses transaction visibility and write-ahead logging. A modified page can reach storage before transaction completion once its required WAL is durable. Physical bytes on a page are insufficient evidence of a committed order. Recovery can replay changes, while transaction status and visibility rules keep aborted versions out of normal reads. PostgreSQL need not synchronously restore every old page on an abort. See [WAL fundamentals](https://www.postgresql.org/docs/18/wal-intro.html) and [MVCC](https://www.postgresql.org/docs/18/mvcc-intro.html).

**External effects.** Send the provider a stable operation reference for authorization. Record authorization, capture and reversal as separate transitions. If a response is lost, query by that reference or use the provider’s documented idempotency contract. If neither is reliable, park the operation for reconciliation. Do not tie up the inventory lock while waiting for the provider. An outbox guarantees a local record of intent. A publisher crash after delivery and before marking the event sent can still cause duplicate delivery.

## 3. Consistency requires a design for every write path

A nonnegative stock constraint catches arithmetic errors. A unique buyer and token pair arbitrates duplicate requests. Neither constraint proves that every decrement created a reservation. A repair job with permission to change stock directly could violate conservation while satisfying both.

For each product, reconcile the following quantities at a common snapshot or event watermark.

```text
opening stock + receipts + accepted returns
    = available + active holds + fulfilled units + recorded losses
```

Define fulfilled units cumulatively and count a returned unit once as a new inbound movement. Releasing an expired hold transfers it back to available. Avoid counting the same unit as both held and fulfilled. If event projections lag, comparing unrelated snapshots can manufacture a discrepancy. First align the cutoff, then isolate the earliest divergent movement.

A useful architecture review asks who can bypass the service. Restrict adjustment paths, record the reason for each correction and make adjustment commands idempotent. Test recovery jobs and support tools against the same invariant as checkout.

## 4. Isolation beyond the last unit

For a single stock row, a conditional decrement under PostgreSQL Read Committed can prevent overselling. After a conflicting updater commits, the waiting update evaluates the condition against the newer row. Now change the rule. The business must retain at least one emergency unit **across two warehouses**. Each warehouse contains one unit.

| Step | Transaction A | Transaction B |
| --- | --- | --- |
| 1 | Reads east = 1 and west = 1 | Reads the same snapshot |
| 2 | Concludes one unit can be sold | Reaches the same conclusion |
| 3 | Sets east to zero | Sets west to zero |
| 4 | Commits | Can also commit under PostgreSQL Repeatable Read |

No row went negative. No two writers touched the same row. The total is now zero. This is **write skew**. Repeating the first read within the same snapshot does not repair the design.

Choose a mechanism that fits the invariant.

| Option | Why it works | Operational price |
| --- | --- | --- |
| Shared guard row per product | All writers conditionally consume one common allowance in the same transaction | Creates the hot key measured in [the scalability case](../01-core-concepts/README.md) |
| Lock both warehouse rows in a fixed order | Serialize decisions on a known, stable set, then recompute using locked values at Read Committed | More waiting. Changing membership needs its own coordination |
| Serializable transactions | PostgreSQL detects dangerous dependency patterns and may abort a participant | All relevant decision paths must participate. Measure retries and tail latency |
| Preallocate regional rights | Reserve the emergency unit centrally and distribute only the spendable remainder | Capacity can become stranded. Transfers need their own durable protocol |

For a small fixed pair I would start with deterministic locking. For a frequently changing predicate I would test Serializable against realistic skew and record abort rates. For disconnected regions, I would first ask whether stranded inventory is acceptable. See [PostgreSQL isolation levels](https://www.postgresql.org/docs/18/transaction-iso.html).

## 5. Durability is a contract with a failure model

Assume reliable storage, normal WAL safety settings and properly configured synchronous standby names where remote guarantees are required. PostgreSQL distinguishes these acknowledgment points.

| synchronous_commit | What success waits for | Design implication |
| --- | --- | --- |
| off | The local durable flush can follow acknowledgment | A crash can lose recent acknowledged work. Unsuitable for this confirmation promise |
| local | Local durable WAL flush | Local crash recovery differs from surviving loss of the writer’s storage |
| remote_write | Local flush and required standbys writing WAL to their operating systems | A standby OS failure can still lose unflushed data |
| on | Local flush and durable WAL flush on required synchronous standbys | The standby can still be behind in replay |
| remote_apply | Required synchronous standbys also replay the transaction | A fresh snapshot there can see the change. Other replicas can still lag |

Without configured synchronous standbys, selecting a remote mode alone does not create a remote durability guarantee. With required standbys unavailable, commits can wait, exhausting the one-second customer deadline. A client disconnect during that wait is especially difficult because a local decision may already exist. See [PostgreSQL WAL settings](https://www.postgresql.org/docs/18/runtime-config-wal.html) and [synchronous replication](https://www.postgresql.org/docs/18/warm-standby.html).

**Interview twist — promote the closest replica.** Suppose B durably acknowledged order 91 while C had received only through order 90. The identifiers are illustrative sequence positions, not real WAL offsets. Promoting C to reduce recovery time can discard a decision the buyer already saw. Establish a safe history and timeline, fence the former writer, recover missing log records where possible and restore the promised replication policy. If safety cannot be established, report an availability incident instead of silently accepting data loss.

## 6. Design the retry boundary

| Evidence available to the application | Response |
| --- | --- |
| Serialization failure, SQLSTATE 40001 | Abort and rerun the entire decision with fresh reads and the original key |
| Deadlock victim, SQLSTATE 40P01 | Retry the complete transaction if time remains, then investigate lock ordering |
| Existing key and same payload | Return the saved decision, including a stored rejection |
| Existing key with different payload | Reject the conflicting request and leave the original outcome intact |
| Connection lost around commit | Resolve against the authoritative history. Never infer rollback from the socket error |
| Promoted copy may lack acknowledged commits | Hold uncertain work, reconcile records and block duplicate external actions |

For a Java implementation, put the retry loop **outside** the transaction boundary. Each iteration opens a fresh transaction, re-reads business state and either commits or aborts. A listener or nested method must not reuse an already failed transaction. Keep one retry owner, cap attempts by the remaining request deadline and measure retry amplification. A repeated unique violation on unrelated business data can signal a permanent defect. See [PostgreSQL serialization failure handling](https://www.postgresql.org/docs/18/mvcc-serialization-failure-handling.html).

Even on a healthy writer an initial lookup may find no row because the original transaction is still running. Re-enter through the same unique claim. It can wait for the original transaction and then return its outcome or acquire the key after rollback. A lookup followed by an unguarded insert into another system reintroduces the race.

## 7. Run the failure exercise

Use a fresh disposable PostgreSQL session with default autocommit. Run both files in one invocation from the repository root so that the temporary objects remain available.

```sh
psql -X -v ON_ERROR_STOP=1 -d practice \
  -f system-design/04-database-fundamentals/reservation.sql \
  -f system-design/04-database-fundamentals/acid-lab.sql
```

The [setup](reservation.sql) creates the temporary tables and function. The [failure exercise](acid-lab.sql) uses a second product and deliberately rejects its outbox insert. The nested exception block rolls back the failed attempt and checks for partial writes. After removing the injected constraint, the script commits, repeats the same key, then rolls back a different buyer’s attempt.

| Checkpoint | Available units | Committed decisions for B | Events for B |
| --- | ---: | ---: | ---: |
| Outbox write fails | 3 | 0 | 0 |
| Buyer 11 commits | 1 | 1 | 1 |
| Buyer 11 retries | 1 | 1 | 1 |
| Buyer 12 gets a provisional success and rolls back | 1 | 1 | 1 |

The provisional result says confirmed inside the transaction. Publishing that value before COMMIT would create a phantom promise. The lab simulates a lost reply by ignoring a successful result. It uses temporary objects and exercises neither crash durability nor concurrent sessions.

**Next rehearsal in staging.** Coordinate two independent sessions on shared disposable rows. Pause both after they read the warehouse total. Update disjoint warehouses under Repeatable Read, record the final state, then reset and repeat at Serializable. Expect both Repeatable Read transactions to be able to commit. With both Serializable transactions reading the full predicate, at least one must abort in the conflicting schedule. Retry from the beginning and verify the emergency unit remains. Separately test physical failover with persistent tables and compare acknowledged keys against the selected survivor.

## 8. Close the design review

**Interviewer — What would you put on the launch dashboard?** I would show deadline success by logical operation, ambiguous commits awaiting resolution, oldest unresolved payment, serialization failures per successful order, outbox age and inventory discrepancies. Break down replication delay into transport, durable flush and replay. Each points to a different customer risk.

**Interviewer — What decision belongs to the business?** Whether to pause confirmations when the required durable copy is unavailable, or explicitly accept a loss window with a funded reconciliation process. My default for confirmed reservations is to preserve the promise and surface the outage. I would put the latency cost and the measured [availability budget](../01-core-concepts/availability.md) alongside that recommendation.

Further reading · [PostgreSQL internals](../../postgresql/01_PostgreSQL_QA_Principal_Architect.md) · [Saga compensation](../../microservices/07-Saga.md) · [Java transaction basics](../../JavaSQL.md)
