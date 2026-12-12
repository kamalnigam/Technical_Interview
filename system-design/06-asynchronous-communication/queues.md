# Message queues when the refund provider stops responding

[Handbook](../README.md) · [← Pub/Sub](README.md) · [Recovery lab](queue_lab.py) · [Message brokers →](brokers.md)

**Interviewer** — Our returns service accepts 600 refund requests per second. The provider has been unavailable for ten minutes. It is back now and allows 1,000 attempts per second. Operations expects the queue to empty in six minutes. Do you agree?

> Six minutes assumes intake stops and every attempt succeeds. Keeping intake open leaves 400 completions per second to reduce the backlog, so the best case is fifteen minutes. At 20% failed attempts that margin halves. Before promising a recovery time, I would also check which timed-out requests the provider might already have processed.

## 1. Decide what accepting work means

A queue lets the application accept durable work without making the customer wait for every downstream step. It moves waiting into the system. That creates obligations around status, eventual completion and recovery.

For this design, commit the return approval, a refund job with a stable identity and an outbox record together. Return a tracking ID and show **refund pending**. A relay sends the command to the queue. Several workers compete for the same work. Separate [Pub/Sub subscriptions](README.md) can update audit and reporting independently.

| State | Durable evidence | Next permitted action |
| --- | --- | --- |
| Pending | Approved amount, currency, destination reference and refund ID | Schedule a worker |
| Processing | Time-bounded claim and attempt identity | Contact the provider using the original business key |
| Outcome unknown | Request may have reached the provider | Query by reference or reconcile before a new economic action |
| Retry scheduled | Definite transient failure and next eligible time | Retry within the time and attempt budgets |
| Settled | Provider reference and confirmed result | Expose final status and publish the outcome |
| Review required | Permanent rejection or exhausted retry policy | Assign an owner and preserve the evidence |

A delivery attempt ID changes on retry. The refund ID stays stable. A second legitimate partial refund against the same order needs its own ID. Enforce the remaining refundable balance in the authoritative transaction. An order ID alone cannot distinguish those cases.

**What if the queue is unavailable?** The outbox retains committed jobs until publication recovers. Track the oldest unpublished record and disk runway. At 600 jobs/s and 2 KB per outbox record, an hour adds 4.32 GB of raw payload before indexes and replication. Once the system cannot safely retain the obligation, change admission before acknowledging further work. A short broker queue can coexist with a large outbox backlog.

## 2. Calculate useful throughput

Assume all queued jobs cost one provider call per attempt. Failed attempts in this calculation are definite, retryable failures. Unknown outcomes take a separate reconciliation path. The provider limit is shared across every worker and retry.

```text
starting backlog = 600 jobs/s × 600 s = 360,000 jobs
successful capacity = 1,000 attempts/s × (1 − failed fraction)
net drain = successful capacity − 600 new jobs/s
ideal time to remove excess work = starting backlog / net drain, when positive
```

| Failed attempts | Useful completions/s at saturation | Net drain/s | Idealized recovery |
| ---: | ---: | ---: | --- |
| 0% | 1,000 | 400 | 15 minutes |
| 20% | 800 | 200 | 30 minutes |
| 40% | 600 | 0 | Existing backlog persists |
| 50% | 500 | −100 | Outstanding jobs grow by 6,000 per minute |

At 20% failure, eliminating 360,000 excess jobs in ten minutes while accepting new traffic requires 1,200 completions/s and 1,500 attempts/s. The provider allows 1,000. More workers cannot close that gap. Negotiate temporary quota, reduce eligible intake, improve success rate or revise the recovery objective.

**Can we meet a 15-minute customer promise?** Time to drain the whole backlog differs from the wait of a specific customer. Under strict FIFO with no failures, the oldest job has already waited ten minutes. A job joining the tail at restart has about 360,000 jobs ahead and waits roughly six minutes to start at 1,000/s. New arrivals behind it do not extend that wait. Retries, provider latency and reconciliation can change completion order. Measure from original acceptance to settlement for each cohort.

## 3. Reproduce the misleading empty queue

Run `python3 system-design/06-asynchronous-communication/queue_lab.py`. The [exercise](queue_lab.py) uses one-second intervals. Every failed attempt waits 30 seconds before becoming eligible again. It stops when ready work reaches zero or after one hour. Each tick checks that completed, ready and delayed jobs sum to all accepted jobs.

| Failure rate | Elapsed | Ready | Delayed | Completed |
| --- | ---: | ---: | ---: | ---: |
| 0% | 900 s | 0 | 0 | 900,000 |
| 20% | 1,770 s | 0 | 6,000 | 1,416,000 |
| 40% | 3,600 s | 348,000 | 12,000 | 2,160,000 |
| 50% | 3,600 s | 705,000 | 15,000 | 1,800,000 |

**Why does the 20% run show 29.5 minutes instead of 30?** During saturation, 200 attempts per second enter the delay window. Thirty seconds of them account for 6,000 outstanding jobs. The ready queue reaches zero when the remaining work is entirely in that window. The steady-rate calculation assumes full utilization all the way to zero. With continuing failures and arrivals a healthy system normally has some retry inventory.

The model has no per-job ordering, network latency, permanent errors or in-flight work across ticks. It cannot tell which original customers have settled. In production, count unique nonterminal jobs from the authoritative job store. Summing broker deliveries and database records can count the same job twice.

## 4. Set concurrency and delivery deadlines together

Suppose an attempt holds a worker slot for an average of 250 ms. Sustaining 1,000 attempts/s requires about 250 concurrent attempts on average. If latency rises to two seconds, those 250 slots sustain only about 125 attempts/s. Opening 2,000 connections into a distressed provider might prolong the outage. Use a shared rate limiter for requests per second and a separate concurrency bound for outstanding calls.

A worker with ten execution slots might reserve 100 jobs. At two seconds per wave the last ten wait roughly 18 seconds before starting. If visibility lasts 15 seconds from receipt, another worker may receive those jobs before the first worker begins. Reduce prefetch, measure time from delivery to completion and renew claims only while making progress. A very long timeout delays recovery after worker death. See [Amazon SQS visibility timeout behavior](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html). Other brokers may requeue unacknowledged work when a channel closes.

A lease expiration does not stop a paused worker. Condition local state updates on the active claim generation. Use the same provider idempotency key across attempts because the external service cannot see the local fence. If the provider lacks deduplication and lookup, an ambiguous result needs reconciliation. Blind retry can issue a second refund.

## 5. Keep retries from taking over

1. **Classify the result.** Respect provider retry guidance on throttling. Repair malformed commands before retry. A network timeout after sending the request requires an outcome check.
2. **Schedule durably.** Persist the next attempt and its outbox record before acknowledging the current delivery. If a duplicate arrives after the commit, inspect the stored generation and status. Avoid immediate requeue loops.
3. **Spread recovery.** Use bounded exponential backoff with jitter, an attempt limit and an elapsed-time limit. Charge retries to the same provider budget as new work. The fixed delay in the lab makes the arithmetic visible but can synchronize retries in production.
4. **Preserve fairness.** A merchant import should not occupy every worker. Allocate service shares, allow borrowing of idle capacity and age waiting work. Separate slow reconciliation from ordinary attempts while accounting for any shared provider quota.
5. **Quarantine with ownership.** Record the failure category, original ID, first acceptance time and redrive history. Before redrive, check current settlement status and repair the cause. Preserve the original business key. A dead-letter queue is still outstanding work.

**Do we require FIFO?** Ordering delivery does not guarantee ordering completion across workers. An amendment arriving during settlement must validate the current job version. Serialize only the business operations that require it. If one invalid command blocks an order, park dependent work for that order while unrelated orders proceed.

## 6. Make recovery observable

During the next drill, disconnect the provider for ten minutes, then restore it with throttling. Plot accepted jobs, successful settlements, attempts per success, oldest outstanding age, ready and delayed counts, unknown outcomes and pending outbox age. Break these down by merchant and original acceptance interval. Verify that settled totals reconcile with provider records after duplicate delivery.

**Decision.** Keep intake open only while the estimated customer delay and storage runway remain acceptable. Report recovery when older cohorts have settled or have accountable exceptions, new traffic meets the objective and the retry inventory is stable. The next decision is [which broker guarantees](brokers.md) support that workflow.
