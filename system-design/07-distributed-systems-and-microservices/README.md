# Heartbeats when the old worker comes back

[Handbook](../README.md) · [← Change data capture](../06-asynchronous-communication/cdc.md) · [Timing and ownership lab](heartbeat_lab.py) · [Service discovery](discovery.md) · [Consensus algorithms](consensus.md) · [Distributed locking](locking.md) · [Gossip](gossip.md) · [Circuit breaker](circuit-breaker.md) · [Disaster recovery](disaster-recovery.md) · [Tracing](tracing.md)

**Interviewer** — A refund projection worker sends a heartbeat every two seconds. After six seconds of silence, its replacement takes over and records a settled refund. The original worker resumes and writes “retry.” Was the timeout too short?

> It may have been too short for the observed pauses, but increasing it cannot make the write safe. Silence tells the observer it has lost timely evidence of progress. I would use that signal to investigate or initiate recovery. The destination must independently reject an obsolete worker’s write, including a request already in the network when ownership changed.

## 1. Decide what the heartbeat is evidence of

A heartbeat is a periodic signal that an observer expects to receive. The useful question is which component had to work for that signal to arrive. A timer on a dedicated thread may keep firing while every worker waits for a database connection.

| Signal | What a recent observation supports | What can still be broken |
| --- | --- | --- |
| Process heartbeat | A process instance can schedule and send periodic work | Consumer loop deadlocked |
| Broker session heartbeat | The broker recently communicated with a member | Consumer commits stalled |
| Readiness probe | The instance met the configured checks | One tenant or partition cannot progress |
| Durable checkpoint advance | The destination committed some work | Another partition is stuck |
| Synthetic marker observed in the dashboard | The instrumented route carried the marker | Other routes, payload types or tenants have different failures |

In Kubernetes, nodes update Lease objects to report availability to the control plane. A recent node lease does not tell us whether the refund projection has applied order 981. See [Kubernetes Leases](https://kubernetes.io/docs/concepts/architecture/leases/).

**Interviewer** — The [CDC stream](../06-asynchronous-communication/cdc.md) has emitted no refunds for twenty minutes. Should we page?

Check whether committed input exists. If the source is idle, the age of the last real refund grows even when the pipeline is healthy. Insert a low-cost marker into a captured control table, observe its commit and follow it through the same connector, partitioning and projection path. Record a sequence and source identity. Keep markers out of financial totals and notifications. A marker published directly to the broker skips the database and connector, so it cannot establish their health.

For multiple independent partitions, track coverage per path. A marker can overtake an earlier slow event if the consumer processes concurrently. Count it as progress only after the preceding required work has committed. A successful marker in one partition cannot certify the fleet.

## 2. Put a clock on suspicion

Use the observer’s monotonic clock to measure silence since the last accepted arrival. Include a process incarnation and increasing sequence so a duplicated or reordered heartbeat cannot repeatedly reset the timer. A restarted process needs a new incarnation. A sender timestamp can help diagnostics, but comparisons across machines require a known clock-error bound.

Assume two-second sends, a six-second silence threshold and checks every 500 ms. The observer last received a heartbeat at second 6. Under ideal scheduling it suspects the worker at second 12. A crash just after the last heartbeat takes roughly six seconds to detect. A crash just before the next scheduled heartbeat takes roughly four. A periodic check can add nearly another half second. Queued messages, jitter and observer pauses change those bounds.

| Observer time | Paused worker | Crashed worker | Observer evidence |
| ---: | --- | --- | --- |
| 6 s | Sends heartbeat | Sends heartbeat | Same recent arrival |
| 8 s | Paused | Stopped | First expected signal missing |
| 10 s | Paused | Stopped | Still indistinguishable |
| 12 s | Paused | Stopped | Both suspected under a six-second threshold |
| 13 s | Sends again | Stopped | Timely evidence returns for only one |
| 14 s | Sends again | Stopped | Eight-second threshold would now suspect the crashed worker |

Run `python3 system-design/07-distributed-systems-and-microservices/heartbeat_lab.py`. The [exercise](heartbeat_lab.py) uses deterministic arrivals and processes an arrival before checking the deadline at the same tick. Six seconds produces a one-second false suspicion on the pause trace. Eight seconds avoids it but delays crash detection by two seconds. A longer pause can defeat either setting.

## 3. Select the timeout from the recovery budget

Suppose the service must resume processing within 20 seconds. Allocate three seconds to a coordinated ownership transfer, four to restore state, two to reconnect and three to verify the first successful commit. That leaves eight seconds for detecting the failure, including monitor scheduling. An eight-second timeout already consumes the entire remaining allowance before check jitter.

Collect interarrival distributions at the observer under peak CPU, memory pressure, deployments, network delay and storage stalls. Measure false suspicions per worker-day and unnecessary transfers per incident. Track the detector’s own scheduling delay. If the observer pauses, it can wake up believing the whole fleet failed simultaneously.

**Why not use the 99.9th percentile directly?** At 10,000 workers sending every two seconds, the observer receives about 432 million intervals per day. Even a 0.1% tail represents roughly 432,000 intervals daily if the measured distribution holds. That is a count of candidate long gaps, not distinct outages. Consecutive samples and shared network disruptions are correlated. Replay real traces and measure actual transitions before mapping a percentile to a paging policy.

A fixed timeout is easy to reason about when timing is stable. An adaptive detector can estimate how surprising the current silence is under recent arrivals. For example, a phi accrual score of 3 corresponds to a modeled tail probability of 0.001 for that gap. It does not establish a 99.9% probability that the process died. Bound adaptation so a deteriorating system cannot keep stretching detection beyond its recovery target.

## 4. Separate suspicion from authority

```mermaid
sequenceDiagram
    participant A as Worker A
    participant O as Observer
    participant C as Coordinator
    participant S as Guarded store
    participant B as Worker B
    A->>O: Heartbeat for generation 7
    O->>C: Suspect A after silence
    C->>S: Transfer generation 7 to 8 atomically
    S-->>C: Ownership changed
    C->>B: Grant generation 8
    B->>S: Publish settled with 8
    A->>S: Delayed publish retry with 7
    S-->>A: Reject obsolete generation
```

A timeout may justify removing an instance from routing or beginning an election. It must not allow every isolated observer to appoint its own writer. Use a single authoritative ownership protocol. In this example, the ownership generation and the protected record are in one transactional store. Only the authorized coordinator can advance the generation. The worker supplies its assigned generation with every mutation.

```sql
UPDATE projection_partition
SET checkpoint = :new_position, summary = :new_summary
WHERE partition_id = :partition
  AND owner_generation = :assigned_generation
  AND checkpoint = :expected_previous_position;
```

This simplified row represents one partition’s state. A zero-row result requires the worker to stop and recheck ownership or progress. For a projection spanning many rows, lock and verify the ownership record in the same transaction as the writes and checkpoint. A separate ownership read followed by an unconditional update leaves a race. Validate that every background writer and repair path follows the same protocol.

**Subtle boundary.** A store that remembers only the largest token seen on a data write can still accept generation 7 after a coordinator issues 8 but before worker B first writes. Here the transfer itself advances the protected store’s generation before B is authorized. The lab rejects A both before and after B’s first publication. Compare the broader [fencing token design](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html).

A generation protects against prior owners. It cannot distinguish two operations within the same generation. The expected checkpoint in the SQL guards that separate ordering problem. Nor can a database generation withdraw an external payment request already sent. Keep the stable refund ID and [reconcile uncertain outcomes](../06-asynchronous-communication/queues.md).

## 5. Diagnose three incidents that look similar

| Observations | First hypothesis to test | Response |
| --- | --- | --- |
| Heartbeats continue, input grows, checkpoint frozen | Timer thread healthy while workers are blocked | Inspect pool waits, oldest in-flight task and partition ownership |
| Many unrelated workers disappear from one observer, other observers see them | Observer pause or shared network path failure | Cross-check independent observers and limit simultaneous replacements |
| Heartbeats disappear, new owner starts and old worker returns | Long pause or temporary isolation | Reject the obsolete generation and require fresh assignment before work resumes |

Keep liveness and readiness actions distinct. A worker unable to reach a shared dependency may need to stop taking new work. Restarting every affected instance can turn a dependency outage into a reconnect storm. Require evidence of sustained recovery before restoring normal traffic and stagger retries across workers.

## 6. Verify the design under failure

1. Pause a worker immediately after it reads ownership. Transfer ownership, then resume the original worker before the replacement’s first write. Verify rejection at the destination.
2. Repeat after the replacement commits. Confirm the checkpoint never moves backward and no duplicate external action occurs.
3. Keep the heartbeat loop running while blocking processing. Confirm the progress alarm detects the stalled partition.
4. Pause the observer and delay heartbeat packets. Verify that duplicate sequences and obsolete incarnations cannot clear suspicion for a replacement.
5. Remove access to the ownership authority. Measure how long commands wait and verify that two competing writers cannot both acquire authority.

The Python exercise models timing traces and guarded writes. It assumes an atomic coordinator decision and does not implement network delivery, real leases or distributed consensus. The last three tests require a deployed system.

**Decision.** I would tune the timeout against observed pauses and recovery time, use an independent progress signal for customer freshness and make safe ownership transfer a property of the write path. A recovered heartbeat can restore confidence in connectivity. Restoring write authority requires a separate decision.
