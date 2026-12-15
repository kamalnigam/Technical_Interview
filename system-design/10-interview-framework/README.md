# How to answer a system design interview problem in 45 minutes

[Handbook](../README.md) · [← Latency vs throughput](../09-system-design-trade-offs/throughput.md) · [Candidate brief](practice.md) · [Scorecard](scorecard.md) · [Roadmap](../ROADMAP.md)

**Practicing today?** Start with the [candidate brief](practice.md). It contains timed disclosures and no worked solution. For a solo rehearsal, run `python3 system-design/10-interview-framework/rehearse.py` from the repository root. Return here after scoring your board.

## What the interviewer should be able to follow

At the end of the conversation, another architect should be able to point to the customer promise, the component that enforces it, the calculation that shaped the design and the condition under which the promise fails. Spend the most time where a plausible alternative produces a materially different outcome.

Use one corner of the board for assumptions and unresolved decisions. Put the main flow in the center. Reserve the right side for a failure timeline. When the interviewer changes a constraint, cross out the affected assumption and revise the smallest part of the diagram that depends on it. That makes your reasoning visible.

| Clock | Lead the conversation | Leave on the board |
| --- | --- | --- |
| 00–05 | Clarify the customer action and failure semantics | One invariant, scope and assumptions |
| 05–10 | Estimate only the quantities that could change a decision | Two calculations with units and a threshold |
| 10–16 | Identify who may change authoritative state | Contracts, identities and one atomic transition |
| 16–25 | Trace a real interaction | Diagram, normal path and rejected alternative |
| 25–33 | Break the design at an uncertain boundary | Timeline, durable evidence and safe retry |
| 33–39 | Respond to a stricter constraint | Two options, changed promise and recommendation |
| 39–43 | Explain how to release and operate it | Launch gates, owner and rollback |
| 43–45 | Summarize without adding new mechanisms | Decision, evidence, risk and next test |

This is a practice schedule. If the interviewer asks for a deep dive at minute eight, follow it. If time runs short, preserve the failure analysis and the final recommendation. Reduce the inventory of optional features.

## Worked case · Publish a nationwide flash-sale price list

**Interviewer** — A retailer wants to publish a new price list for a nationwide flash sale. Stores must explain the price a customer paid, even when a sale crosses a price change. Design publishing and checkout.

### Minutes 0–5 · Clarify the promise

**Candidate** — “If a shopper scans one item before noon and another just after noon, should the second scan use the new price list? That choice determines whether I need a stable basket revision or a fresh lookup for each scan.”

**Interviewer** — “Use one complete revision for the basket. Honor it for up to fifteen minutes. New baskets at eligible stores should use the scheduled revision at noon.”

| Clarifying question | Answer assumed in this exercise | Design consequence |
| --- | --- | --- |
| Are prices personalized or store-specific? | One common catalog, one currency | Build one reusable artifact |
| How many stores, items and operations? | 400 stores, one million items, five new baskets/s per store, 20 items/basket | Estimate transfer and checkout independently |
| What does fast mean? | Local lookup p99 below 20 ms | Keep the line-item path local |
| How far ahead can we publish? | Artifact ready at least ten minutes before activation, staged within five | Separate distribution from activation |
| How precise is noon? | Connected store clocks have at most one second of error | Define behavior when the current time is uncertain |

**Candidate** — “I will cover publication, basket pricing, release reversal and receipts. Payment and tax computation are outside scope. My invariant is that every line on a completed receipt can be explained by one pinned catalog revision. I will assume a basket that expires needs a complete, visible requote. I still need a decision on stores that cannot contact headquarters.”

If the interviewer declines to supply a number, choose an explicit range and state what would change at its upper end. An estimate that cannot affect a decision can wait.

### Minutes 5–10 · Do the arithmetic that changes the diagram

Assume 64 bytes per encoded item, decimal network units and no compression. Each store has 4 Mbit/s available for distribution. The central publisher can send 500 Mbit/s.

| Estimate | Calculation | Decision |
| --- | --- | --- |
| Catalog size | 1,000,000 × 64 bytes = 64 MB | A complete local copy is plausible |
| Single-store transfer | 64 MB × 8 / 4 Mbit/s = 128 seconds | One store can fetch within five minutes under ideal conditions |
| Direct publisher fan-out | 400 × 64 MB × 8 / 500 Mbit/s = 409.6 seconds | Direct simultaneous distribution misses the 300-second target |
| Required aggregate delivery | 400 × 64 MB × 8 / 300 s ≈ 683 Mbit/s | Use regional distribution or change the deadline |
| Peak price checks | 400 × 5 × 20 = 40,000/s across the fleet | About 100/s per store on average under the stated peak mix |

**Candidate** — “If I only computed the store link, I would approve the wrong design. The aggregate publisher is the constraint. I will pre-position one artifact at each of four regional caches. Each cache serves 100 stores. With a tested 500 Mbit/s per region, its 400 Mbit/s aggregate store demand fits. I still need evidence that those links do not share a smaller upstream bottleneck.”

Four copies consume about 4.1 seconds of central outbound capacity at the assumed rate. A simplified sequential budget of 4.1 seconds to populate regional caches, 128 seconds for store transfer and 30 seconds for local validation leaves about 138 seconds for overhead and retries. Two retained revisions need at least 128 MB per store before indexes, staging and recovery copies. Test actual file size, disk space and verification time. These are planning inputs, not measured guarantees.

### Minutes 10–16 · Choose identities and transaction boundaries

**Interviewer** — “Can I just replace a file named current at noon?”

**Candidate** — “A partially copied file could expose mixed prices. I will prepare immutable content separately from the instruction that makes it current. Reverting to yesterday’s bytes is itself a new decision.”

| Record | Essential fields | Purpose |
| --- | --- | --- |
| Catalog | Content digest, length, schema, currency, item count | Identify exact approved bytes |
| Release | Monotonic generation, catalog digest, effective time, approval identity | Order activation and rollback decisions |
| Store readiness | Store ID, generation, digest, verification result, observed time | Distinguish staged, active and unavailable stores |
| Basket | Basket ID, generation, digest, opened time, expiry | Preserve the pricing rule across tills and restarts |
| Receipt | Basket ID, line prices, quantities, currency, generation and digest | Explain the actual charge independently of the current pointer |

A publishing command supplies a request identity and expected prior generation. The release authority checks both atomically before assigning the next generation. A duplicate returns the original release. A conflicting request against a stale generation must be reviewed. Reject a reused generation with different content.

At the store, verify the artifact against an approved manifest before marking it ready. Serialize activation with basket creation. A new basket reads the active revision and persists that revision under a unique basket ID in one local transaction. A repeated open returns its existing assignment. Line scans resolve against that assignment. Keep old catalogs while a live basket references them and retain receipt evidence for the required audit period.

### Minutes 16–25 · Trace one checkout and compare alternatives

```mermaid
flowchart LR
    P[Merchandising] --> R[Release authority]
    R --> M[(Approved manifest and generation)]
    R --> O[(Immutable catalogs)]
    O --> C[Regional caches]
    C --> S[Store staging and verification]
    M --> S
    S --> A[(Ready catalogs and active pointer)]
    T[Tills] --> B[Store basket service]
    B --> A
    B --> L[(Basket assignments and receipts)]
    S --> V[Readiness dashboard]
```

**Candidate** — “A till asks the store service to open basket X. The service checks admission, pins generation 7 and returns the basket ID. The next scan supplies X and the item ID. The service uses generation 7 even if generation 8 has since become active. If the pinned catalog cannot be recovered, I pause the transaction or obtain approval for a full requote. Silently switching one line would break the promise.”

| Alternative | What it buys | What would make me choose it |
| --- | --- | --- |
| Central request per item | One centrally managed evaluation path | Dynamic rules require an authoritative check and the measured network path meets the budget |
| Full catalog per till | A till can continue through a store-service outage | Independent till operation is mandatory and we can recover a basket at another till |
| Store-local service with regional distribution | Shared local revision and one distribution target per store | Current workload, with a tested local recovery path |

A local service concentrates failure inside the store. Keep verified artifacts on a second local host where warranted. Replicate basket assignments durably before acknowledging if loss of one host is in scope. Prevent two local writers from independently assigning revisions to the same basket. If local authority is uncertain, pause new baskets. The [failover chapter](../01-core-concepts/failover.md) gives a deeper treatment.

**Boundary challenge.** At a displayed local time of 12:00:00 the true time could be 11:59:59 or 12:00:01. Admit an old revision only when the latest possible true time is before noon. Admit the new one when the earliest possible true time is at or after noon. Otherwise briefly hold new opens. Recheck the time and active release inside the admission decision. If clock health is unknown, the one-second bound cannot be assumed.

### Minutes 25–33 · Recover from an ambiguous activation

| Time | Event | Decision and evidence |
| --- | --- | --- |
| 11:59:58 | Basket X opens on generation 7, catalog A | Persist X → 7/A, expires at 12:14:58 in the exercise |
| 12:00 | Generation 8 activates catalog B, acknowledgment lost | Read the durable pointer. A retry of 8/B is harmless |
| 12:01 | Store restarts | Reload X from storage. New eligible basket Y uses 8/B |
| 12:02 | Merchandising reverses the sale | Publish generation 9 referencing A. Existing baskets retain their original grants under the agreed policy |
| 12:03 | Delayed activation 8/B arrives | Reject 8 as older than 9. New basket Z receives 9/A |
| 12:14:58 | X reaches its expiry | Require a full requote and customer confirmation |

Run `python3 system-design/10-interview-framework/release_lab.py`. The [SQLite exercise](release_lab.py) closes and reopens a temporary database, retries an activation, reuses earlier content under a new generation and checks pinned totals of 1,500 and 1,200 cents. It models one store with two preloaded catalogs. It assumes a trusted admission decision and scripted time. It does not implement clock synchronization, regional replication or live release authorization.

**Interviewer** — “What if the corrected price must apply to existing baskets too?”

**Candidate** — “That changes our original 15-minute promise. I would introduce an explicit revocation rule, stop finalization for affected baskets and show a complete repricing for confirmation. Already issued receipts remain historical evidence. I need the business owner to approve how affected shoppers are treated.”

### Minutes 33–39 · Change the design when the promise changes

Twenty stores lose contact at 11:55 and reconnect at 12:20. Merchandising now requires that no new basket use a superseded price after an emergency reversal. Operations wants every store to continue selling.

Draw two histories for an isolated store. In both it has the same verified A and B and the same clock. In one history headquarters leaves B active. In the other headquarters reverses to A at 12:02. At 12:03 the store cannot distinguish the histories. Choosing either list is wrong in one of them. A scheduled noon release solves advance distribution. It cannot communicate an unexpected reversal.

| Option | Changed promise | Implementation consequence |
| --- | --- | --- |
| Preserve immediate revocation for new baskets | Offline stores may pause new sales | Serialize each new basket’s grant with the release authority. Refuse new grants when it is unreachable |
| Preserve limited offline operation | Merchandising accepts a bounded interval of stale admissions | Issue time-bounded grants, enforce conservative expiry and pause once a grant expires |

**Candidate** — “For immediate revocation I recommend the first option. Define basket creation at the central grant’s commit. Persist an idempotent grant keyed by basket ID. A delayed grant response still belongs to the earlier basket. A retry must recover that decision. We now need about 2,000 central opens/s at peak instead of 40,000 central line checks/s. We have introduced WAN latency on opening a basket, so agree a separate opening-time objective and test it.”

If the business defines creation at a later local action, a grant approved earlier may already be obsolete. Resolve that definition before promising strict cutover. With a five-minute offline grant, a reversal just after issuance can leave nearly five minutes of exposure. That policy cannot cover a 25-minute disconnection uninterrupted. The [partition exercise](../01-core-concepts/cap-pacelc.md) develops the same reasoning.

### Minutes 39–43 · Show how the system earns a rollout

1. **Merchandising owns the approved revision.** Test the manifest, changed-price sample and reversal before the campaign. A bad digest must block activation.
2. **Platform operations owns admission health.** Display per-store staged generation, active generation, clock uncertainty, last contact and successful grants. Separate unreachable stores from verified successes.
3. **Store operations owns customer impact.** Provide an explicit paused state and escalation path. Resume only after the store verifies the current manifest, regains authority and completes a test basket.
4. **Rehearse the failure.** Disconnect twenty stores, replay an obsolete instruction and restart a store between scans. Verify zero mixed-revision receipts. Measure staging completion, grant latency, lookup p99 and paused store-minutes.
5. **Roll out in cohorts.** Shadow compare against known prices, then enable a small group of representative stores. Reverse by advancing the generation and retaining the previous artifact. Never erase the earlier receipt trail.

A fleet percentage can conceal a local failure. At an assumed five attempted opens/s per store, twenty disconnected stores for 25 minutes could affect 150,000 opening attempts if the rate holds throughout. That is exposure, not an estimate of unique customers or lost revenue. Bring that cost to the product decision.

### Minutes 43–45 · Close the interview

> “I would distribute immutable catalogs regionally, pin each basket to one revision and retain the prices actually charged. Central distribution alone needs about 410 seconds against a 300-second target. The emergency-reversal requirement changes my original local admission design. I would authorize basket creation centrally at roughly 2,000 opens/s and keep line checks local. Isolated stores must pause new baskets unless merchandising explicitly accepts a stale interval. Before launch I would rehearse a lost acknowledgment and a reversal during isolation, then verify receipts and measure paused store-minutes.”

## Apply the method to another design

For a write-heavy problem, ask which two commands can violate an invariant together. For a read-heavy problem, ask which stale answer causes harm. For an asynchronous workflow, ask who owns unfinished work after acknowledgment. Pick the one uncertainty most likely to reverse the design and spend the deep dive there.

Use the [scorecard](scorecard.md) and repeat the weakest segment aloud. For the next [design problem](../11-interview-problems/short-links.md), replace the catalog with a short-link destination and ask what a redirect service may return after revocation.
