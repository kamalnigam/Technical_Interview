# Design WhatsApp-style chat when two devices reconnect after a week

[Handbook](../README.md) · [← UPI-style transfers](upi-transfers.md) · [Problem index](README.md) · [Sync exercise](chat_lab.py) · [Spotify-style audio →](spotify-audio.md)

**Interviewer** — Mira takes her phone and laptop offline for a week. The phone reconnects first and marks a group conversation read. The laptop comes online a minute later. Should it download seven days of messages that are already marked read?

**Candidate** — Yes, assuming both devices were authorized recipients. The phone tells us what Mira has read. It cannot tell us what the laptop has stored. I would keep an independent delivery position per device and a shared read position per conversation. Let me draw the failure that happens when one number does both jobs.

This exercise designs an encrypted messaging service with familiar product requirements. The workload, retention policy and interfaces are interview assumptions.

## Minutes 0–5 · Agree on what the checkmarks mean

Scope the first release to direct messages, groups of up to 250 accounts, attachments and multiple linked devices. Assume 30 days of encrypted offline delivery. Linked devices have their own identities. New devices receive future messages and can import history through a separately authorized encrypted transfer.

| Signal | Evidence | What can safely change |
| --- | --- | --- |
| Accepted | The conversation service durably commits the message and its delivery work | The sender can stop retrying the send |
| Delivered to an account | At least one eligible device confirms durable receipt | Update the sender's delivery indicator |
| Stored on device D | D commits a contiguous prefix of its own inbox | Retire that prefix from D's pending delivery queue |
| Read through message M | A device reports that the user read through M in this conversation | Advance the account's read position and synchronize unread indicators |

Decide whether read receipts are visible to others separately from synchronizing a user's own devices. A message may be stored while its decryption key is temporarily unavailable. In this design the client retains the encrypted envelope and tracks key recovery separately. It cannot mark that message read.

## Minutes 5–10 · Size the replay workload

Assume 20 million daily active users each send 60 messages/day. That is 1.2 billion logical sends/day, about 13,900/s on average. At eight times average and four destination devices per send including the sender's linked devices, budget roughly 444,000 device enqueues/s. At 256 bytes per delivery reference, the fleet writes about 1.23 TB/day of references alone before replication. Media, encrypted payloads and per-device key material have separate budgets.

For the incident, assume 100,000 devices reconnect together with 3,500 pending envelopes each. At 1 KiB per envelope that is about 334 GiB. A spare 500,000 envelopes/s drains the backlog in 700 seconds under ideal load. Serving every device immediately would compete with fresh messages for more than eleven minutes.

Reserve capacity for live traffic, limit recovery bandwidth per device and schedule small pages fairly. Send conversation summaries early so users can choose which threads to open. A summary never advances a delivery cursor.

## Minutes 10–16 · Give each sequence number one purpose

```mermaid
flowchart LR
    A[Sender] --> G[Connection gateways]
    G --> C[Conversation shard]
    C --> F[Durable fanout workers]
    F --> P[Phone inbox]
    F --> L[Laptop inbox]
    P --> X[Phone]
    L --> Y[Laptop]
    X --> R[Account read state]
    R --> Y
    D[Device directory] --> C
```

Partition canonical messages by conversation and delivery queues by device. A conversation leader assigns a sequence within the thread. A device inbox assigns a local offset across many conversations. The numbers belong to different domains. A read marker for thread 17 at sequence 900 says nothing about inbox offset 900.

| Durable record | Key and critical fields |
| --- | --- |
| Send receipt | Conversation, sender device incarnation, client message ID, payload digest, committed sequence |
| Conversation entry | Sequence, message ID, membership revision, encrypted content reference, intended device set |
| Device envelope | Device incarnation, inbox offset, message ID, encrypted key material. Unique delivery per device and message |
| Sync state | Device incarnation, last contiguous durable offset, retention floor |
| Read state | Account, conversation, highest authorized read-through sequence |

Use a reviewed encryption protocol for asynchronous device sessions. [Signal's Sesame specification](https://signal.org/docs/specifications/sesame/) discusses the device and session lifecycle. The server can route ciphertext while still observing sensitive metadata such as membership and timing. Minimize access to it and define retention explicitly.

## Minutes 16–25 · Trace one send and its retries

1. The sender writes a stable client message ID to its local outbox. It obtains the authorized device list and prepares encrypted envelopes. The conversation service checks sender membership and the recipient revision at commit. A stale recipient set requires a refresh before accepting a new message.
2. Within the conversation shard, persist the message, send receipt and fanout intent together. A retry of a committed send returns its original receipt after authenticating the caller. Reject a conflicting payload under that ID. Never assign a second conversation sequence because a response disappeared.
3. A worker expands the committed audience. It appends each envelope once using the unique device-message key. A crash after 300 of 400 writes can replay the whole fanout safely. Removal of a device blocks delivery to that incarnation even if queued work remains.
4. Use a live connection for quick delivery and a push notification as a wake-up hint. Both paths refer to the same durable inbox. The receiver commits the envelope, deduplication record and cursor change atomically before acknowledging.
5. An attachment is encrypted on the sender and uploaded once. The protected message carries the content reference and decryption material. Keep the object available through the advertised retrieval window. Fetch large media on demand so a week of videos cannot block text recovery.

One very active group can overload a conversation leader. Split fanout downstream while retaining a single ordering decision per thread. If the requirement changes to million-person channels, consider a shared channel log and recipient pulls. Revisit membership history and encryption costs before applying that design to private groups.

## Minutes 25–33 · Reconnect both devices

The phone finishes its backlog and advances the account read position to conversation sequence 903. The laptop has stored through inbox offset 40. Its next three envelopes carry thread messages 901, 902 and 903 in this simplified trace.

| Laptop event | Durable local offsets beyond 40 | Safe cumulative acknowledgment |
| --- | --- | ---: |
| Live delivery of 43 races historical replay | 43 | 40 |
| Replay supplies 41 | 41, 43 | 41 |
| Laptop restarts, then receives duplicate 43 | 41, 43 | 41 |
| Replay fills 42 | 41, 42, 43 | 43 |

At reconnect, capture a device inbox high-water mark H. Page through the interval after the cursor up to H. Subscribe from H + 1 using the same durable log so a live event between subscription and replay cannot disappear. If the gateway cannot resume, reread from the last durable acknowledgment and deduplicate.

**Interviewer** — Why not acknowledge 43 immediately and fetch 42 later?

**Candidate** — A cumulative acknowledgment authorizes the server to discard earlier envelopes. Once 42 is gone, the laptop may have no other source of its encrypted copy. Selective acknowledgments can reduce retransmission, but the server must preserve every hole. Bound the out-of-order buffer and request the oldest gap first.

## Minutes 33–39 · Change the device lifecycle

Suppose Mira unlinks the laptop on day six. Recheck device authorization before issuing a replay page and invalidate ongoing delivery sessions. A subsequent link receives a new incarnation. Never reuse the old cursor or release queued keys to a replacement device. Already downloaded content remains outside the delivery service's control.

For an authorized laptop returning after 40 days, the cursor may precede the retention floor. Return an explicit history gap with the first available position. Offer an authorized device transfer when possible. If no trusted copy survives, show the missing interval. Quietly resetting the cursor would make permanent loss look like successful sync.

## Minutes 39–45 · Test the recovery boundary

Run `python3 chat_lab.py`. It interleaves two independent devices, duplicates deliveries and restarts each receiver from durable state. Compare cumulative acknowledgment with the largest offset observed. The exercise models storage order and excludes encryption and real transports.

In staging, suppress a sender acknowledgment, crash fanout midway, deliver the latest message first and revoke one device during replay. Check one logical send, one visible copy per eligible device, no unexplained gaps and no later pages for the revoked device. Monitor oldest unfilled gap, lag by device, time to first readable conversation and replay impact on live p99 delivery.

**Closing recommendation** — Let devices recover independently while sharing the user's reading progress. If recovery gets expensive, reduce media prefetch and page size before weakening the meaning of an acknowledgment.

Further practice · [WebSocket recovery](../03-api-fundamentals/websockets.md)
