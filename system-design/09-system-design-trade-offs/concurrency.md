# Concurrency vs parallelism when eighty workers perform like forty

[Handbook](../README.md) · [← Scaling](scaling.md) · [Scheduling lab](concurrency_lab.py) · [Long polling vs WebSockets →](transports.md)

**Interviewer** — A refund worker validates a command for 10 ms of CPU time, then waits 90 ms for an external lookup. We have four cores, ten worker slots and a backlog. One team wants eight cores. Another wants 500 concurrent requests. Which proposal do you approve?

> I would first measure where the ten slots spend their time. If each holds one job across both stages, they can complete about 100 jobs/s while consuming roughly one core on average. More cores alone cannot fix that limit. I would increase in-flight work in measured steps, check the provider’s quota and stop when latency or the next resource becomes the constraint.

## 1. Ask what can overlap

Concurrency describes how many operations can be in progress over overlapping intervals. Parallelism describes work executing simultaneously. A single core can advance several requests by switching to runnable work while others await responses. Four available cores can run four independent CPU stages at the same time if the runtime and workload permit it.

| Question | Unit | Evidence |
| --- | --- | --- |
| How much work have we admitted? | Jobs in progress | Active handlers, pending futures and checked-out permits |
| How much work is runnable? | Tasks waiting for CPU | Scheduler queue, throttling and runnable time |
| How much executes at once? | Active execution resources | CPU seconds consumed per wall-clock second |
| How much useful work finishes? | Distinct completed jobs/s | Durable outcomes excluding duplicate attempts |

A worker slot here is a logical admission permit. An asynchronous handler may release its execution thread while retaining the permit, request state and a network connection. A thread count alone cannot tell us the concurrency limit. Draw the lifetime of each scarce resource before changing the pool.

## 2. Derive independent capacity ceilings

Assume CPU demand of 0.010 seconds per job, an independent wait of 0.090 seconds, no other overhead and a slot held from admission until completion.

```text
ideal slot ceiling = slots / (CPU seconds + wait seconds)
ideal CPU ceiling  = usable cores / CPU seconds
useful throughput cannot exceed the smallest applicable ceiling
```

Ten slots give 10 / 0.100 = 100 jobs/s. Four cores give 4 / 0.010 = 400 jobs/s. To keep four cores continuously busy under this ideal workload takes 400 × 0.100 = 40 jobs in progress on average. Of these, roughly four execute CPU work and 36 await I/O. This is a saturation estimate. Running continuously at the ceiling leaves no room for bursts, garbage collection or slower responses.

**What if the provider permits only 250 lookups/s?** One lookup per job makes 250 jobs/s the next ceiling. At that rate the workload needs 2.5 CPU cores and about 25 concurrent jobs on average. A concurrency limit alone cannot enforce the quota. If the provider gets faster, the same slots can issue more requests per second. Apply a rate budget independently, including retries.

## 3. Run the scheduling experiment

Run `python3 system-design/09-system-design-trade-offs/concurrency_lab.py`. The [scheduler](concurrency_lab.py) starts with 1,000 waiting jobs. Each takes the earliest available slot, waits for a free core, executes for 10 ms and keeps the slot during its external wait. Other jobs can use that core immediately. Time starts with all resources free and ends when the final response returns.

| Slots | Cores | Time for 1,000 jobs | Completions/s |
| ---: | ---: | ---: | ---: |
| 1 | 1 | 100,000 ms | 10.00 |
| 10 | 1 | 10,090 ms | 99.11 |
| 40 | 1 | 10,090 ms | 99.11 |
| 10 | 4 | 10,020 ms | 99.80 |
| 40 | 4 | 2,590 ms | 386.10 |
| 80 | 4 | 2,590 ms | 386.10 |

The ten-slot, four-core run starts faster than the one-core run, but both spend most of the batch limited by slot availability. At forty slots the four cores stay busy through the CPU portion of the workload. The last 90 ms is the wait for the final response. That explains why a finite batch averages 386.10/s instead of reaching the 400/s steady-state ceiling.

**Why do eighty slots tie forty?** After four cores are continuously occupied, extra admitted tasks wait for CPU. They can consume more memory without shrinking the batch’s completion time. If each admitted job retains 2 MiB of buffers, allowing eighty instead of forty can add 80 MiB of resident data before runtime overhead.

Change the external wait to 190 ms. At forty slots the batch takes 5,090 ms, about 196.46 jobs/s. CPU demand per job has not changed. Recovering the ideal 400/s would now require about eighty concurrent jobs. Before increasing the limit, verify that the provider can absorb that load. A latency increase caused by saturation can worsen when clients send more work.

The model assumes identical jobs, ideal scheduling, unlimited independent I/O and no retries. It is a deterministic capacity exercise. It cannot predict a production latency percentile.

## 4. Separate parallel requests from a faster single request

Suppose a settlement report takes 200 ms on one core. Of that, 50 ms is serial coordination and 150 ms can be divided into independent partitions.

| Execution resources | Ideal elapsed time | Ideal speedup |
| ---: | ---: | ---: |
| 1 | 200 ms | 1.00× |
| 2 | 125 ms | 1.60× |
| 4 | 87.5 ms | 2.29× |
| 8 | 68.75 ms | 2.91× |

Even unlimited workers leave the 50 ms serial portion. If partitioning and merging cost another 20 ms, the four-core result becomes 107.5 ms and misses a 100 ms target. This is the practical use of Amdahl’s law. Measure the serial fraction, partition skew and merge overhead before funding more parallel execution.

Four independent requests on four cores may improve aggregate throughput while each request still takes 200 ms. Giving one request all four cores can improve its latency while making the next three wait. Compare both policies under the same arrival trace. Use [distributed tracing](../07-distributed-systems-and-microservices/tracing.md) to establish which branches delay the response.

## 5. Preserve the business invariant under concurrency

Two workers read 3,000 refundable cents and independently approve 2,000 each. That race is possible on one core if the first worker yields between its read and update. Parallel execution is unnecessary for a lost update.

Perform the balance check and reservation inside a single conditional mutation, and persist the operation identity in the same transaction. Parallelize across independent orders. If the application holds one merchant-wide lock for 100 ms across a provider call, that merchant can complete at most ten serialized operations/s. More workers add lock wait. Move the external call outside the critical section and use a durable dispatch record. See [distributed locking](../07-distributed-systems-and-microservices/locking.md).

**What does an asynchronous runtime change?** An event loop can manage many pending network operations with few platform threads. Blocking that loop with a long CPU task delays unrelated completions. Move heavy transformations to a bounded execution pool. In a thread-per-task implementation, cheap waiting tasks can still overwhelm the database. Bound database checkouts and provider calls explicitly in either design.

## 6. Make the production decision

At a target of 300 completed jobs/s, the original workload needs three CPU cores on average. Four cores would run at about 75% before background work. If the operating target is 65%, the arithmetic minimum is ceiling(3 / 0.65) = five equivalent cores. Thirty average in-flight jobs follow from the 100 ms service demand. Neither five cores nor thirty slots guarantees the tail objective.

1. Replay the measured job mix at ten, twenty, forty and eighty permits while holding CPU capacity fixed. Track useful completions, admission wait, runnable time, memory and provider throttles.
2. Hold permits fixed and vary core allocation. Verify whether additional CPU changes the sustained completion rate.
3. Double dependency latency, inject a hot order and force retries. Isolate constrained dependencies with separate permits and bounded queues. Include original acceptance time when measuring delay.
4. Stop increasing concurrency when throughput flattens, the latency budget breaks or another customer’s workload loses capacity. Reduce intake or defer eligible work before queues grow without bound.

**Recommendation.** Test forty slots on the current four cores before purchasing hardware. If the provider caps us at 250/s, negotiate capacity or revise the target. If the 300/s target and 65% CPU ceiling are firm, add measured CPU capacity as well. The next chapter applies the same distinction to [thousands of waiting clients](transports.md).
