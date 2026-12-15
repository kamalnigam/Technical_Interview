# Design notifications when the provider accepts a send and the reply disappears

[Handbook](../README.md) · [← Instagram-style photos](instagram-photos.md) · [Problem index](README.md) · [Delivery exercise](notification_lab.py) · [Job scheduler →](job-scheduler.md)

**Interviewer** — We emailed a customer that their order shipped. Our worker timed out, another worker retried through a second provider and the customer got two emails. The queue contains exactly one event. Where did duplication enter?

**Candidate** — The first provider may have accepted the send before our worker lost the acknowledgment. The second provider has no record of that decision. I would trace one business event through recipient selection, channel delivery and provider attempts. Before promising a retry policy, I need to know which messages are worse to miss and which are worse to send twice.

## Minutes 0–5 · Specify the unit of delivery

Design a service for push, email, SMS and an in-app inbox. Assume transactional updates, time-sensitive reminders and promotional campaigns. The producer supplies a stable business event ID, recipient account, notification type, template data and relevance deadline. The notification service owns preferences, rendering, scheduling, dispatch and evidence collection.

| Product requirement | Identity and completion criterion |
| --- | --- |
| One order update in the inbox | Unique recipient, order event and notification type. Complete at durable insertion. |
| Email and push both requested | Two separate delivery obligations. One successful channel cannot close the other. |
| Reach the user through one channel | One shared delivery plan with explicitly ordered alternatives and a fallback deadline. |
| Promote a sale before it ends | Recheck preferences and campaign expiry at dispatch. Suppress late work. |

Ask what the dashboard calls delivered. The service can prove it stored an intent. A provider can confirm it accepted a request. A later channel-specific report may indicate delivery. A person opening the app is a separate observation. For a concrete example, [Twilio's outbound status lifecycle](https://www.twilio.com/docs/messaging/guides/track-outbound-message-status) distinguishes several stages.

## Minutes 5–10 · Size the busiest queue and the recovery queue

Assume 60 million business notifications/day and 1.5 channel deliveries each. That averages about 1,042 deliveries/s. At a twelvefold peak, plan for 12,500/s before retries. Suppose 40% of peak traffic is email. A ten-minute email outage at 5,000/s creates three million queued deliveries.

After recovery the provider permits 8,000 submissions/s. With continuing arrivals at 5,000/s, the queue drains in about 1,000 seconds, or 16 minutes 40 seconds. If 10% of submission capacity goes to retries, fresh and queued work share 7,200/s. The backlog then takes roughly 23 minutes to drain. Recompute after dropping expired campaigns.

Now separate ambiguous outcomes. If 2% of 5,000 email calls/s lose their replies, 100 new unknowns/s reach reconciliation. A status interface allowing 60 inquiries/s cannot keep up even if every inquiry resolves a case. Reserve capacity for callbacks, batch inquiries or reduce submissions before unknowns grow indefinitely.

## Minutes 10–16 · Draw the durable boundaries

```mermaid
flowchart LR
    B[Business transaction and outbox] --> I[Intent inbox]
    I --> P[Policy and channel planner]
    P --> D[(Delivery ledger and outbox)]
    D --> Q[Priority queues]
    Q --> W[Channel workers]
    W --> V[Providers]
    V --> C[Callback inbox]
    C --> D
    R[Reconciliation workers] --> V
    R --> D
    D --> S[Status and support views]
```

Partition intent creation by tenant and recipient. Keep a unique business key in durable storage even if the message broker redelivers months later within the supported replay horizon. Queue messages carry references. A worker rereads the authoritative delivery row so stale queue entries cannot override newer policy or completed work.

| Record | Critical fields |
| --- | --- |
| Intent | Tenant, event ID, recipient, kind, digest, relevance deadline |
| Delivery | Intent ID, channel, target incarnation, template revision, locale, policy revision, state and row version |
| Provider operation | Delivery ID, provider account, stable operation key, immutable request digest, first submission time, retry deadline |
| Attempt | Operation ID, attempt number, worker generation, start time, response and provider message ID if available |
| Evidence | Provider account, callback ID, external reference, observed status, provider time and receipt time |

A provider operation may have multiple network attempts. A new provider is a new operation with a different deduplication domain. For push, decide whether the obligation is per account or per registered device before deriving delivery IDs.

## Minutes 16–25 · Follow an order update

1. The order service commits its shipping transition and outbox entry together. On ingestion, create the intent once. Return the existing reference for the same payload. Treat conflicting content under the same business identity as a producer error.
2. Resolve channel preferences, quiet hours, destination and verified ownership. Store the selected template version and a protected rendering snapshot. A retry should not pick up tomorrow's wording or send sensitive content to a newly assigned address.
3. Persist delivery rows and their queue work in one transaction. Reserve separate provider quotas for transactional and bulk traffic. Enforce tenant fairness within each class. Schedule delayed work using an absolute due time derived from the user's time zone and the product's quiet-hour rules.
4. Claim a due delivery with a conditional version update. Recheck permission, destination incarnation and expiry. Persist the stable provider key and attempt before making the network call. If the process stops here, the successor may be unable to distinguish a crash before submission from one after submission.
5. Record a successful provider response as accepted. Persist verified callbacks before acknowledging them. If a callback arrives first, match the client-supplied operation reference where supported. Otherwise retain unmatched evidence for later correlation through the provider message ID.
6. Apply a channel-specific transition table. A late accepted response cannot erase a delivered report. A contradictory terminal report goes to reconciliation. Keep attempt history so support can explain a duplicate after a later success.

## Minutes 25–33 · Lose the acknowledgment

At second zero worker A submits operation K. At second one the provider accepts it. At second three the connection closes without a response. At second ten worker B acquires the expired lease. Worker B sees exactly the same durable journal it would see if the original request had never reached the provider.

| Provider contract | Safe next step | Remaining risk |
| --- | --- | --- |
| Replay protection for the same account, key and payload | Retry the same operation within its documented retention window if still permitted | Provider acceptance alone cannot prove downstream delivery |
| Lookup by our stable reference | Query and reconcile before deciding whether to resend | An eventually consistent missing record may be inconclusive |
| Lookup only by provider-generated ID lost with the response | Wait for correlated evidence or a provider report | The operation may remain unknown |
| No useful deduplication or inquiry | Apply the notification class's explicit loss-versus-duplicate policy | No algorithm can guarantee both outcomes across this boundary |

For example, [Resend documents a 24-hour idempotency window](https://resend.com/docs/dashboard/emails/idempotency-keys). Store a conservative retry cutoff from the first possible submission and account for transport delay. Reusing a key after the provider forgets it may create another email. [HTTP retry semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) explain why a transport failure alone is insufficient evidence for repeating a side effect.

**Interviewer** — Our database rejects the stale worker's update. Why did the customer still receive two emails?

**Candidate** — The database fence controls our rows. It cannot retract a provider call already in flight. Two workers can both pass through the external boundary. Use the same provider operation key across those attempts, and preserve late response evidence even when the old worker can no longer change delivery state directly.

## Minutes 33–39 · Change the fallback policy

For a promotional email, suppress ambiguous retries when reliable evidence is unavailable. Record unknown separately from confirmed failure. If the customer unsubscribes while the first attempt is unresolved, allow status inquiries and block further sends. A same-key replay can still produce a first send if the initial request never arrived.

For a time-critical service interruption, the product owner may approve SMS fallback after a short wait despite possible duplicate contact. Use a conditional transition on the shared plan to authorize one fallback. Recheck the primary outcome just before dispatch. A confirmation racing an external call can still arrive too late. Measure duplicate contacts across channels and disclose this trade-off in the service objective.

During provider recovery, admit work by remaining relevance and priority. Expire stale promotions, collapse superseded updates where product semantics permit it, and spread retries with jitter. Preserve unknown operations separately from unsent work so a bulk queue replay cannot accidentally resubmit them.

## Minutes 39–45 · Demonstrate what can be guaranteed

Run `python3 notification_lab.py`. It compares two indistinguishable histories with four recovery policies. Examine the difference between repeating a key at the original provider, repeating it after retention expires and sending it elsewhere. The model counts provider acceptances. It does not simulate carrier behavior or inbox placement.

In staging, interrupt the provider response after acceptance, pause the original worker beyond its lease and deliver callbacks before and after recovery. Include a preference withdrawal during the outage. Verify the provider's recorded operations alongside local state. A single completed database row can hide two external submissions.

Track time from business event to first submission, acceptance rate, confirmed delivery where supported, duplicate contacts, oldest unknown, suppression reasons and expired backlog by message class. Keep addresses and rendered content out of metric labels.

**Closing recommendation** — Guarantee one durable intent internally. Make each external retry conditional on provider capabilities, customer permission and message relevance. Give the product owner a clear choice when the available evidence cannot eliminate both missed and duplicate contact.

Further practice · [Webhook processing](../03-api-fundamentals/webhooks.md) · [Queue delivery](../06-asynchronous-communication/queues.md)
