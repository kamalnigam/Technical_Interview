# Push vs pull architecture when a merchant falls behind

[Handbook](../README.md) · [← Cache policies](cache-policies.md) · [Delivery exercise](delivery_lab.py) · [REST vs RPC →](rest-rpc.md)

**Interviewer** — A merchant can commit 100 refund changes per second. We generate 600/s during a sale. The merchant wants immediate webhooks, finance wants every movement and operations wants to stop retry storms. Would switching to pull solve the backlog?

> The merchant’s commit rate sets the lower bound on recovery. Pull lets the merchant ask for work when it has room. Push can achieve the same pacing if the receiver advertises capacity. I would separate the notification that work exists from the durable feed that proves every movement was processed. Then I would price the cost of keeping that feed recoverable through an outage.

## 1. Identify who controls each step

Push and pull describe who initiates delivery at a particular boundary. A producer can push a fact to a broker, a dispatcher can pull it from a subscription and the dispatcher can push a webhook to a merchant. Draw each edge separately. The [Google Pub/Sub subscription overview](https://cloud.google.com/pubsub/docs/subscriber) gives a concrete example of selecting delivery behavior per subscription.

| Question | Push delivery | Pull delivery |
| --- | --- | --- |
| Who starts the transfer? | Sender invokes a registered destination | Consumer requests the next records |
| How is capacity communicated? | Admission responses, negotiated limits or explicit credits | Page size, outstanding requests and polling schedule |
| Where can work wait? | Sender outbox, broker or receiver inbox | Retained feed, broker or local processing queue |
| Who notices silence? | Sender sees failed deliveries but may receive a misleading acknowledgment | Consumer can poll a high-water mark and compare progress |
| How does a replacement resume? | Sender retries unconfirmed records or receiver requests replay | Consumer restores its committed cursor |

**Is long polling push or pull?** The client initiates a request and controls when another request is issued. The server controls when the pending response completes. That combination gives low idle traffic and timely notification while keeping admission at the client. A persistent socket can also carry either pushed messages or explicit requests for more work. See [transport selection](transports.md).

## 2. Calculate what a delivery change can fix

For the first 60 seconds, the source emits 600 movements/s. It then drops to 50/s. The merchant can process 100/s except during seconds 21 through 30 inclusive, when it processes nothing. Assume every accepted record is durably applied. We start with an empty queue.

| Period | New movements | Applied | Pending at end |
| --- | ---: | ---: | ---: |
| Seconds 1–20 | 12,000 | 2,000 | 10,000 |
| Seconds 21–30 | 6,000 | 0 | 16,000 |
| Seconds 31–60 | 18,000 | 3,000 | 31,000 |
| Following 620 seconds | 31,000 | 62,000 | 0 |

After the sale, the net drain is 100 − 50 = 50/s. Clearing 31,000 outstanding changes takes 620 seconds. A product requirement to clear them in five minutes would require at least 50 + 31,000 / 300 ≈ 153.33 useful completions/s, or 154 whole records/s. Changing the initiator cannot supply those extra database commits.

**Is every customer waiting 620 seconds?** At the end of the burst, a newly accepted movement has about 31,000 records ahead under FIFO. At 100 completions/s it waits about 310 seconds to begin processing. Later arrivals extend the time needed to empty the system. Monitor the age of the oldest unapplied movement and completion time by acceptance cohort alongside backlog depth.

## 3. Reproduce overload and compare fairly

Run `python3 system-design/09-system-design-trade-offs/delivery_lab.py`. The [simulation](delivery_lab.py) checks that accepted plus outstanding records equals cumulative input every second. It stops after the burst when the queue first empties.

| Policy | Record attempts | Data requests | Unique records applied | Seconds to clear after burst |
| --- | ---: | ---: | ---: | ---: |
| Retry every pending record individually every second | 10,612,000 | 10,612,000 | 67,000 | 620 |
| Push one batch up to advertised capacity | 67,000 | 670 | 67,000 | 620 |
| Pull one page when ready | 67,000 | 670 | 67,000 | 620 |

The first row is a deliberately bad policy. It assumes excess attempts are rejected at zero processing cost. Real overload can consume the very capacity needed to recover. Its 158-fold amplification in attempted records comes from indiscriminate retries. The additional request-count difference comes from batching. Attributing it all to push would mislead the review.

The last two rows assume perfect knowledge of available capacity, batches of 100, no delivery loss and no cost for communicating credits. A credit is permission to send a bounded amount of work. A production protocol must expire stale grants, prevent duplicate grants from creating extra capacity and bound both bytes and records in flight. A pull client opening 100 concurrent requests for 100 records each can still overload itself.

## 4. Combine fast notification with recoverable pull

```mermaid
sequenceDiagram
    participant S as Refund feed
    participant M as Merchant
    participant D as Merchant store
    S-->>M: Hint through position 6
    M->>S: Read after committed position 3
    S-->>M: Movements 4 through 6
    M->>D: Commit effects and cursor 6 together
    S-->>M: Delayed hint through position 3
    M->>M: Ignore obsolete hint
    M->>S: Scheduled reconciliation after 6
    S-->>M: Movements 7 and 8
```

Keep a durable merchant-scoped feed with a defined retention window. A notification carries a high-water mark or tells the merchant to check for changes. Coalesce several notifications while a fetch is active. The merchant retrieves pages after its own committed position, applies movements idempotently and advances progress only after durable processing.

**What if the final notification disappears?** A later notification can expose earlier missed work, but the last change of the day may have no successor. Schedule reconciliation even when the channel is quiet. With a 60-second interval and 20 seconds of processing, a lost hint leaves roughly ten seconds of margin against a 90-second target before queueing. Under the burst above, processing capacity already violates that target. Separate time to notification from time to application.

The second part of the exercise uses consecutive positions 1–8, repeats one page, delivers a stale hint and omits the final hint. Scheduled reconciliation finds positions 7 and 8. Real cursors may be opaque or partition-specific. Never use a hint to skip unread records. When a cursor expires, fetch a consistent baseline and a matching resume point. A current balance alone cannot reconstruct omitted financial movements.

## 5. Plan for an uneven fleet

Suppose 40,000 idle merchants poll every ten seconds. Staggering requests gives about 4,000 checks/s on average. Synchronized clients can still produce 40,000 requests together. A cheap conditional response saves response bytes while authentication, routing and cursor checks remain. Prefer adaptive polling or coalesced hints when most partners are idle.

A different workload has one popular catalog change affecting 40,000 merchants. Push fan-out creates 40,000 delivery obligations even if only a few merchants open the catalog. A shared versioned object and pull on demand can be cheaper. A refund ledger has a different obligation because every subscribed accounting system needs its own movements.

For slow partners, isolate pending bytes and concurrency by tenant. Apply fairness across destinations. A durable webhook acknowledgment can mean that the merchant has accepted custody in an inbox while its accounting view is hours behind. Expose separate received and applied positions where business reconciliation requires them. The [webhook exercise](../03-api-fundamentals/webhooks.md) covers a receiver commit followed by a lost reply.

## 6. Make the decision reversible

Start the largest merchant on a resumable feed with explicit page limits and pushed wake-ups. Offer direct batched delivery to partners with a tested durable inbox. Preserve one source of movement identity so changing delivery mode does not create a second economic effect.

During migration, run the new reader in comparison mode with external effects disabled. Compare movement IDs and totals by currency at a common cutoff. Transfer processing authority at a known position and retain enough history to reverse the handoff. Test a lost last hint, a duplicate page, a partner outage and a single tenant exhausting its quota.

**Decision.** Prefer pull when receivers need independent pacing and catch-up. Prefer push when prompt notification matters and destinations can absorb the offered work. Use both when fast discovery and complete replay matter independently. Judge the result by applied age, duplicate effects and cost per useful movement. The next question is how to expose that contract through [REST or RPC](rest-rpc.md).
