# Design web search when a deleted page survives an index refresh

[Handbook](../README.md) · [← YouTube-style video](youtube-video.md) · [Problem index](README.md) · [Removal exercise](search_lab.py) · [Amazon-style commerce →](amazon-commerce.md)

**Interviewer** — A publisher removed a page. Search stopped returning it in one region, but another still shows the title and snippet. An index rebuild brings the page back everywhere. Can you guarantee removal within one minute?

**Candidate** — I need to establish when that minute starts. A crawler may discover an unannounced removal hours later. For an authenticated publisher request that we accept at a known time, I can design a serving deadline independent of crawl and index refresh. The price is that a region without sufficiently current removal information must withhold uncertain results.

## Minutes 0–5 · Establish what the publisher means

Scope this hypothetical service to public HTML pages, keyword retrieval, ranking, snippets and verified publisher removals. Distinguish a temporary origin failure from a confirmed withdrawal. [HTTP 410 Gone](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.11) indicates likely permanent unavailability. A connection timeout alone provides much weaker evidence. Put ambiguous crawl observations through a separate recrawl policy.

Assume a 60-second deadline from the durable removal commit to suppression on new search requests. The removal covers the canonical page, known aliases, snippets and cached previews. An independent copy on another domain needs its own scope decision. Ask whether a later republication is permitted. Here a verified restoration creates a new content generation. A successful crawl cannot lift an explicit withdrawal.

| Decision | Authority | Freshness target for this interview |
| --- | --- | --- |
| Which pages match the words? | Inverted index | Minutes for ordinary updates |
| In what order should they appear? | Ranking and feature services | Scores may lag individual edits |
| May this document appear at all? | Removal ledger and verified serving snapshots | Within 60 seconds of acceptance |
| When can old bytes be reclaimed? | Index merge and retention workflows | Tracked separately from serving suppression |

## Minutes 5–10 · Estimate crawl, storage and query pressure

Assume two billion canonical documents. Refreshing 5% daily requires 100 million fetches/day, about 1,157/s on average. At 200 kB of compressed HTML per successful fetch, that is about 20 TB/day before retries. Per-host limits can dominate the schedule even with spare global bandwidth.

If compressed postings and stored fields average 12 KiB per document, the primary search index occupies about 22.4 TiB. Three copies need roughly 67 TiB before merge space, stored originals or parallel rebuilds. Replacing an entire index beside the current one can temporarily double the index footprint.

At 10,000 queries/s over 64 document shards, broadcasting every request creates 640,000 shard searches/s. Returning 30 candidates per shard yields 19.2 million candidate references/s at the coordinators. A remote authorization call for each candidate would dominate the design. Use local removal snapshots and batch the final checks.

## Minutes 10–16 · Separate discovery, retrieval and withdrawal

```mermaid
flowchart LR
    F[Crawl frontier] --> C[Fetch and parse]
    C --> D[Canonical document registry]
    D --> I[Index builders]
    I --> S[Search shard replicas]
    Q[Query coordinator] --> S
    S --> R[Merge and rerank]
    P[Verified publisher] --> L[Removal ledger]
    L --> V[Regional visibility snapshot]
    V --> R
    R --> H[Snippet and response assembly]
    V --> H
```

Schedule URLs by change rate, authority and host budget. Parse text, normalize URLs, resolve aliases and assign a stable document identity. Avoid aggressive normalization that collapses distinct pages with meaningful query parameters. Keep the canonical mapping versioned so a removal remains effective across a URL rename.

Index documents by a hash of document ID. Each shard holds a local inverted index mapping terms to documents and positions. A coordinator analyzes the query, requests local candidates, merges scores, removes duplicate documents and reranks a smaller set. Use compatible scoring statistics across shards or compare candidates with a common second-stage model.

| Record | Fields that prevent stale results |
| --- | --- |
| Document | Stable ID, canonical URL, known aliases, source generation and fetch token |
| Index entry | Document ID, indexed generation, postings and snippet reference |
| Policy event | Ordered position, document ID, decision, minimum permitted generation and scope |
| Serving snapshot | Partition, contiguous applied position, authority certification time and expiry |
| Cached candidate | Document ID, generation and score, with any snippet bound to that same generation |

## Minutes 16–25 · Trace a normal query and a removal

1. The coordinator asks one eligible replica per shard for its best candidates. Bound slow-shard waits and decide whether a partial response satisfies the search product. A stalled retrieval shard costs recall. An unavailable policy partition affects which candidates may be released.
2. Filter candidates against current removal information before generating snippets. Apply the same rule to cached results, related links and subsequent pages. A cache of final HTML that bypasses this check defeats the deadline.
3. If suppression removes too many top candidates, request deeper results within a latency budget. A shard returning only its first ten hits may hide the eleventh eligible page. Carry a continuation per shard. Return a short page when the budget expires.
4. When a verified publisher withdraws document D, record the decision and an outbox event atomically. Return a reference with the accepted time. Invalidate URL aliases, initiate search-index removal and clear cached representations asynchronously.
5. Regional consumers apply the policy change and advance a durable checkpoint together. Shard-local suppression speeds retrieval. A final independent check at the coordinator protects against stale replicas. [Elastic's explanation of near-real-time search](https://www.elastic.co/guide/en/elasticsearch/reference/current/near-real-time.html) illustrates the distinction between an indexed change and its visibility to readers.

The authority can issue a serving certificate for a consistent checkpoint at time T. A region uses it only after applying every policy event through that checkpoint. An idle partition can receive a fresh certificate for an unchanged position. An isolated consumer cannot renew a certificate using its own clock.

## Minutes 25–33 · Break the policy stream and restore an old shard

At second zero a region has applied through policy position 40. At second one position 41 removes D. Position 42 concerns another document and arrives first. A consumer that records the largest observed position will advertise 42 while still returning D.

Buffer 42 and retain the contiguous checkpoint at 40. The authority's certificate for 42 becomes usable only after 41 is applied. Give each certificate 45 seconds from the authoritative snapshot, with up to two seconds of uncertainty at each endpoint. A pre-removal certificate can remain acceptable for up to 49 seconds. At expiry, route to another current region or withhold candidates in the affected partition. Apply the same deadline before releasing a delayed response.

**Interviewer** — Why not just force an immediate refresh on every shard?

**Candidate** — A refresh helps replicas that already received the change. It cannot fix an omitted event, a disconnected region, a cached snippet or an old index restored tomorrow. I would keep serving policy independently durable and require every replacement shard to pass a removal replay check before it receives traffic.

## Minutes 33–39 · Allow a publisher to restore the URL

Suppose generation 7 was withdrawn. The publisher explicitly restores the page at generation 8. A boolean flag that simply changes from hidden to visible would make an old generation 7 snippet eligible again. Store the minimum permitted generation with the restoration. Keep the result absent until a suitable index entry and matching snippet are available.

A crawler that started before deletion must retain its original fetch token. Reject its completion if the registry generation changed. Never assign an old response a new generation simply because it finished later. For an alias discovered after withdrawal, resolve it through the current identity registry before indexing. Unknown aliases remain a discovery limitation and should be reported as such.

To rebuild, pin a registry snapshot and log position, build the new shards privately and replay later changes. Compare removed IDs and generation floors with the serving policy. Keep the policy check during cutover and rollback. Purge old policy records only after older backups, crawler responses and cached generations can no longer reenter service without revalidation.

## Minutes 39–45 · Prove the deadline

Run `python3 search_lab.py`. It reorders removal, an unrelated event and restoration. It checks that a missing position prevents checkpoint advancement, a stale certificate eventually blocks service and a restored page cannot expose its old snippet. The model assumes a known canonical identity and a reliable authority.

For a production drill, warm query and snippet caches in two regions. Disconnect one policy consumer, withdraw the page, then restore yesterday's index in the other region. Search by exact title, alias and a rare phrase from the body. Test old cursors and cached previews. Include an unrelated result to quantify unnecessary suppression.

Track the last visible response relative to the removal commit, oldest missing policy position, short-page rate, affected query volume and stale crawler rejections. Report time to discover an unannounced deletion separately. A fast propagation metric cannot explain a slow crawl.

**Closing recommendation** — Keep index freshness and removal enforcement independently measurable. Spend coordination on the decision to disclose a document while allowing ordinary ranking and index refresh to progress at their own rates.

Further practice · [Autocomplete removal](autocomplete.md) · [Distributed key-value store](key-value-store.md)
