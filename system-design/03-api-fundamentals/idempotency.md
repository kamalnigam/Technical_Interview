# Idempotency when a payment capture succeeds but the reply disappears

[Handbook](../README.md) · [← Webhooks](webhooks.md) · [Rate limiting →](rate-limiting.md) · [Recovery exercise](capture_recovery.py)

**Interviewer** — An order worth $25 is ready to ship. Our payment provider commits the capture. Its response never reaches us, our worker restarts and the customer taps Pay again. How many times can we call the provider? How many times can we charge the customer?

> We might send multiple attempts. The invariant is one full capture for this order. I would persist one merchant operation and its provider reference before any network call. Every retry resolves that operation. If the provider can no longer recognize the reference, I stop automatic capture and reconcile the outcome. A local database transaction cannot establish what happened at a remote processor.

The case assumes one merchant account, one currency and one full capture per order. The [delivery confirmation chapter](README.md) protected a local transition. This time the irreversible business effect occurs across a boundary we cannot roll back.

## 1. Define the effect before choosing a key

[HTTP idempotency](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) concerns the intended effect of repeating the same request. Two successful responses can differ. A first submission may return 202 while a replay returns the completed receipt. A POST requires an explicit application contract before a caller can safely treat it as repeatable.

| Identity | Example | Question it answers |
| --- | --- | --- |
| Request key | merchant A, capture, k7 | Is this a retry of the caller’s original intent? |
| Business key | merchant A, order 42, full capture | Can a second caller create another capture for this order? |
| Provider reference | One generated reference persisted with the intent | Can the processor recognize another attempt after a lost reply? |
| Receipt | Provider’s final transaction identifier | Which external effect did we reconcile? |
| Attempt ID | A new trace ID for each call | How many tries and how much latency did recovery consume? |

**Why not hash the request body?** Two identical orders for the same amount can be legitimate. A caller-supplied key expresses intent. A separately stored comparison of material fields prevents reuse of that key for another purpose. Include operation type, order, merchant account, amount in minor units, currency and relevant authorization reference. Normalize agreed defaults and field order. Exclude request timestamps and trace IDs. Check authorization again on replay before disclosing the old outcome.

**What changes for partial shipments?** A unique order key would reject a legitimate second partial capture. Scope identity to an approved installment or shipment and enforce the aggregate amount against the authorized balance. Two distinct shipment keys can still exceed that balance concurrently. Serialize the balance update or use a conditional database mutation and reserve uncertain amounts until resolved. A refund has its own reference and lifecycle.

## 2. Identify the two commit points

```mermaid
sequenceDiagram
    participant C as Client
    participant M as Merchant ledger
    participant W as Worker
    participant P as Provider
    C->>M: Submit order 42 with key k7
    M->>M: Commit intent and provider reference R
    M-->>C: 202 with operation ID
    W->>M: Read pending intent R
    W->>P: Capture 2500 cents using R
    P->>P: Commit receipt for R
    P--xW: Reply lost
    C->>M: Repeat k7
    M-->>C: Same operation, still pending
    W->>P: Resolve R under provider contract
    P-->>W: Original receipt
    W->>M: Commit captured state and outbox event together
```

**Transaction A — accept.** Atomically claim the scoped request key and the business key. Store the immutable inputs and provider reference. A pending table can supply recoverable work, or an outbox record can schedule dispatch in the same transaction. Return acceptance only after commit. If two clients race, let uniqueness arbitrate. A separate read followed by an unguarded insert leaves a race.

**Remote step — execute or resolve.** Release local locks before the network call. A worker lease schedules work but cannot prevent a paused worker from resuming after its lease expires. Every worker must reuse the same external reference. If supported, query the authoritative provider status or repeat the exact request under the still-valid provider key. Verify account, reference, amount, currency and the meaning of the returned state. An authorization is not a capture.

**Transaction B — finalize.** Apply a conditional transition from unresolved to captured. Persist the receipt and one outbox intent atomically. If a provider webhook races the synchronous response, both should converge on that same operation. If two different receipt IDs claim success for one reference, preserve both pieces of evidence and investigate. Never discard a conflicting receipt merely because the order is already marked paid.

[Webhook delivery](webhooks.md) can repeat the outbox event. A unique local outbox record does not guarantee exactly one network transmission or exactly one downstream shipment.

## 3. Give the client a deterministic answer

| Situation | Response for this proposed contract | Recovery action |
| --- | --- | --- |
| First valid intent committed | 202 with a stable status URL | Track the same operation |
| Same key and inputs, still unresolved | 202 with the same URL | Poll with backoff |
| Same key, completed | 200 with stored outcome | Stop automatic retries |
| Same key, changed amount or order | 409 conflict | Correct input or explicitly initiate a new permitted operation |
| New key, existing full capture intent | 409 with an authorized recovery reference | Resolve the existing intent |
| Failure before any durable admission | Explicit retryable rejection if known | Retry the same key within the deadline |
| Lost response or ambiguous provider error | Unresolved, even when a caller saw an error | Do not mint a new payment reference |

A definitive decline differs from an unknown outcome. Whether the buyer can change payment method after a decline is a separate business rule. For that extension, keep one order-level payment record and version its attempts. Release the right to try again only after the previous attempt is conclusively unable to capture.

### The provider contract determines the recovery window

Suppose the mobile app can retry for seven days, the merchant keeps the request mapping for 30 days and the processor promises duplicate recognition for only 24 hours. At hour 26 the merchant can identify the intent, yet blindly resending its original key may create a new remote effect. Local retention cannot extend the processor’s guarantee.

As a concrete example, [Stripe’s API v1 documentation](https://docs.stripe.com/api/idempotent_requests) describes retaining the initial result after execution starts, including certain errors, and removing keys once they are at least 24 hours old. Treat that as a provider-specific contract. Do not assume a repeated 500 is proof that nothing happened. See also [AWS on late arrivals and caller intent](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).

**Interviewer — The status lookup returned no record. Can we retry with another processor?** Ask whether the lookup is authoritative, whether the first request can still finish and how long reporting can lag. A reference scoped to processor A provides no duplicate protection at B. Hold fulfillment when required, reconcile the original provider ledger and escalate uncertainty rather than automatically switching processors.

## 4. Reproduce two interruptions in separate databases

Run `python3 system-design/03-api-fundamentals/capture_recovery.py` from the repository root. The [exercise](capture_recovery.py) creates independent temporary SQLite files for a fictional merchant and provider. No external calls or payments occur.

| Checkpoint | Provider captures | Merchant captured orders | Merchant outbox rows |
| --- | ---: | ---: | ---: |
| Provider commits, response vanishes | 1 | 0 | 0 |
| Reopen both databases and retry, then interrupt merchant finalization | 1 | 0 | 0 |
| Resolve once more and commit | 1 | 1 | 1 |
| Replay completed operation | 1 | 1 | 1 |

The first failure leaves a real discrepancy between ledgers. The second rolls back only the merchant’s pending changes. The provider retains its receipt. On recovery, the original reference links the two histories. The program relies on SQLite write serialization and a mock provider that remembers references indefinitely. It models neither key expiration nor the real processor’s status API. Its uniqueness exceptions are persistence signals that an HTTP adapter would translate into the contract above.

**Challenge the design.** Submit the same order with a different token. The business constraint must stop it even though the request key is fresh. Submit a different amount with the original token. The input check must reject it before dispatch. Finally, invoke dispatch concurrently from separate connections and verify the receipt identities as well as the row counts.

## 5. Operate the guarantee at scale

Assume 1,200 new operations/s at peak but 120/s sustained. Thirty days at the sustained rate produces 311,040,000 intent records. At an illustrative 600 bytes per record, that is about 186.6 GB before indexes, replicas and outbox history. Retaining full request bodies or responses can dominate storage. Keep the material fields and outcome reference required for recovery, and separate operational replay data from longer-lived accounting evidence.

Avoid deleting unresolved rows when a retention timer fires. Partitioning by date also deserves scrutiny. A uniqueness constraint scoped only to a day may permit a duplicate shortly after midnight. Maintain a stable lookup across the supported retry window and preserve the business invariant beyond it.

**Multi-region challenge.** Two regions with independent unique indexes can each accept the same intent before replication catches up. Assign one write authority per merchant or order, or coordinate the claim using a suitable strongly consistent store. Preserve the mapping during [failover](../01-core-concepts/failover.md). If the replacement writer lacks a recent reference, generating another one can convert data loss into a second capture.

**What belongs on the dashboard?** Track unique accepted intents, dispatch attempts per intent, unresolved amount by age, oldest pending reference relative to provider expiry, mismatched receipts and outbox lag. Reconcile the two ledgers at a common reporting cutoff. A high replay rate can mean successful recovery or a client retry storm. Compare it with unique outcomes and deadline success.

**Closing decision.** I would approve automated retry only while the original reference remains valid, payloads match and the provider can enforce the intended effect. I would separately bound retry traffic. A duplicate that cannot charge twice can still consume database connections and take checkout offline. The [rate-limiting chapter](rate-limiting.md) addresses that second failure.
