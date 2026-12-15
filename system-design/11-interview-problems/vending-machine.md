# Design a vending machine that loses power after payment

[Handbook](../README.md) · [← Parking garage](parking-garage.md) · [Problem index](README.md) · [Recovery exercise](vending_lab.py) · [Key-value store →](key-value-store.md)

**Interviewer** — A customer pays ₹80. Power fails before the drink drops. The machine restarts ten minutes later. Should it dispense the drink now?

**Candidate** — No. The original buyer may have left. First determine whether the payment was authorized or captured and whether we have durable delivery evidence. Cancel an unused authorization or refund a settled sale when delivery is unproven. Keep the slot unavailable if its physical stock is uncertain. I would give the buyer a reference they can use without standing beside the machine.

## Minutes 0–5 · Define the customer promise

Assume unattended machines with a card terminal, one shared delivery chute, a local durable journal, a motor controller and a drop sensor. A cloud service handles payment operations, receipts and reconciliation. Start with one item per sale and require connectivity to initiate payment. Cash and multi-item baskets introduce separate change and partial-fulfillment decisions.

Ask what counts as delivery. A motor completing one revolution proves movement. A product crossing the chute sensor is stronger evidence, but it cannot prove the customer collected it. For this design the business accepts a correlated chute event during an active session as delivery evidence and offers a dispute process for retrieval failures.

Write three commitments.

* Never initiate another physical vend automatically after an ambiguous attempt.
* Every captured payment without adequate delivery evidence must enter a tracked refund workflow. An outstanding authorization requires release or confirmed expiry.
* Every unresolved physical attempt consumes a stock reservation until reconciliation. A refund alone cannot put a drink back on the shelf.

These commitments deliberately allow an occasional free drink when evidence is lost. Have the product owner approve that loss policy.

## Minutes 5–10 · Size the machine and the fleet separately

Suppose the shared chute is occupied for eight seconds per sale including confirmation. Its ceiling is 7.5 sales/minute. With 12 arrivals/minute for four minutes, at least 18 customers accumulate. Faster cloud processing cannot eliminate that queue. A second independent chute may help if the terminal and pickup area can also support parallel buyers.

For 20,000 machines averaging 150 sales/day, expect three million sales/day, roughly 35/s on average. At a 15-fold peak and eight journal events per sale, ingestion sees about 4,170 events/s. If 5,000 devices reconnect with 200 events each, one million extra events arrive. With 2,000 events/s of spare ingestion capacity, recovery takes at least 500 seconds. Prioritize unresolved financial operations ahead of routine telemetry.

## Minutes 10–16 · Separate the state machines

```mermaid
flowchart LR
    T[Terminal and display] --> L[Local sale coordinator]
    L --> J[(Journal and outbox)]
    L --> M[Motor controller]
    M --> S[Chute sensor]
    S --> L
    J --> C[Cloud reconciliation]
    C --> P[Payment provider]
    C --> R[Receipt and support]
```

One sale ID joins four independent records. A single status called FAILED would erase the information needed to recover.

| Record | Minimum durable information | Authority |
| --- | --- | --- |
| Sale | machine, sale ID, slot, price in minor units, currency, quote version, session deadline | Local coordinator |
| Payment operation | sale ID, operation type, provider reference, amount, request digest, observed status | Provider for financial outcome |
| Vend attempt | command ID, sale ID, controller generation, intent sequence, sensor evidence | Local journal and controller |
| Inventory | slot, stock version, reserved units, confirmed drops, uncertain units | Device until physical audit |

Use a unique operation per sale and action, such as `sale-82/capture` and `sale-82/refund`. For this one-item design a full refund is the only supported refund. Keep payment credentials in the terminal and provider integration. Support staff look up the opaque sale reference.

## Minutes 16–25 · Walk through a successful purchase

1. Reserve a unit with a conditional stock update and persist the quoted ₹80 as 8,000 paise. Reject a second selection if the chute is occupied. Display a short receipt reference before requesting payment.
2. Request authorization through the cloud using the stable sale ID. Persist the provider reference and verify amount, currency, authorization validity and the active customer session. A delayed authorization after the customer cancels goes to release.
3. Persist a vend intent and command ID before touching the motor. An exclusive device worker issues the command once during the live session. Disable automatic transport retries for hardware without durable deduplication. After restart, recovery never replays an outstanding motor command.
4. Correlate a new chute event with the current command and sensor sequence. In one durable transaction record the evidence, consume the reservation and enqueue capture. A delayed event from a previous cycle must never satisfy the current purchase. Quarantine a chute whose events cannot be distinguished.
5. The cloud records the capture request before calling the provider. On confirmed capture, issue the final receipt. If the response disappears, retrieve the existing payment state before deciding whether any retry is safe.

Where supported, [separate authorization and capture](https://docs.stripe.com/payments/place-a-hold-on-a-payment-method) reduces the number of refunds for mechanical failures. Authorization windows vary. A capture that fails after delivery creates merchant loss or a reconciliation case. Never ask the device to dispense again to resolve that accounting problem.

## Minutes 25–33 · Pull the power plug

The machine restarts with motor outputs disabled. Rebuild reservations and pending operations from the journal. Compare the latest controller evidence with cloud and provider records before enabling another sale.

| Last reliable evidence | Recovery decision | Inventory action |
| --- | --- | --- |
| Payment request sent, result missing | Query the existing operation. If still unknown, keep a pending case. | Release stock only if no vend intent exists. |
| Authorized, no motor intent | Cancel the hold. | Release the reservation. |
| Captured, no motor intent | Request a full refund. | Release the reservation. |
| Intent durable, no reliable drop record | Do not vend again. Release the hold or refund a capture. | Quarantine the affected slot and check the chute. |
| Drop durable, capture reply lost | Retrieve payment state. Capture only if still valid and safely retryable. | Keep the stock decrement. |
| Refund accepted, acknowledgement lost | Reconcile the original refund through its provider reference. | Leave physical state unchanged. |

**Interviewer** — We write a command ID before dispensing. Doesn't that give us exactly-once delivery?

**Candidate** — Consider two histories. In one, the machine crashes immediately before sending the command. In the other, the drink falls and power fails before the sensor event reaches durable storage. The coordinator sees the same intent in both. Retrying risks a second drink. Skipping risks an unfulfilled purchase. A controller with persistent command outcomes narrows the uncertainty window, but we still need a policy for missing or contradictory physical evidence.

## Minutes 33–39 · Change the payment contract

The acquiring partner now requires immediate capture. Persist the cloud sale before charging so a destroyed device cannot erase the refund obligation. Require the machine to obtain a short-lived permission to vend after capture. A machine that has rebooted or lost the buyer session cannot use an old approval.

Suppose the cloud sees a charge with no delivery evidence after two minutes. Allow the vend window to expire first, including clock uncertainty and motor completion time. If that bound cannot be enforced, require live coordination before starting the motor. Start compensation after the agreed evidence deadline. A very late drop record updates the loss ledger. It must never silently recharge the customer.

Serialize capture, cancellation and refund decisions for a sale. Deduplicate webhook deliveries and retrieve current provider state on conflicting events. Request keys have finite retention. For example, [Stripe API v1 idempotency](https://docs.stripe.com/api/idempotent_requests) permits pruning after 24 hours. A machine returning after a week needs durable provider references and reconciliation before a new financial request.

## Minutes 39–45 · Demonstrate recovery and define ownership

Run `python3 vending_lab.py`. It interrupts both payment flows at successive boundaries, including a physical drop before durable evidence. Recovery runs twice against the same provider state. Identify the two cases where the customer gets a free item and explain which design decision permits them.

For a hardware acceptance test, interrupt power on both sides of each journal flush, jam a slot, duplicate a sensor event and withhold the provider reply. Check the physical stock, receipt, provider ledger and reconstructed journal. A clean application restart alone proves little.

Operations owns quarantined inventory and chute inspection. Payments owns aging unknown charges and unconfirmed refunds. Support needs the receipt reference, amount, current disposition and next review time. Track refund initiation separately from settlement. Alert on duplicate motor commands, captures without evidence, unresolved cases by age and discrepancy between physical and recorded stock.

**Closing recommendation** — Prefer authorization followed by evidence-based capture when available. For immediate capture, budget for automatic refunds and occasional inventory loss. The most important recovery decision is whether we have enough evidence to move money or machinery again.
