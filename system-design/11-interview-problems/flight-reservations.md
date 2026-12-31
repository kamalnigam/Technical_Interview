# Design flight reservations when payment approval arrives after seat expiry

[Handbook](../README.md) · [← Kafka-style messaging](kafka-messaging.md) · [Problem index](README.md) · [Seat exercise](flight_lab.py) · [Online code editor →](online-editor.md)

**Interviewer** — Priya holds the last seat on a flight until 10:05. Her bank approves payment at 10:04:59. We receive the approval at 10:05:03, after another traveler has acquired the seat. Who flies?

**Candidate** — I would first establish what the airline promised at checkout. Under a hard hold deadline, the inventory service must commit a valid claim before the seat can be sold to Priya. A bank timestamp alone cannot take inventory away from the next traveler. I would preserve the new hold, resolve Priya's authorization and offer her a new itinerary with explicit consent.

This is a hypothetical airline operating its own inventory. Assume assigned seats, no overbooking, one currency and a payment method supporting separate authorization and capture. External airline inventory needs a different authority boundary.

## Minutes 0–5 · Identify the three promises

A search result tells the customer a seat was recently available. A hold gives exclusive use of inventory until a deadline. A ticket is issued only after the booking and financial requirements are satisfied. Ask whether the customer is buying cabin capacity or a particular seat. Here seat 14A represents one unit of inventory on a specific dated flight leg.

| State | Who owns the fact? | What the traveler can rely on |
| --- | --- | --- |
| Quoted | Pricing service | Fare and conditions through the quote deadline |
| Held | Inventory service | Exclusive claim until the hold deadline |
| Committed for booking | Inventory service | The ordinary expiry sweep cannot resell this seat |
| Authorized or captured | Payment provider | Financial state of the specific operation |
| Ticketed | Ticketing service | A durable ticket reference tied to the confirmed itinerary |

Do not collapse these into one success flag. A seat can be committed while capture is unresolved. A payment can be authorized while the original hold is gone. Support needs to see both facts without inferring one from the other.

## Minutes 5–10 · Size contention on the last seats

Assume 40,000 searches/s, 2% progressing to hold attempts and 75% of attempts succeeding. That gives 800 attempts/s and 600 successful holds/s. At a five-minute lifetime, up to 180,000 holds can coexist under sustained arrivals if none complete sooner.

Now isolate a 180-seat flight. With 30 seats remaining and 600 customers attempting to reserve in the same second, at most 30 new single-seat holds can succeed. Adding inventory writers cannot change that bound. Use availability projections to absorb searches, limit retries per flight and collapse duplicate requests for the same booking.

If 5% of 600 new holds/s request an additional 90 seconds for bank authentication, the extension can tie up 2,700 additional seat-seconds per second of steady demand, equivalent to 2,700 concurrent holds. Check the concentration by departure. A small fleet-wide percentage can exhaust a particular flight.

## Minutes 10–16 · Draw the transaction boundaries

```mermaid
flowchart LR
    C[Customer] --> S[Flight search]
    S --> V[Availability projection]
    C --> B[Booking coordinator]
    B --> I[(Flight inventory and hold ledger)]
    I --> O[Transactional outbox]
    O --> V
    O --> P[Payment worker]
    P --> G[Payment provider]
    G --> R[Verified result inbox]
    R --> B
    B --> T[Ticketing service]
```

Partition inventory by operating flight instance. Route codeshare listings for the same physical seat to the same authority. The search index may lag. Every final seat decision goes through a writable inventory shard. During loss of that authority, preserve search and booking-status access where possible and pause new commitments.

| Record | Identity and critical fields |
| --- | --- |
| Seat | Flight instance, seat number, current state, hold ID, generation, deadline and booking ID |
| Hold history | Unique hold ID, customer, seat generation, quoted fare, expiry and final disposition |
| Booking | Stable booking ID, traveler references, itinerary revision and per-leg commitment receipts |
| Payment operation | Booking, action, amount, currency, repeat-safe operation ID and provider status |
| Ticket | Booking, traveler and leg, unique issuance reference and status |

A seat returning to available and being held again can look identical to an old worker. Require both hold identity and generation on every expiry, release and confirmation.

## Minutes 16–25 · Walk through the normal booking

1. The client submits the selected offer and a stable request ID. Validate ownership, fare and passenger count. Lock the relevant inventory rows in a deterministic order. Record the hold, expiry, request receipt and availability event together. A retry returns the same deadline.
2. At payment initiation, verify remaining time. If the product offers an extension, acquire it conditionally before contacting the provider. Display the revised deadline. Bound repeated extensions to prevent inventory hoarding.
3. Persist the payment operation and dispatch it outside the inventory transaction. After a timeout, query the original operation or reconcile a verified callback. Verify the booking, amount and currency before acting.
4. On approval, lock the seat row and evaluate the deadline using the inventory store's clock after acquiring the lock. Transition the exact live hold to committed and append the capture intent atomically on that shard. For a multi-leg booking, defer capture until the coordinator has every required commitment.
5. Capture using the existing authorization. Once capture is confirmed, issue the ticket idempotently. If the ticketing reply disappears, look up the issuance reference before repeating the operation.

For a single leg, the decisive PostgreSQL write inside the locked transaction looks like this.

```sql
UPDATE seat_inventory
SET state = 'committed', booking_id = $1
WHERE flight_instance = $2 AND seat_no = $3
  AND hold_id = $4 AND generation = $5
  AND state = 'held' AND expires_at > clock_timestamp()
RETURNING booking_id, generation;
```

Define the deadline as the instant of the locked decision in a transaction that ultimately commits. [PostgreSQL time functions](https://www.postgresql.org/docs/current/functions-datetime.html#FUNCTIONS-DATETIME-CURRENT) distinguish wall-clock time from the transaction start time. A transaction that began before expiry may wait on a lock until afterward.

## Minutes 25–33 · Put the bank and inventory clocks on one board

| Inventory time | Event | Required behavior |
| --- | --- | --- |
| 10:04:50 | Authorization dispatched for H7 | Keep H7's deadline unchanged |
| 10:05:00 | Deadline reached | H7 cannot transition to committed, even if the expiry worker is late |
| 10:05:01 | H8 takes the seat | Advance the generation and retain H7's historical outcome |
| 10:05:03 | Approval for H7 reaches booking | Record the approval and request release of the unused authorization |
| 10:05:04 | H7 expiry and approval both replay | Preserve H8 and deduplicate the financial operation |

**Interviewer** — The conditional update affected zero rows. Should we immediately cancel the authorization?

**Candidate** — First read the durable disposition for H7. A prior confirmation may have succeeded and lost its reply. If this booking already committed, resume its capture workflow. If H7 expired, release the authorization. If the store is unreachable, keep the outcome unresolved. Guessing can cancel payment for a valid booking.

For payment methods that capture immediately, a verified charge without a seat requires a tracked refund. [Separate authorization and capture](https://docs.stripe.com/payments/place-a-hold-on-a-payment-method) illustrates why provider capabilities matter. Never describe a requested release or refund as completed until the financial system confirms it.

## Minutes 33–39 · Add a connection and a family

For four seats on one flight, claim all four in a single transaction or return a conflict. For a connecting itinerary on two shards, obtain holds in a stable order and use the earliest effective deadline to budget payment time. A common deadline alone cannot make two independent commits atomic.

If the first leg commits and the second expires, record a durable abort decision, release the first leg by booking identity and resolve the payment. Exclude ticket issuance while any leg is unresolved. During a partition, committed seats may remain unavailable while the coordinator recovers. If the airline demands an indivisible multi-leg inventory decision, consider a transaction coordinator with prepared participants and explicitly budget the blocking and recovery cost.

A capture timeout after all legs commit is a different failure. Protect those seats from the normal hold sweeper. Reconcile with the provider and escalate aging cases to an owner. Automatically reselling the seats could leave a paid passenger without inventory.

## Minutes 39–45 · Prove both outcomes

Run `python3 flight_lab.py`. It interleaves approval, expiry and a competing hold before, at and after the deadline. Duplicate callbacks must recover the original decision. The model records financial intents and assumes serialized inventory transitions.

In staging, delay a callback while a second booking acquires the seat. Repeat with a lost commit response, a stalled expiry worker and a failure between two leg commitments. Check seat ownership, ticket count, capture and release references independently. Monitor expired approvals, oldest committed but unticketed booking, hold extension usage and time to confirmed financial resolution.

**Closing recommendation** — Make the inventory decision explicit, record its history and recover payment against that history. If bank authentication routinely exceeds the hold, change the customer promise before dispatching payment.

Further practice · [Rental inventory](airbnb-rentals.md) · [Checkout pricing](amazon-commerce.md)
