# Design Amazon-style checkout when a promotion changes mid-purchase

[Handbook](../README.md) · [← Web search](web-search.md) · [Problem index](README.md) · [Checkout exercise](checkout_lab.py) · [TikTok-style video →](tiktok-video.md)

**Interviewer** — At 11:59 a shopper sees a basket total of ₹1,800. At noon a promotion ends. At 12:01 the shopper taps Place order twice, then the payment service times out. The catalog now says ₹2,000. What do we charge?

**Candidate** — Which screen showed ₹1,800, and did we promise to hold it? If the customer received a binding quote through 12:04 and submitted the same basket in time, the order should carry ₹1,800 through every retry. First I would look up the original order and payment attempt. A timeout tells me nothing about whether the bank accepted it.

This exercise uses a hypothetical marketplace. The promotion, funding policy and deadlines are design choices for the interview.

## Minutes 0–5 · Draw the boundary of the promise

Support product discovery, a cross-device cart, one currency per checkout, seller offers, inventory reservation, payment and fulfillment. Keep browsing available during a pricing outage. Require a valid quote to accept an order. Ask whether the business guarantees a price, a unit of stock or both.

| Surface | Promise in this design |
| --- | --- |
| Search and product pages | Indicative price with an offer version |
| Cart | Recalculable estimate for a specific cart revision |
| Checkout review | Five-minute quote for exact items, sellers, quantities, destination, shipping method and currency |
| Order confirmation | Frozen line amounts, discount allocation and total for payment and subsequent adjustments |

The platform funds the quoted discount even when the campaign expires normally. Stock is reserved after submission. If a seller runs out, fail the checkout and ask the shopper to approve any replacement. A mandatory product withdrawal overrides fulfillment. Never silently substitute a seller or increase the amount.

## Minutes 5–10 · Quantify the cost of holding a price

Assume 3,000 checkout quotes/s at peak with a five-minute lifetime. Up to 900,000 unexpired quotes can coexist. At 2 KiB each, that is about 1.72 GiB before indexes and replication. If 30% convert, expect 900 orders/s. At four lines per order that is roughly 3,600 line reservations/s before retries.

The larger risk may be financial exposure. If 10% of quotes carry a ₹200 discount, 90,000 outstanding discounted quotes represent up to ₹18 million of commitments before redemption or expiry. A campaign with only ₹2 million remaining can fund 10,000 such guarantees. Conversion forecasts cannot enforce that hard limit.

For a strict cap, reserve promotion funds at quote issuance. Track available, held and consumed amounts. Return unused holds on expiry or cancellation. Reuse an existing valid quote for the same user and cart revision where appropriate. Rate-limit repeated quote creation and bound outstanding holds per shopper. If the business cannot tolerate unused reservations, agree to fund the overage or label the discount provisional before submission.

## Minutes 10–16 · Separate discovery from checkout

```mermaid
flowchart LR
    B[Browse and search] --> C[Cart service]
    C --> Q[Quote service]
    P[Versioned prices and promotions] --> Q
    Q --> L[(Checkout ledger)]
    U[Place order] --> L
    L --> O[Order workflow]
    O --> I[Inventory reservations]
    O --> G[Payment gateway]
    O --> F[Fulfillment]
```

Use the search index for discovery and a versioned pricing catalog for checkout. The [flash-sale interview](../10-interview-framework/README.md) examines publishing a coherent price list. Here we follow a promise that remains valid after the list changes.

| Record | Durable fields and constraints |
| --- | --- |
| Quote | ID, owner, cart revision, normalized input digest, line snapshots, pricing revision, expiry and state |
| Promotion hold | Quote, campaign, amount, expiry and disposition. One hold per quote and campaign |
| Order | Unique quote ID, customer, immutable line allocations, currency, total and workflow state |
| Submission receipt | Customer, request ID, input digest and order ID |
| Operation | Order, action, stable operation ID, external reference and observed outcome |

For the first release, colocate quote consumption, order creation and the outbox in one transactional store. A popular campaign's remaining balance can become a hot row. Allocate bounded portions of its budget to checkout shards ahead of time. The sum of allocated portions cannot exceed the funded pool. A shard that spends its portion may have to stop offering the discount while another has spare funds.

## Minutes 16–25 · Follow ₹1,800 from review to payment

1. Resolve a consistent set of offers and pricing rules. The basket contains ₹1,200 and ₹800 items. Allocate the ₹200 basket discount proportionally as ₹120 and ₹80. Persist net lines of ₹1,080 and ₹720 in integer paise. Assume shipping and tax are already included. For fractional allocations, distribute leftover paise by largest remainder with a deterministic line-ID tie-breaker.
2. Store the quote, price components and promotion hold together. Display the exact expiry and total. Bind the quote to the reviewed inputs. A changed address, quantity or shipping option requires a new review. A new catalog revision by itself does not change the reviewed inputs.
3. The server receives the quote ID, expected basket revision and stable submission ID. Authenticate ownership. Look up an existing receipt before checking expiry. Reject a request ID reused with different inputs. Check the authoritative basket revision under the same serialization boundary as acceptance, or explicitly define checkout as purchasing a sealed snapshot independent of subsequent cart edits.
4. In this design, the reviewed basket is sealed. Validate its digest and use the store clock to conditionally consume the open quote. Create one order, transfer the promotion hold to that order, store the receipt and enqueue reservation work in the same transaction. A second request ID for the same quote resolves to the existing order after ownership and input checks.
5. Reserve stock with a stable order-line identity. Release partial reservations on definitive failure. Authorize payment for the frozen total only after all required lines are reserved. Hand off fulfillment under the agreed payment policy.

The expiry worker and checkout compete for the same open quote. For a PostgreSQL implementation, use a short transaction and a conditional write such as the following.

```sql
UPDATE quotes
SET state = 'accepted', order_id = $1
WHERE quote_id = $2 AND owner_id = $3
  AND input_digest = $4 AND state = 'open'
  AND expires_at > clock_timestamp()
RETURNING total_paise, currency;
```

The expiry worker uses the complementary time predicate and releases funds only if its own transition succeeds. See [PostgreSQL transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html#XACT-READ-COMMITTED) for concurrent update behavior. Define acceptance at the successful conditional transition in a transaction that ultimately commits. A device timestamp cannot reserve a place in the queue.

## Minutes 25–33 · Lose the payment response

At 12:01 the first submission commits. At 12:02 the provider accepts the authorization but its reply disappears. At 12:05 the customer reopens the app. The original quote has expired. The order still exists.

**Interviewer** — Why not run checkout again with today's price and refund the difference later?

**Candidate** — The shopper authorized one amount. Repricing would create a different instruction and could consume a second discount or stock reservation. Return the existing order as payment pending. Query the provider using the original operation reference and reconcile callbacks. Retry only if the provider contract still covers that operation key. For example, [Stripe documents a finite idempotency retention window](https://docs.stripe.com/api/idempotent_requests).

If the inventory hold expires while payment is uncertain, keep fulfillment blocked. A late authorization requires a fresh stock check. If stock cannot be secured, cancel the authorization or initiate a tracked refund for a captured amount. Keep the monetary outcome open until confirmed. Quote expiry never authorizes a second charge.

## Minutes 33–39 · Change the return policy

The shopper returns only the ₹800 item. Under our proportional allocation policy, the refundable merchandise amount is ₹720. The retained line stays at ₹1,080. If the promotion instead requires a minimum retained spend, specify that policy at purchase and preserve the rule revision. Running today's promotion engine against yesterday's purchase makes a support dispute impossible to reproduce.

If a promotion was issued by mistake, separate stopping new quotes from cancelling existing commitments. Record who approved an exception, which quotes it affects and what customers see. Test a region losing contact with the campaign authority. Continue issuing funded local holds within its allocation and stop when it is exhausted.

## Minutes 39–45 · Test the promise

Run `python3 checkout_lab.py`. It permutes expiry, submission and a double tap at the deadline. It also checks recovery after a lost response, changed inputs and partial-return arithmetic. The model represents serialized decisions. It does not call a payment provider.

In staging, race the expiry worker against two database sessions, change the promotion between quote and order, then interrupt the provider response. Verify a single order, one discount disposition, stable payment amount and no duplicate fulfillment. Measure quote-to-order price mismatches, stranded funds, oldest uncertain payment and reservation expiry during authorization.

**Closing recommendation** — Make the quote a funded, expiring promise and preserve the accepted order as the source of monetary truth. Price changes affect future quotes. Recovery follows the original order.
