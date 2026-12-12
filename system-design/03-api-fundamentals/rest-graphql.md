# REST versus GraphQL for a delivery dashboard

[Handbook](../README.md) · [← API gateway](api-gateway.md) · [Query exercise](query_shapes.py) · [WebSockets →](websockets.md)

**Interviewer** — A mobile courier needs a compact list of deliveries. Support wants depot names and proof status. Operations wants a desktop view with additional details. The mobile team says GraphQL will eliminate overfetching and the database team worries about unpredictable queries. What would you adopt?

> I would keep the existing confirmation command and compare two read designs on the same screen. One is a resource-oriented HTTP collection with a bounded summary view. The other is a typed GraphQL query with bounded pagination and batched field resolution. Both can use one network request. The question is whether independent client evolution saves enough engineering work to justify another execution and governance model.

The decision in this case is a scoped GraphQL pilot for the multi-client dashboard if query shapes keep diverging. The stable courier view can ship on the existing HTTP API. The [delivery confirmation contract](README.md) remains authoritative regardless of the read interface.

## 1. Clarify the comparison

REST is an architectural style whose constraints include a uniform interface, stateless interaction, cacheability and layering. A JSON endpoint does not automatically satisfy all of them. GraphQL defines a typed schema, a language for requesting fields and execution rules. It is commonly carried over HTTP. See [Fielding’s REST description](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm) and the [GraphQL specification](https://spec.graphql.org/September2025/).

For this review, hold the authorization scope, dataset, sort order, selected fields, freshness requirement and page size constant. Compare a useful screen, including retries and backend fan-out. Comparing a poorly designed REST client with a fully optimized graph would tell us very little.

## 2. Put both contracts on the board

The first screen needs 20 deliveries ordered by stable ID, each with an ID, state and depot name. Four depots are shared across the page. The server derives the courier’s permitted scope from the authenticated request.

### Resource-oriented HTTP

```http
GET /v1/deliveries?view=summary&limit=20 HTTP/1.1
Host: api.shop.example
Accept: application/json
```

```json
{
  "items": [
    {"id": "d1", "state": "confirmed", "depot": {"name": "Depot 1"}},
    {"id": "d2", "state": "pending", "depot": {"name": "Depot 2"}}
  ],
  "nextCursor": "page-2"
}
```

The response is abbreviated. A summary representation can include the depot name without forcing one additional request per row. A small number of named views makes cost, caching and compatibility easy to test. If every new screen requires another combination of flags, the provider begins maintaining a bespoke query language.

### GraphQL

```graphql
query DeliveryList($first: Int!, $after: String) {
  deliveries(first: $first, after: $after) {
    nodes {
      id
      state
      depot { name }
    }
    pageInfo { endCursor hasNextPage }
  }
}
```

Use 20 for the first page and omit the cursor. The schema advertises available fields. The caller selects a subset. The server still controls authorization, maximum page size, cost and execution. Selecting one field can require an expensive downstream join. A response containing fewer JSON bytes does not prove a cheaper database plan.

**Cursor question.** In production, make the cursor opaque and bind it to the tenant scope, filters and ordering contract. If sort order is by creation time, add a stable ID as a tie-breaker. A cursor alone cannot freeze a mutable result set. If support requires a repeatable audit export while records change, provide a snapshot or versioned export job. The lab uses a simple increasing ID to isolate the query-plan comparison.

## 3. Explain N+1 by tracing the calls

```mermaid
flowchart TD
    S[One screen request] --> L[Read 20 deliveries]
    L --> A[Resolve each depot independently]
    L --> B[Collect four distinct depot IDs]
    A --> C[20 additional lookups]
    B --> D[One batched lookup]
    C --> R[Assemble response]
    D --> R
```

Run `python3 system-design/03-api-fundamentals/query_shapes.py`. The [SQLite exercise](query_shapes.py) creates synthetic deliveries and four shared depot records. It counts executed SQL statements and compares the ordered result rows for equality. Each plan is usable behind either API. The script runs no HTTP service or GraphQL runtime.

| Execution plan | One delivery | 20 deliveries | 100 deliveries |
| --- | ---: | ---: | ---: |
| Join deliveries and depots in one query | 1 | 1 | 1 |
| List, then look up every row independently | 2 | 21 | 101 |
| List, then reuse each depot within the request | 2 | 5 | 5 |
| List, collect distinct IDs, then batch | 2 | 2 | 2 |

For a page of N rows with U unique depots, naive resolution costs 1 + N statements. Request-local memoization costs 1 + U. If the backend accepts at most B IDs per batch, a single collection phase costs 1 + ceiling(U / B). Fields discovered in later execution phases can create additional batches.

At 400 screens/s and 20 rows, the naive implementation dispatches 8,400 SQL statements/s. Batching reduces that to 800. A join issues 400. These are statement counts. They do not measure database CPU, bytes scanned, lock contention or end-to-end latency. A one-to-many join that expands every delivery into hundreds of photo rows could be more expensive than two bounded queries.

**Interviewer — Why not always join?** In this lab, deliveries and depots are in one relational store and the relationship is many-to-one. A join is a strong default. If depot data belongs to a separate service, a direct database join may violate ownership. Use a bounded batch endpoint or a local projection with a freshness contract. A projection introduces change capture, lag monitoring and rebuild costs.

**What goes wrong with batching?** A loader must preserve key-to-result correspondence even when the backend returns rows out of order or one ID is absent. Create request-scoped loaders with the relevant authorization context. Do not reuse cached private results across principals. Awaiting every lookup serially can prevent the loader from collecting keys into a batch. See [GraphQL.js guidance on N+1 and DataLoader](https://www.graphql-js.org/docs/n1-dataloader/).

## 4. Design partial failure as part of the schema

Suppose the depot service stalls. The delivery state is authoritative and the depot name is optional. With a resource API, return the list with a documented unavailable indication for the affected enrichment. Use an explicit status if callers must distinguish a missing association from a lookup failure.

In GraphQL, make the optional boundary deliberate. Assume the depot field is nullable and its name is non-null when a depot exists. A failed name resolution can propagate null to the depot while leaving the delivery available. If every parent edge is non-null, an error may instead invalidate the entire data result. See [GraphQL response semantics](https://graphql.org/learn/response/).

```json
{
  "data": {
    "deliveries": {
      "nodes": [{"id": "d1", "state": "confirmed", "depot": null}],
      "pageInfo": {"endCursor": "d1", "hasNextPage": false}
    }
  },
  "errors": [
    {
      "message": "Depot information temporarily unavailable",
      "path": ["deliveries", "nodes", 0, "depot", "name"]
    }
  ]
}
```

The example shows a one-row result. A successful HTTP exchange can still contain partial GraphQL data and errors. Instrument whether the client received usable mandatory fields. Separate missing optional enrichment from a failed delivery list. Never infer that a null confirmation means the courier should submit another delivery.

## 5. Bound work at the gateway and in the service

A route quota alone cannot distinguish a cheap status query from a deeply expanded dashboard. Suppose 20 deliveries can each include five packages and each package can include three tracking updates. That is 20 delivery objects, 100 package objects and 300 update objects before counting other fields. Doubling the outer page size doubles the entire expansion. A shallow query can still be costly.

| Control | Resource API | GraphQL |
| --- | --- | --- |
| Admission | Bound views, filters, expansion options and page sizes | Validate operations, bound list arguments and estimate field work using actual variables |
| Execution | Apply per-dependency deadlines and cap batch sizes | Apply the same controls to resolvers and cap concurrent downstream work |
| Authorization | Scope collection and individual resource access | Enforce domain permissions at every reachable data path, including nested fields |
| Cache | Key on valid representation and visibility dimensions | Include operation, variables and visibility scope. Resolve invalidation for composed results |
| Observability | Route template, view, result count and dependency timings | Stable operation identifier, cost estimate, resolver latency, batch size and partial errors |

A persisted operation helps identify a known query shape. A registered query taking an unbounded page-size variable can still overload the service. Validate variables too. Pre-register first-party mobile operations where release coordination allows it. Keep existing operation versions available while old apps remain supported.

For private delivery data, do not rely on a public shared cache. For reusable public reference data, ordinary HTTP validators may be sufficient. A GraphQL client can normalize returned objects by stable identifiers, but it still needs rules for eviction, tenant changes and stale fields. [HTTP caching semantics](https://www.rfc-editor.org/rfc/rfc9111.html) apply independently of what the UI framework calls its cache.

## 6. Defend the migration decision

**Would mutations eliminate the existing POST endpoint?** A mutation can expose the same domain command. Serial execution of top-level mutation fields within one GraphQL operation does not serialize independent requests, create a distributed transaction or deduplicate a mobile retry. Both interfaces must use the same request key, confirmation uniqueness rule and durable operation record.

**How do you introduce a new field without breaking clients?** Establish data availability and permissions first. Add the field with documented nullability, observe adoption and migrate consumers before removing the old field. Generated clients may treat new enum values as unexpected. Test the oldest supported mobile version. Deprecation is a signal to consumers, not proof they have upgraded.

**What would the pilot measure?** Run equivalent requests against the same authorized fixture. Test page sizes 1, 20 and 100, repeated and unique depot IDs, empty pages, a slow depot service and an expired cursor. Compare time to a usable screen, payload bytes, backend calls, database time, partial failures and the engineering effort to add one new view. Include cache misses and clients using older contracts.

**Recommendation for this retailer.** Ship the stable courier list as a bounded resource representation backed by a join. Pilot a graph for the independently evolving support and operations screens if repeated composition work justifies another runtime. Retain the original read path until the pilot demonstrates equivalent authorization, predictable cost and a viable fallback. If the only measured improvement comes from batching, apply batching to the current service first.
