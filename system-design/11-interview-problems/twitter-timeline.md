# Design a Twitter-style timeline when one post floods the fanout queue

[Handbook](../README.md) · [← Facebook-style feed](facebook-feed.md) · [Problem index](README.md) · [Fanout exercise](timeline_lab.py) · [Reddit-style communities →](reddit-communities.md)

**Interviewer** — A sports star posts the winning goal to 60 million followers. A minute later, people cannot see posts from their friends. The post API is healthy. What do you inspect first?

**Candidate** — I would follow a normal post from commit to its first appearance in a follower's timeline. If the delay is in distribution, I want the oldest queued work by author class, the number of recipient writes ahead of it and the spare write capacity. Counting posts alone hides the difference between a family update and a broadcast to millions.

This exercise designs a hypothetical reverse-chronological following timeline. The figures below are workload assumptions. For personalized ordering and privacy changes, see the [feed design](facebook-feed.md).

## Minutes 0–5 · Define a measurable freshness objective

Assume public short posts, follows, unfollows, blocks, deletions and reposts. Exclude global search, recommendations and trends. The author should see their own committed post immediately. For active followers, target 99% of ordinary posts becoming retrievable within five seconds under an agreed peak load.

Define retrievable precisely. If the reader issues a fresh home request five seconds after commit and the post belongs in the requested window, it should appear. A person who never opens the application should not inflate latency. Use synthetic readers and sampled production traces. An already open page can show a new-post indicator without changing the order beneath the reader.

Ask whether the five-second promise also covers broadcast accounts. For this design, their posts must be queryable through a shared author stream. We can meet that objective without writing every follower inbox in five seconds.

## Minutes 5–10 · Calculate how long the incident lasts

Assume the inbox fleet sustains 500,000 recipient writes/s. Ordinary authors already generate 400,000/s. The sports star has 60 million followers, of whom 12 million meet the recent-activity rule for push delivery.

| Question | Calculation | Result |
| --- | --- | ---: |
| Time to copy to every follower with the fleet dedicated to one post | 60M ÷ 500k | 120 s |
| Time to copy to active followers with the entire fleet | 12M ÷ 500k | 24 s |
| Time to clear the active burst while ordinary traffic continues | 12M ÷ (500k − 400k) | 120 s |
| Extra writes that fit in five seconds at spare capacity | 100k × 5 | 500,000 |

These numbers describe different harms. In a FIFO queue, a normal post arriving just behind the burst can wait about 24 seconds. Returning to the original queue depth takes two minutes. If the author posts every minute, the added average demand is 200,000 writes/s. The queue grows by six million writes per minute even though the worker fleet is fully utilized.

## Minutes 10–16 · Draw two paths to the same post

```mermaid
flowchart LR
    W[Post API] --> A[(Author stream and outbox)]
    A --> P[Distribution planner]
    G[Follow graph] --> P
    P --> Q[Bounded recipient batches]
    Q --> I[Reader inboxes]
    A --> C[Shared recent-post cache]
    I --> M[Timeline merge]
    C --> M
    G --> M
    M --> R[Reader]
```

Partition canonical streams by author. Give each post a stable ID and an immutable ordering key combining server-assigned publication time and a unique tie-breaker. Assign a monotonic sequence within each author stream to support recovery. Across regions, acknowledge clock skew and define the display order by the assigned key. Do not promise perfect real-time ordering.

Partition inboxes by reader. Store compact references with a uniqueness constraint on reader and post. Keep the graph in both directions. The planner enumerates followers of an author. The reader obtains followed authors and identifies the subset requiring pull. A graph projection can lag, so use current exclusion checks before returning sensitive content.

## Minutes 16–25 · Choose between push and pull

When a post commits, store its dispatch intent in the same transaction. The planner estimates active recipients, current queue delay and available capacity. Persist the chosen mode and its policy generation with the post so a retry observes the same plan.

| Mode | Best fit | Primary cost |
| --- | --- | --- |
| Push | Active readers of ordinary authors | Recipient writes, retry work and inbox storage |
| Pull | Authors whose bursts exceed the remaining delivery budget | Shared stream lookups and merge CPU |
| Hybrid | A hot account with predictable high-interest readers | Both paths, overlap accounting and deduplication |

For push, split the eligible recipient set into bounded batches with stable graph cursors. At 1,000 recipients per batch, 12 million followers still produce 12,000 tasks. Persist progress after idempotent writes. Limit the outstanding batches per author. Workers should be able to service other authors before the next batch from the same celebrity.

For pull, cache recent author posts near readers. At 80,000 timeline reads/s with 25 pulled authors per reader, the merge tier sees two million logical author lookups/s. A 99% cache hit rate still leaves 20,000 upstream lookups/s. Batch reads by shard, collapse simultaneous misses and replicate hot stream heads. A single central cache key can become the next bottleneck.

**Interviewer** — Why not use one million followers as the permanent threshold?

**Candidate** — An author with 800,000 active followers posting every second is more expensive to push than an author with ten million dormant followers posting monthly. Use both burst size and sustained rate. Estimate pull cost from how often followers open the app. Use separate entry and exit thresholds to prevent repeated switching during a short spike.

## Minutes 25–33 · Recover while the queue is already full

First stop expanding the hot post into additional batches. Preserve its canonical entry. Give ordinary authors a guaranteed service share and reserve a smaller allowance for repair. Priority alone will not help if all workers already hold enormous, uninterruptible tasks. The batch size limits time to regain control.

Suppose six million of the twelve million inbox writes have completed. Dropping the rest immediately would leave half the intended readers without a source. Establish pull coverage first.

1. Publish a routing revision identifying the author and first sequence covered by the shared stream. Ensure the cache can fall back to the canonical author log on a miss.
2. Make timeline readers consult the revised source list. During rollout, keep the old path available for readers still using older routing information. Require refresh or a server-side merge for expired source lists.
3. Once reader coverage is proven, stop redundant batches for the covered range. Already completed copies can coexist with pulled entries. Merge by post ID before applying the page limit.
4. To resume push, start it from a recorded sequence and retain pull coverage through the transition. Retire historical pull coverage only after backfill is verified or those posts leave the supported timeline window.

This is a queue recovery decision as well as a storage decision. The [Amazon Builders' Library discussion of backlogs](https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/) covers prioritization and keeping recovery work separate.

## Minutes 33–39 · Keep pagination stable during a mode switch

A reader's inbox contains posts 105, 102 and 99. The shared stream returns 104, 102 and 101. For a three-item page, merge both ordered sources and return 105, 104 and 102. The next page should start strictly below 102, yielding 101 and 99. Deduplicating after truncating each merged page can return a short page despite available content.

Bind the cursor to the viewer, upper ordering bound, last emitted key and source-plan revision. For the exercise, retain compatible source plans for the cursor lifetime. If the plan expires, request a refresh. A delayed insertion above the cursor may be missing until refresh. If the interviewer demands gap-free historical scrolling, materialize a bounded session or maintain per-source snapshot positions and account for their cost.

An unfollow or block overrides the older source plan. A deleted post is filtered during hydration even if its reference remains in several inboxes. Keep repost identity separate where the product intentionally shows distinct commentary.

## Minutes 39–45 · Check both sides of the trade-off

Run `python3 timeline_lab.py`. Compare FIFO, reserved capacity and pull delivery. The model uses one-second ticks, deterministic service and a single burst. It also merges overlapping sources during handoff. It does not model network latency, cache warming or real follower distributions.

In a load test, inject a second broadcast before the first backlog clears. Simultaneously flush one regional author cache and measure ordinary commit-to-visible latency, oldest batch age, read amplification, merge latency and duplicate or missing IDs. Roll back a routing change only when the replacement path covers the same sequence interval.

**Closing recommendation** — Reserve capacity for ordinary writers, route bursts that cannot fit the freshness budget to shared streams and test the read tier before shifting traffic. A healthy write queue can still hide a slow timeline.

Further practice · [Message queues](../06-asynchronous-communication/queues.md) · [Distributed cache](distributed-cache.md)
