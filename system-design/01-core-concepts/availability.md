# Availability when checkout loses its writer

[Handbook](../README.md) · [← Scalability](README.md) · [ACID transactions →](../04-database-fundamentals/acid.md) · [Budget calculator](availability.py) · [Reliability](reliability.md)

**Interview challenge** — The database team reports a successful 45-second failover. The storefront served every page. The checkout team says the monthly availability objective is already lost. Who is right?

> All three statements can be true. I would ask how many distinct buyers’ operations missed the promised deadline, which acknowledged reservations survived, and whether the replacement writer can take full traffic safely. A failover stopwatch tells me when a server changed roles. My customer objective measures when buyers could get a trustworthy decision.

This is a hypothetical continuation of the [flash sale](README.md). The retailer promises a definitive reservation decision within one second for 99.9% of eligible operations over a rolling 30-day window. The peak is 1,200 new reservation operations per second. These numbers are exercise inputs.

## 1. Negotiate what counts before calculating nines

Give each logical reservation a stable key scoped to the buyer. Start the clock at the first valid submission. A retry inherits the original deadline. At the gateway, record the final response completion, then compare it with client-side observations to find disconnects and DNS or routing failures invisible to the gateway. Use synthetic probes for paths with no arrivals. Do not mix probe volume into a customer denominator without an explicit weighting rule.

| Customer outcome | Count for the one-second objective | Reason |
| --- | --- | --- |
| Confirmed at 820 ms after a retry | One good operation | The same intent completed in time |
| Honest sold-out response at 90 ms | One good operation | A valid business decision was delivered |
| HTTP 200 with a generic “processing” body | Bad | No definitive decision |
| Overload rejection of a valid request | Bad | The platform could not serve the intended load |
| Committed at 200 ms, reply lost, status recovered at 4 s | Bad | Recovery protects correctness but misses the deadline |
| Malformed request | Outside this denominator | Track contract failures separately and audit exclusions |

Keep an independent correctness check for duplicate confirmations, overselling and acknowledged orders lost after promotion. Treat any such event as an incident even if the aggregate objective passes. Track sold-out rates against inventory to catch a broken implementation that returns a fast refusal to everyone.

Instrument at two levels. Per-attempt counters diagnose a retry storm. A deduplicated outcome stream computes the customer indicator. Assign operations to the time of first submission, finalize after the deadline and handle late telemetry explicitly. A vanished completion record must not quietly remove its request from the denominator. Never emit a buyer or token as a metric label.

## 2. Turn the objective into a launch decision

Assume 120 million eligible operations in the window, including the incident. Before this event, 70,000 other operations missed their deadline. Freeze the denominator for comparison. In a live rolling window both the numerator and denominator change as cohorts age out.

- Allowed bad operations = 120,000,000 × 0.001 = **120,000**.
- Remaining before the incident = 120,000 − 70,000 = **50,000**.
- A complete interruption at peak consumes that remainder in **41.67 seconds** if every affected operation misses its deadline.

| Scenario | Additional bad operations | Budget left | Window success |
| --- | ---: | ---: | ---: |
| 45 s at peak | 54,000 | −4,000 | 99.896667% |
| Same 45 s at 40 operations/s | 1,800 | 48,200 | 99.940167% |
| 25% affected at peak for 45 s | 13,500 | 36,500 | 99.930417% |
| Full peak incident plus 60 s at 10% failures | 61,200 | −11,200 | 99.890667% |

Run `python3 system-design/01-core-concepts/availability.py` from the repository root. The model counts disjoint cohorts by start time. A brief interruption can spare requests rescued before their deadline. Conversely, work already in flight can fail too. Use measured outcomes in the incident report.

**Interviewer — Doesn't 99.9% allow 43.2 minutes a month?** That is the time allowance for a 30-day, time-based indicator. The same conversion for a request indicator assumes uniform arrivals and a complete outage. In this workload an off-peak second and a launch second have very different consequences. I would reserve some budget for unrelated failures and choose a recovery target materially below 41.67 seconds, then prove it in a rehearsal.

## 3. Draw the actual dependencies

```mermaid
flowchart TD
    G[Checkout gateway] --> S[Reservation service]
    S --> W[(Writer in zone A)]
    W -->|Synchronous WAL flush| B[(Standby in zone B)]
    W -.->|Async copy| C[(Recovery copy in zone C)]
    W --> O[Committed outbox]
    O -.-> P[Publisher and notifications]
    F[Failover controller] -->|Fence former owner| W
    F -->|Promote eligible copy| B
```

A reservation requires the gateway, service, writable database and configured durability acknowledgments. Email delivery is outside the critical path. A blocked publisher can still fill storage, so monitor outbox age and disk headroom. A dependency can become critical over time even when no request waits for it.

For a rough planning bound, three required independent components at 99.99% each give 0.9999³ ≈ 99.970003% simultaneous availability. That model assumes aligned definitions and independence. Shared DNS, credentials, control planes and deployments can make failures correlated. Two replicas behind one broken routing rule offer no alternative path. Measure the joint customer outcome and rehearse common causes.

**The uncomfortable design flaw.** With one required synchronous standby, losing B can stall commits while A is healthy. Promoting B after losing A leaves B without its previous protection. If the promise requires a second durable copy for every new acknowledgment, allow time to establish another eligible replica before declaring recovery. An asynchronous C is not automatically safe to promote. For a tighter target, price a second eligible synchronous candidate in a third zone, and test selection of a survivor that contains every acknowledged commit. A voting majority in a separate control plane cannot establish which data is durable.

## 4. Give the incident commander a sequence

Suppose the observed critical path consists of eight seconds of detection, seven of fencing, twelve of recovery and promotion, eight of routing and pool replacement, and ten of controlled traffic restoration. These illustrative serial stages total 45 seconds. Measure overlap with timestamps in a real drill. Database promotion finishes at second 27, leaving 18 seconds of customer impact.

| Elapsed | Owner and action | Evidence before proceeding |
| --- | --- | --- |
| 0–8 s | On-call compares failed transactional probes, connection errors and zone reachability | Distinguish a dead writer from an isolated observer |
| 8–15 s | Platform controller revokes the old writer’s ability to accept writes | Independent fencing confirmation, including old pooled sessions |
| 15–27 s | Database operator selects a safe survivor, replays required WAL and promotes | Correct timeline and durable commit evidence. No unsafe fallback to a lagging copy |
| 27–35 s | Application team replaces stale connections and checks durability policy | A keyed test write commits and its status can be read through the application |
| 35–45 s | Incident lead restores traffic in steps | No diverging outcomes, stable pool wait, deadline success and acceptable queue age |

This optimistic timeline assumes protection for new commits is ready by second 35. If the team cannot prove fencing or establish the required replica, keep confirmation closed and report the longer outage. Serving a cached catalogue is useful degradation. It earns no credit toward successful reservation decisions.

After recovery, reconcile request keys, stock changes and outbox events before releasing uncertain downstream effects. Rejoin the old writer only as a verified follower of the chosen timeline. Avoid an immediate second role switch just to restore the preferred zone. PostgreSQL describes the operational responsibilities in its [failover guidance](https://www.postgresql.org/docs/18/warm-standby-failover.html).

## 5. Monitor burn and contain the incident

Burn rate is observed bad fraction divided by the allowed bad fraction. At a 0.1% allowance, a 1.44% error fraction burns at 14.4 times the sustainable rate. A common starting page condition is burn above 14.4 in both the preceding hour and five minutes. The short window checks whether the problem is ongoing. The often quoted 2% budget cost for that hour assumes the hour carries 1/720 of the monthly traffic. Compute actual lost operations during a sale. See [Google SRE on multi-window alerts](https://sre.google/workbook/alerting-on-slos/).

A 45-second failure can exhaust the remaining budget before a long-window alert is evaluated. Pair the SLO alert with fast detection of a missing writable endpoint, stalled commits and sustained failures of end-to-end probes. During quiet hours, inspect counts and probe results before interpreting ratios based on a handful of requests.

**What would you change first?** At peak, shaving eight seconds off pool recovery could save up to 9,600 operations in this model. Reducing detection by the same amount through aggressive election timeouts could create false promotions. I would first measure stale connection lifetime, test bounded reconnects with jitter and pre-warm a small pool. Keep a fleet-wide connection ceiling so reconnects do not overwhelm the new writer.

## 6. Change the requirement in the interview

**The business now accepts “pending” within one second. Can you claim success?** Define a separate durable acceptance objective and a deadline for final decisions. Persist the request before acknowledging it, expose a status lookup and track the age of the oldest unresolved operation. A queue receiving 1,200 operations/s for 45 seconds accumulates 54,000. With 1,500 completions/s and continuing arrivals of 1,200/s, draining takes 180 seconds. An acceptance SLO alone would conceal that delay.

**The CTO wants active-active across two regions.** Ask which region may spend the last unit during a partition. Disjoint inventory allocations permit local selling within a quota. A global single owner avoids conflicting claims but makes some clients wait or fail during isolation. Quantify stranded stock, cross-region latency and the extra on-call responsibility before choosing.

**What is your sign-off criterion?** Repeat writer loss, standby loss and an asymmetric network partition under representative skew. Capture client outcomes through recovery, prove no acknowledged key disappears and verify the former writer cannot commit. If one rehearsal consumes more than the agreed incident allowance, defer launch or revise the customer contract explicitly.

**Continue** — [ACID transactions](../04-database-fundamentals/acid.md) follows a single reservation through the same outage and explains why recovering availability cannot resolve an ambiguous commit by itself.
