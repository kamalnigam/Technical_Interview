# Batch vs stream processing when yesterday’s refund arrives today

[Handbook](../README.md) · [← Long polling vs WebSockets](transports.md) · [Late-data exercise](processing_lab.py) · [Stateful vs stateless design →](state.md)

**Interviewer** — Support wants a discrepancy alert within 90 seconds. Finance closes the day at 00:30 UTC. At 00:37 we receive a correction effective at 23:59. The dashboard changes but yesterday’s published report does not. Which system is wrong?

> I would compare the effective day, the information available at publication and the correction policy. A published close of 3,200 cents and a revised estimate of 3,000 can both be correct. I would keep the original close reproducible, post the difference explicitly and make the operational view show its current coverage. Then I would choose how frequently each result needs to be computed.

## 1. Define the result before selecting the engine

A batch job processes a bounded input such as a named snapshot or a set of files. A streaming application keeps consuming arriving records and updates results incrementally. A microbatch processes successive bounded chunks of a continuing feed. These execution choices do not determine the business definition of a day or whether a result is final.

| Consumer | Promise for this example | Input and output contract |
| --- | --- | --- |
| Support | Alert within 90 seconds of durable ingestion | Provisional discrepancy keyed by merchant and interval, followed by resolutions |
| Finance | Publish the previous UTC day at 00:30 using a frozen cutoff | Immutable report version with an input manifest and signed adjustment amounts |
| Audit | Reproduce both original and restated results | Retained movements, rule version, cutoff and links between revisions |

**Which clock starts the 90 seconds?** A movement effective at 23:59 and first received at 00:37 was unavailable for 38 minutes. No processing engine can detect that specific movement within 90 seconds of its effective time from this feed. If the business requires that promise, improve source capture or alert separately on missing source progress. Measure ingestion delay and processing delay independently.

Keep effective time, arrival time and processing time separate. Effective time selects the accounting day under this example’s rules. Arrival time determines which facts were known at a cutoff. Processing time describes when the job ran. If finance closes by merchant-local day, resolve the appropriate time zone and daylight-saving rules before converting boundaries to UTC. A local day need not contain 24 hours.

## 2. Reconcile one day by hand

Use a half-open interval from the start of the day up to, but excluding, the next midnight. The following day starts exactly at 00:00. All amounts are integer cents in one currency. Negative amounts are distinct ledger movements with their own identity. Repeated delivery of the same movement must have no additional effect.

| Movement | Effective time | Arrival | Cents | Treatment for the closing day |
| --- | --- | --- | ---: | --- |
| A | 23:50 | 23:51 | +1,200 | Include |
| B | 23:58 | 23:59 | +800 | Include |
| C | 00:00 | 00:00 | +900 | Next day |
| A again | 23:50 | 00:02 | +1,200 | Duplicate |
| D | 23:59 | 00:04 | +500 | Include when known |
| E | 23:57 | 00:18 | +700 | Include when known |
| F | 23:59 | 00:37 | −200 | Adjustment after publication |

Run `python3 system-design/09-system-design-trade-offs/processing_lab.py`. The [exercise](processing_lab.py) recomputes each bounded answer from the visible records and compares it with an incrementally maintained total. Both methods check movement identity. A reuse of A with conflicting content raises an error.

| Information available through | Recomputed batch | Incremental view | Interpretation |
| --- | ---: | ---: | --- |
| 00:00 | 2,000 | 2,000 | Day ended, inputs still arriving |
| 00:05 | 2,500 | 2,500 | D included, duplicate ignored |
| 00:30 | 3,200 | 3,200 | Published close v1 |
| 01:00 | 3,000 | 3,000 | Restated value after F |

Grouping solely by arrival day produces 2,000 for the prior day. It omits D, E and F. Comparing the 01:00 dashboard to the 00:30 report without matching cutoffs produces a different apparent discrepancy of 200. The first is a grouping error under this policy. The second is new information.

The fixture is deliberately ordered by arrival and retains every movement ID. Production needs a durable ingestion boundary per source partition. A timestamp alone can be ambiguous when several records arrive together. Capture the exact source offsets or snapshot identity, transformation version, currency rules and output checksum for every close.

## 3. Decide when to publish and when to correct

Use a daily event-time window for the report and smaller intervals for operational alerts. A watermark expresses estimated event-time progress. A trigger controls when a result is emitted. Allowed lateness influences how long the processor retains window state for updates. These are separate decisions. See the [Apache Beam guide to watermarks, triggers and late data](https://beam.apache.org/documentation/programming-guide/#watermarks-and-late-data).

Suppose a processor emits early results every minute, produces an on-time result when its watermark reaches midnight and accepts changes for another 30 minutes of watermark progress. F arrives at 00:37 wall time. Can we conclude it was discarded? We need the watermark at that instant. If it has advanced to 00:20, the window can still be eligible. If it has advanced beyond 00:30 and state has been removed, use a retained correction feed or independent reconciliation.

**What if a merchant’s partition goes quiet?** A downstream stage using the minimum input watermark may stall. Marking a partition idle can allow active partitions to progress while making later arrivals from the idle partition eligible for late handling. Monitor the source independently. Silence can mean no business activity, a failed connector or a delayed upload.

For the published close, retain v1 and generate an adjustment keyed to F. If finance requires restatement, publish v2 referencing v1 and the −200 difference. A replay of F must not post a second adjustment. If a consumer receives cumulative totals of 2,500 and 3,200, it must replace the earlier value by version. Adding them as deltas invents 2,500 cents.

## 4. Price the latency target

Assume the operational feed takes up to 20 seconds to process a chunk and 15 seconds to deliver an alert, with no queueing in this first estimate.

| Trigger cadence | Worst scheduling wait | Processing plus delivery | Total budget consumed |
| --- | ---: | ---: | ---: |
| Every 60 seconds | Nearly 60 s | 35 s | Nearly 95 s |
| Every 30 seconds | Nearly 30 s | 35 s | Nearly 65 s |
| Every 10 seconds | Nearly 10 s | 35 s | Nearly 45 s if capacity permits |

A single serial worker that takes 20 seconds per chunk cannot sustain a new chunk every ten seconds at that fixed service time. It accumulates work and invalidates the third estimate. Reducing the interval changes batch size, fixed scheduling overhead and downstream concurrency. Measure the new duration rather than assuming it scales proportionally.

At 2,000 movements/s, a 30-second chunk contains about 60,000 movements. A 20-second execution implies 3,000 movements/s while running. If a ten-minute outage accumulates 1.2 million movements and processing can run continuously at 3,000/s, net drain is 1,000/s. Catch-up takes 20 minutes after restart. Smaller triggers alone cannot restore the freshness objective. Show a delayed indicator and prioritize current alerts separately if historical replay can run out of order safely.

## 5. Choose a design the team can operate

| Option | Strongest reason to choose it | Failure to rehearse |
| --- | --- | --- |
| Scheduled batch | Bounded dataset, predictable cutoff and easy independent rerun | Partial file arrival and duplicate publication |
| Frequent microbatch | Moderate freshness requirement and efficient bulk writes | Overlapping runs, skewed chunks and startup cost |
| Continuous stream | Tight deadlines, per-key state or rapid reactions | Checkpoint loss, hot keys and late corrections |

For the 90-second target I would benchmark a 30-second microbatch first. It has about 25 seconds of nominal margin. Measure end-to-end delay under peak ingestion, failed runs and downstream throttling. Move to continuous processing if the measured tail or a tighter contract justifies the extra operational state.

Use a common definition of a valid movement for both paths. Keep an independent batch reconciliation against the source ledger so a shared decoder bug cannot silently validate itself. Compare by merchant, currency, day and movement identity. Matching global totals can conceal offsetting errors.

**Release decision.** Inject the midnight boundary, a duplicate, an out-of-order movement, an idle partition and a correction after the close. Verify each published version and the number of alerts or adjustments actually sent. Then kill the worker halfway through replay. The next design question is [which state must survive](state.md) for the recovered result to remain trustworthy.
