# Design Reddit-style communities when a breaking story overwhelms ranking

[Handbook](../README.md) · [← Twitter-style timeline](twitter-timeline.md) · [Problem index](README.md) · [Vote exercise](vote_lab.py) · [Netflix-style streaming →](netflix-streaming.md)

**Interviewer** — A breaking story attracts 60,000 vote changes per second. A reader switches from upvote to downvote. The arrow changes, the score barely moves and the story stays at the top. Did we lose the vote?

**Candidate** — I would inspect three records. Which choice did the vote service commit for that reader? Through which version has the score processor applied their changes? Which score snapshot did the community ranking use? The arrow, score and position have different freshness requirements. I want to explain their disagreement without making every voter wait for a leaderboard rebuild.

This is an original interview model. The scoring rule and traffic assumptions are illustrative.

## Minutes 0–5 · Define what a successful vote means

Support communities, posts, threaded comments, voting, moderation and two views called New and Hot. Use the same vote protocol for posts and comments. Rank comments within their parent thread. Exclude personalized recommendations and cross-community trending from the first release.

| Surface | Contract for this exercise |
| --- | --- |
| My vote | After acknowledgment, a refresh shows my committed choice or a later accepted change |
| Public score | Sum of the latest eligible contributions, with a target lag below five seconds under normal load |
| Hot listing | Publish a new ordered snapshot every 30 seconds when healthy |
| New listing | Read recent eligible posts without waiting for the ranking pipeline |
| Moderator removal | Exclude the item on new reads after the removal commits, including reads of older snapshots |

Ask whether a locked thread permits voting. Assume a lock stops comments and an explicit voting restriction stops votes. These decisions need distinct policy fields. An unavailable ranker must not change either rule.

## Minutes 5–10 · Locate the hot write

Assume one story receives 60,000 accepted changes/s for three minutes. That is 10.8 million changes. At 200 bytes per event, allow 2.16 GB of raw event data before replication and indexing. Updating one post row synchronously would force every writer to contend on the same record.

Distribute votes for the story across 128 logical buckets using a stable hash of voter ID. Average demand becomes about 469 changes/s per bucket. If a tested bucket sustains 800/s, a bucket at twice the average still overloads. Inspect the maximum bucket rate and the mapping of buckets to physical nodes. Hosting all 128 on one node defeats the placement decision.

Suppose consumers can apply 40,000 changes/s during the burst. They accumulate 3.6 million changes in three minutes. After traffic drops to 10,000/s, the net recovery rate is 30,000/s. Catch-up takes another 120 seconds. That estimate tells support how long readers might see old rankings even after voting traffic looks healthy.

## Minutes 10–16 · Draw the write path and the two listings

```mermaid
flowchart LR
    C[Client] --> V[Vote API]
    V --> D[(Vote shards and outbox)]
    D --> E[Change stream]
    E --> B[Bucket projections]
    B --> S[Score snapshots]
    S --> R[Community ranker]
    R --> H[Hot listing]
    P[Post catalog] --> N[New listing]
    H --> F[Visibility and hydration]
    N --> F
    M[Moderation authority] --> F
    F --> C
```

Partition canonical votes by target and bucket. A post belongs to one community, but the community ID alone is a poor write key during a major event. Keep the post body and comment tree independent of the score. Store each comment's parent and thread root. Page popular branches separately so opening the story does not fetch every reply.

| Record | Key and durable state |
| --- | --- |
| Vote | Target and voter, choice in −1, 0, +1, increasing version |
| Command receipt | Voter, target, request ID, payload digest and original result |
| Projected contribution | Target and voter, latest applied version and effective choice |
| Bucket summary | Target and bucket, subtotal and increasing summary revision |
| Ranking snapshot | Community, generation, calculation time, input progress and ordered IDs |

## Minutes 16–25 · Follow a change of mind

The client sends the desired choice, request ID and last observed vote version. A toggle command is ambiguous on retry. Setting the desired state makes the caller's intention explicit.

1. Authenticate the voter and check eligibility. In a shard transaction, look for a previous command receipt before checking the expected version. An identical retry recovers its outcome. Reject a changed payload under the same identity.
2. Serialize changes to the voter-target row. If another device has already advanced the version, return the current choice for reconciliation. Commit the new state, receipt and outbox event together. Return the choice and version immediately.
3. Associate the client's displayed arrow with that version. A delayed response from an older request cannot overwrite a newer choice. On refresh, use a sufficiently current replica or read from the authoritative shard.
4. Emit an absolute contribution with its version. In one projection transaction, ignore older or equal versions, subtract the previously projected contribution, add the new one and persist the new version. Keep a versioned zero for a withdrawn vote. Removing the entire row too early lets an old event restore a vote.
5. Publish full bucket subtotals with revisions once per second. The score service replaces only older summaries. For a hot story this bounds normal summary traffic to 128 updates/s. Avoid writing a global score for each vote.

A consumer may crash after updating the projection and before acknowledging its stream position. [Kafka's delivery semantics](https://kafka.apache.org/41/design/design/#semantics) provide useful context. Here the projection's atomic state transition makes replay safe even when the destination is a separate database.

## Minutes 25–33 · Deliver the events out of order

Consider one voter. The previous contribution is zero. The voter selects +1 at version 1, switches to −1 at version 2 and clears the vote at version 3.

| Arrival | Previous projected choice | Applied change | New subtotal for this voter |
| --- | ---: | ---: | ---: |
| Version 2 arrives first | 0 | −1 | −1 |
| Version 1 arrives late | −1 | 0 | −1 |
| Version 2 repeats | −1 | 0 | −1 |
| Version 3 arrives | −1 | +1 | 0 |

**Interviewer** — Why not send the original change of minus two for version 2 and discard older versions?

**Candidate** — Minus two assumes the projection already includes plus one. If version 2 arrives first, applying that delta and skipping version 1 produces an impossible contribution. An absolute choice lets us jump across missing intermediate versions. If the business needs the full history for abuse review, preserve the event log separately.

During lag, keep the reader's own choice accurate and mark the public score as delayed. Avoid adding a local delta to a score snapshot unless the system knows whether that snapshot already includes the change. Otherwise the same vote can appear twice.

## Minutes 33–39 · Publish a useful ranking despite lag

Use a simple interview formula such as net score divided by the square root of age in hours plus two, with newer posts winning ties. Recompute candidates periodically even when no votes arrive because the time term changes. Negative scores drift toward zero under this formula. Ask whether the product wants that behavior before adopting it.

Take candidates from recent submissions and recently competitive posts. Publish an immutable generation and atomically swap the community pointer. A cursor holds the generation and position. This yields stable scrolling while newer snapshots are built. Sampling a limited candidate set can miss an older story gaining momentum. Include newly active items from the change stream and measure recall against an offline full ranking.

If one bucket stops reporting, retain its last subtotal, expose its age and avoid treating silence as zero. Track progress using source offsets or explicit checkpoints even during idle periods. Fall back to New if inputs exceed the agreed freshness budget. Recheck moderation independently at response time. An old Hot snapshot cannot override removal.

## Minutes 39–45 · Rebuild and verify

Run `python3 vote_lab.py`. Compare versioned source deltas with absolute state across every unique ordering of three changes and a duplicate. Then inspect a late event after withdrawal and a second voter's independent contribution.

For a rebuild, snapshot canonical votes at recorded shard positions, build a separate projection, replay subsequent changes and compare both projections at a common boundary. Compare sampled per-voter versions as well as totals. Opposite errors can cancel in a sum. Switch readers only after verifying the new generation and retain the previous one for rollback.

In staging, stop one consumer, vote from two devices, remove the story and replay the backlog. Measure vote acknowledgment latency, stale arrow reversions, oldest unapplied change, rank age and removed-story disclosures.

**Closing recommendation** — Keep the durable vote small and independently recoverable. Spend the freshness budget on aggregation and ranking while protecting the user's choice and moderator decisions.

Further practice · [Change data capture](../06-asynchronous-communication/cdc.md) · [Feed privacy](facebook-feed.md)
