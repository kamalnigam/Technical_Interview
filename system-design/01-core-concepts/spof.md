# Single points of failure in a three-zone checkout

[Handbook](../README.md) · [← Reliability](reliability.md) · [Failure model](failure_sets.py) · [Latency and throughput →](latency.md)

**Interviewer** — We run in three zones. Every application instance is replaceable, every database has replicas, and the gateway can route around unhealthy endpoints. Can I tell the board we tolerate any single failure?

> I would narrow that claim to a named customer operation, a peak load, an allowed recovery interval and a set of faults we have actually tested. I would then ask the team to renew credentials, replace a worker and promote a writer with the usual management services unavailable. A warm fleet can conceal a dependency until the moment we need recovery.

## 1. Specify what must survive

The flash sale sends 12,000 application requests/s, including 1,200 reservation operations/s. We want to restore full throughput within 30 seconds after one zone disappears and preserve all acknowledged reservations. The [one-second buyer objective](availability.md) still applies. Even a successful 30-second recovery could cost 36,000 missed decisions at peak. Treat that as exposure to the budget, rather than a free outage allowance.

A **single point of failure** is one component, event or shared dependency whose loss alone breaks the stated requirement. A **minimal cut set** is a combination that breaks it when no proper subset does. Minimal means every member is necessary for that combination. Several minimal sets can have different sizes.

Consider three different questions.

- Can existing sessions continue to reserve inventory right now?
- Can the platform restore the writer after losing zone A?
- Can it still serve traffic after the next credential renewal or fleet restart?

An identity service outage might spare existing sessions, prevent new workers from starting and eventually stop all renewals. A useful review records the exposure time as well as the dependency.

## 2. Draw the shared paths

```mermaid
flowchart TD
    E[Regional ingress] --> A[Zone A workers]
    E --> B[Zone B workers]
    E --> C[Zone C workers]
    A --> K[Shared configuration service]
    B --> K
    C --> K
    A --> W[(Writer A)]
    B --> W
    C --> W
    W --> X[(Standby B)]
    W --> Y[(Standby C)]
    F[Promotion controller] -.-> X
    F -.-> Y
    I[Identity issuer] -.-> A
    I -.-> B
    I -.-> C
```

Solid worker-to-configuration edges mean the baseline calls configuration on the request path. Dotted edges represent dependencies exercised by recovery or renewal. The diagram shows normal database routing. After promotion the surviving workers must replace connections to A.

**Model boundary.** For this exercise, assume regional ingress stays available, B and C are eligible candidates with a safe history, and two live zones can re-establish the required durable copies. Those assumptions strengthen the [earlier failover design](availability.md), where C could lag. The fault model does not prove data safety or recovery timing. An actual promotion still requires fencing, timeline validation, replay and a working acknowledgment policy.

## 3. Derive the failure combinations

Let A, B and C denote *loss* of the corresponding zone. Each zone runs eight workers at a tested 900 requests/s per worker. Two survivors offer 14,400 requests/s, 20% above demand before routing imbalance. We also require two live data copies. A begins as writer. The controller is required only when A is lost.

| Failure events | Outcome after the recovery interval | Minimal? |
| --- | --- | --- |
| Shared configuration offline | All workers fail their mandatory lookup | Yes, one shared dependency |
| A alone | B and C can take traffic if promotion succeeds | No failure under these assumptions |
| Controller alone | A can still serve | No immediate outage, but failover readiness is lost |
| A and controller | No surviving worker can reach an authorized writer | Yes, neither event alone stops service |
| B and C | Only A remains, with insufficient capacity and copies | Yes |
| A, B and controller | Service cannot meet the objective | No, A and B already suffice |

Run `python3 system-design/01-core-concepts/failure_sets.py`. The [Python model](failure_sets.py) considers six events, so there are 64 possible subsets including the healthy baseline. It tests smaller combinations first and skips supersets of known cuts. That pruning assumes failures cannot improve service. Do not apply it blindly to systems where an extra failure triggers a useful fallback.

| Scenario | Single events that break service | Minimal pairs |
| --- | --- | --- |
| Warm credentials, remote config | Config | AB, AC, BC, A + controller |
| Credentials must renew | Config, identity issuer | Same four pairs |
| Warm credentials, valid local config | None in this bounded model | Same four pairs |
| Only six workers per zone | A, B, C, config | None needed |

With six workers per zone, total capacity is 16,200 requests/s but losing one zone leaves 10,800. A perfectly functioning routing system still has a 1,200 requests/s deficit. No individual worker is special. Any one zone has become critical because deployment capacity changed.

The model enumerates structural exposure. It assigns no probabilities. Treating a failed zone and every host in that zone as independent events would double-count the same incident. A global bad release can affect all three zones simultaneously and deserves its own event.

## 4. Decide which dependencies to remove

### Configuration on the request path

Classify settings by how dangerous stale values are. A product presentation flag can usually survive a short outage with a last-known-good snapshot. A rule that revokes a seller’s authority may require a much shorter freshness limit or a targeted refusal. Agree the maximum age per class with its owner. A blanket fail-open policy makes the availability dashboard look better while violating the business rule.

Distribute versioned, validated snapshots before activation. Replace the local version atomically, retain a known-good predecessor and expose version age. Verify cold-start behavior separately. A new worker with an empty disk has no previous snapshot. A local cache that expires simultaneously across workers merely postpones the outage.

### Capacity and management dependencies

Pre-position enough capacity for the first recovery interval. If recovery needs a fresh compute allocation, it also depends on quota, image access, identity, network configuration and scheduling. A live data plane may continue serving even when these management operations fail. [AWS on static stability](https://aws.amazon.com/builders-library/static-stability-using-availability-zones/) describes the reasoning behind preparing capacity in advance.

Validate distribution too. After one loss, a 65/35 split sends 7,800 requests/s to one survivor with capacity for 7,200. Total spare capacity cannot rescue that overloaded zone unless the router moves work. At 12,000 requests/s the largest safe share per survivor is 60% at this operating limit. Measure per-zone admission, latency and completed work.

### One logical authority

The writer is a single active role. Losing its current host need not violate a 30-second recovery target if a safe successor can assume the role in time. A second uncontrolled writer can violate inventory ownership. Require independent evidence that the previous writer cannot accept mutations, then exercise the switchover using real application connections. Include the controller’s own state store, credentials and network path in the next level of analysis.

### Shared change and shared evidence

A configuration push, schema change or library rollout can cross every infrastructure boundary. Stage changes by independent cohorts and preserve compatibility through the rollback window. Check whether the rollback tool needs the same broken configuration service. If dashboards and alarms both consume one exporter, add an independent end-to-end probe and a destination-ledger reconciliation path. See the [fulfillment investigation](reliability.md).

## 5. Hand the team a rehearsal plan

Use isolated staging with synthetic inventory and payment substitutes. Establish a baseline at the target mix, change one condition at a time, and preserve per-operation evidence. Stop on a duplicate effect, loss of an acknowledged key or uncertainty over write ownership.

| Drill | Owner | What would falsify the design? |
| --- | --- | --- |
| Remove the busiest worker zone at peak | Traffic team | A survivor exceeds its measured limit, or the recovery interval expires |
| Make the configuration endpoint unavailable to a test cohort | Platform team | Warm workers block on lookups, stale rules exceed policy or cold workers receive traffic before ready |
| Exercise a scheduled renewal while issuance is unavailable | Identity team | Workers fail together without advance warning or accept credentials beyond validity |
| Simulate controller unavailability, then loss of A | Database team | Unsafe promotion or two active writers. Safe refusal is expected service loss in this paired fault |
| Roll back a bad test configuration with normal distribution impaired | Release owner | Restoration needs the failed distribution path or a single unavailable operator |

Measure from the first customer-visible failure through sustained recovery, including pool reconnection and retry traffic. Preserve a separate timestamp for the initial fault so a delay in detection remains visible. Restore one dependency at a time and verify traffic distribution returns to steady state. A synchronized retry surge can create a second failure during recovery. [Google SRE on cascading failures](https://sre.google/sre-book/addressing-cascading-failures/) discusses this feedback loop.

## 6. Defend the recommendation

**Interviewer — Which investment would you make first?** With eight workers per zone, remove the mandatory configuration lookup for settings that tolerate bounded staleness. It is the only modeled warm-path singleton. With six workers, restoring reserve capacity is also mandatory for zone tolerance. Test the 65/35 case before claiming the extra workers solve it.

**Would you buy another region?** Only after naming a regional failure that the business must survive and showing that the new region has independent routing, change control, credentials and a safe plan for inventory ownership. A second region that reads the same broken global configuration preserves the common failure while adding cost.

**What would you tell the board today?** The model identifies plausible single failures and paired weaknesses. It does not establish that the service passed a drill. Report the last tested peak, observed recovery time, missed operations, preserved commitments, excluded dependencies and remediation owners. Make the claim expire when a change invalidates a tested assumption.
