# Design search autocomplete when a suggestion must disappear worldwide

[Handbook](../README.md) · [← URL shortener](short-links.md) · [Problem index](README.md) · [Prefix exercise](autocomplete_lab.py) · [Load balancer →](load-balancer.md)

**Interviewer** — A retailer returns suggestions from memory on every keystroke. Ranking indexes rebuild hourly. A catalog term must disappear globally within 30 seconds. One region loses its update stream. Can you preserve a 50 ms response target without serving the removed term?

> I would separate candidate generation from permission to display a candidate. Keep the hourly ranking index. Apply a small, independently versioned removal policy after collecting candidates and before returning them. If the region cannot establish policy freshness, return an empty suggestion list and keep ordinary search available. I would count that as degraded service even though the HTTP request succeeded.

## Minutes 0–5 · Ask what counts as a correct suggestion

| Question | Working agreement | Why it matters |
| --- | --- | --- |
| What is being completed? | Public product and category phrases, scoped by market and language | Eligible sources are controlled and reusable across users |
| What matching is required? | Prefix after locale-aware normalization, up to eight results | Typo tolerance and semantic completion are separate candidates for later work |
| What can be stale? | Popularity may lag an hour. Emergency removals have a 30-second decision deadline | Ranking and policy need different refresh paths |
| What latency is measured? | Server p99 below 50 ms, excluding the device’s debounce and network | Track keystroke-to-render independently |
| What if suggestions are unavailable? | Typing and explicit search still work | A stale suggestion index can be bypassed safely |

Define the removal promise carefully. Here it covers new service responses after the cutoff. A browser can still display an older in-flight response. If product requires removal from already visible screens, add client-side expiry, foreground revalidation and a clear policy for disconnected devices. The server cannot remove text already observed by a person.

## Minutes 5–10 · Estimate the workload

Assume 20 million daily active shoppers, five search sessions each and six requests per session after minimum-prefix and debounce rules. That is 600 million requests/day, about 6,944/s on average. A twelvefold peak gives approximately 83,333/s. At 800 bytes per response the peak application payload is about 66.7 MB/s before headers and compression.

A design that calls a remote ranking service for every candidate can multiply that rate. Fetching features separately for 32 candidates per request would require about 2.67 million feature reads/s. Precompute stable features and use bounded local reranking. Measure whether personalization earns enough additional successful searches to justify another dependency.

**Can we afford an in-memory index?** Assume one large locale has ten million phrases and an average of 18 normalized characters. A naive trie has an upper bound of 180 million non-root nodes before prefix sharing. Storing 32 four-byte candidate IDs on every such node could consume 23.04 GB for those IDs alone. Edges, scores, phrases, allocator overhead and the second index during replacement are additional costs. This upper bound is a reason to benchmark the actual corpus, not an estimate of the final resident size.

## Minutes 10–16 · Define interfaces and storage

A client sends `GET /v1/suggestions?q=caf&market=IN&locale=en-IN&limit=8`. Validate the prefix length, request size, allowed locale and maximum result count. The client assigns a local request sequence so that a delayed result for “ca” cannot overwrite a newer result for “caf.” For sensitive inputs, review URL logging and minimize retained query text.

```json
{
  "index_version": 104,
  "policy_version": 8,
  "suggestions": [
    {"id": "p3", "label": "Cafe table"},
    {"id": "p4", "label": "Cafe chair"}
  ],
  "degraded": false
}
```

| Record | Key | Contents |
| --- | --- | --- |
| Phrase catalog | market, locale, phrase ID | Approved display text, canonical form, category and lifecycle |
| Ranking input | locale, phrase ID, window | Aggregated counts, recency and quality features |
| Index manifest | locale, generation | Immutable index location, normalization version, digest and build cutoff |
| Policy release | scope, policy generation | Blocked IDs, canonical labels, effective time and coverage boundary |
| Serving telemetry | region, generation, time bucket | Response latency, candidate counts, filtered counts and degraded responses |

An authorized removal command names the affected scope, identities and reason. Return a durable policy generation and commit time. Expose regional application status separately. A command being recorded does not prove that every region has enforced it.

## Minutes 16–25 · Build the fast path

```mermaid
flowchart LR
    C[Approved catalog] --> B[Hourly index builder]
    P[Aggregated search signals] --> B
    B --> M[Verified immutable index]
    M --> R[Local candidate retrieval]
    Q[Prefix request] --> R
    R --> K[Merge and rerank]
    K --> F[Final policy and duplicate filter]
    A[Removal authority] --> V[Versioned local policy]
    V --> F
    F --> O[Up to eight suggestions]
```

**Candidate retrieval.** Start with a sorted normalized phrase array. Binary search finds the beginning of the prefix range. A broad prefix such as “s” can still match millions of rows. Precompute ranked candidates for high-traffic prefixes and scan only small ranges within a fixed work budget. A compressed trie or finite-state structure can reduce repeated traversal and memory. Compare build time, lookup p99, peak memory during swaps and quality of the returned results. See [Elasticsearch’s completion suggester](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-suggesters.html#completion-suggester) for a production implementation to evaluate.

**Ranking.** Start with approved phrases, aggregate recent popularity over a fixed window, discount old observations and use stable ID ordering to break ties. A product that is newly available may need editorial inclusion before it has enough impressions. Evaluate by locale and prefix length. Clicks alone reward entries already displayed near the top. Track successful searches, reformulations and abandonment alongside selection rate.

**Placement.** Replicate a locale’s index across workers if it fits comfortably during a two-generation swap. If a large locale must be split, prefix routing limits fan-out but concentrates common prefixes. Replicate the hottest prefix answers separately or split a large subtree and retain a parent summary. Hashing by phrase ID balances storage but requires querying multiple partitions for a prefix. Budget the slowest partition and define whether partial results are acceptable.

**Why store more than eight candidates?** Filtering and deduplication can remove the highest-ranked entries. If eight out of the top eight are suppressed, a cache of only eight returns nothing. Retrieve a bounded reserve such as 32, filter, then take eight. This is a quality heuristic. To promise the exact best eight allowed phrases, continue through ordered candidates until the remaining scores cannot beat the eighth result or the set is exhausted. Never relax the removal policy to fill the list.

## Minutes 25–33 · Remove a term without rebuilding the index

At time zero, a region has policy generation 7, proven current through that instant. At second 10, generation 8 suppresses a campaign phrase. The current ranking index still contains it. One region receives the new policy at second 12 and another stays disconnected.

1. **Publish an ordered change.** Persist the new policy and its publication obligation. Deliver full snapshots or a contiguous sequence of changes. A gap requires repair before declaring coverage current.
2. **Filter at the last decision point.** Union mandatory global restrictions with market restrictions. Match both stable identities and the intended canonical aliases. Apply this check after merging cached, local and personalized candidates. Prevent alternate sources from reintroducing a removed result.
3. **Bound disconnected operation.** Allow at most 30 seconds from proven policy coverage, reduced by clock uncertainty. The isolated region stops suggesting at second 30. The removal deadline is second 40, so stopping early is safe. A replayed older snapshot cannot extend the deadline.
4. **Renew evidence even when nothing changes.** A quiet policy stream needs an authoritative progress signal. Track freshness separately from policy generation. A valid refresh can attest that an unchanged generation remains current. A mere network heartbeat cannot prove the consumer applied all earlier changes.
5. **Keep caches inside the guarantee.** Cache candidate IDs before final filtering. Avoid shared response caching that can bypass the gate. Recheck policy generation and its deadline at emission. If the policy changes during a request, filter again or return no results.

**Interviewer** — “Can a rollback restore the removed phrase?” Reverting the ranking artifact must leave the latest restrictions in place. A policy rollback is another authorized, higher-generation action. During a normalization change, validate rules under both old and new representations before shifting traffic.

## Minutes 33–39 · Reproduce two failures

Run `python3 system-design/11-interview-problems/autocomplete_lab.py`. The [exercise](autocomplete_lab.py) creates two prefix indexes containing the same five records. The first retains three candidates per prefix. The second retains five. The two highest-ranked labels describe the same phrase using different case, whitespace and Unicode composition.

| Trial for prefix “caf” | Returned IDs | Explanation |
| --- | --- | --- |
| Five candidates, initial policy | 1, 3, 4 | Equivalent labels collapse into one |
| Three candidates, new restriction | 3 | The first two entries both match the removal |
| Five candidates, new restriction | 3, 4, 5 | Reserve candidates restore the requested three results |
| Isolated node at second 29 | 1, 3, 4 | Old evidence is still within its permitted lifetime |
| Isolated node at second 30 | None | Old policy expires and suggestions stop |

The lab uses case folding, whitespace normalization and Unicode NFC. It deliberately preserves accents. Canonically equivalent spellings of “café” match, while unaccented “cafe” is a separate word under this rule. Decide accent, transliteration and tokenization behavior per locale. Use [Unicode normalization guidance](https://www.unicode.org/reports/tr15/) and test against real vocabulary.

This small simulation uses full policy snapshots and an exact clock. It omits same-generation freshness renewal, a network and production ranking. Test those separately. If policy must disappear from a client screen within the same deadline, the client also needs an enforceable display lifetime.

## Minutes 39–45 · Defend launch and cost

Suppose one instance sustains 2,500 requests/s at the target latency with the production index. With three zones and an even split after one fails, each surviving zone needs ceiling(83,333 / 2 / 2,500) = 17 instances. At 60/40 skew, the busy zone needs 20. These figures use the unrounded demand of 600 million × 12 / 86,400 requests/s. Check the actual zone split and per-locale traffic. Reserve rollout memory and benchmark simultaneous policy replacement and index activation.

Run a shadow build, compare the top results by prefix cohort and then canary live traffic. Inject a delayed older response, a disconnected region, a missed policy change and an index rollback. Measure p99, useful suggestions per request, policy age, empty results caused by expired policy and the last emission of a removed phrase. Monitor each region individually. A global average can hide a single stale serving pool.

**Recommendation.** Start with replicated local retrieval and a versioned final policy check. Add more sophisticated ranking only after the simple path meets freshness, memory and quality goals. A temporary loss of autocomplete is acceptable under this contract. Serving a removed phrase beyond the agreed bound is a release failure.
