# API fundamentals through a delivery confirmation contract

[Handbook](../README.md) · [← Checksums and data integrity](../02-networking-fundamentals/checksums.md) · [SQLite contract exercise](confirmations.py) · [API gateway →](api-gateway.md) · [REST vs GraphQL](rest-graphql.md) · [WebSockets](websockets.md) · [Webhooks](webhooks.md) · [Idempotency](idempotency.md) · [Rate limiting](rate-limiting.md) · [API design](api-design.md)

**Interviewer** — A courier uploads a photo and taps “Delivered.” Verification can take minutes. The phone loses the response, retries twice and then switches networks. What should the API promise, and how will support determine what happened?

> I would acknowledge a durable submission separately from a confirmed delivery. The courier needs a stable way to recover the same operation after a lost response. The business needs a second guarantee that two different submissions cannot confirm one delivery twice. I would put both rules in the public contract, then enforce them independently in the write path.

This is an original design for the [proof-of-delivery case](../02-networking-fundamentals/checksums.md). Assume one final delivery per shipment. Split drops, corrections and reversals would require distinct operations and their own authorization rules.

## 1. Define the API before choosing its transport

An API is the agreement a provider offers a consumer about operations, inputs, observable results and behavior over time. A method signature or JSON shape describes only part of that agreement. A mobile release may remain installed for months, so a change in retry behavior or the meaning of success can break clients even when every field still parses.

| Participant | Decision it owns | Contract it needs |
| --- | --- | --- |
| Courier app | When to stop retrying and what to display | Stable operation identity, status vocabulary and retry instructions |
| Delivery service | Whether a shipment can transition to delivered | Tenant, courier assignment, current shipment state and uniqueness |
| Verification worker | Whether the exact photo version passes integrity checks | Pinned version, expected evidence and a repeatable outcome |
| Support console | How to explain an unresolved submission | Authorized lookup, timestamps, reason code and next action |
| Downstream consumer | Whether to start invoicing or notifications | A committed delivery event with a stable event identity |

**Why an HTTP operation resource?** A synchronous RPC is simple if work finishes inside the caller’s deadline. A durable operation with a queryable status survives mobile disconnections and absorbs variable verification times. Events let internal consumers react independently, but a disconnected phone still needs a way to recover the result. The public HTTP contract and internal event contract can coexist without exposing the queue implementation.

## 2. Walk the wire contract

The app generates an opaque request key, saves it with the delivery and proof version locally, and reuses it until the outcome is known. The header below is an application convention. Our key scope is the authenticated tenant and the confirmation operation type. The server independently checks the caller’s authority over the referenced delivery and proof before returning any existing result.

```http
POST /v1/deliveries/d42/confirmation-requests HTTP/1.1
Host: api.shop.example
Content-Type: application/json
Idempotency-Key: k7

{"proofVersion":"photo-v3"}
```

The examples omit authentication and message framing for readability. Production keys should be high-entropy, not short illustrative labels. The server derives the tenant from verified identity. It validates ownership of the pinned upload version rather than trusting a client-supplied storage location.

```http
HTTP/1.1 202 Accepted
Location: /v1/operations/op-17
Content-Type: application/json
Cache-Control: no-store

{"id":"op-17","deliveryId":"d42","state":"pending","pollAfterSeconds":5}
```

For **this API**, returning 202 means the pending operation is committed and recoverable. HTTP alone does not require a particular persistence implementation. A lost response after that commit is recoverable by submitting the same key and inputs. If durable acceptance fails, do not manufacture a pending operation ID. [RFC 9110 on 202](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.3) distinguishes acceptance from eventual completion.

The client follows the returned status URL. An authorized GET returns 200 for an existing operation, including one that was rejected by the business.

```http
GET /v1/operations/op-17 HTTP/1.1
Host: api.shop.example
Accept: application/json
```

```json
{
  "id": "op-17",
  "deliveryId": "d42",
  "state": "confirmed",
  "confirmationId": "c-81"
}
```

A 200 on this GET means the status query succeeded. The app checks the state before it displays “Delivered.” A rejected outcome includes a stable reason such as `proof_mismatch` and an allowed next action. A transient storage outage keeps work pending and triggers operational escalation.

## 3. Specify the state machine and invariants

```mermaid
stateDiagram-v2
    [*] --> Pending: Submission committed
    Pending --> Pending: Transient failure or same-key replay
    Pending --> Confirmed: Verified proof and valid delivery transition
    Pending --> Rejected: Definitive failure or competing winner
    Confirmed --> [*]
    Rejected --> [*]
```

Three identities solve different problems.

- **Request key** identifies a caller’s intent across transport attempts. The same key with different material input is a conflict.
- **Operation ID** identifies the server’s durable record of progress. A caller who never received it can recover it using the original request key.
- **Delivery ID** identifies the business object. Two phones can create different request keys for the same delivery. The delivery invariant must survive both.

| Situation | Contract in this example | Client action |
| --- | --- | --- |
| New authorized submission | 202 with a pending operation | Save the status URL |
| Same key, same input, still pending | 202 with the same operation ID | Resume polling |
| Same key, same input, already terminal | 200 with the recorded outcome | Display that outcome |
| Same key, changed delivery or proof | 409 with a machine-readable conflict | Recover original input or begin a deliberate new intent |
| Two keys compete for one delivery | Both can become pending. Only one can confirm | Read each operation’s final disposition |
| No response or gateway timeout | Outcome unknown | Retry the original intent within its retry horizon |
| Status lookup outside authorized scope | 404 under the chosen non-disclosure policy | Do not infer that a new submission is safe |

**Why permit two pending operations?** Verification is expensive and may reject the first photo. Allowing pending submissions keeps the model simple but can waste work. A stricter workflow could enforce a single active submission per delivery and expose a replacement command. That changes what happens when a courier corrects a photo. Decide whether the first valid submission or the latest authorized revision should win. Here the first valid transaction to commit wins.

### Define errors that clients can act on

```http
HTTP/1.1 409 Conflict
Content-Type: application/problem+json
Cache-Control: no-store

{
  "type": "https://api.shop.example/problems/key-conflict",
  "title": "Request key already used for different input",
  "status": 409,
  "code": "key_conflict"
}
```

The example follows [RFC 9457 Problem Details](https://www.rfc-editor.org/rfc/rfc9457.html). Use a stable problem type for program logic. Keep human messages localizable. Do not expose another caller’s identifiers, internal exception traces or private photo URLs. A definitive business rejection after acceptance is a terminal operation state. A malformed request rejected before acceptance is an HTTP error.

## 4. Explain the transaction boundaries

**Submission transaction.** Authorize the request, validate the referenced resource, claim the scoped request key and persist a pending operation. Compare material fields on a replay. Comparing raw JSON bytes would treat a change in whitespace as a different order. Normalize only according to explicit contract rules. A changed proof version is meaningful even when its size is identical.

**Verification outside the transaction.** A worker reads the immutable proof, checks the [integrity evidence](../02-networking-fundamentals/checksums.md) and associates the outcome with the exact version. Do not keep a delivery row locked while reading a large object. The worker needs a recoverable work source. A pending table can serve this purpose if claiming, worker expiry and retries are coordinated.

**Completion transaction.** Recheck the shipment state and that the verification result still belongs to this operation. Claim the unique confirmation for the tenant and delivery, transition the shipment, finalize the operation and persist an outbox event together. If two workers race, a database constraint decides the winner. A repeated completion returns the stored terminal state. Downstream consumers still need their own deduplication because the publisher can retry.

**Interviewer — What happens when the app comes back after a week?** Specify a retry horizon that covers supported offline use and retain request mappings throughout it. For example, a seven-day offline promise needs at least seven days of recoverable mappings plus the agreed retry margin. Retain the business uniqueness rule independently. Beyond that horizon, resolve the delivery through an authorized lookup before accepting another command. A short-lived cache of request keys cannot enforce a permanent delivery invariant.

## 5. Run the contract exercise

Run `python3 system-design/03-api-fundamentals/confirmations.py` from the repository root. The [Python example](confirmations.py) creates a temporary SQLite file, closes the connection after acceptance, reopens it and repeats the request. The directory is removed when the program exits.

| Step | Expected result |
| --- | --- |
| Submit k7 for d42 with photo-v3 | 202, operation 1, pending |
| Lose the reply and reopen the database | Same submission recovers operation 1 |
| Submit k7 with photo-v4 | 409, original operation unchanged |
| Complete operation 1 twice | Both calls report confirmed. One confirmation row exists |
| Replay k7 after completion | 200, operation 1, confirmed |
| Submit k8 for the same delivery and complete it | Second operation rejected. Confirmation count remains one |
| Query operation 1 from another tenant | 404 |

The exercise implements the persistence rules with SQLite write serialization. The boolean verifier input represents a definitive result for the stored proof version. The model omits HTTP serving, authentication, real storage, an event publisher and production concurrency control. Closing and reopening demonstrates persistence across connections. It does not test regional durability or crash recovery.

## 6. Estimate the operational cost of the contract

Suppose 120,000 proofs arrive per hour and average completion time is 90 seconds. At steady state that gives about 3,000 pending operations. Polling each every five seconds produces roughly 600 status queries/s, compared with 33 submissions/s. If a sustained backlog stretches average residence to ten minutes at the same stable arrival and completion rates, about 20,000 requests remain pending and polling approaches 4,000 queries/s.

Use server-guided intervals, jitter and a bounded backoff. Keep status reads independent of the expensive verification operation. Distinguish the time to durable acceptance, time to a terminal decision and time until the courier observes that decision. A fast 202 can coexist with a broken verification pipeline. Monitor oldest pending age, duplicate attempts, conflicting keys, unexpected state transitions and confirmation-to-event reconciliation.

**What happens if a delayed replica reports pending after the app saw confirmed?** Terminal states must not regress. Return a monotonic operation version, preserve the terminal result on the device and route a read requiring a newer version to an eligible source. Be explicit about what the status endpoint can guarantee during failover.

## 7. Prepare the architecture review

Document payloads, headers, errors and examples in an [OpenAPI description](https://spec.openapis.org/oas/v3.1.1.html). Pair it with behavioral contract tests. An interface schema can validate the shape of a status response without detecting that a replay created another delivery.

Before adding a new terminal state, test the oldest supported app. An apparently additive enum value can break exhaustive switches or leave clients polling forever. Prefer a stable top-level state with a documented reason when semantics permit. Use a compatible migration or new contract version when the meaning changes. Keep old and new request handlers on the same business uniqueness boundary.

**Final interview challenge** — Product wants the success banner immediately after photo upload. I would show “Submitted, verification pending” once the operation is durable. Only a confirmed state earns “Delivered.” The distinction determines when a courier can stop retrying, when support can resolve an exception and when invoicing may begin.
