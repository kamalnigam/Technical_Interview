# Stateful vs stateless design when a replacement worker loses 1,200 cents

[Handbook](../README.md) · [← Batch vs stream processing](processing.md) · [Checkpoint exercise](state_lab.py) · [Strong vs eventual consistency →](consistency.md)

**Interviewer** — A replacement worker restores a valid snapshot and reads the broker’s last committed position. Both checks pass. The report now shows 1,800 cents instead of 3,000. The team proposes making every worker stateless. Would that prevent the error?

> I would check whether the snapshot and the input position describe the same completed work. A snapshot through movement 2 paired with a cursor through movement 4 silently skips two movements. Moving the total to a database helps only if we also move the progress record into a transaction that protects the total. First decide which component owns that guarantee.

## 1. Specify the boundary at which state matters

Call an API instance stateless for a request if another eligible instance can process the next request without recovering private history from the first. Call a processor stateful when its next correct decision depends on remembered information from earlier inputs. Both descriptions can apply to the same product at different boundaries.

| State | Authority and lifetime | What may be lost on instance failure? |
| --- | --- | --- |
| HTTP request parsing and a connection pool | Process lifetime | Recreate the pool and resolve uncertain requests by identity |
| Buyer’s unsent draft | Client until submission or a durable draft service | Depends on the product’s cross-device and offline promise |
| Approved refund receipt | Durable order ledger | No acknowledged receipt within the agreed failure scope |
| Running merchant total | Rebuildable projection plus matching source position | Local copy, if a verified recovery path fits the deadline |
| WebSocket connection | One gateway process | Connection may drop, durable notification progress must survive |
| Dashboard cache | Disposable copy with a freshness deadline | Entries may disappear if the source can absorb recovery traffic |

A stateless API can use a database. A stateful worker can be replaced. The distinction is the recovery work required before the replacement can serve correctly. A local cache that may be discarded is different from an in-memory deduplication set whose loss causes another refund.

**Why not use sticky sessions?** Affinity can improve locality. It cannot reconstruct an abandoned shopping cart after the owner disappears. If a buyer must recover a draft on another device, persist the draft under the buyer’s identity and resolve concurrent edits explicitly. If losing the draft is acceptable, local storage may be simpler.

## 2. Compare three ways to calculate a running total

| Design | Processing step | Main operational cost |
| --- | --- | --- |
| Stateless handler with external state | Atomically claim movement ID and update the aggregate in a store | Network round trips, contention and database availability |
| Partition-local stateful worker | Route each key to its owner, apply locally and checkpoint with input progress | Assignment, restore time, fencing and replay retention |
| Recompute from immutable history | Read the required range and aggregate on demand | Repeated scan cost and longer response time |

For 2,000 movements/s, a transactional update per movement implies 2,000 operations/s before duplicates and retries. At 8 ms mean database occupancy that is about 16 concurrent operations across independent keys. One merchant may dominate. If its aggregate row is exclusively locked for 8 ms per update, that single row can handle at most about 125 serial updates/s before overhead. Extra application instances do not remove that bottleneck.

For an additive report, separate partial totals by merchant and bucket, then merge them at a common input boundary. For a hard spending cap, independent buckets could overspend. Keep a serialized owner or allocate non-overlapping rights. The arithmetic operation may look identical while the business invariant changes the architecture.

## 3. Reproduce the checkpoint mismatch

Run `python3 system-design/09-system-design-trade-offs/state_lab.py`. The [exercise](state_lab.py) uses the five distinct movements from the [daily close](processing.md) after filtering out the next day and eliminating duplicates. The fixture assigns consecutive positions to one ordered stream.

| Position | Movement | Running total |
| ---: | ---: | ---: |
| 1 | +1,200 | 1,200 |
| 2 | +800 | 2,000 |
| 3 | +500 | 2,500 |
| 4 | +700 | 3,200 |
| 5 | −200 | 3,000 |

A snapshot contains 2,000 cents through position 2. The worker later reaches position 4 in memory. The broker records 4, but the process dies before another snapshot completes. Position 5 is waiting. Consider three recovery choices.

| Restored total | Last applied position used | Replay | Result |
| ---: | ---: | --- | ---: |
| 2,000 | 2 | +500, +700, −200 | 3,000 |
| 2,000 | 4 | −200 | 1,800 |
| 3,200 | 2 | +500, +700, −200 | 4,200 |

The first row recovers from the snapshot’s own position. The second combines old state with newer progress. The third is a different failure injection using newer state with older progress. All results are numerically plausible. Checking that the worker reached position 5 would miss both errors.

The script writes a temporary JSON checkpoint, discards the in-memory result and restores from an in-memory retained log. It also removes movement 3 and verifies that restoration stops. A real source may use sparse offsets or opaque resume tokens. Use its continuity and retention guarantees instead of assuming every integer exists. The example does not implement a distributed checkpoint protocol or atomic file publication.

## 4. Design the recovery unit

For a database-backed projection, update the aggregate and its progress record in one transaction. If a queue delivers a record twice, recognize the stable movement identity in that transaction. The [SQLite CDC lab](../06-asynchronous-communication/cdc.md) demonstrates rollback and replay across a local commit.

For a partition-local processor, retain a recoverable checkpoint containing or referencing the following information.

- The immutable state snapshot, schema version, checksum and transformation version.
- The source identity, partition set and matching resume positions, with an explicit last-applied or next-to-read convention.
- Pending windows, timers and deduplication records required to reproduce the output.
- A completed checkpoint manifest and enough metadata to restore the correct key ranges under a new assignment.

Write immutable checkpoint objects, validate them and publish a completed manifest only after every required part is available. Keep the previous complete generation until the replacement is verified. If a process dies halfway through a new generation, recover the older complete one. For a processor joining payments and returns, independently selected latest offsets can describe incompatible inputs. Use an engine-supported consistent checkpoint that accounts for records in transit. See [Apache Flink’s stateful stream processing overview](https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/stateful-stream-processing/).

**What about the output?** Replaying from position 2 may reissue results already visible through position 4. A versioned upsert can reject an older total. An append-only payment instruction needs a stable operation identity and external reconciliation. Restoring internal state alone cannot make an external provider forget a request. For a full rebuild, publish to a separate generation and suppress historical side effects.

## 5. Derive the checkpoint interval from the recovery target

Assume one partition receives 2,000 movements/s. A replacement processes 5,000/s while new records continue arriving. Detection and assignment take ten seconds. Restoring the snapshot takes twenty seconds. The service must reach current input within ninety seconds of failure.

If the last usable checkpoint is 45 seconds old at failure, it lacks 90,000 movements. Another 60,000 arrive during detection and restore. Replay starts 150,000 movements behind. Net catch-up is 3,000/s, so it takes 50 more seconds. Total recovery is 80 seconds, leaving ten seconds for variation and validation.

```text
fixed delay = detection + assignment + snapshot restore
recovery = fixed delay + arrival rate × (checkpoint age + fixed delay)
                         / (replay rate − arrival rate)
```

Solving the same equation for a 90-second limit gives a maximum checkpoint age of 60 seconds with no margin. A scheduled checkpoint every minute can exceed that bound because the latest checkpoint may still be uploading, may fail or may be unusable. Alert on the age of the latest **restorable** checkpoint. If replay rate falls to the arrival rate, no checkpoint interval can eliminate an existing backlog while arrivals continue.

At 200 MiB/s effective restore throughput, a twenty-second transfer allowance supports at most 4,000 MiB before initialization. A 20 GiB partition needs over 102 seconds for transfer alone. Reduce partition size, stage a warm replica or change the recovery objective. Repeat the calculation during simultaneous restores when workers compete for the same storage bandwidth.

## 6. Plan a safe handoff

Stop new ownership grants to the old worker, fence its writes, establish the replacement’s authority and restore from a verified boundary. During a planned move, drain the old worker and capture a final checkpoint first where possible. Route reads to the replacement only after it meets the freshness target. A delayed old process must fail its [generation check](../07-distributed-systems-and-microservices/locking.md) even if it still has local state.

A Kubernetes [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) can give a replica stable identity and storage association. It cannot determine whether the mounted data matches broker progress. A replaceable deployment can also host a stateful processor when an external runtime owns partition assignment and recovery.

**Recommendation.** Keep the buyer-facing API stateless across requests. Use external transactional state for approvals and a checkpointed projection where repeated local aggregation justifies it. Require a restore drill with a failed snapshot, expired history, a delayed old worker and a slow restore. Compare recovered totals at a known cutoff with the independent batch result. A healthy process and a current cursor are insufficient evidence of a correct recovery.
