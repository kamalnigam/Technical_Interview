# 05. Event Sourcing Pattern

[Back to index](README.md) | [Previous](04-Service-Discovery.md) | [Next](06-CQRS.md)

## 1. Definition and problem

Event Sourcing persists immutable, ordered domain events as the authoritative source of business state. Current state is reconstructed by replaying those events. A CRUD database may maintain history separately, but that does not automatically make it event-sourced.

| Version | Event | Amount | Reconstructed balance |
|---:|---|---:|---:|
| 1 | AccountOpened | +10,000 | 10,000 |
| 2 | MoneyDeposited | +5,000 | 15,000 |
| 3 | MoneyWithdrawn | -3,000 | 12,000 |
| 4 | MoneyDeposited | +2,000 | 14,000 |
| 5 | MoneyWithdrawn | -2,000 | 12,000 |

CRUD overwrites the balance; Event Sourcing preserves the historical sequence. Replaying up to version 2 yields ₹15,000; version 5 yields ₹12,000. A further deposit of ₹2,000 appends version 6 with balance ₹14,000. A withdrawal of ₹20,000 would be rejected without appending a successful withdrawal event.

```mermaid
flowchart LR
    E1[Opened +10k] --> E2[Deposit +5k]
    E2 --> E3[Withdraw 3k]
    E3 --> E4[Deposit +2k]
    E4 --> E5[Withdraw 2k]
    E5 --> S[Derived balance 12k]
```

## 2. Architecture and terminology

```mermaid
flowchart TD
    C[WithdrawMoney command] --> H[Command Handler]
    H --> A[Aggregate: enforce invariants]
    E[(Event Store)] -->|Rehydrate| A
    A -->|Append MoneyWithdrawn| E
    E --> P[Projection handler]
    P --> R[(Read DB)]
    E --> B[Event publisher]
    B --> K[Kafka or other consumers]
```

| Command | Event | State |
|---|---|---|
| Intention, can be rejected | Immutable past fact | Derived condition |
| WithdrawMoney | MoneyWithdrawn | balance = 12000 |
| RotateKey | KeyRotated | key version = 2 |
| CompleteBatchJob | BatchJobCompleted | status = COMPLETED |

Apply historical events deterministically; do not re-run current command-validation rules on old facts. Event Sourcing and CQRS are independent patterns.

## 3. PostgreSQL event store

```sql
CREATE TABLE domain_events (
    event_id UUID PRIMARY KEY,
    aggregate_id UUID NOT NULL,
    aggregate_type VARCHAR(100) NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    event_version BIGINT NOT NULL CHECK (event_version > 0),
    schema_version INTEGER NOT NULL DEFAULT 1,
    payload JSONB NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (aggregate_id, event_version)
);
SELECT * FROM domain_events
WHERE aggregate_id = :account_id ORDER BY event_version;
```

Assume aggregate IDs are globally unique; otherwise include aggregate type in identity/constraints. Version orders events per aggregate; schema version describes payload format. Metadata may contain correlation ID, actor and trace IDs. Restrict runtime roles to append/read; apply controlled retention/privacy policies separately.

```json
{
  "aggregateId": "7f38a2f1-c1b7-49dc-8f17-35b8c381a101",
  "aggregateType": "BankAccount",
  "eventType": "MoneyWithdrawn",
  "eventVersion": 3,
  "schemaVersion": 1,
  "payload": {"amount": 3000, "currency": "INR"},
  "metadata": {"correlationId": "TXN-10001"}
}
```

## 4. Java 21 and Spring Boot implementation

```java
public sealed interface AccountEvent
    permits AccountOpened, MoneyDeposited, MoneyWithdrawn {
    BigDecimal amount();
}
public record AccountOpened(BigDecimal amount) implements AccountEvent {}
public record MoneyDeposited(BigDecimal amount) implements AccountEvent {}
public record MoneyWithdrawn(BigDecimal amount) implements AccountEvent {}

public final class BankAccount {
    private BigDecimal balance = BigDecimal.ZERO;
    private long version = 0;
    public static BankAccount reconstruct(List<AccountEvent> events) {
        BankAccount account = new BankAccount();
        events.forEach(account::apply);
        return account;
    }
    public AccountEvent withdraw(BigDecimal amount) {
        if (version == 0) throw new IllegalStateException("Account does not exist");
        if (amount.signum() <= 0) throw new IllegalArgumentException("Positive amount required");
        if (balance.compareTo(amount) < 0) throw new IllegalStateException("Insufficient funds");
        return new MoneyWithdrawn(amount);
    }
    public void apply(AccountEvent event) {
        balance = switch (event) {
            case AccountOpened e -> e.amount();
            case MoneyDeposited e -> balance.add(e.amount());
            case MoneyWithdrawn e -> balance.subtract(e.amount());
        };
        version++;
    }
    public BigDecimal getBalance() { return balance; }
    public long getVersion() { return version; }
}

public interface AccountEventStore {
    List<AccountEvent> load(UUID accountId);
    void append(UUID accountId, long expectedVersion, AccountEvent event);
}
```

```java
@Repository
public class PostgresEventStore implements AccountEventStore {
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    public PostgresEventStore(JdbcTemplate jdbc, ObjectMapper mapper) {
        this.jdbc = jdbc;
        this.mapper = mapper;
    }
    public void append(UUID id, long expectedVersion, AccountEvent event) {
        jdbc.update("""
            INSERT INTO domain_events (event_id, aggregate_id, aggregate_type,
               event_type, event_version, payload)
            VALUES (?, ?, ?, ?, ?, CAST(? AS JSONB))
            """, UUID.randomUUID(), id, "BankAccount",
            event.getClass().getSimpleName(), expectedVersion + 1, serialize(event));
    }
    public List<AccountEvent> load(UUID id) {
        return jdbc.query("""
            SELECT event_type, schema_version, payload FROM domain_events
            WHERE aggregate_id = ? ORDER BY event_version
            """, (rs, row) -> deserialize(rs.getString("event_type"),
                rs.getInt("schema_version"), rs.getString("payload")), id);
    }
    // Explicit allowlisted event mapping, upcasters and serialization omitted.
}
@Service
public class WithdrawMoneyHandler {
    private final AccountEventStore eventStore;
    public WithdrawMoneyHandler(AccountEventStore eventStore) { this.eventStore = eventStore; }
    @Transactional
    public void handle(UUID accountId, BigDecimal amount) {
        BankAccount account = BankAccount.reconstruct(eventStore.load(accountId));
        AccountEvent event = account.withdraw(amount);
        eventStore.append(accountId, account.getVersion(), event);
    }
}
```

This simplified append assumes a contiguous stream and callers loading the current version; robust stores enforce expected current version atomically (e.g., stream-version row compare-and-set). A unique stream/version constraint detects concurrent appends at the same next version. Multi-event appends, command idempotency and validated opening/deposit commands are omitted.

## 5. Optimistic concurrency

```mermaid
sequenceDiagram
    participant A as Thread A
    participant DB as Event Store
    participant B as Thread B
    A->>DB: Load v5, balance 10k
    B->>DB: Load v5, balance 10k
    A->>DB: Append v6 withdraw 8k
    DB-->>A: Commit, balance 2k
    B->>DB: Append v6 withdraw 7k
    DB-->>B: Unique version conflict
    B->>DB: Reload v6
    DB-->>B: Balance 2k; reject command
```

Rollback conflicting transaction, start a fresh transaction, reload, revalidate command and append only if valid. Never increment the version and blindly retry the same event. For hot aggregates evaluate serialized writers, row locks, partitioned ownership or domain decomposition. Aggregate version and command idempotency solve different issues.

## 6. Snapshots and replay performance

```mermaid
flowchart LR
    E[Historical events 1 to 999900] --> S[Snapshot v999900]
    S --> R[Replay remaining 100 events]
    R --> A[Current aggregate v1000000]
```

```sql
CREATE TABLE aggregate_snapshots (
    aggregate_id UUID NOT NULL,
    aggregate_version BIGINT NOT NULL,
    schema_version INTEGER NOT NULL,
    snapshot_data JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (aggregate_id, aggregate_version)
);
SELECT * FROM domain_events
WHERE aggregate_id = :id AND event_version > :snapshot_version
ORDER BY event_version;
```

Worked example: 1 million events × 10 microseconds = 10 seconds CPU replay. Snapshot load 5 ms + 100 × 10 microseconds = 6 ms; theoretical speedup ~1,667×, excluding DB fetch/network/serialization. Snapshots are disposable optimization, not authoritative history. Select compatible snapshot schema; regenerate when needed.

## 7. Kafka vs event store

| Feature | Kafka | Aggregate event store |
|---|---|---|
| Ordering | Partition | Aggregate stream |
| Replay | Offset-based | Stream history |
| Expected version | Not built in | Typically supported |
| Indexed aggregate lookup | Not native | Typically supported |
| Retention | Configurable | Domain history policy |
| Snapshots | App-managed | Store/framework-dependent |

```mermaid
flowchart TD
    A[Account Service] --> T[PostgreSQL transaction]
    T --> E[(domain_events)]
    T --> O[(outbox_events)]
    O --> D[Debezium CDC]
    D --> K[Kafka: key aggregateId]
    K --> R[Projection]
    K --> N[Notification]
    K --> L[Analytics]
```

Kafka can be authoritative in specially designed stream architectures, but partition offsets are not an indexed per-aggregate lookup; compacted topics do not retain all historical events. Use reliable outbox/CDC, stable aggregate key and idempotent consumers; ordering can be affected by repartitioning or retries. Do not expose all internal events as integration contracts.

Event-driven architecture transports events even if CRUD tables remain authoritative. Audit logging records activity, including rejected commands; an event store records business facts needed for reconstruction. CDC captures database changes, not necessarily domain intent.

## 8. Evolution, corrections and side effects

Old events remain immutable. Schema upcasting translates historical payloads at read time. Example version 1 deposit amount only, version 2 adds currency; add INR only if historical records were known to use INR.

```java
public JsonNode upcastMoneyDeposited(JsonNode payload, int schemaVersion) {
    ObjectNode upgraded = (ObjectNode) payload.deepCopy();
    if (schemaVersion == 1) upgraded.put("currency", "INR");
    return upgraded;
}
```

Use explicit schema versions, compatibility rules and replay regression tests. Correct incorrect deposits using a new event: Opened 10k, Deposited 50k, DepositCorrection -45k yields 15k. Preserve original and correction.

```mermaid
flowchart TD
    E[Stored PaymentProcessed] --> R[Replay apply method]
    R --> S[Reconstruct balance only]
    E --> L[Live integration consumer]
    L --> I[Controlled idempotent side effects]
```

Never charge again, resend mail or reactivate revoked keys during replay. Use deterministic state transitions; live side effects belong in separate controlled workflows.

## 9. Security lifecycle example

```mermaid
stateDiagram-v2
    [*] --> CREATED: KeyCreated
    CREATED --> ACTIVE: KeyActivated
    ACTIVE --> ACTIVE: KeyRotated
    ACTIVE --> SUSPENDED: KeySuspended
    SUSPENDED --> ACTIVE: KeyReactivated
    ACTIVE --> REVOKED: KeyRevoked
    REVOKED --> DESTROYED: KeyDestroyed
```

Event sourcing can reconstruct which key version and policy were active historically. Never persist plaintext keys, credentials or sensitive customer payloads. Replay is not key recreation. Revocation authorization must use sufficiently authoritative current state; stale projections can be unsafe. This is illustrative.

## 10. Capacity, trade-offs and recovery

At 1,000 events/sec × 1 KB × 86,400 sec = 86.4 GB/day. At 365 days = 31.536 TB raw; three storage copies = 94.608 TB, excluding indexes, WAL, backups, snapshots and compression. Use decimal units. Select event retention and partitioning based on requirements; archive without undermining reconstruction. Privacy/erasure may require opaque identifiers, separate personal data and controlled deletion or cryptographic erasure (not a blanket compliance solution).

| Benefits | Costs |
|---|---|
| Historical reconstruction and auditability | Storage growth, schema evolution |
| Meaningful domain facts | Replay and snapshot complexity |
| Rebuildable derived models | Eventual consistency of projections |
| Optimistic concurrency | Hot-stream contention |

Rebuild a projection by creating a new index/table, capturing consistent replay/checkpoint, replaying history, catching up with new changes, validating invariants, switching query traffic and retaining a rollback window. Use command IDs and stable event IDs for idempotency; consumer dedup or version-aware updates. Monitor append latency, conflict rate, replay duration, events per replay, snapshot age, consumer/projection lag, serialization errors and disk use. Test projection rebuild regularly.

Use selectively for ledger, lifecycle, security policy, claims and inventory movements rather than simple CRUD configuration. Evaluate PostgreSQL, Axon, KurrentDB, Kafka, Debezium and read stores according to domain and operational capabilities.

## 11. Interview Q&A

**Q1. Same as CQRS?** No; event sourcing is persistence, CQRS is read/write separation.

**Q2. Is Kafka required?** No; durable event persistence is required.

**Q3. Can stored events change?** Normal business correction appends new events; exceptional privacy/retention remediation needs controlled procedures.

**Q4. Ordering?** Per-aggregate version; Kafka partition by aggregate where appropriate.

**Q5. Why not timestamps?** Clocks collide/drift; versions explicitly order and protect concurrent writes.

**Q6. Improve replay?** Snapshots, indexes, caching and bounded aggregates.

**Q7. Is it audit logging?** Business history is valuable, but rejected commands and infrastructure actions may require separate audit records.

**Q8. Prevent lost updates?** Correct atomic expected-version append and revalidation.

**Q9. Exactly once?** Not inherent; command and consumer idempotency needed.

**Q10. Projection lost?** Rebuild if retained history, upcasters and logic are sufficient.

**Q11. Does it violate ACID?** No; event appends can be ACID locally.

**Q12. CDC vs Event Sourcing?** CDC captures row changes; sourcing stores business facts as truth.

**Q13. Changed business rules?** Apply new rules to new commands, replay existing facts without retroactive validation.

**Q14. Hot aggregate?** Serialized writers, bounded retries, appropriate partitioning and domain design.

**Q15. Rehydration?** Restore aggregate from events and optionally a snapshot.

**Interview answer:** I select Event Sourcing for complex histories and reconstructable state, design explicit aggregate ordering and optimistic concurrency, make replay deterministic, and address snapshots, schema evolution, idempotency, privacy and operational cost. PostgreSQL can persist domain events, Kafka distributes integration events reliably through outbox or CDC.

## References

- [Azure Event Sourcing](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)
- [AWS Event Sourcing](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/event-sourcing-pattern.html)
- [GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
