# Serverless architecture when the database cannot scale with the functions

[Handbook](../README.md) · [← Microservices](microservices.md) · [Burst exercise](serverless_lab.py) · [Event-driven architecture →](event-driven.md)

**Interviewer** — The returns team wants queue-triggered functions for a seasonal workload. Traffic rises from 400 to 1,200 records/s for one minute. The database team can spare 48 active sessions. Should we let the platform scale freely and pay only for the work we use?

> I would first ask how long a record can wait and how many database sessions one invocation can occupy. With ten records per half-second batch, absorbing the peak immediately takes 60 concurrent invocations. If each holds one session, that violates the budget. Forty invocations can absorb the burst through a queue and clear the excess in one minute after traffic subsides, provided the processing time holds.

## 1. Separate architecture from deployment

Serverless execution delegates provisioning and parts of scaling and lifecycle management to a provider. The application still owns data correctness, capacity limits, failure recovery and cost. A microservice may use functions, containers or both. A function boundary is a deployment choice. The [refund ownership decision](microservices.md) should survive changes to the runtime.

For this exercise the worker records durable dispatch jobs from approved commands. A separate dispatcher contacts the payment provider under its own rate limit. Keeping the provider call outside the database transaction avoids occupying a scarce session during a slow remote call.

```mermaid
flowchart LR
    A[Approval transaction and outbox] --> Q[Durable command queue]
    Q --> F[Bounded function invocations]
    F --> D[(Unique dispatch jobs)]
    F -->|Return failed record IDs| Q
    D --> W[Rate-limited dispatcher]
    W --> P[Payment provider]
    Q -->|Exhausted delivery policy| X[Quarantine and review]
```

The retry arrow represents the queue integration making failed records eligible again. The handler should avoid manually republishing a second copy while the original delivery also remains pending. The queue decouples admission from processing. It creates a customer-visible waiting time that needs an objective.

| Workload | Candidate execution model | Main reason to reconsider |
| --- | --- | --- |
| Short, independent bursts of projection updates | Queue-triggered functions | Concurrency spikes overwhelm a shared store |
| Latency-sensitive synchronous eligibility lookup | Functions with measured startup control or a warm service | Tail latency after idle periods or deployments |
| Long-lived streaming connection | Persistent worker or managed stream processor | Reconnect costs and bounded invocation lifetime |
| Refund review waiting days for a human | Durable workflow with short event handlers | In-memory state cannot survive arbitrary waits |

## 2. Calculate the sustainable envelope

Let C be concurrently processing invocations, B the average number of useful records per batch and T the average occupied duration in seconds. Under sustained load with no failures, approximate capacity as C × B / T. The result is an upper estimate when queues deliver partial batches, retries consume slots or the database slows under contention.

Assume a full batch of ten, 500 ms including database time and one checked-out database session per invocation. Reserve eight of the 48 available sessions for variability and recovery. The initial worker ceiling is 40.

| Quantity | Calculation | Result |
| --- | --- | ---: |
| Normal demand | 400 × 0.5 / 10 | 20 concurrent invocations |
| Peak with no queuing | 1,200 × 0.5 / 10 | 60 concurrent invocations |
| Protected throughput | 40 × 10 / 0.5 | 800 records/s |
| Accumulated excess | (1,200 − 800) × 60 | 24,000 records |
| Net drain after the burst | 800 − 400 | 400 records/s |
| Time to clear | 24,000 / 400 | 60 seconds |

**Does a 60-second drain mean every record waits a minute?** At the end of the burst a new record has about 24,000 ahead. Under FIFO with 800 completions/s, it waits about 30 seconds for that work to pass. New arrivals behind it contribute to the time until the whole queue empties. A ten-second per-record objective would fail despite the seemingly fast recovery. Measure oldest age and completion percentiles by arrival cohort.

**Could we meet the peak with forty invocations?** At ten records per invocation, average batch duration must fall to about 333 ms or less. At 500 ms the batch would need at least 15 useful records. Benchmark the larger batch. It can change transaction duration, lock contention, memory and retry cost. Do not assume the original 500 ms survives.

## 3. Run a sensitivity analysis

Run `python3 system-design/08-architectural-patterns/serverless_lab.py`. The [model](serverless_lab.py) adds arrivals in one-second buckets, subtracts available processing capacity and computes net drain at the post-burst rate. One scenario starts with five invocations and adds five each second until the cap. This ramp is hypothetical.

| Concurrent limit | Batch duration | Startup | Steady capacity/s | Backlog at 60 s | Further time to clear |
| ---: | ---: | --- | ---: | ---: | ---: |
| 40 | 500 ms | Immediate | 800 | 24,000 | 60 s |
| 40 | 500 ms | Five more each second | 800 | 26,800 | 67 s |
| 40 | 800 ms | Immediate | 500 | 42,000 | 420 s |
| 40 | 1,000 ms | Immediate | 400 | 48,000 | Never at current intake |
| 60 | 500 ms | Immediate | 1,200 | 0 | 0 s, exceeds session budget |

Moving from 500 to 800 ms increases duration by 60% but multiplies recovery time by seven. Two effects compound. More work accumulates during the burst and the excess processing capacity afterward falls from 400 to 100 records/s. At one second per batch the system can sustain normal traffic while carrying the entire old backlog indefinitely.

The model assumes steady arrivals within each interval, full batches, no failed records in the throughput calculation and a fixed execution duration. It does not benchmark a cloud provider. Replay measured batch distributions and hold times before agreeing to a production limit.

## 4. Translate the cap into runtime controls

For an AWS Lambda and SQS implementation, distinguish the [event source mapping’s maximum concurrency](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html) from the function’s [reserved and provisioned concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html). A queue-specific limit bounds that source’s concurrent invocations. Reserved concurrency allocates and caps capacity for the function. Provisioned concurrency prepares initialized environments to reduce startup latency. It does not create database capacity.

If three queues each allow 40 invocations and share a database, the aggregate could reach 120 unless another control intervenes. Budget all sources, deployment versions and unrelated maintenance jobs. Parallel processing of ten records inside one invocation can multiply database demand again. Verify the maximum simultaneous checkouts per invocation under the real implementation.

Reuse connections where practical, validate stale connections and bound client pools. Warm environments can retain idle connections after an invocation ends. A limit on active invocations does not by itself cap all open sessions. A connection proxy can multiplex short transactions, but long transactions and session-specific state can limit reuse. Measure open connections, active transactions, checkout waits and database CPU separately.

**How would you handle a cold start?** Measure initialization, connection setup, handler time and queue wait independently. Reduce unnecessary initialization and load only what the route needs. Compare latency after idle periods, new deployments and sudden growth. Pay for initialized capacity when the measured latency benefit justifies the standing cost.

## 5. Prevent one record from multiplying the batch

Suppose one of ten records fails twice and succeeds on its third delivery. Retrying the whole batch attempts 30 record operations. Retrying only the failed item attempts 12. The lab checks both paths. The 18 avoided attempts save useful work only if the handler identifies successful records correctly.

For Lambda with SQS, enable the appropriate partial batch response behavior and return failed message identifiers. An exception escaping the handler can fail the entire batch. With FIFO ordering, stop after a failure and report unprocessed records as required to preserve ordering. Review the [AWS batch failure guidance](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html).

Commit the unique dispatch job before reporting success. If execution stops after commit, a repeated delivery finds the same record. Size visibility around processing time, batching delays and retry behavior. Check the remaining execution deadline before starting another expensive operation. Route repeated failures to an owned review process. See [message queue recovery](../06-asynchronous-communication/queues.md).

## 6. Compare cost and decide when to move

For one million useful records in full batches of ten, the model requires 100,000 invocations. At 1 GiB and 500 ms each, that represents 50,000 GiB-seconds of execution before retries and billing adjustments. At an average batch fill of five and unchanged duration, both invocation count and compute double. Multiply by the applicable regional rates and add queue operations, logs, network transfer, database proxies and any pre-initialized capacity.

Compare with a persistent worker pool at the same latency, durability and recovery objectives. Include idle time, minimum redundant capacity, patching and staffing. Measure cost per successfully recorded job. A cheap invocation that repeatedly times out can be expensive per completed obligation.

**Decision.** Start with a queue-triggered worker capped at 40 only if the measured delay fits the product objective and connection behavior matches the assumption. Test a slow database, a deployment during peak and one failed record per batch. If the baseline remains high enough to keep a worker pool busy all day, compare a steady pool with bounded burst capacity. The choice should follow measured cost and recovery behavior.
