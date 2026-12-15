# Design a UPI-style transfer when the payer times out after credit

[Handbook](../README.md) · [← Authentication](authentication.md) · [Problem index](README.md) · [Reconciliation exercise](transfer_lab.py) · [WhatsApp-style chat →](whatsapp-chat.md)

**Interviewer** — Priya sends ₹750 to Arun. Her app spins for ten seconds and shows a timeout. Arun says his account has already been credited. Priya taps Retry. What exactly happens next?

**Candidate** — I would make that button retrieve the existing transfer. The first request may already have moved money. Show the original reference and a pending status until we have reliable evidence. I want to know whether we operate the payer app, the routing network or a bank ledger, because each can establish different facts.

This is a hypothetical person-to-person payment design. The interfaces, state names, timings and accounting example below are interview assumptions. They do not describe private UPI message formats or prescribe production dispute rules.

## Minutes 0–5 · Assign responsibility for each fact

Scope the exercise to an immediate INR push transfer between different banks. Exclude merchant acquiring, recurring mandates and cross-border settlement. Assume the customer completes an approved bank authentication flow bound to the intended transfer. The app backend never stores a payment PIN.

| Participant | Fact it can establish |
| --- | --- |
| Payer app and payment service | Which instruction the customer confirmed and which reference was submitted |
| Routing service | Which participants received the instruction and the authoritative outcome its protocol reports |
| Remitter bank | Whether a debit or linked restoring credit was posted to the payer |
| Beneficiary bank | Whether a credit was posted to the intended account |
| Reconciliation service | Where records disagree and which cases remain unresolved |

Define success for this model as matching evidence of a final payer debit and beneficiary credit. A single verified network result can supply both facts if its contract guarantees them. The recipient's screenshot and the payer's HTTP timeout supply neither. Settlement of obligations between banks is tracked separately.

## Minutes 5–10 · Size the exception path

Suppose the service handles 30 million transfers/day, about 347/s on average and 5,000/s during a peak. At a 0.4% uncertain response rate, 20 new cases/s need evidence. Five minutes of stalled status resolution creates 6,000 pending cases. If each app checks every two seconds, that is 3,000 status requests/s before background workers begin.

Answer app reads from a durable local projection. Coalesce external inquiries by transfer reference and enforce a budget per participant. With 80 completed inquiries/s, 20 new cases/s and one conclusive inquiry per case, clearing the backlog takes 100 seconds. If only half the inquiries resolve a case, net progress falls to 20/s and recovery takes 300 seconds.

Prioritize cases by age, evidence of debit and applicable deadline. Monitor pending rupees alongside counts. One unresolved high-value transfer can matter more to customers than a large batch of low-value inquiries.

## Minutes 10–16 · Draw the authority boundaries

```mermaid
flowchart LR
    A[Payer app] --> P[Payment service]
    P --> D[(Transfer journal and outbox)]
    D --> W[Dispatcher]
    W --> N[Routing service]
    N --> B[Remitter bank]
    N --> C[Beneficiary bank]
    N --> I[Verified result inbox]
    I --> D
    R[Reconciler] --> N
    R --> D
    D --> V[Status and notification projection]
    V --> A
```

Partition the application journal by payer account so customer request uniqueness and transfer creation share one transaction. Maintain a lookup by immutable external reference for incoming evidence. If callbacks can beat the lookup projection, retain unmatched events durably and retry matching.

| Record | Required fields and constraint |
| --- | --- |
| Instruction | Payer, client request ID, canonical payload digest, transfer ID. Unique on payer and request ID. |
| Transfer | Reference, confirmed beneficiary binding, 75,000 paise, INR, consent reference, submission state, revision |
| Evidence | Participant, event ID, reference, amount, currency, posting ID, outcome, observed time. Unique on participant and event ID. |
| Inquiry | Reference, participant, next attempt, lease generation, case owner and deadline |
| Adjustment | Original posting, adjustment ID, reason and evidence. Only one full restoration per eligible debit in this model. |

The request digest includes the confirmed beneficiary and amount. A retry must never resolve an alias again and silently pay a different recipient. A customer deliberately sending another ₹750 needs a new confirmed instruction. Amount and recipient alone cannot distinguish an accidental repeat from a second legitimate payment.

## Minutes 16–25 · Follow the ₹750 through the system

1. The app persists the request ID before submission. The server verifies the confirmed details and atomically writes the transfer plus dispatch intent. A repeated request with the same digest returns that transfer. A mismatched digest is rejected.
2. A worker records the external reference before sending. The network call cannot share the journal transaction. If the worker crashes after sending, the next worker must treat submission as uncertain. Resubmit only under an explicit participant guarantee that the same reference cannot execute twice. Otherwise inquire and reconcile.
3. The payer bank checks available funds and records the debit atomically with its posting identity. The receiving bank posts the credit once for the accepted instruction. These are separate local commits. The payment service cannot roll either back by changing its status row.
4. Verify incoming evidence against the expected sender, reference, beneficiary binding, amount and currency. Persist it before acknowledging delivery. In one local transaction update the derived status and append a notification intent. Duplicate delivery under another event ID still cannot create another bank posting.
5. At ten seconds Priya receives a pending view with the transfer reference and a **Check status** action. A later confirmed result updates the same screen. If she reinstalls the app, account history restores the reference.

For a simplified bank accounting discussion, the remitter bank debits its customer deposit liability and credits an outgoing clearing payable by ₹750. The beneficiary bank debits an incoming clearing receivable and credits its customer deposit liability by ₹750. Each bank balances independently. Interbank settlement subsequently clears the obligations. These entries illustrate the accounting boundary. The app keeps an evidence journal and does not create customer funds.

## Minutes 25–33 · Resolve conflicting reports

At second 2 the debit commits. At second 4 the credit commits. The success reply is lost. At second 10 the payer times out. At second 12 a beneficiary confirmation reaches the app backend first. At second 18 an inquiry confirms the debit. A delayed pending callback arrives at second 30.

| Evidence available | Customer view | Next action |
| --- | --- | --- |
| Transport timeout only | Pending | Inquire using the same reference. |
| Credit only | Pending verification | Obtain the matching payer result. Never issue a fresh debit. |
| Debit and credit confirmed | Successful | Publish one success transition. Ignore an older pending observation. |
| Debit and definitive non-credit | Resolution in progress | Follow the applicable participant reversal process. Track the actual restoring entry. |
| Debit, definitive non-credit and restoration confirmed | Reversed | Show the linked restoration reference. |
| Credit plus a contradictory non-credit or restoration | Under review | Preserve both records and escalate. Stop automatic adjustments. |

**Interviewer** — Why not refund Priya immediately and recover the money later?

**Candidate** — If Arun has already received ₹750, a second unconditional credit to Priya creates ₹750 of exposure. A business may separately fund a provisional adjustment under an approved policy. That needs its own ledger, limits and recovery owner. It cannot substitute for evidence that the original transfer reversed.

The [RBI circular of 20 September 2019](https://rbi.org.in/commonman/Upload/English/Notification/PDFs/CIRCULAR677EC931A7A65E4D99AA957D8E85BC0A2A.PDF) distinguishes failed transaction circumstances, including debit without beneficiary credit. Keep the exercise's ten-second screen timeout separate from applicable resolution and compensation deadlines. For deployment, have payments operations maintain current rules by transaction type and effective date.

## Minutes 33–39 · Lose a participant for an hour

If the beneficiary bank cannot answer, stagger inquiries with backoff and jitter. Isolate its worker pool so a single participant cannot exhaust every connection. Where authorized, reconcile independent participant reports against our journal. A missing line in an incomplete report is weak evidence. Verify reporting period, completeness, totals and reference mapping before acting.

Build an exception queue for duplicate postings, amount mismatches, orphan credits, missing restorations and contradictory final results. Preserve the original entries. Any correction must reference the original posting, record who authorized it and undergo independent review. When an inquiry races a callback, serialize the evidence reduction per transfer. Arrival order cannot determine financial truth.

If a valid late contradiction follows a success notification, open a review and communicate the changed status explicitly. A notification already delivered cannot be erased by replaying the journal.

## Minutes 39–45 · Demonstrate recovery

Run `python3 transfer_lab.py`. It permutes observations, duplicates each delivery and checks request reuse. The model treats facts as already verified. It does not execute payments or certify a bank integration.

For an integration test, interrupt dispatch after the participant accepts the instruction, suppress the response and retry from a second device. Verify one original debit, one intended credit, one reference and no automatic restoration. Repeat with a definitive non-credit and a delayed restoring entry. Reconcile the actual posting IDs rather than relying on the application status alone.

Track oldest unresolved debit, outstanding amount, duplicate posting count, inquiry yield by participant and elapsed time from bank resolution to customer notification. Give support a reference-based timeline with masked participant details.

**Closing recommendation** — Separate retrying a status read from initiating a new payment. Preserve the instruction and every piece of evidence until reconciliation can explain where the ₹750 went.

Further practice · [Idempotency](../03-api-fundamentals/idempotency.md) · [Webhook delivery](../03-api-fundamentals/webhooks.md)
