# Vertical vs horizontal scaling when a zone disappears

[Handbook](../README.md) · [← Fifteen decisions](README.md) · [Fleet calculator](scaling_lab.py) · [Concurrency vs parallelism →](concurrency.md)

**Interviewer** — The returns API must sustain 12,000 requests/s after losing any one of three zones. We can upgrade existing instances or buy more small ones. The database team gives us 210 sessions. Which proposal should we approve?

> I would compare complete fleets at the same latency objective and failure tolerance. With the assumed 55/45 traffic split after an outage, six large instances cost less than eighteen small ones. If operations must also drain a surviving instance during that outage, I would choose twenty-one small instances under the current pool settings. Nine large instances would exceed the database allowance. The maintenance requirement changes the purchase.

## 1. Establish the bottleneck before scaling

Vertical scaling gives one instance more CPU, memory or I/O capacity. Horizontal scaling distributes work across more instances. A resilient deployment usually combines both. Changing instance size does not remove the requirement to place independent copies across failure domains.

| Observation under load | First experiment | Reason to change direction |
| --- | --- | --- |
| CPU saturation on independent requests | Compare an extra instance with the next larger size | A shared dependency may saturate before application CPU does |
| Large working set repeatedly misses memory | Add memory to one instance and measure physical reads | Replicating the same undersized cache can multiply misses |
| One request must process a large in-memory object | Test a larger worker or divide the operation explicitly | A load balancer cannot split one indivisible request |
| One order balance serializes updates | Measure lock hold time and remove remote work from the critical section | Additional writers can increase contention |
| Queue grows while workers wait on a provider quota | Bound attempts and isolate retry work | More workers cannot raise the provider’s limit |

Ask for throughput at an acceptable p99, error rate and sustained utilization. A machine processing 5,000 requests/s while violating the customer deadline is not a 5,000 requests/s planning unit. Use the same payload distribution, cache state, connection settings and test duration for each candidate.

## 2. Compare discrete fleet sizes

The numbers below are hypothetical inputs for a stateless API. They are not vendor benchmarks or current cloud prices. Assume each zone has the same number of instances. Healthy instances within a zone balance evenly. The safe throughput already includes per-instance operating headroom.

| Shape | Safe requests/s per instance | Relative cost/hour | Maximum database sessions per instance |
| --- | ---: | ---: | ---: |
| Small | 1,200 | 1.0 | 10 |
| Large | 3,400 | 2.8 | 24 |

The large shape offers 2.83 times the throughput at 2.8 times the price. Per-unit efficiency is close. Rounding and traffic placement determine most of the difference.

After any zone loss, let the busier of the two remaining zones receive 55% of requests. Provision for the busiest zone because we do not know which zone will fail. Add one extra instance **per zone** only in the scenario where a node may also be unavailable in the busier survivor.

```text
busy-zone demand = peak requests/s × busiest surviving share
instances per zone = ceiling(busy-zone demand / safe rate) + extra unavailable nodes
fleet count = 3 × instances per zone
maximum sessions = fleet count × per-instance pool limit
```

At 12,000 requests/s, demand in the busiest survivor is 6,600/s. Five small instances would handle only 6,000/s, so each zone needs six. Two large instances handle 6,800/s. That leaves 600/s of spare safe capacity on the small option and 200/s on the large option in that zone.

| Assumption | Small fleet / hourly cost / sessions | Large fleet / hourly cost / sessions | Decision under a 210-session cap |
| --- | --- | --- | --- |
| 12,000/s, even split | 15 / 15.0 / 150 | 6 / 16.8 / 144 | Small costs less if the split holds |
| 12,000/s, 55/45 | 18 / 18.0 / 180 | 6 / 16.8 / 144 | Large costs less |
| 12,000/s, 60/40 | 18 / 18.0 / 180 | 9 / 25.2 / 216 | Only small fits |
| 12,000/s, 55/45 plus one unavailable node | 21 / 21.0 / 210 | 9 / 25.2 / 216 | Small fits exactly |
| 13,600/s, 55/45 | 21 / 21.0 / 210 | 9 / 25.2 / 216 | Small fits exactly |

Run `python3 system-design/09-system-design-trade-offs/scaling_lab.py`. The [calculator](scaling_lab.py) uses exact fractions before rounding the instance count. The session test covers the full provisioned fleet, including periods when all zones are online. The model excludes temporary deployment overlap.

## 3. Calculate exactly when the recommendation flips

**Interviewer** — Sales forecasts 3% more traffic. Do we still buy six large instances?

At a 55% share, two large instances per zone support a total peak of 6,800 / 0.55 ≈ 12,363.64/s. The largest whole-number rate that fits is 12,363/s. At 12,364/s the symmetric plan needs three large instances per zone. A 3% increase produces 12,360/s. It technically fits but leaves only two requests/s of modeled margin in the busiest zone. Relying on that forecast precision would be difficult to defend.

Six small instances per zone support 7,200 / 0.55 ≈ 13,090.91/s. The script tests both boundaries at consecutive integer rates. From 12,364 through 13,090/s, the existing eighteen-small plan fits while the large option requires a new capacity step.

**What if we reduce the large pool from 24 to 23?** Nine instances would then request at most 207 sessions and clear the connection test. Repeat the throughput benchmark. The 3,400/s figure came from the original pool configuration. A lower limit may increase connection wait and invalidate the assumed safe rate. The revised large fleet also costs 25.2 units/hour versus 21 for the small alternative.

## 4. Check the shared database independently

Suppose 20% of requests use one connection for an average of 40 ms. At 12,000 requests/s, the database sees 2,400 checkouts/s and about 96 concurrent checkouts on average. In the busiest surviving zone, 6,600 × 0.20 × 0.040 = 52.8 average checkouts.

That second calculation challenges our initial recommendation. Two large instances have only 48 pool slots in that zone. Even though 144 sessions fit the fleet-wide budget, the local pools cannot sustain 52.8 busy connections on average. Six small instances have 60 slots there. They clear the arithmetic floor but still need a tail-latency test.

This is a **changed workload assumption**. If the original benchmark really included this exact database mix and hold time, its large-instance throughput claim would contradict the measured pool limit. Investigate whether the hold time increased, the checkout fraction changed or the benchmark used a different pool. At 48 slots and 1,320 checkouts/s, mean hold time must be below roughly 36.4 ms to leave any slack.

The script checks pool ceilings. It does not simulate checkout queuing. Use database wait histograms, active transactions, CPU, storage latency and [writer capacity](../04-database-fundamentals/scaling.md) to determine whether increasing a pool simply moves the queue into the database.

## 5. Price scaling time and deployment overlap

**Can autoscaling replace idle capacity?** Assume a failed zone leaves the service 2,000 requests/s short. Detection, provisioning and warm-up take 90 seconds. The deficit reaches 180,000 requests. For an interactive API, many callers will time out long before the backlog clears. For durable asynchronous work, an extra 1,000 useful completions/s would take another 180 seconds to clear that backlog after the deficit stops.

Keep enough warm capacity for the failure the service promises to absorb immediately. Use automatic scaling for slower changes, scheduled capacity for predictable peaks and admission control for overload. Measure time from demand change to **useful** capacity, including registration, connection initialization and cache warming. Review [service discovery and draining](../07-distributed-systems-and-microservices/discovery.md) before assuming a newly launched process can take a full share.

A 21-small fleet already reserves all 210 potential database sessions. Adding one replacement before its predecessor drains raises the ceiling to 220. A rollout may need a bounded connection proxy, a tested smaller pool or a drain-before-add sequence. The last option spends redundancy. Verify whether a zone failure during that rollout remains within the specified failure budget.

## 6. Make the purchase reversible

1. Replay the same peak trace on both shapes. Capture useful completions, p99, database checkout time, CPU and cost per thousand successful requests.
2. Remove each zone in turn. Measure the actual busiest surviving share and per-instance skew. Repeat with long-lived connections and a cold cache.
3. Drain one additional instance if the maintenance contract requires it. Check whether database sessions remain inside the allowance throughout replacement.
4. Test a slower database and compare observed checkout demand with the 52.8-slot counterexample. Stop expanding a shape if the original safe rate no longer holds.
5. Shift traffic gradually while retaining a tested reversal path. Include cross-zone transfer, licensing, operational effort and minimum billing commitments in the final cost comparison.

**Recommendation.** Under the original rates and a validated 55/45 split, six large instances are the lowest-cost of the two feasible plans. Under the slower database example, I would withhold approval for that shape until pool behavior is resolved. If maintenance during zone loss is mandatory, test twenty-one small instances and a rollout that cannot exceed 210 sessions. These are different commitments, so record which one the business is buying.
