# Microservices architecture when two teams own one refund

[Handbook](../README.md) · [← Client-server architecture](README.md) · [Two-database lab](microservices_lab.py) · [Serverless architecture →](serverless.md)

**Interviewer** — The returns team releases weekly. The payments team needs to change provider integrations several times a day. A slow provider recently exhausted the application’s connection pool. Management wants separate services for eligibility, balances, approval, dispatch and notifications. Which split would you fund first?

> I would isolate provider dispatch first. Keep eligibility enforcement, the refundable balance, the approval receipt and the obligation to dispatch inside one transaction. Give the payments team ownership of provider attempts and reconciliation. A slow provider can then delay settlement without consuming every checkout connection. I would justify a second extraction with evidence of another independent bottleneck or release constraint.

## 1. Find the boundary by trying to break it

Start with an order worth 3,000 cents. Two distinct requests each ask for 2,000. If a balance service answers both eligibility checks before either approval is recorded, both callers observe 3,000 available. Two individually successful approvals now promise 4,000. A synchronous network call to check the balance made this race possible because observation and reservation are separate operations.

The invariant is that available, reserved and settled amounts add up to the original eligible amount, assuming no new adjustments. Each amount stays nonnegative. One authority must atomically reserve funds and record the operation identity. A separate balance service could own that complete decision if it accepts a conditional reservation command and can replay its result. Extracting a read-only balance check does not provide that guarantee.

| Boundary | Authoritative records | Independent reason to change |
| --- | --- | --- |
| Returns | Order entitlement, reservation, refund identity and approval outbox | Return policy and customer contract |
| Payment dispatch | Provider routing, stable provider key, attempts and uncertain outcomes | Provider releases, quotas and reconciliation |
| Support projection | Rebuildable summaries and consumer progress | Search, ranking and dashboard latency |
| Notifications | Delivery jobs, recipient preferences and send history | Channel integrations and delivery rules |

A service boundary should give a team a decision it can implement, deploy and operate independently. Check who can mutate each record and who handles an incident at 02:00. The [Azure architecture guide to service boundaries](https://learn.microsoft.com/en-us/azure/architecture/microservices/model/microservice-boundaries) discusses the relationship between consistency and grouping related behavior.

**Would you still split a six-person team?** If the main issue is connection starvation, first try a dedicated worker pool and bounded [circuit breaker](../07-distributed-systems-and-microservices/circuit-breaker.md) inside the current deployment. A modular application can provide explicit ownership and local transactions. Independent deployments become more valuable when release coordination, scaling or failure isolation continues to impose measurable costs.

## 2. Walk an approval across two databases

```mermaid
sequenceDiagram
    participant R as Returns
    participant O as Order store
    participant Q as Broker
    participant P as Payment dispatch
    participant D as Dispatch store
    R->>O: Commit reservation, receipt and outbox
    O-->>R: Refund R1 reserved
    R->>Q: Relay publishes R1
    Q->>P: Deliver command
    P->>D: Create unique dispatch job for R1
    P-->>Q: Acknowledge after commit
    P->>Q: Publish verified outcome from durable outbox
    Q->>R: Deliver outcome
    R->>O: Settle or release reservation once
```

The diagram omits the actual provider exchange between job creation and outcome publication. The payment worker uses the same provider operation identity across retries. It persists a verified outcome and its outgoing event together. A missing provider response leaves the job unresolved. The return service cannot infer a decline from a timeout.

The **first local commit** lets the API report durable acceptance. The **second local commit** makes dispatch work recoverable even when the broker acknowledgment is lost. The **final local commit** records the authoritative balance transition. The application must tolerate time between all three. See [transactional outbox and receipts](../06-asynchronous-communication/README.md) and [broker confirmation failures](../06-asynchronous-communication/brokers.md).

**Why not call all services synchronously?** A request needing five independent dependencies, each available for 99.9% of calls, succeeds through all five about 99.50% of the time under an independence assumption and no retries. Real dependencies share failure domains. Moving dispatch off the request path changes what acceptance means. It creates a queue whose oldest unresolved job must be monitored. If the customer contract requires immediate settlement, that change needs explicit product agreement.

## 3. Design compensation around evidence

| Current state | Incoming evidence | Local action |
| --- | --- | --- |
| Reserved | Confirmed provider settlement | Move the reserved amount to settled |
| Reserved | Definitive final decline | Return the reserved amount to available |
| Reserved | Timeout or ambiguous response | Preserve the reservation and reconcile |
| Declined | Duplicate decline | Leave the balance unchanged |
| Settled | Unexpected decline | Preserve the settlement and investigate the contradiction |

Compensation is a new business transaction. A database rollback cannot retract an external payment. If the provider already settled and a later step fails, follow an explicit reversal policy. Releasing the balance automatically could permit a second payment.

For this short workflow, the returns service can own the state transitions while dispatch reports outcomes. With additional participants such as inventory, fraud review and store credit, a durable orchestrator can make deadlines, compensations and unresolved steps visible. Choreography works well for independent reactions such as updating search or sending a receipt. Avoid making a chain of subscribers the only record of a mandatory workflow. Compare the repository’s [Saga guide](../../microservices/07-Saga.md) and [AWS saga orchestration guidance](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-orchestration.html).

## 4. Verify the failure boundaries

Run `python3 system-design/08-architectural-patterns/microservices_lab.py`. The [exercise](microservices_lab.py) opens two independent SQLite files. The order database cannot roll back a committed dispatch insert. The lab deliberately loses the acknowledgment between those commits.

| Experiment | Verified result |
| --- | --- |
| Interrupt the order transaction after debiting the balance | All 3,000 cents remain available and no dispatch message exists |
| Reserve 2,000 under R1, retry R1 and request another 2,000 under R2 | R1 remains reserved once and R2 has insufficient funds |
| Commit the dispatch insert, lose the acknowledgment and relay again | One R1 dispatch job exists |
| Mark the provider outcome unknown | Only 1,000 cents are available |
| Deliver a definitive decline twice | The first releases 2,000 and the second releases nothing |
| Settle a new reservation R3, then deliver a late decline | 1,000 remain available and the late change is blocked |

The exercise scripts message delivery and provider evidence. It omits a live broker, provider calls and the reverse outbox. It checks balance protection on contradictory outcomes. Production must also record and escalate the conflict. The fixture stores successful reservations only. If an insufficient-funds response must remain stable across retries, persist that rejection under the same operation identity.

## 5. Make ownership enforceable

Start with separate schemas and restricted write permissions if shared infrastructure meets operational needs. Require a service contract for mutations. An unrestricted cross-schema write lets a reporting fix bypass the balance invariant. Separate physical stores become useful when restore schedules, workload isolation or scaling needs diverge. They add a recovery problem when one store returns to an earlier point. See [database per service](../../microservices/02-Database-Per-Service.md).

For the command contract, include the refund identity, order reference, amount in minor units, currency, destination reference and schema version. Treat a repeated ID with different immutable fields as a conflict. Keep provider credentials and provider-specific retry codes inside dispatch. Introduce optional fields first, deploy tolerant consumers, then change producers. Test old messages still sitting in retry and quarantine queues before removing a field.

**How does support read across services?** Build a projection carrying the latest approval and provider milestones with their source versions. Display uncertainty explicitly. Avoid synchronous fan-out to every service for each list row. For a disputed payment, retrieve the authoritative provider evidence and order ledger rather than authorizing a new transaction from a cached dashboard.

## 6. Extract one capability reversibly

1. Measure provider-related checkout failures, deployment delays, pending age and cost per settled refund. Record the threshold that justifies a separate service.
2. Put the current provider adapter behind a module interface. Create stable operation IDs and an auditable dispatch ledger before changing where the code runs.
3. Shadow the new service with dispatch disabled. Compare routing, amounts and eligibility using recorded requests. Never issue a second live payment for comparison.
4. Transfer a small merchant cohort with a single active dispatcher. Drain old work, record the ownership boundary and reconcile in-flight provider calls. Guard against delayed workers using [generation checks](../07-distributed-systems-and-microservices/locking.md).
5. Rehearse rollback. Stop new claims, identify which jobs the new service already sent and return only verified outstanding work to the old path. Switching an endpoint alone cannot undo an accepted provider call.

**Decision.** Expand the extraction if payment releases become independent and checkout remains healthy during provider failure without increasing unresolved refunds. If dispatch is now easy to isolate but traffic is highly seasonal, evaluate the [serverless execution model](serverless.md) against a persistent worker pool.
