# Design a URL shortener when a revoked link goes viral

[Handbook](../README.md) · [Problem index](README.md) · [SQLite and cache lab](short_links_lab.py) · [Search autocomplete →](autocomplete.md)

**Interviewer** — A retailer prints a short link on packaging. The owner revokes the link, then a popular video sends 80,000 clicks per second to that code. How quickly can you stop redirects without taking down every other campaign?

> I would distinguish a decision our service makes from a destination somebody has already learned. I can bound when our edges stop issuing new redirects. I cannot make a browser forget a URL or recall an earlier response. For this exercise I will offer a five-second cutoff after the authoritative revocation commits. An isolated edge must stop redirecting when its evidence expires. That availability cost needs explicit product agreement.

## Minutes 0–5 · Establish the contract

| Ask the interviewer | Working assumption | Design implication |
| --- | --- | --- |
| Can owners edit a destination or reuse an expired code? | Destinations are immutable. Owners can expire or revoke. Never reassign a code | Old printed links cannot acquire a new meaning |
| Who can create and manage links? | Authenticated owners, one managed short domain, optional custom aliases | Enforce ownership on changes and global alias uniqueness within the domain |
| What counts as a successful click? | An eligible GET receives a temporary redirect. HEAD is supported separately | A redirect is not proof the destination loaded |
| What latency matters? | Edge decision p99 below 30 ms at peak, excluding user-to-edge transit | Keep ordinary lookups local and measure misses separately |
| How exact are analytics? | Approximate counts by campaign and minute are acceptable | Do not serialize a click counter on the mapping row |

Clarify that the five-second cutoff applies to new redirect decisions, including any managed CDN layer. A response issued before the cutoff may arrive later. Never promise to revoke access to the destination itself. A private resource must enforce its own authorization.

## Minutes 5–10 · Size the workload and identifier space

Assume 10 million new links and one billion redirect requests per day. A sale produces a tenfold read peak. Use decimal storage units.

| Quantity | Calculation | Implication |
| --- | --- | --- |
| Average creations | 10,000,000 / 86,400 ≈ 116/s | Even a tenfold write peak is about 1,160/s |
| Average and peak lookups | About 11,574/s and 115,741/s | One 80,000/s campaign can dominate the peak |
| Five-year mapping count | 10 million × 365 × 5 = 18.25 billion | Retention and indexes deserve explicit budgets |
| Logical mapping storage | 18.25 billion × 500 bytes ≈ 9.13 TB | Three copies need about 27.4 TB before indexes, backups and overhead |
| Raw click records | One billion × 150 bytes = 150 GB/day | A month of analytics can rival years of mapping data |

Ten case-sensitive base62 characters provide 62¹⁰ ≈ 8.39 × 10¹⁷ values. At 18.25 billion allocated codes, the chance the **next** uniform candidate collides is about 2.17 × 10⁻⁸. Across the entire build, the expected number of colliding pairs is about n(n−1)/(2 × 62¹⁰), or 198. A low probability on one request does not justify skipping uniqueness enforcement.

I would generate a random candidate and perform an atomic insert-if-absent. Retry collisions within a small budget. A sequential allocator encoded in base62 avoids random collisions but concentrates allocation and produces predictable codes. Preallocated ID ranges reduce coordination at the cost of managing ownership during failover. Neither encoding is an access-control mechanism. Preserve path case through every proxy.

## Minutes 10–16 · Define the API and storage model

| Request | Success | Important alternative |
| --- | --- | --- |
| POST /v1/links with destination, optional alias, expiry and Idempotency-Key | 201 with canonical short URL and revision | Same key and body recover the original link. Changed input or claimed alias returns 409 |
| GET /{code} on the short domain | 302 with Location and Cache-Control no-store | Unknown code 404, confirmed retired code 410, unable to establish freshness 503 |
| GET /v1/links/{code} on the management domain | Owner-authorized metadata and revision | Do not expose owner data to public redirect callers |
| DELETE /v1/links/{code} | 204 after the durable retirement transaction | Repeating the same authorized retirement preserves the original decision |

Keep the redirect host separate from management paths. Accept supported absolute HTTP or HTTPS destinations, enforce size and policy limits, and prevent direct loops into the short domain. A failed validation must not consume a custom alias. Scope replay keys by owner and bind them to normalized creation input.

| Logical record | Key | Fields and access pattern |
| --- | --- | --- |
| Mapping | domain, code | destination, owner, state, revision, expiry. One lookup on redirect |
| Creation receipt | owner, request key | input digest and assigned code. Resolve ambiguous creation |
| Owner listing | owner, creation time, code | Paginated management view. May lag if documented |
| Invalidation outbox | event ID | domain, code, revision and state. Retry publication |
| Click aggregate | campaign, minute, bucket | Merge counters asynchronously without touching the mapping |

Start with a transactional store that enforces both creation identities. Reserve the code, insert the receipt and publishable state in one transaction. A separate hash-sharded store keyed by code may place the owner receipt on another shard. Before splitting, choose a transaction-capable store or an explicit recoverable allocation protocol. Two independent conditional inserts can leave an orphaned code after a crash.

## Minutes 16–25 · Draw the two paths

```mermaid
flowchart LR
    O[Campaign owner] --> M[Management API]
    M --> D[(Mapping, receipt and outbox)]
    D --> I[Invalidation relay]
    I --> E[Edge lookup and policy check]
    C[Browser] --> E
    E -->|Miss or expiry| R[Regional request coalescer]
    R -->|Authoritative validation| D
    E -->|302 or explicit refusal| C
    E -.-> A[Buffered click summaries]
```

**Creation.** A successful POST returns the assigned code. An immediate click can race an earlier negative cache entry for a custom alias. Invalidate that entry on creation and bound negative caching. If first-click visibility is mandatory, recheck negative hits against the authority for newly activated names or eliminate negative caching for that namespace. Protect the source with a separate admission budget for unknown codes.

**Redirect.** Look up the case-sensitive code in an internal edge cache. Validate the mapping’s revision, business expiry and freshness deadline immediately before issuing the response. On a miss, coalesce concurrent reads by code. The regional layer returns a verified mapping with its original deadline. A cold read may exceed the 30 ms target. Measure the actual p99 under small campaigns as well as the popular code.

**Why a temporary redirect?** Permanent responses can outlive our ability to correct a destination. Use an explicit no-store policy for the outbound response, including negative and uncertain responses where appropriate. Keep the managed mapping cache separate from HTTP response caching. A temporary status alone does not define every cache’s behavior. See [HTTP redirect semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.4.3) and [HTTP cache controls](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5).

## Minutes 25–33 · Prove the revocation bound

Let an authoritative validation at time S establish that v1 is active. Its latest permissible use is the earlier of business expiry and S + 5 seconds. Use a conservative allowance for clock uncertainty and delivery processing. The authority must give a current answer or a proven coverage boundary. A fresh timestamp attached by a lagging replica is insufficient.

If revocation commits at R after that validation, then S ≤ R and S + 5 ≤ R + 5. An older active result cannot authorize a redirect beyond the promised cutoff as long as **every** layer preserves the deadline. For a validation overlapping revocation, use a conservative observation time such as the start of the authoritative read. Never start a fresh lifetime when the response eventually arrives.

| Second | Event | Required decision |
| ---: | --- | --- |
| 0 | Authority validates v1 | Deadline is second 5 |
| 1 | Owner revokes, committing v2 and its outbox record | Contract cutoff is second 6 |
| 2 | One edge receives v2 while another is isolated | Connected edge raises its minimum revision and drops v1 |
| 4 | An old v1 load finishes | Connected edge rejects it. Isolated edge may use it only until second 5 |
| 5 | Original evidence expires | Revalidate or withhold the redirect |
| 7 | A cache that restarted its five-second timer still serves v1 | Contract violation |

Run `python3 system-design/11-interview-problems/short_links_lab.py`. The [lab](short_links_lab.py) forces a code collision, tests a replay and conflicting input in SQLite, then injects the two cache histories. Its clock is exact and the cache steps are sequential. A production implementation needs atomic version checks and a measured clock-error bound. If the clock becomes unreliable, require authoritative validation or decline the redirect.

## Minutes 33–39 · Challenge the design

**“Why not just push a purge?”** A purge reduces typical delay. A disconnected edge can miss it. The deadline supplies the upper bound. If the product demands zero stale decisions after acknowledgment, consider an authoritative check on every decision or a revocation protocol that waits for earlier grants to expire before acknowledging. Both change latency or availability.

**“Will five-second validation melt the origin?”** With 100 active edge locations, one coalesced refresh per location every five seconds averages 20 validations/s for a single hot code. The synchronized burst can still be 100. Ten million distinct active codes refreshed at that cadence would need two million validations/s even with one location per code. Refresh on demand, coalesce regionally and measure distinct active code-location pairs. If the long tail dominates, test a replicated revocation index with a proven freshness checkpoint and stop serving when coverage expires.

**“What about region loss?”** Keep one authoritative write path per code, replicate durable state across the chosen failure domains and reject unsafe writes during an uncertain promotion. Edges can continue only through their remaining validity. Never mistake an unavailable validation service for a confirmed deletion. Track time spent returning 503 separately from expected 410 responses.

## Minutes 39–45 · Launch and close

Replay a hot campaign, disconnect one edge from invalidations, delay a fill and fail the writer during a revoke retry. Probe every region with controlled links. Collect the last observed redirect decision relative to the revocation commit, validation delay, hit rate by popularity, coalesced origin reads and user-visible failures. A high hit rate cannot excuse a single redirect outside the promised cutoff.

**Recommendation.** Keep mappings immutable, make retirement durable and enforce the freshness bound at the last managed decision point. Fund the hot-key and disconnected-edge drills before optimizing identifier length. The next [autocomplete problem](autocomplete.md) applies a similar removal deadline to millions of prefix lookups without rebuilding the ranking index on every change.
