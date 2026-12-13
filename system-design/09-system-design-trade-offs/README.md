# Fifteen architecture decisions to defend in a design review

[Handbook](../README.md) · [← Peer-to-peer architecture](../08-architectural-patterns/peer-to-peer.md) · [Practice questions](practice.py) · [Vertical vs horizontal scaling](scaling.md) · [Concurrency](concurrency.md) · [Long polling vs WebSockets](transports.md) · [Batch vs stream](processing.md) · [Stateful vs stateless](state.md) · [Consistency](consistency.md) · [Cache policies](cache-policies.md) · [Push vs pull](push-pull.md) · [REST vs RPC](rest-rpc.md) · [Communication](communication.md) · [Latency vs throughput](throughput.md)

**Interviewer** — The returns platform has one quarter to prepare for a sale. Support wants a faster dashboard, finance wants every refund reconciled and operations expects one zone to fail during peak. How would you decide which improvements deserve funding?

> I would first separate the promises. A buyer must never be refunded more than the eligible amount. A confirmation must reflect the decision just accepted. A support list may lag by five seconds. These promises justify different consistency, latency and cost decisions even when they concern the same order.

Each case below changes one constraint. The numbers are illustrative and belong to the individual case. For each answer, state the assumption, choose a design, identify who pays the cost and specify what observation would reverse the choice.

## Practice without seeing the answers

Run these commands from the repository root. The [question picker](practice.py) reads this chapter directly. The same seed gives the same draw on the same runtime. Use the first command for a mock interview and the second to compare your reasoning.

```sh
python3 system-design/09-system-design-trade-offs/practice.py --seed 17 --count 3
python3 system-design/09-system-design-trade-offs/practice.py --seed 17 --count 3 --answers
```

## Capacity and execution

### 1. Vertical or horizontal scaling

The API handles 12,000 requests/s. After a zone fails, one surviving zone receives 55% of traffic. Should we buy bigger instances or add smaller ones?

I would size the busiest survivor for 6,600 requests/s. At 1,200 safe requests/s per small instance we need six per zone. At 3,400 per large instance we need two. Using the [fleet exercise](scaling.md) prices, six large instances across three zones cost 16.8 units/hour compared with 18 small instances at 18 units/hour. The larger fleet members also make each individual failure more expensive.

**Reconsider when** the busiest zone exceeds 6,800 requests/s or a node must be drainable during the outage. The large option then needs a third instance per zone and exceeds the assumed database session budget.

### 2. Concurrency or parallel execution

A request waits on two independent network calls taking 120 and 180 ms, then performs 40 ms of CPU work. Would more cores cut latency in half?

I would overlap the network waits first. Serial execution takes 340 ms. Concurrent reads followed by the same CPU work take about 220 ms before scheduling overhead. A second core cannot make the remote services answer sooner. Limit concurrency so hundreds of callers cannot multiply outbound work without bound.

**Reconsider when** profiling identifies a dominant CPU stage that can be partitioned. Even perfect parallelization of the 40 ms stage here can save at most 40 ms. If a 150 ms deadline is fixed, the slower dependency must also change.

### 3. Long polling or WebSockets

One hundred thousand buyers monitor refund status. Most wait several minutes. Do we need a persistent bidirectional channel?

For occasional one-way changes, I would evaluate long polling against the existing HTTP stack. A 25-second idle timeout implies roughly 4,000 new requests/s from timeouts alone, plus renewals after changes. Both designs can hold about 100,000 concurrent connections or outstanding requests. Measure memory, reconnect waves and intermediary timeouts. A reconnect must recover state from an authorized status endpoint.

**Reconsider when** frequent two-way updates make request renewal expensive or the gateway cannot sustain the renewal rate. Test [WebSocket recovery](../03-api-fundamentals/websockets.md) under a simultaneous reconnect before moving the fleet.

### 4. Batch or stream processing

Finance needs an audited daily report. Support wants an alert within 90 seconds of a settlement discrepancy. Should one pipeline serve both?

Keep a reproducible daily close with a defined cutoff and correction procedure. Build the alert path from changes. With a 60-second microbatch, 20 seconds of processing and 15 seconds of delivery, a record arriving just after the cutoff waits up to 95 seconds even without a backlog. The daily job remains useful as an independent reconciliation check.

**Reconsider when** a shorter batch interval plus measured processing and delivery tails fits the alert budget. Continuous processing adds checkpoint, late-event and replay responsibilities. Choose it when those responsibilities buy required freshness.

### 5. Stateful or stateless processing

A replacement worker spends four minutes rebuilding its in-memory order history. Recovery must complete within one minute. Should we remove all local state?

Keep API instances replaceable and persist operation receipts outside them. For a stream processor, retain partition-local state if it avoids a remote lookup for every event. Use recoverable checkpoints and incremental replay. If restoring a snapshot takes 20 seconds and replay drains 2,000 excess events/s, only 80,000 outstanding events fit in the remaining 40 seconds before other overhead.

**Reconsider when** the measured checkpoint gap exceeds that budget. Shorten the checkpoint interval, maintain a ready copy or move state to a service that can meet the recovery target. Include the cost of restoring many partitions simultaneously.

## Data and interface contracts

### 6. Strong or eventual consistency

A buyer sees a draft immediately after approval, while an agent sees a slightly older support list. Which read path must change?

Return the committed version to the buyer and require at least that version on confirmation. Use the writer or a reader that proves sufficient progress. The agent’s five-second list can use a delayed projection. The approval itself must atomically check the remaining balance. A minimum version on one object cannot validate a complete multi-order report.

**Reconsider when** the agent starts making financial decisions from the list. Revalidate at command time. If the list itself must represent a common cutoff, add snapshot semantics and price the reduced read availability during lag.

### 7. Read-through or write-through caching

Only 2% of updated orders are viewed again before expiry. Should every update synchronously populate the cache?

Start with a read-through loader for support summaries and invalidate existing copies on change. At 10,000 distinct updates/s, eager population would construct about 9,800 unused summaries each second. Reads now pay first-load latency. Coalesce concurrent misses and prevent a delayed loader from restoring an obsolete version.

**Reconsider when** the first post-update read repeatedly violates its latency objective and most new summaries get used. Benchmark eager population with the cache unavailable. A cache timeout after database commit must preserve the original business outcome. See [caching strategies](../05-caching-fundamentals/strategies.md).

### 8. Push or pull delivery

A merchant can process 100 updates/s but receives 600/s for ten minutes. Should we push every change as soon as it happens?

Offer a resumable pull feed when the merchant controls its available capacity. Optionally push a lightweight wake-up notification. The burst leaves 300,000 changes outstanding. At a continuing arrival rate of 50/s, the merchant drains only 50/s and needs another 100 minutes. Retention must cover outages as well as this recovery.

**Reconsider when** a partner requires immediate notification and has a proven intake buffer. Use signed deliveries, durable acceptance and replay. Push alone cannot fix a consumer whose sustained processing rate is below arrival rate.

### 9. REST or RPC

Public merchants need a stable refund API, while an internal pricing service handles calls from several typed clients. Should the organization standardize on one style?

Use resource-oriented HTTP for the public refund lifecycle, including an operation URL, documented errors and replay identity. Consider a typed RPC contract internally when schema tooling, streaming or measured serialization costs justify it. Keep domain semantics consistent. Both interfaces must carry deadlines and preserve safe retry behavior.

**Reconsider when** the team spends more time translating models and maintaining gateways than it gains from the second protocol. Benchmark an actual request mix. If serialization takes 2 ms in a 200 ms request, eliminating it entirely saves only 1%.

### 10. Synchronous or asynchronous communication

Payment processing can take 30 seconds. The application must acknowledge the buyer within 300 ms. What can the response promise?

Commit the approval, reservation and dispatch obligation together. Return an accepted operation with a status URL. The synchronous portion ends at durable acceptance. Settlement proceeds independently and requires a deadline, reconciliation owner and explicit unknown-outcome state.

**Reconsider when** the contract requires confirmed settlement before responding. A queue cannot make that guarantee in 300 ms. Change the provider, the deadline or the product promise. See [the lost-response exercise](../08-architectural-patterns/README.md).

### 11. Latency or throughput

A sink flushes 100 records at once. At 200 arrivals/s, can it meet a 100 ms end-to-end objective?

With evenly spaced arrivals the first record waits about 495 ms for the other 99. I would flush on either batch size or elapsed time. If downstream processing consumes 60 ms, a 40 ms flush timer uses all remaining budget and leaves no scheduling margin. Smaller batches also raise the number of writes per second.

**Reconsider when** smaller writes saturate the sink. Measure queue age and service time together. Isolate interactive records from bulk imports before adding parallel consumers that might break per-order ordering.

## Ownership, rollout and recovery

### 12. Modular application or independently deployed services

The payments team releases daily, but a six-person returns team owns eligibility and balances together. Where would you split?

Keep balance and approval in one transactional boundary. Isolate provider dispatch behind an adapter and bounded worker pool. If releases still block each other, extract dispatch with a durable handoff and its own reconciliation responsibilities. The additional operational cost includes tracing, schema compatibility and recovery across two stores.

**Reconsider when** the isolated module already meets release and failure objectives. A second deployment needs a measurable benefit. Test the [two-store handoff](../08-architectural-patterns/microservices.md) before accepting that cost.

### 13. Shared database or shards

One merchant generates 40% of 12,000 submissions/s. Each writer can safely process 2,100/s. Would a shard per merchant work?

That merchant alone needs 4,800/s and therefore at least three groups under ideal distribution. Route independent orders across groups and keep lines, balances and receipts for one order together. A merchant-wide daily limit now requires an explicit shared reservation authority or disjoint allowances.

**Reconsider when** profiling shows the entire bottleneck is one serially locked record. Moving unrelated orders will not increase that record’s throughput. Revisit the invariant before funding distributed ownership.

### 14. Build or buy the messaging platform

A managed broker costs 18,000 units/month. Hosting it internally costs 8,000 in infrastructure. Does the lower infrastructure bill justify migration?

The difference buys 10,000 units of operational work per month. At 125 units per engineering hour that covers 80 hours before migration, upgrades or incident costs. Include recovery drills, on-call coverage, network transfer and an exit path. Require both options to satisfy retention and restore objectives before comparing price.

**Reconsider when** measured support effort falls below the break-even point after amortizing migration, or a mandatory capability is unavailable. Test representative throughput during one-node failure and a historical replay.

### 15. Active-active or warm standby

Two regions must serve local reads. During a regional failure the business tolerates ten minutes of command interruption but no acknowledged refund loss. Must both regions accept writes?

I would serve eligible reads locally and benchmark one authoritative writer per order with durable protection across the required failure domains. A warm secondary can meet the target only if fencing, recovery, routing and verification fit ten minutes. Independent writes to the same balance in both regions introduce a double-spend risk.

**Reconsider when** cross-region write latency or measured recovery violates the contract. Explore assigning different orders to regional owners before allowing concurrent writers for one order. Rehearse the [promotion and reconciliation procedure](../07-distributed-systems-and-microservices/disaster-recovery.md).

## Close the interview

Pick two decisions that interact. For example, asynchronous acceptance improves response latency, but it creates a durable backlog that must survive a regional outage. State which metric improves, which new obligation appears and who owns it. Give the interviewer a falsifiable conclusion such as “I will keep a single writer per order if two independent recovery drills finish within ten minutes and reconcile every acknowledged approval.”
