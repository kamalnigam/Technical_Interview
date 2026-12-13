# Latency vs throughput when the fastest writer misses the deadline

[Handbook](../README.md) · [← Synchronous vs asynchronous communication](communication.md) · [Batching exercise](batching_lab.py) · [Interview framework →](../10-interview-framework/README.md)

**Interviewer** — A refund ledger writer commits one record in 5 ms. With batches of 32 it can sustain nearly 889 records/s. Demand is 500/s and 99% of records must commit within 50 ms. Should we use the largest batch?

> I would ask when the timer starts and how long the first record waits for its neighbors. At 500 arrivals/s, filling a 32-record batch from empty takes 62 ms after the first arrival. That first record misses the deadline before the database starts. I would test a smaller batch and a shorter flush deadline, then compare the rate of useful completions with the database work each choice consumes.

## 1. Make the performance contract precise

The [core latency chapter](../01-core-concepts/latency.md) explains critical paths and tail amplification. This design review focuses on a narrower decision. How much work should a writer group together before committing it?

| Measure | Definition for this exercise | Misleading shortcut |
| --- | --- | --- |
| Offered rate | Distinct records arriving each second | Counting only requests admitted by a saturated client |
| Throughput | Distinct records durably committed per second | Measuring records enqueued instead of completed |
| Latency | Scheduled arrival through durable completion | Starting the timer after a batch has filled |
| Deadline attainment | Fraction of all offered records committed within 50 ms | Dropping timeouts or unfinished work from the denominator |
| Goodput | Unique records completed correctly within their deadline per unit time | Counting retries or late duplicates as additional useful work |

The customer objective here ends at ledger commit. A real refund journey also includes network, approval and provider work. If the full API budget is 50 ms, allocate only part of it to this writer. Measure the path end to end rather than adding unrelated p99 values.

## 2. Find the feasible batch range

Assume one serial writer with a fixed transaction cost of 4 ms plus 1 ms per record. All records in a batch become visible at commit. If B is the batch size, full-batch capacity is 1,000 × B / (4 + B) records/s.

| Full batch | Commit time | Ideal sustained capacity | First record’s fill wait at 500/s |
| ---: | ---: | ---: | ---: |
| 1 | 5 ms | 200/s | 0 ms |
| 4 | 8 ms | 500/s | 6 ms |
| 8 | 12 ms | 667/s | 14 ms |
| 16 | 20 ms | 800/s | 30 ms |
| 32 | 36 ms | 889/s | 62 ms |

At 500/s, a batch of four exactly matches demand without any slack. For an empty writer with evenly spaced arrivals, the oldest record in a full batch waits 2 × (B − 1) ms for collection and 4 + B ms for commit. The sum is 3B + 2 ms. To stay at or below 50 ms, B must be at most 16 under those assumptions. To exceed 500/s capacity, B must exceed four. That gives a starting range of five through sixteen for this specific full-batch experiment.

**Is sixteen safe?** The oldest record takes exactly 50 ms before any scheduling delay, retries or storage variance. A real p99 objective needs measured headroom. A timer can make a larger maximum batch viable by flushing partial batches when arrival rates fall.

## 3. Replay the same writer across three demand levels

Run `python3 system-design/09-system-design-trade-offs/batching_lab.py`. The [exercise](batching_lab.py) schedules arrivals independently of completions for ten seconds. The oldest queued record starts a timer. The writer starts a batch when it fills or its timer expires, whichever occurs first, subject to the preceding commit finishing. At dispatch it includes available records up to the limit. The simulation drains all remaining work and uses the nearest-rank p99.

| Offered/s | Maximum batch | Timer | Commits | p99 | Within 50 ms | Drain after arrivals stop |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 1 | 0 ms | 1,000 | 5 ms | 100% | 0 ms |
| 100 | 8 | 50 ms | 167 | 60 ms | 83.30% | 18 ms |
| 100 | 32 | 10 ms | 500 | 16 ms | 100% | 0 ms |
| 500 | 1 | 0 ms | 5,000 | 14,852 ms | 0.32% | 15,000 ms |
| 500 | 8 | 50 ms | 625 | 26 ms | 100% | 10 ms |
| 500 | 32 | 50 ms | 193 | 80 ms | 42.28% | 46 ms |
| 500 | 32 | 10 ms | 834 | 20 ms | 100% | 12 ms |
| 900 | 32 | 10 ms | 286 | 180.89 ms | 5.62% | 154 ms |

**What explains the 80 ms p99 when the timer is 50 ms?** At 500/s, 26 records arrive from time zero through the 50 ms boundary inclusive. A 26-record commit takes 30 ms. The oldest record finishes at 80 ms. The timer limits intentional collection time. It cannot reserve database time or interrupt an existing commit.

**Which passing option would you select?** At 500/s, batches of eight use 625 transactions while a limit of 32 with a 10 ms timer uses 834. The latter improves p99 by 6 ms at a cost of 209 additional transactions. At 100/s the eight-record policy with a 50 ms timer fails because batches fill slowly. If one configuration must cover both rates, the shorter timer is a better candidate among these tests. The lab also checks an eight-record cap with a 10 ms timer. It produces identical results to the 32-record cap at 100 and 500/s because the timer fires before either batch fills.

**Why is the single-record writer so slow at 500/s?** The first record commits at 5 ms. Subsequent records arrive every 2 ms but consume 5 ms of service each. Waiting grows by 3 ms per record. The 4,950th record therefore takes 5 + 4,949 × 3 = 14,852 ms. The writer reports a constant 5 ms database service time throughout the incident.

## 4. Identify a capacity problem that a timer cannot fix

At 900 records/s, the maximum 32-record batch can complete only about 889/s. The deficit is small but persistent. A ten-second run already misses the deadline for most records. A longer test would accumulate more waiting. Increasing the timer can help fill batches but cannot increase the full-batch ceiling.

Ignoring variability, a single writer would need a batch larger than 36 to exceed 900/s. At 37 records the commit itself costs 41 ms. The first record waits another 40 ms to collect the remaining 36 at that arrival rate. A throughput-only solution can therefore fail the latency objective even before queueing.

The script also tests two independent writers with a 32-record limit and 10 ms timer. Splitting evenly at 450/s each produces 19 ms p99 on both. A 70/30 split at 630/s and 270/s produces 21 ms and 17 ms respectively. Every simulated record meets the deadline. This assumes independent capacity. If both writers contend for the same serialized log, lock or storage device, those results may not survive deployment.

Partition by an ownership key that preserves required order. If two refunds spend the same balance, keep the reservation decision atomic. Parallel writers are most straightforward for independent orders or rebuildable summaries. Revisit [the shard boundary](../04-database-fundamentals/sharding.md) before treating the second writer as a simple configuration change.

## 5. Design a load test that reveals the queue

A closed-loop client that waits for a response before issuing its next request slows down with the service. That can be realistic for an interactive user, but it can conceal the backlog of an independent arrival stream. Use both workload models for their respective questions. Record intended arrival time as well as actual dispatch time so a saturated load generator cannot silently remove waiting from the results.

1. **Warm the system and hold each rate.** Include cache warm-up, checkpoints and ordinary maintenance. Compare offered and completed rates plus the slope of queue depth.
2. **Measure all outcomes.** Report successful deadlines, late completions, rejected records, errors and outstanding work. Publish percentiles for defined cohorts and preserve counts for requests that never finish.
3. **Change one input.** Sweep the size cap, timer and writer count separately. Then introduce variable record sizes, a hot partition and a slow storage interval.
4. **Test recovery.** Stop the burst and measure time to drain while normal demand continues. The table stops all arrivals after ten seconds, so it understates recovery time for a continuously running service.
5. **Protect the boundary.** Bound admitted work, prioritize mandatory traffic and signal overload before queues grow beyond the useful deadline. Keep already accepted financial obligations durable. See [Google SRE on handling overload](https://sre.google/sre-book/handling-overload/).

## 6. Give a decision with a reversal condition

I would start with the 10 ms timer and 32-record cap for the 100–500/s range, then check whether real bursts justify lowering the cap to protect first-record latency. If the 900/s forecast is sustained, I would verify independent writer capacity or reduce the fixed commit cost before launch. If finance allows a slower export path, isolate it from interactive confirmations and use larger batches there.

**Final interview challenge.** A team improves ingestion throughput by returning HTTP 202 before writing the ledger. Did ledger throughput improve? The answer requires downstream completion data. The [communication exercise](communication.md) demonstrates how a faster acknowledgment can leave settlement latency entirely unchanged.
