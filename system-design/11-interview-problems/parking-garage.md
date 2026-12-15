# Design a parking garage when two entrances see the last space

[Handbook](../README.md) · [← CDN](cdn.md) · [Problem index](README.md) · [Admission exercise](parking_lab.py) · [Vending machine →](vending-machine.md)

**Interviewer** — At 18:00 both entrance displays say one space remains. The network fails. Two cars arrive at opposite ends of the garage. Which driver gets in?

**Candidate** — I need to know which network failed. If the garage lost its cloud connection, a local controller can still serialize both decisions. If the entrances lost contact with each other and the controller, only the entrance already holding the final admission right can use it. If neither holds it, both drivers wait. Would the operator accept an empty space in exchange for never promising it twice?

## Minutes 0–5 · Establish what a ticket promises

Assume a 1,200-space garage with six entrances, four exits and multiple floors. Drivers park anywhere within their assigned class. A ticket guarantees capacity in that class. It does not assign a bay. Separate the inventories for standard vehicles, reserved customers and vehicles requiring particular facilities. Decide eligibility before consuming a right. An EV bay available to two classes still represents one physical space.

I would put the following invariant on the whiteboard for each disjoint pool.

> Central free rights + unspent rights delegated to lanes + pending entries + active visits + quarantined rights = physical capacity.

Count each right once. A pending entry already consumes capacity even if the driver is waiting for the barrier. A paid visit still consumes capacity until the car leaves. A quarantined right covers an uncertain passage or unavailable bay. The central replica may be stale while a lane is offline. The invariant describes the authoritative states across all owners.

Ask whether tailgating and unauthorized parking are in scope. A software protocol can prevent duplicate grants. Physical occupancy also depends on counting vehicles correctly and resolving discrepancies.

## Minutes 5–10 · Find the bottleneck before choosing a database

At a measured six seconds per entry, six lanes admit at most 60 cars/minute. A concert sends 75 cars/minute for 12 minutes. The queue grows by at least 180 cars even if every database call is instantaneous. With 90 cars of staging capacity, start diversion before minute six. Include signs upstream of the turn, where drivers still have a choice.

Assume a ten-minute outage at four cars/minute per lane. Full offline service would require 240 free rights across six lanes. With 36 available, an equal allocation buys six cars per lane, about 90 seconds at that rate. A busy entrance can exhaust its allocation while another sits idle. Show the operator that cost before adding offline support.

## Minutes 10–16 · Choose the local authority

```mermaid
flowchart LR
    A[Entry lanes and journals] --> C[Garage admission service]
    X[Exit lanes and journals] --> C
    C --> D[(Local transactional store)]
    C --> S[Occupancy signs]
    C --> Q[Event outbox]
    Q --> H[Cloud reporting]
    K[Payment kiosk] --> C
```

Keep one writable authority per garage with synchronous local redundancy if the availability target warrants it. Only a fenced leader can issue central rights. A minority replica cannot promote itself merely because it cannot reach the leader. If local authority is unavailable, lanes may spend only their durable allocations.

| Record | Fields that drive the decision |
| --- | --- |
| Capacity right | garage, pool, right ID, owner, generation, state, visit ID |
| Passage | lane, device incarnation, sequence, visit ID, direction, evidence |
| Visit | ticket ID, right ID, entry time, tariff version, payment status, exit time |
| Admission request | stable request ID, request digest, result, associated visit |

The display consumes a projection with a timestamp. When disconnected, show the lane's own remaining allocation or route drivers to assistance. Claiming global availability from an old projection creates avoidable queues.

## Minutes 16–25 · Walk a driver through the system

1. The lane persists a request ID for the approaching vehicle. It sends that ID, lane and class to `POST /admissions`. A lost response retries the same request. A repeated ID with a different class is rejected.
2. In one transaction, claim the request ID, choose an eligible central right, conditionally move it to pending, create the visit and append an outbox event. Commit before issuing a ticket. A duplicate returns the existing result. If a candidate right was taken, retry selection within a bounded deadline.
3. The lane records the grant durably and associates the barrier cycle with the visit. A duplicate response cannot start a second cycle. A confirmed passage activates the visit. A proven cancellation returns the right. An ambiguous passage goes to reconciliation.
4. At payment, calculate the tariff using the recorded version and entry time. Save a receipt against the visit. An exit checks the receipt and grace period. Keep any policy for unpaid exits separate from capacity accounting.
5. A confirmed departure closes the visit and releases its right in one transaction. Match the current visit ID before release. A duplicate departure for yesterday's occupant must never free today's space.

For a selected right, the decisive write can be as small as this PostgreSQL statement inside step 2.

```sql
UPDATE capacity_right
SET state = 'pending', visit_id = $1
WHERE garage_id = $2 AND right_id = $3
  AND owner = 'central' AND state = 'free' AND generation = $4
RETURNING right_id;
```

Require one returned row. Under PostgreSQL Read Committed, a concurrent updater can wait and then recheck the predicate against the updated row. See [transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html#XACT-READ-COMMITTED). A separate read of the available count cannot grant the same protection.

## Minutes 25–33 · Sever both lane links

Before the outage the controller commits right 117 to East at generation 9, removing it from central sale. East persists that grant before use. If the acknowledgement disappears, the controller resends the same grant. East retains the spent state across replay and restart.

At 18:00 East and West both display one. East journals a transition from unspent to pending before opening. West owns zero and redirects its driver. If East crashes now, the pending right stays unavailable until passage evidence resolves it.

**Interviewer** — East has been silent for five minutes. Why can't I increment the generation and give West the space?

**Candidate** — The isolated device can still operate under generation 9. The future database rejection arrives after the vehicle has crossed. To transfer an unused grant, East first durably disables local spending, then returns the grant with its generation and final journal position. Central verifies the unused balance and advances ownership once. A lost return acknowledgement leaves East disabled. If East is destroyed, physically isolate the device and reconcile passages before reissuing capacity.

An offline exit at West may observe a ticket issued by East before the central service has seen its entry. Preserve the departure as unmatched evidence. Apply it after matching the visit and its grant. Blindly incrementing a counter here manufactures a second right.

## Minutes 33–39 · Add a guaranteed reservation

A customer books the last space for 19:00 while a walk-in wants it at 18:30. Without an enforceable maximum stay, I cannot rely on the walk-in leaving in time. Hold capacity from now, reserve a dedicated pool, or offer a waitlist. The choice changes revenue and the promise in the booking interface.

A prepaid QR code copied to two phones creates the same offline double-spend problem. Bind offline redemption to one designated lane with a durable redemption record, or require connected validation at any lane. A signature establishes authenticity. It cannot tell West whether East already admitted the holder.

## Minutes 39–45 · Prove the invariant and decide what to ship

Run `python3 parking_lab.py`. The exercise enumerates the six possible interleavings of two reads and two decisions that respect each lane's local order. It also tests duplicate grant delivery, restart, surrender and late departure. Explain why a single unsafe ordering is enough to reject the algorithm.

For commissioning, disconnect East after durable admission but before the barrier reports passage. Reboot it, replay the grant and deliver an exit before its entry. Compare the journal, visit ledger and physical count. Alert on unmatched passages, aging pending rights, rights stranded per lane and drivers turned away while capacity remains elsewhere.

**Closing recommendation** — Start with a garage-local authority for cloud outages. Add bounded offline grants only where measured lane isolation justifies the utilization loss. Report lost admissions and oversubscription separately so the operator can see the price of the guarantee.
