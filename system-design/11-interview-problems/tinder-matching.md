# Design Tinder-style matching when two people swipe at the same time

[Handbook](../README.md) · [← Job scheduler](job-scheduler.md) · [Problem index](README.md) · [Matching exercise](matching_lab.py) · [Facebook-style feed →](facebook-feed.md)

**Interviewer** — Asha and Dev like each other at almost the same instant. Each request reaches a different region. In one incident the service created two conversations. In another it created none. Would a unique constraint fix both?

**Candidate** — A unique constraint can reject a second match. It cannot create the first one if each transaction checks for a reciprocal like before the other transaction commits. I would route both directions to the same unordered pair, serialize the decision there and commit the match with its downstream work. Then I would test what happens if a block arrives before either notification leaves.

This is a hypothetical adult dating service. The design and workload assumptions are independent of any company's private implementation.

## Minutes 0–5 · Define the relationship lifecycle

Scope the problem to discovery, likes, passes, mutual matches, blocks and opening a conversation. Assume a unilateral like remains private. A pass removes a pending like by that actor. Once matched, only explicit unmatch or block can close the relationship. A delayed pass from an old screen must never silently end a conversation.

Use an unordered pair key made from the smaller and larger immutable account IDs. Reject self-pairs. Store each user's decision separately inside that pair. Introduce a relationship generation so an old queued like cannot recreate a relationship after unmatch. In this exercise unmatch clears both likes and a future match requires two fresh likes. Block prevents further interaction until an explicit policy transition permits a new generation.

Write two obligations.

* **Safety.** At most one match exists per pair and generation. A block closes any active match and prevents subsequent messaging.
* **Progress.** If both valid likes commit in the same open generation and no conflicting action intervenes, a durable match and its creation event exist when the second transaction commits.

Ask whether a swipe is accepted while disconnected. The client may queue the gesture locally. It must not display a confirmed match until the authoritative pair transaction commits.

## Minutes 5–10 · Size discovery and decisions independently

Assume eight million daily active accounts, 100 swipes per account per day and a tenfold peak. That produces 800 million swipes/day, about 9,260/s on average and 92,600/s at peak. At 25% likes, peak like traffic is roughly 23,150/s. If 4% of incoming likes complete a new pair, plan for approximately 926 match creations/s. The 4% is measured on the completing action, so dividing by two again would undercount.

A 200-byte immutable swipe record at this rate costs 160 GB/day before replication and indexes. Thirty days would consume 4.8 TB logical. Separate bounded request receipts from durable relationship state and analytics. Set retention based on the product's privacy requirements. Avoid creating a permanent two-person history merely because the event pipeline makes it convenient.

With 20 profiles per page, 800 million viewed cards require at least 40 million fully consumed pages/day. If ranking evaluates 300 candidates per page, that is 12 billion scoring operations/day. Measure partial page consumption, repeat views and eligibility filtering before provisioning the ranking tier.

## Minutes 10–16 · Put discovery and matching on different paths

```mermaid
flowchart LR
    U[Mobile clients] --> D[Discovery API]
    D --> I[Coarse geographic index]
    D --> R[Eligibility and ranking]
    U --> W[Swipe API]
    W --> P[Pair shard leader]
    P --> S[(Pair state and match outbox)]
    S --> C[Conversation provisioner]
    S --> N[Notification planner]
    S --> V[Per-user match lists]
```

Retrieve candidates from coarse geographic cells, expand neighboring cells where necessary and apply mutual preferences, account eligibility, blocks and recent exposure filters. Rank the survivors, then recheck sensitive exclusions at serving time. Avoid exposing exact coordinates or fine-grained distance changes. Keep candidate indexing asynchronous. A stale recommendation does not authorize a new relationship.

Hash the canonical pair into a virtual shard. A popular profile receives writes across many different pair keys. Partitioning solely by the recipient would concentrate that traffic. The trade-off is that listing all of one person's matches requires a derived per-user index. Recheck active relationship state when opening chat, even if the index still shows an old match.

| Record | Decision it protects |
| --- | --- |
| Pair | Low ID, high ID, generation, both decisions, per-actor versions, block flags, active match ID |
| Request receipt | Pair, actor, request ID, command digest and original outcome |
| Match | Stable match ID, pair, generation, creation time and closure reason. Unique on pair and generation |
| Outbox | Event ID, match ID, transition type and pair revision. Unique on match and transition for this lifecycle |

## Minutes 16–25 · Serialize only the two people involved

The client submits the candidate ID, decision, observed generation, actor's expected decision version and stable request ID. Derive the actor from the authenticated session. Both users can legitimately start at actor version zero. A shared expected pair version would reject one of those independent likes unnecessarily.

In a PostgreSQL implementation, begin a short Read Committed transaction on the authoritative shard. Materialize the pair row before trying to lock it. An empty query result provides no row to lock.

```sql
INSERT INTO pairs (low_id, high_id, generation)
VALUES ($1, $2, 1)
ON CONFLICT (low_id, high_id) DO NOTHING;

SELECT generation, low_likes, high_likes, low_version, high_version,
       low_blocked, high_blocked, active_match_id
FROM pairs
WHERE low_id = $1 AND high_id = $2
FOR UPDATE;
```

The statements run in the same transaction with a primary key on the two IDs and defaults for empty decisions. Under contention, the second statement reads the locked current row. See PostgreSQL's [conflict handling](https://www.postgresql.org/docs/current/sql-insert.html#SQL-ON-CONFLICT) and [row locks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS).

1. Look up the command receipt under the lock. Reject a reused request ID with a different command. For a duplicate return the original command outcome filtered through current disclosure policy.
2. Check generation, block flags and the actor's decision version. Reject stale offline gestures. Independently check any account-level eligibility required for the operation. A cross-shard account suspension needs its own coordination contract.
3. Update the actor's decision and increment that actor's version. If both decisions are positive and the pair is open, insert the match and its creation event, then set the active pointer.
4. Save the command receipt and commit. Only now return a confirmed match. No call to chat or push providers occurs while holding the pair lock.
5. Provision a conversation with a unique match ID. Build both match lists idempotently. A client arriving before chat provisioning finishes sees a pending conversation and can retry opening it with the same match ID.

## Minutes 25–33 · Reproduce both incidents

In the missing-match incident, Asha writes her uncommitted like and reads Dev's older decision. Dev does the symmetric operation. Each transaction commits a like and neither schedules another evaluation. A unique match index sees zero inserts.

In the duplicate incident, two consumers observe both likes after commit. Each creates a different conversation before attempting to insert the match. Even a rejected second insert cannot retract that external side effect. Require a durable match ID before provisioning and enforce uniqueness again at the conversation service.

**Interviewer** — Mumbai and London lose contact. Both users expect an instant answer. Can both regions confirm a match locally?

**Candidate** — I would allow local pending gestures and route decisive writes to one leader per pair. A region that cannot establish authority must wait. If product accepts delayed matches, an alternative is a durable log of directional decisions and an idempotent pair evaluator. That design needs a repair scan for pairs whose evaluation was missed and explicit ordering for blocks and undo. I would choose it only if measured cross-region latency justifies the operational cost.

## Minutes 33–39 · Let a block overtake the notification

Suppose the second like commits at revision 18. A block commits at 19 while the creation event is still queued. Close the match and write the closure event atomically. Consumers retain the latest revision even when closure arrives first. A delayed creation event must never reopen chat or restore a profile to an active list.

Recheck current eligibility before releasing a notification. Use generic lock-screen content because an already accepted push may arrive after the block. The chat service must enforce current permission independently on sends and reads. If the requirement forbids even a concurrent send after the block commits, serialize message admission with the block decision at the pair authority. A cached match list cannot provide that guarantee.

An unmatch increments the generation and clears both decisions. A retry from the prior generation may return a historical receipt internally. It cannot recreate the relationship or reveal a now-hidden profile. A later mutual match receives a distinct conversation identity.

## Minutes 39–45 · Demonstrate safety and progress

Run `python3 matching_lab.py`. The first experiment enumerates interleavings of two independent reciprocal checks and commits. The second tries every ordering of two likes, their retries and a block. The final case replays old commands after unmatch and creates a new match with fresh commands.

The model assumes serialized pair transitions. In staging, start two database sessions against a previously absent pair, synchronize their first inserts and drop the winning response. Verify one committed match, one creation intent and one provisioned conversation after replay. Then deliver closure before creation and verify that chat stays closed.

Monitor reciprocal likes without a match beyond the repair threshold, conflicting request identities, lock wait by shard, match-to-chat latency and stale post-block projections. Avoid logging raw relationship decisions in general-purpose traces.

**Closing recommendation** — Spend coordination on the pair decision. Let ranking and list projections scale independently. Prove both that a duplicate cannot escape and that a valid mutual like cannot disappear.

Further practice · [Idempotency](../03-api-fundamentals/idempotency.md) · [Notification delivery](notifications.md)
