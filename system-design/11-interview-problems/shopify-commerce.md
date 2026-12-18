# Design Shopify-style commerce when one store launches a limited release

[Handbook](../README.md) · [← TikTok-style video](tiktok-video.md) · [Problem index](README.md) · [Isolation exercise](tenant_lab.py) · [Airbnb-style rentals →](airbnb-rentals.md)

**Interviewer** — A sneaker brand launches at noon. Its queue is expected. What surprises us is that a bakery sharing the platform can no longer sell a cake. Fleet CPU is only 45%. Where do you look?

**Candidate** — I would trace a bakery checkout and measure time waiting for each shared resource. A tenant can exhaust a connection pool, lock a hot inventory row or fill a payment queue while most CPUs sit idle. First I want to know what the two merchants share and which service promise the bakery paid for.

The design and workload below are hypothetical. [Shopify's public account of its pods architecture](https://shopify.engineering/a-pods-architecture-to-allow-shopify-to-scale) provides background on grouping stores into independently operated units.

## Minutes 0–5 · Define the isolation contract

Assume a hosted storefront platform with custom domains, product pages, carts, checkout, merchant administration and order webhooks. Each order belongs to one store. Cross-store baskets and platform-wide inventory are out of scope. Shared infrastructure should reduce cost for small merchants while containing disruptions from a large sale.

| Surface | Launch behavior | Measure |
| --- | --- | --- |
| Product browsing | Serve cacheable content and omit optional recommendations under pressure | Page latency and origin traffic by store |
| New checkout | Admit within tested capacity or return a bounded wait | Attempt-to-admission time and rejection rate |
| Accepted order | Preserve the price, stock reservation and payment identity across retries | Duplicate effects and oldest unresolved order |
| Merchant imports | Pause bulk work before it crowds out transactions | Import age and backlog recovery time |

Set an interview target of p99 below 500 ms for admitted ordinary-store order creation, excluding the external payment round trip. Track rejected attempts separately. A service that rejects every bakery request has no meaningful successful-request latency. Compare each affected merchant with its own baseline as well as the aggregate.

## Minutes 5–10 · Find the first exhausted resource

Assume a cell has 200 usable database connections. Reserve 20 for recovery and critical maintenance. Under the tested mix, each order holds one connection for 60 ms total. With 180 connections the theoretical ceiling is 3,000 orders/s. Use 2,400/s as the initial operating budget to leave room for variance.

At noon, ordinary stores collectively need 600 orders/s and the launch store offers 4,000/s. At the operating budget we can serve the ordinary demand and admit 1,800 launch orders/s. If we queue all 2,200 excess attempts/s for a minute, 132,000 are waiting. Even if new launch traffic stops, clearing them at 1,800/s takes about 73 seconds. A two-second API deadline cannot absorb that queue.

Now let contention double the launch store's connection time to 120 ms. At the previous rates, ordinary work needs 36 connections and launch work needs 216. A request-rate quota that looked safe now demands 252 connections. Preserve the original operating target of 144 busy connections and the launch allowance falls to 900/s. This is why I would enforce concurrency at the database boundary as well as admission at the edge.

## Minutes 10–16 · Choose a placement boundary

```mermaid
flowchart LR
    U[Shopper] --> E[Domain resolution and edge cache]
    D[Store directory] --> E
    E --> A[Cell A admission]
    E --> B[Cell B admission]
    A --> Q[Per-store queues]
    Q --> W[Checkout workers]
    W --> L[(Cell A order and stock shards)]
    L --> O[Cell A outbox]
    O --> P[Budgeted payment and webhook workers]
```

A cell is a bounded set of application workers, storage shards, queues and connection pools. Assign a store to one writable cell at a time. A directory maps verified domain to store ID, cell and routing generation. Cache known routes locally. The cell must validate its ownership generation before accepting mutations. A stale edge cannot authorize an old writer.

| Record | Critical invariant |
| --- | --- |
| Store placement | One authoritative cell and monotonically increasing generation |
| Resource allocation | Store, workload class, guaranteed share, maximum in-flight work and expiry |
| Cart and order | Store ID participates in lookups, foreign keys and customer request uniqueness |
| Background task | Store ID, operation ID, routing generation, deadline and retry count |

Resolve the tenant from a verified domain or authenticated merchant context. Reject inconsistent identifiers. Include the store in cache keys and authorization checks even when two stores sell SKU 123. A test with identical account and product IDs across stores catches mistakes a throughput test cannot. If using [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), test with the actual application role, including pooled connection reuse and ownership privileges.

## Minutes 16–25 · Admit an order without starving the next store

1. Serve static assets at the edge. Use a store-specific cache namespace and a version for theme and catalog changes. Keep cart and buyer-specific data outside shared rendered responses.
2. Apply a cheap edge limit to repeated attempts. Give a waiting shopper a short-lived, store-bound admission token. Control token issuance across edge replicas. Each replica spending the entire allowance would multiply capacity claims.
3. Schedule ready work from per-store queues. Reserve capacity for normal traffic, distribute it fairly among active stores and let launch traffic borrow idle capacity in short units. Bound both queue length and queue age. Once a request cannot meet its deadline, release it before it holds a database connection.
4. At the worker, acquire an in-flight permit for the store and the cell. Charge expensive operations according to observed connection time. Keep the transaction short. Persist the order and outbox before calling a remote payment provider. The [checkout walkthrough](amazon-commerce.md) covers price and payment recovery.
5. Give payment reconciliation and existing order completion their own capacity. A paused promotion email or inventory import can resume later. A captured payment with an unresolved order deserves immediate attention.

A reservation is a minimum share under an agreed load envelope. It cannot protect an unlimited number of active tenants simultaneously. If a thousand stores each need ten guaranteed slots, the admission contract must account for all ten thousand slots or explicitly define a shared service class.

## Minutes 25–33 · Inject the noisy neighbor

At 12:00:10, the launch starts locking one popular stock row. Database hold time doubles. The edge continues admitting 1,800 launch orders/s. The bakery waits for a connection before executing any SQL.

**Interviewer** — Can we double the worker count?

**Candidate** — Additional workers increase the number of contenders for the same pool. I would reduce launch concurrency, bound work per hot SKU and inspect lock wait separately from query execution. For scarce stock, serialize reservation attempts by SKU or allocate bounded inventory portions to independent workers. Once available units are exhausted, stop issuing admission tokens for that offer.

Use per-cell measurements of connection occupancy and wait time to reduce admission quickly and restore it slowly. A single fleet average can hide a failed cell. Apply a separate ceiling to a shared payment provider too. If every cell independently assumes it owns the provider's regional quota, a launch can still harm unrelated stores.

## Minutes 33–39 · Move the next launch to a dedicated cell

For a scheduled high-risk event, compare the cost of a dedicated cell with the revenue exposed by a shared failure. Rehearse the move before the event. Copy the store snapshot, replay changes, freeze source writes, verify the target through the final position and switch the directory generation. Include payment receipts, undelivered outbox entries and pending reservations.

Workers resuming with old routes must re-resolve ownership. Preserve operation IDs during transfer so a resumed webhook does not become a second logical send. After the target accepts writes, a directory flip back to the old snapshot can lose orders. Use a fresh reverse transfer if the store must return. See [live range migration](key-value-store.md).

If the issue begins during an unplanned launch, first control admission in place. A full migration consumes extra storage bandwidth at precisely the point the cell has little to spare.

## Minutes 39–45 · Prove the guarantee

Run `python3 tenant_lab.py`. It compares a launch-first queue, reserved ordinary capacity and a scheduler that shares connection time. The simplified model uses one-second windows and identical requests within each class. It cannot predict p99 latency or lock behavior.

In staging, replay the launch with a slow SKU, repeated customer retries and a delayed payment dependency. Keep a synthetic bakery checkout running in the same cell and another in a separate cell. Measure attempts, admissions, completions, permit waits and payment backlog. Verify that idle capacity is reclaimable and that imports recover after the launch.

**Closing recommendation** — Price the isolation promise in the units of the constrained resource. Preserve a path for ordinary checkouts and accepted orders, and make the cost of dedicated placement an explicit commercial decision.
