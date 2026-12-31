# Design Airbnb-style rentals when cancellation races a new booking

[Handbook](../README.md) · [← Shopify-style commerce](shopify-commerce.md) · [Problem index](README.md) · [Calendar exercise](calendar_lab.py) · [Rate limiter →](rate-limiter.md)

**Interviewer** — One guest checks out on 12 November. Another requests 12–15 November. Meanwhile a cancellation arrives twice for a previous reservation covering the same weekend. Can the second guest book? Can the duplicate cancellation free the nights again?

**Candidate** — I would first establish the unit of inventory and the property's local calendar. For an entire home with same-day turnover, departure on the 12th permits another arrival on the 12th. A cancellation identifies a particular reservation and its revision. It must never issue an unconditional instruction to mark those dates available.

This exercise uses a hypothetical rental marketplace. Assume one independently rentable unit per calendar, instant booking and overnight stays. The hold duration, payment workflow and cancellation rules are interview choices.

## Minutes 0–5 · Define what occupies a night

Represent a stay as a half-open interval of **property-local calendar dates**. A reservation from 10 to 12 November occupies the nights of the 10th and 11th. The checkout date is excluded. For two nonempty intervals A and B, they overlap exactly when both comparisons hold.

```text
A.start < B.end  AND  B.start < A.end
```

| Existing stay | Requested stay | Decision with same-day turnover |
| --- | --- | --- |
| [10, 12) | [12, 15) | Accept if other nights are free |
| [10, 12) | [11, 13) | Reject because the 11th overlaps |
| [10, 12) | [9, 13) | Reject because the existing stay is contained |
| [10, 12) | [12, 12) | Reject the empty request before checking conflicts |

Calculate billed nights by local date subtraction. A daylight-saving transition can change elapsed hours without changing the number of nights. Store the property's time-zone identifier for check-in instructions and cancellation deadlines. Use a server-controlled instant for a ten-minute checkout hold. Mixing these two clocks creates hard-to-reproduce errors near midnight.

If a host requires an empty night for cleaning, extend the blocked interval while keeping the billed stay unchanged. A property listed through multiple storefronts must share one physical inventory identity.

## Minutes 5–10 · Size search and booking separately

Assume five million listings and a 365-night search horizon. A raw availability bitmap needs 1.825 billion bits, about 228 MB before indexing, replicas and per-listing metadata. It can reject many unavailable listings cheaply. It cannot establish the current owner of a night or represent every pricing and minimum-stay rule.

Suppose 20,000 searches/s each filter 300 nearby candidates. That is six million date-window checks/s. Keep date filters close to the search index. At 500 accepted holds/s with a ten-minute lifetime, up to 300,000 holds can coexist if none finish early. Most listings will see little contention. One beachfront property at festival time may see hundreds of overlapping attempts per second.

For an alternative per-night ledger, a seven-night reservation writes seven ownership records under one transaction. A range-based ledger writes one interval and maintains an overlap index. Choose based on typical stay length, calendar edits, database support and measured contention.

## Minutes 10–16 · Draw the consistency boundary

```mermaid
flowchart LR
    G[Guest] --> S[Location and date search]
    S --> V[Availability projection]
    G --> B[Booking API]
    H[Host calendar] --> B
    B --> C[(Authoritative calendar shard)]
    C --> Q[Transactional outbox]
    Q --> V
    Q --> P[Payment workflow]
    P --> B
    Q --> N[Guest and host notifications]
```

Route every hold, extension, confirmation, host block and cancellation for the same physical unit to the same writable shard. A regional replica can answer search requests. If the authoritative shard is unavailable, allow browsing and postpone confirmation. A pending client request is not a reservation.

| Record | Fields used for recovery |
| --- | --- |
| Calendar entry | Entry ID, physical unit, occupied dates, state, revision and hold expiry |
| Booking | Guest, stay dates, frozen price, cancellation terms, calendar entry and payment reference |
| Command receipt | Actor, command ID, payload digest and result |
| Calendar event | Unit, ordered revision, affected entry and changed dates |

Keep the calendar entry, booking transition and outbox commit together. The payment provider participates through a separate workflow. A callback can arrive after the calendar has moved on.

## Minutes 16–25 · Make overlapping commits impossible

For a PostgreSQL design, use an exclusion constraint over unit identity and occupied dates. [PostgreSQL range types](https://www.postgresql.org/docs/current/rangetypes.html#RANGETYPES-CONSTRAINT) describe combining scalar equality with range overlap. The [constraint predicate](https://www.postgresql.org/docs/current/sql-createtable.html) restricts the check to active entries.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE calendar_entry (
    entry_id bigint PRIMARY KEY,
    unit_id bigint NOT NULL,
    arrival date NOT NULL,
    departure date NOT NULL,
    state text NOT NULL CHECK (state IN
        ('held', 'confirmed', 'blocked', 'expired', 'cancelled')),
    revision bigint NOT NULL DEFAULT 1,
    expires_at timestamptz,
    CHECK (arrival < departure),
    CHECK (state <> 'held' OR expires_at IS NOT NULL),
    EXCLUDE USING gist (
        unit_id WITH =,
        daterange(arrival, departure, '[)') WITH &&
    ) WHERE (state IN ('held', 'confirmed', 'blocked'))
);
```

Here arrival and departure delimit the occupied interval. Store customer-facing dates separately if cleaning expands it. Host maintenance uses the same exclusion rule. An application-side availability read followed by an independent insert leaves two guests free to observe the same gap.

1. Verify the actor, quote and dates. Resolve the physical unit. Deduplicate the request by actor and command ID. Reject a changed payload under the same identity.
2. In a short transaction, expire eligible overlapping holds using the database clock. Insert the new hold, receipt and outbox record. Handle a conflicting exclusion constraint as unavailable inventory. Retry transient transaction failures within a bounded budget.
3. Commit before contacting the payment provider. A slow authorization must never hold a calendar transaction open.
4. On authorization, conditionally confirm the same held entry with the expected revision and an unexpired deadline. If confirmation loses to expiry, reconcile the authorization without displacing a later guest.
5. Run a background expiry sweep as well as on-demand cleanup. A timestamp passing does not by itself change the indexed state. Both paths must use the same conditional transition.

## Minutes 25–33 · Replay the cancellation

Guest A holds a confirmed reservation R1 for [12, 15). Guest B asks for [13, 16). The cancellation worker receives the same message twice.

| Commit order | Result |
| --- | --- |
| B attempts before A cancels | B sees a conflict and can initiate another attempt after cancellation |
| A cancels before B attempts | B can obtain R2 if the remaining night is free |
| A's duplicate arrives after R2 | The old command returns its receipt or updates zero rows. R2 stays active |

The decisive write targets the reservation identity and expected revision. The API also validates the actor's authority over that reservation.

```sql
UPDATE calendar_entry
SET state = 'cancelled', revision = revision + 1
WHERE unit_id = $1 AND entry_id = $2
  AND state = 'confirmed' AND revision = $3
RETURNING entry_id, revision;
```

**Interviewer** — The search calendar still turns green after the second cancellation. How can the database be correct?

**Candidate** — A consumer may be applying an old date-range clear after a newer reservation. Project from current ownership or apply a contiguous per-unit event sequence. If an event is missing, fetch a fresh snapshot with its revision and resume after that position. Using the largest observed revision alone can skip a change affecting different nights. The booking authority still rejects an overlapping commit.

## Minutes 33–39 · Move a stay and introduce a shared calendar

For a date change on the same unit, conditionally update the existing active range and revision in one transaction. If the new dates conflict, roll back and retain the original reservation. Decide who funds a price difference before confirming the amendment. A late cancellation carrying the prior revision must trigger reconciliation.

Changing units across shards requires a different workflow. Acquire a bounded hold on the destination before surrendering the original, then record which booking the customer accepted. Define compensation if the move fails. Exposing both stays as independently confirmed creates an avoidable support problem.

If a host rents individual rooms and the full house, one calendar per listing is insufficient. Reserve every affected physical room in a deterministic order within a common transaction. For partners that synchronize by periodic calendar imports, quantify the external conflict window. A local exclusion constraint cannot prevent a remote platform from accepting the same dates independently.

## Minutes 39–45 · Test the boundaries

Run `python3 calendar_lab.py`. The exercise compares interval logic with an explicit set of occupied nights across a leap-day boundary. It enumerates two competing guests and duplicate cancellations, then checks an amendment and a delayed payment confirmation. It models serialized transitions in memory.

For a database integration test, race overlapping inserts in separate sessions. Commit one, roll it back in another trial and check the waiting transaction's result. Repeat with adjacent bookings, a host block and a delayed expiry worker. Measure confirmed overlaps, stale search conflicts, time to release expired holds and unresolved authorizations after expiry.

**Closing recommendation** — Optimize the search calendar for discovery. Commit every inventory change against the physical unit and keep the booking identity attached to every release. That protects a new guest even when an old cancellation resurfaces.
