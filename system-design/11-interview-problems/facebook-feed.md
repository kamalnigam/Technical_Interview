# Design a Facebook-style feed when a public post becomes private

[Handbook](../README.md) · [← Tinder-style matching](tinder-matching.md) · [Problem index](README.md) · [Visibility exercise](feed_lab.py) · [Twitter-style timeline →](twitter-timeline.md)

**Interviewer** — An author changes a public post to friends only. A reader has already loaded page one. On page two, a friend's reshare exposes the original text. The post service correctly denies a direct lookup. What would you change?

**Candidate** — I would separate the list of stories worth considering from the decision to show each story. A ranking session may preserve yesterday's ordering. It cannot preserve yesterday's permission. I also need to know whether a reshare is an independent copy or a reference whose visibility depends on the original.

## Minutes 0–5 · Decide what must disappear

Assume a personalized home feed with original posts, reshares and group activity. A reshare references the original. For this exercise, hide the entire reshare if the viewer loses access to either object. That includes the resharing user's caption, the preview and the explanation of why it was recommended. Independently authored copies and previously downloaded content are outside this guarantee.

Use a strict interview contract. Any feed request beginning after a successful privacy update must respect it. A request overlapping the update may use a consistent decision made before the change. If the interviewer also prohibits releasing an overlapping response, revisit that boundary explicitly.

| Viewer action | What must remain stable | What must be checked again |
| --- | --- | --- |
| Scroll to page two | Relative order of surviving candidates | Current audience, blocks and group membership |
| Open a reshare | Original post identity | Permission for both original and wrapper |
| Refresh the feed | No dependency on the previous cursor | Current candidates, scores and permissions |
| Open an old media link | Asset identity | Current right to retrieve that asset |

The workload and protocol below are hypothetical. [Meta's public discussion of ranking](https://engineering.fb.com/2021/01/26/ml-applications/news-feed-ranking/) provides background on personalized scoring.

## Minutes 5–10 · Size permission checks separately from scoring

Assume 25 million daily readers request 12 pages each. At eight times the daily average, expect about 27,800 page requests/s. A first-page ranker evaluating 400 candidates would score 11.1 million candidates/s if every request started a new session. Measure the actual fraction of first pages before sizing that tier.

For a 20-card page, check a first batch of 40 candidates. If a quarter are reshares, that is 50 object references before deduplication, or roughly 1.39 million references/s at peak. Batching cuts network calls. The policy service still needs to evaluate the relationships. Group requests by authority, reuse identical checks within one snapshot and bound the number of refill batches.

A five-minute session holding 200 references at 32 bytes each costs 6.4 kB before indexes and replication. Two million concurrent sessions need 12.8 GB of raw references. That is the price of stable scrolling. If most users leave after page one, materialize shorter sessions and measure duplicate stories after refresh.

## Minutes 10–16 · Draw the read path first

```mermaid
flowchart LR
    P[Post catalog] --> O[Change outbox]
    O --> I[Candidate inboxes]
    O --> X[Projection cleanup]
    I --> R[Ranker]
    L[Recent author and group posts] --> R
    R --> S[Ordered session IDs]
    S --> H[Feed assembler]
    A[Audience and relationship authority] --> H
    P --> H
    H --> V[Viewer]
```

Push references from ordinary authors into active readers' inboxes. Pull recent posts from large groups and high-fanout accounts. Merge by story ID. Apply inexpensive eligibility filters before scoring, rank for relevance and freshness, and limit repeated authors. A ranking timeout can fall back to chronological order. A permissions timeout must suppress uncertain stories.

| Record | Fields that matter |
| --- | --- |
| Post | ID, author, immutable content revision, audience, policy revision, deletion state |
| Story | Story ID, original ID, wrapper ID if present, group context |
| Session | Viewer, session ID, ordered story IDs, model version, expiry |
| Projection update | Object ID, increasing revision, state and event ID |

Partition candidate inboxes by viewer. Store canonical posts by post ID. Keep the audience and relationship checks behind a service capable of returning a consistent authorization decision. Its cost is a first-class part of this design.

## Minutes 16–25 · Serve one page safely

1. The writer commits a post revision and an outbox record together. The post's authoritative policy becomes effective at commit. An asynchronously updated copy of that policy cannot satisfy the strict contract on its own.
2. On the first read, collect candidates and freeze their order for a short session. Return an opaque, viewer-bound cursor containing the session identity and scan position. Keep protected text out of cursors and candidate caches.
3. Resolve dependencies for the next batch. Ask the authority to evaluate each story against a snapshot current at or after request start. Include the original, wrapper, author blocks and applicable group membership. With separate stores, require a coordinated snapshot or a validated revision protocol. Independent reads can combine permissions that never coexisted.
4. Fetch only the content revisions covered by those decisions. If the catalog returns a newer revision, reevaluate it before release. A permissive decision for older text must never expose a later edit. [Google's Zanzibar paper](https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/) discusses ordering between object changes and access decisions.
5. Return up to 20 authorized cards. Advance the cursor through the last candidate actually consumed, including denied candidates. Do not discard eligible candidates merely because they were prefetched. If the scan budget expires, return a partial page with a continuation.
6. Authorize media bytes separately. A cached image or rendered feed response must not bypass the policy decision. See the [private photo walkthrough](instagram-photos.md) for the trade-off if the business accepts bounded revocation delay.

## Minutes 25–33 · Change privacy between pages

Consider a frozen candidate order of A, B, C, D, E and F. Page one returns A and B. C is the original post. D is a public reshare of C. The author restricts C before the next request. The reader is outside the new audience.

| Strategy | Page two | Consequence |
| --- | --- | --- |
| Reuse the rendered page | C, D | Both representations leak |
| Check only the outer story | D, E | The reshare leaks |
| Check every dependency and refill | E, F | The remaining order is preserved |

A cleanup worker receives revision 12 restricting C, then revision 11 announcing its original publication. Retain the latest applied revision even when a projection entry becomes invisible. A delayed add cannot recreate the entry. For viewer-specific changes, invalidate only affected candidates where practical. Shared ranking data can retain an opaque reference while cleanup runs.

**Interviewer** — Why spend money on cleanup if every response checks visibility?

**Candidate** — Stale entries consume scan capacity. If only one candidate in ten survives, a 20-card page needs about 200 candidates on average. With a scan cap of 120, users see short pages. Measure the rejection rate by reason and rebuild affected inboxes when filtering becomes expensive.

## Minutes 33–39 · Isolate a serving region

An isolated region cannot prove that a public post is still public if the author can immediately restrict it elsewhere. Route to a healthy authority or omit the item. Even public content needs that check under this contract. Continue serving only independently eligible content, and explain partial results without revealing which author changed privacy.

If product demands uninterrupted availability, propose a measured alternative such as a 30-second withdrawal window. Cache decisions only until their original deadlines and quantify the extra exposure. If the requirement instead covers overlapping responses, a final read alone leaves a race. Coordinate response admission with revocation, drain earlier admissions before acknowledging withdrawal and define how stalled connections are handled.

## Minutes 39–45 · Test the exposure paths

Run `python3 feed_lab.py`. The exercise changes access at every boundary in a six-story session, varies page size and reorders projection updates. It assumes a correct authority and tests how the assembler uses its decisions.

In staging, freeze the feed workers, revoke access, load an old cursor and inspect the response body, previews and recommendation explanations. Include a viewer who remains eligible. Replay an older publication event and repeat with the authority unavailable. Track denied-object disclosures, authorization latency, partial-page rate and candidates scanned per returned card.

**Closing recommendation** — Preserve ordering for a pleasant read, evaluate permissions for each response and use cleanup to recover efficiency. The price of immediate privacy is that a disconnected region may have to return less content.
