# Webhooks when the partner commits but the reply is lost

[Handbook](../README.md) · [← WebSockets](websockets.md) · [Signed inbox exercise](webhook_inbox.py) · [Idempotency →](idempotency.md)

**Interviewer** — Our retailer sends a delivery confirmation to a warehouse partner. The partner stores it, but the network drops the HTTP response. We retry. Two warehouse receipts appear. The partner says we sent the event twice. Who owns the defect?

> Both sides own part of the guarantee. The sender needs a stable event identity across delivery attempts. The receiver needs a durable inbox and a separate business rule preventing two receipts for one delivery. A timeout leaves the sender uncertain. The contract must let it repeat delivery without repeating the business effect.

The [dashboard](websockets.md) can recover its current view from a snapshot. A warehouse may need every committed delivery transition. A webhook is an outbound HTTP callback to a registered recipient. It works without a persistent client connection, but it still needs durable delivery state and a recovery plan for prolonged outages.

## 1. Define the contract before building the dispatcher

| Identity | Example | Lifetime and purpose |
| --- | --- | --- |
| Business object | delivery d42 | Stable across events about the same delivery |
| Event | e7 | One immutable statement that delivery d42 was confirmed |
| Subscription | warehouse-west | Recipient configuration and authorized event scope |
| Delivery attempt | a91, then a92 | New for every HTTP attempt. Used for timing and troubleshooting |
| Delivery version | 44 | Ordering within one delivery when provided by the source |

An attempt ID makes a poor deduplication key because it changes on retry. A delivery ID also makes a poor universal event key because a later correction can be legitimate. Define the **business effect** precisely. This lab allows one confirmation receipt per source and delivery. A retailer supporting partial drops would need a different key, such as delivery and package.

A proposed event envelope includes an event ID, type, schema version, delivery ID, aggregate version, occurrence time and any authorized reference needed by the partner. Keep the event stable across attempts. Separate the timestamp for *when the business fact occurred* from the timestamp for *when this HTTP attempt was signed*. A two-day-old event can legitimately arrive with a fresh signature.

## 2. Draw the two durable boundaries

```mermaid
sequenceDiagram
    participant L as Delivery ledger
    participant D as Dispatcher
    participant I as Partner inbox
    participant W as Partner worker
    L->>L: Commit delivery and outbox event e7
    L->>D: Publish event for warehouse-west
    D->>I: Attempt a91 for e7
    I->>I: Verify and commit inbox row
    I--xD: 204 response lost
    D->>I: Attempt a92 for same e7
    I->>I: Verify and find matching saved body
    I-->>D: 204 accepted
    W->>I: Claim pending e7
    W->>W: Persist receipt and completion together
```

**Sender.** Commit the delivery transition and event intent in one database transaction. Relay the event into independently retryable delivery records keyed by subscription and event. If the relay crashes halfway through fan-out, replaying it should fill missing records and leave existing ones intact. An outage at one partner should not block all recipients.

**Receiver.** Verify the attempt and commit the event to durable storage before returning success. In our agreement, 204 means the receiver owns recovery of the accepted event. It does not mean a warehouse receipt was issued. If the sender needs proof of the final result, define a separate status resource, completion event or reconciliation report.

**Worker.** Create the receipt and mark the inbox row complete in the same local transaction when both live in one database. If issuing a receipt requires a remote ERP call, that database transaction cannot include the remote effect. Use a stable ERP operation reference, record intent, resolve unknown outcomes and reconcile before repeating an ambiguous call. See [the ACID boundary](../04-database-fundamentals/acid.md).

## 3. Verify the message without changing its bytes

The [local exercise](webhook_inbox.py) defines a small teaching protocol. Real integrations must follow their provider’s exact signing rules, including header grammar, byte encoding, key selection and timestamp handling. Compare [GitHub’s signature guidance](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) with [Stripe’s webhook documentation](https://docs.stripe.com/webhooks).

1. Resolve the expected source and secret from trusted endpoint configuration. Use separate credentials per integration and environment. Protect delivery with HTTPS.
2. Bound the request body at ingress. Preserve the exact bytes required by the agreed signing protocol before JSON decoding, transformation or reserialization.
3. For this lab, calculate HMAC-SHA256 over the ASCII attempt timestamp, a period and the raw body. Compare the supplied and expected tags with a constant-time comparison. The lab uses a random in-memory key, a pre-parsed timestamp and binary tags.
4. Reject attempts outside the illustrative five-minute tolerance. Monitor clock accuracy. A valid message can be repeated inside that window, so timestamp checks do not replace durable deduplication.
5. Validate the event type, schema and authorization for the target subscription. Bind the event identity to the signed content. Store the accepted bytes or the protected evidence required by the retention policy.

**Rotation question.** Give the delivery attempt a key identifier that selects from a bounded set of active verification keys for that endpoint. Provision the replacement before the sender changes keys. During overlap, record verification counts by key ID without logging secrets. Retire the predecessor after the negotiated transition. For a delayed retry, sign the original immutable content again under the agreed active key.

**Why does a duplicate body matter?** Under this lab’s byte-stable contract, receiving the same source and event ID with different verified bytes is a conflict. Preserve the original and investigate. If a provider legitimately reserializes an event or adds attempt fields inside the body, negotiate which immutable fields define identity. Do not assume all webhook providers guarantee byte-identical retries.

## 4. Choose retries by outcome

This table is a proposed bilateral policy. Providers differ on automatic redelivery, timeouts and retention. Confirm those details per integration.

| Observed outcome | Sender action | Operational concern |
| --- | --- | --- |
| Agreed 2xx acknowledgment | Mark this subscription’s delivery accepted | Receiver processing can still fail later |
| Timeout or broken connection | Retry the same event with a fresh signed attempt | The receiver may have committed already |
| 429 or transient 5xx | Apply bounded backoff, spread retries and respect applicable retry guidance | A synchronized retry wave can delay recovery |
| Repeated signature rejection | Pause affected delivery and investigate clock, key and body handling | Unchanged rapid retries amplify a configuration problem |
| Unknown event version or conflicting identity | Quarantine with reason and alert the integration owner | Preserve evidence for a corrected replay |
| Retry horizon exhausted | Retain a terminal exception and schedule reconciliation | A dead-letter entry does not prove the business action occurred |

Assume the contract allows automated retry for 24 hours and operator replay through day seven from the original event. Retain inbox identities beyond day seven with a margin for delayed attempts, restore operations and clock differences. Retain the receipt uniqueness rule for the business lifetime. If replay is possible after the deduplication window, use an authoritative receipt lookup or a controlled backfill process.

**Ordering challenge.** Suppose correction version 45 arrives before confirmation 44. A latest-state projection may accept a complete newer snapshot and ignore an older snapshot. A financial or inventory workflow that must process both transitions needs per-delivery sequencing, a gap timeout and a source for missing history. A version jump can be valid if the subscription filters some event types. Define ordering on the delivered stream, not an unspecified internal counter.

## 5. Run the inbox failure exercise

Run `python3 system-design/03-api-fundamentals/webhook_inbox.py`. The program uses a temporary SQLite file and a locally generated demonstration key. It performs no outbound requests. The event schema is intentionally reduced to ID, type and delivery.

| Checkpoint | Durable inbox rows | Receipts | Recovery |
| --- | ---: | ---: | --- |
| Receiver commits e7, sender misses reply | 1 | 0 | Sender cannot infer acceptance |
| Database reopened, sender re-signs e7 after 400 seconds | 1 | 0 | Matching duplicate receives 204 |
| Worker interrupted after receipt insert but before commit | 1 | 0 | Transaction rolls back and event remains pending |
| Worker retries and then runs again | 1 | 1 | Receipt and completion commit together |

**Extend the exercise.** Deliver a second valid event ID for the same delivery. The inbox should contain both facts while the business table has one receipt. Submit different signed content under e7 and expect 409. Replay an old signature beyond the allowed window and expect rejection. These checks test three independent contracts: attempt authenticity, event identity and business uniqueness.

SQLite serializes writers in this model. A production pool also needs fair scheduling, bounded claims, crash recovery, secret management, a policy for unsupported event versions and a way to observe delivery age. The exercise does not simulate live HTTPS, an external ERP or multiple regions.

## 6. Size partner isolation and recovery

Assume a partner normally receives 120 events/s. It is unavailable for 30 minutes. A durable sender accumulates 120 × 1,800 = **216,000 pending deliveries** for that partner. At 2 KiB per payload, that is roughly 422 MiB of raw content before indexes, attempt history, replicas or compression. Storing one event plus references can reduce fan-out storage where the same payload is valid for several recipients.

The partner can process 300 successful deliveries/s after recovery. Live traffic consumes 120/s, leaving 180/s for repair. Draining takes **20 minutes** at that rate. If 300 is instead the limit on HTTP attempts and every ten successful deliveries cost eleven attempts on average, useful throughput falls to about 273/s. The same backlog now needs about 23.6 minutes with live traffic included.

**Interviewer — Why not increase worker count?** If the receiver’s agreed ceiling is 300 attempts/s, more concurrent senders can increase throttling. At 200 ms mean response time, sustaining 300 attempts/s takes about 60 concurrent attempts in steady state. If the mean rises to two seconds, holding that rate would need about 600. Set both an attempt budget and an in-flight ceiling. Give each partner a fair share of capacity, isolate persistent failures and preserve enough workers for fresh deliveries.

## 7. Decide when the incident is over

Monitor outbox age, pending delivery age per subscription, attempt amplification, receiver acceptance, worker completion and unique business receipts. A near-perfect 2xx rate can coexist with a stopped partner worker. Agree on a reconciliation cutoff, compare eligible event IDs against accepted events and compare confirmed deliveries against receipt identities.

**Final challenge** — The partner restored its database to yesterday’s backup after acknowledging today’s events. The sender has no pending deliveries. Reconcile against the source ledger, determine which downstream effects survived independently, and replay missing events under their original identities. Do not reissue physical fulfillment merely because the partner’s local record disappeared. The defensible promise is recoverable delivery with explicit evidence at each boundary.
