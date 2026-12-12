# API design when a customer and an agent edit the same return

[Handbook](../README.md) · [← Rate limiting](rate-limiting.md) · [SQL vs NoSQL →](../04-database-fundamentals/sql-vs-nosql.md) · [Contract exercise](return_contract.py)

**Interviewer** — A buyer changes a return from pickup to drop-off. A support agent has the older screen open and saves pickup again. Meanwhile, a second device submits another return for the same order line. Design the API so neither user silently loses work and the retailer never approves more units than it sold.

> I would separate the editable draft from the decision to reserve returnable units. A version precondition protects a single draft against stale edits. An operation key makes submission recoverable after a lost reply. The order-line balance protects the business across different drafts. Each mechanism answers a different question, and all three are needed.

The retailer sold three units of one product. Several partial returns are allowed. Drafts consume no entitlement. Submission reserves units, while inspection and refund occur later. These are explicit business choices for this case. Changing when the retailer promises a refund changes the transaction boundary.

## 1. Name the promises before the endpoints

| Caller | What the caller needs to know | Required evidence |
| --- | --- | --- |
| Customer | Did my preferred handoff method change? | Current draft representation and validator |
| Support agent | Am I editing the version I reviewed? | Version precondition evaluated at the write |
| Warehouse | Which units may we accept? | An approved allocation against the order line |
| Finance | May we issue a refund, and has it happened already? | Inspection outcome and independently recoverable refund reference |

One field called status cannot explain all four decisions. A submitted return may have an active pickup, an incomplete inspection and no refund. Model parallel lifecycles separately. Use a concise customer-facing summary, with a link to the authoritative operation when a decision is pending.

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted: Reserve eligible units
    Draft --> Cancelled: Discard draft
    Submitted --> Cancelled: Cancel before intake and release units
    Submitted --> Received: Warehouse intake
    Received --> Inspected: Record inspection result
    Inspected --> Closed: Resolve customer outcome
```

If cancellation and warehouse intake race, only one transition out of Submitted can win. Require an expected state in the mutation and release quantities only inside the winning cancellation transaction. A second cancellation must not return stock twice. If intake wins, route the customer to an exception process instead of overwriting the warehouse record.

## 2. Select the resource and operation boundaries

| Operation | Proposed interface | Observable contract |
| --- | --- | --- |
| Create draft | POST /v1/returns | 201 with Location and initial representation. Recover a lost reply by request key |
| Read draft | GET /v1/returns/r3 | 200 with current state and a strong ETag |
| Change method | PATCH /v1/returns/r3 | Require the reviewed version. Return the resulting representation and ETag |
| Submit | POST /v1/returns/r3/submissions | Validate the reviewed draft version and remaining entitlement. Return 201 for a committed submission |
| List | GET /v1/returns?state=draft&limit=20 | Stable ordering and a continuation cursor |
| Cancel | POST /v1/returns/r3/cancellations | Record a reason and the winning transition. Retain the return history |

**Why a submission resource?** Submission can reserve inventory rights, start a pickup workflow and produce an externally visible reference. It needs its own audit trail and replay semantics. Exposing an unrestricted PATCH of the lifecycle state would let callers request a transition without supplying its prerequisites. A smaller application could model submission as a command instead if it preserves those same checks.

The submission request carries the expected draft version in its body because the POST targets the submissions collection. An If-Match on that collection does not automatically validate the parent draft. Define which resource a precondition protects.

## 3. Reconstruct the lost update

Both clients read the same authorized representation. The snippets omit transport details.

```http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "v1"
Cache-Control: no-store

{"id":"r3","created":20,"method":"pickup","state":"draft","version":1}
```

The customer changes only the method.

```http
PATCH /v1/returns/r3 HTTP/1.1
Host: api.shop.example
If-Match: "v1"
Content-Type: application/merge-patch+json

{"method":"dropoff"}
```

The update succeeds with ETag `"v2"`. The agent submits `{"method":"pickup"}` with the old tag. Reply with **412 Precondition Failed**. The agent must fetch the current state, review the customer’s choice and decide whether a deliberate override is appropriate. Automatically resending the old form with the latest ETag recreates the lost update.

Use [strong comparison for If-Match](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1). The lab assumes a single deterministic representation whose version changes whenever its bytes change. In production, include representation variants in validator design. A row version alone is insufficient if unrelated computed fields, localization or encoding can change the returned representation independently.

A production write can express the version check as one conditional mutation. The application maps the opaque validator to a trusted expected revision and validates the requested method before issuing SQL.

```sql
UPDATE returns
SET handoff_method = $1, revision = revision + 1
WHERE tenant_id = $2 AND return_id = $3
  AND state = 'draft' AND revision = $4
RETURNING return_id, handoff_method, revision;
```

A zero-row result can mean a stale revision, invalid lifecycle or an inaccessible resource. Resolve the reason within the caller’s authorized view. Avoid exposing another tenant’s data. This statement advances the revision even for an identical method. The lab preserves the version for a no-op. Choose a consistent policy if callers depend on that distinction.

[JSON Merge Patch](https://www.rfc-editor.org/rfc/rfc7396.html) gives null a removal meaning. If method is required, reject attempts to remove it. Arrays are replaced as a unit. For edits to a single line in a long basket, consider an addressable line resource. [PATCH semantics](https://www.rfc-editor.org/rfc/rfc5789.html#section-2) require atomic application of the patch.

### Which error tells the caller what to do?

| Condition | Status in this design | Caller behavior |
| --- | --- | --- |
| Missing required validator | 428 | Read the current resource and supply a precondition |
| Stale validator on an editable draft | 412 | Reconcile competing edits |
| Current version but the return has already been received | 409 | Stop trying to change the pickup method |
| Valid JSON with an unsupported method | 422 | Correct the field |
| Caller cannot access this resource | 404 under our non-disclosure policy | Do not infer global absence |
| Submission result lost after dispatch | Unknown to the client | Resolve using the original key |

Use stable machine-readable problem types with [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html). A missing precondition and a stale one are different recovery paths. [RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html#section-3) defines 428.

**Interviewer — The first PATCH succeeded but its response disappeared. Does 412 on retry mean my edit failed?** No. The old tag is stale even if this caller made the successful change. Read the latest representation. If the exact actor and outcome matter, resolve the operation using its request record. A matching state alone cannot establish who changed it.

## 4. Design pagination under concurrent inserts

Support sorts drafts by creation time descending, then immutable return ID descending. The tie-breaker matters when two drafts share a timestamp. At the first read the order is r4, r3, r2, r1. The client receives r4 and r3. A new draft r5 arrives before the next page.

| Second request | Result | Why |
| --- | --- | --- |
| Offset 2, limit 2 | r3, r2 | The new first row shifted the offset |
| Continue after the tuple for r3 | r2, r1 | The old boundary remains meaningful despite the insertion |
| Continue only after the timestamp of r3 | r1 | r2 shares the timestamp of r3 and disappears |

```sql
SELECT return_id, created_at, state
FROM returns
WHERE tenant_id = $1 AND state = $2
  AND (created_at, return_id) < ($3, $4)
ORDER BY created_at DESC, return_id DESC
LIMIT $5;
```

Use non-null, stable sort fields with the same comparison rules in the query and index. Fetch one extra row to determine whether more data exists. Bind an opaque continuation token to the principal’s permitted scope, filters, sort version, last emitted tuple and expiry. Recheck authorization on every page. The token is not permission to read a tenant. See [AIP-158 on pagination](https://google.aip.dev/158).

Keyset navigation does not freeze membership. A draft can be submitted and disappear from the filter while support is scrolling. For a legally or operationally significant export, create an asynchronous snapshot with a recorded cutoff, or use a versioned history that can reconstruct membership at the cutoff. A creation-time upper bound alone does not preserve later edits or deletions.

## 5. Run and challenge the contract

Run `python3 system-design/03-api-fundamentals/return_contract.py` from the repository root. The [offline model](return_contract.py) returns 200 for the buyer, 412 for the stale agent, and shows the repeated offset row beside the cursor result. It stores cursors for 900 simulated seconds and rejects a changed tenant or filter. It models sequential requests in memory. It does not implement an HTTP server, authentication or a concurrent database write.

**What would you test before shipping?** Run two writers against the same production-like row revision. Require one change and one conflict. Lose the response after the winning write. Verify that reopening the mobile app preserves the user’s intent. Change tenant access between pages and expire a cursor mid-session. Document whether clients restart the list or request an export.

## 6. Evolve the API without trapping older clients

Suppose the next release adds locker delivery. Adding a new response enum can break a generated client with an exhaustive switch. A second risk is an old client reading an unknown value and writing a default pickup method back. Test the oldest supported client against the proposed response. Keep partial updates narrow, preserve fields that clients never edited and avoid enabling locker selection for clients unable to display or retain it.

Track stale-write conflicts by application version, invalid cursor rates, repeated submissions and time to a definitive result. A sudden increase in 412 after a frontend release may indicate forms posting stale representations. Do not remove preconditions to improve the success graph. Review [API compatibility guidance](https://google.aip.dev/180) and retire older representations only after measuring consumer migration.

**Final challenge** — Two independent drafts each request two of the same three purchased units. Both ETags are current. Both operation keys are valid. The database still has to reject one allocation. [Compare SQL and NoSQL designs for that invariant](../04-database-fundamentals/sql-vs-nosql.md).
