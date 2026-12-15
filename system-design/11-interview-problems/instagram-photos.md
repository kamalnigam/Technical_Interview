# Design Instagram-style photos when a private image must disappear

[Handbook](../README.md) · [← Spotify-style audio](spotify-audio.md) · [Problem index](README.md) · [Privacy exercise](photo_lab.py) · [Notifications →](notifications.md)

**Interviewer** — Anika removes a follower from her private account. The follower refreshes their feed and still sees her photo. Opening the post now fails, but yesterday's thumbnail URL works. Which service owns this bug?

**Candidate** — I would trace the feed response and the byte response separately. The feed may contain an old post ID, a cached caption or even an embedded preview. The image edge may treat possession of a URL as authorization. I want one visibility decision that covers every representation, and a time limit on how long any serving path can rely on old evidence.

This is a hypothetical photo-sharing service. All traffic figures, retention choices and privacy deadlines below are interview assumptions.

## Minutes 0–5 · Define removal before choosing a cache

Ask the interviewer to distinguish three operations. Removing a follower changes one relationship. Making an account private changes the audience for many posts. Deleting a photo withdraws every derivative for everyone. An implementation that purges a shared object whenever a single follower leaves still has to decide who may fetch it again.

Assume that within 30 seconds of a committed change, new requests from an excluded viewer must receive neither the protected bytes nor revealing metadata. This includes home feed, profile grid, search results, shared links, resized images and pending notification previews. Keep private content out of third-party push payloads. Use a generic prompt that opens an authorized view.

Separate three clocks on the whiteboard.

| Clock | Completion evidence |
| --- | --- |
| Access withdrawal | No new unauthorized feed response or byte delivery after the deadline |
| Projection cleanup | Feed candidates, search documents and cached derivatives have been reconciled |
| Physical deletion | Object versions and backups have followed the approved retention process |

Previously downloaded files and screenshots cannot be recalled. A cooperative app can remove local entries when it learns about withdrawal. If the business also wants ongoing transfers terminated, add periodic checks during streaming and budget their interval separately.

## Minutes 5–10 · Quantify the feed and the media path

Assume ten million daily active users open the feed eight times each and see 20 cards per open. That produces 80 million feed requests and 1.6 billion card decisions per day. At ten times the daily average, plan for about 9,260 feed requests/s and 185,200 card checks/s. Batch checks by author and viewer. Twenty independent remote calls per feed would make a slow authorization shard visible on almost every page.

If 60% of those cards fetch a 100 KiB thumbnail, clients receive roughly 98.3 TB/day. At a 98% byte hit ratio, about 1.97 TB/day reaches the upstream tier. The edge must evaluate access on hits too. A high byte hit ratio says nothing about the capacity of the decision service.

For uploads, two million originals/day averaging 4 MiB plus 1 MiB of derivatives consume about 9.54 TiB/day before replication. A creator with eight million followers would take 160 seconds to reach every inbox at 50,000 inserts/s. Making privacy depend on finishing that fanout would already violate the deadline.

## Minutes 10–16 · Draw the two serving paths

```mermaid
flowchart LR
    U[Uploader] --> O[Private object store]
    O --> T[Image workers]
    T --> P[Post catalog]
    P --> F[Feed and search projections]
    F --> H[Feed hydration]
    V[Viewer] --> H
    V --> E[Authorized media edge]
    H --> A[Visibility service]
    E --> A
    E --> B[Internal byte cache]
    B --> O
    P --> A
    G[Relationship graph] --> A
```

Use a hybrid feed. Push post IDs to recent followers of ordinary accounts. Pull recent posts for high-fanout creators at read time and merge them with the inbox. Deduplicate by post ID, rank, filter and hydrate. Overfetch a bounded candidate page so filtered posts can be replaced. Advance pagination by the last examined candidate to avoid looping over invisible items.

| Record | Fields and purpose |
| --- | --- |
| Post | Author, post ID, state, visibility revision and current asset generation |
| Relationship | Author, viewer, approved or removed, relationship revision |
| Variant manifest | Asset generation, allowed sizes, content digests and publication state |
| Feed candidate | Viewer, post ID, ranking inputs and sort position |
| Access decision | Viewer, author, post, relevant revisions, allowed generation and absolute expiry |

The candidate cache deliberately omits captions, embedded thumbnails and bearer URLs. A stale candidate costs a lookup. A stale rendered card could disclose the image before the lookup happens.

## Minutes 16–25 · Publish and retrieve one photo

1. The client requests an upload session with a stable request ID. Return a scoped destination for a private staging object. On completion verify ownership, media format, size and checksum. Strip location metadata from served derivatives unless explicitly required.
2. Workers generate a finite set of immutable variants. Key each by asset generation and transformation profile. Commit the manifest only if the post still expects that generation and remains publishable. A removed post cannot be revived by a delayed resize job.
3. Commit publication and an outbox record together. Feed workers insert idempotent references. An author can see the new post directly from the catalog while fanout catches up.
4. At feed read, batch current post, account and relationship checks. Fail closed for uncertain private items. Hydrate permitted cards and recheck that the evidence is still valid before releasing the response. Do not let a general-purpose response cache share a viewer-specific page.
5. At the media edge, authenticate the viewer and validate access to the requested generation before returning bytes, including range requests and cache hits. The origin accepts reads only through the delivery service. Avoid a public fallback URL for thumbnails.
6. Internally, reuse identical image bytes across eligible viewers. Apply a restrictive downstream cache policy for protected responses. [HTTP caching rules for no-store](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5) inform that policy. Authorization and the treatment of previously stored copies still require separate controls.

## Minutes 25–33 · Remove the follower during a cache hit

At second zero, the relationship shard commits removal at revision 18 and durably records an invalidation. The feed service observes it immediately. An isolated image edge has an older approval at revision 17. The viewer retries a copied thumbnail URL at seconds 10 and 31.

Give each positive decision 20 seconds from its authoritative observation. If policy components are read separately, use the earliest component deadline. Assume at most two seconds of clock error at each endpoint. Opposing clocks can extend the effective lifetime to 24 seconds. The ten-second request might still succeed. The 31-second request must fail even if invalidation never arrives.

**Interviewer** — The feed had one second left on its approval and minted a fresh 20-second image ticket. What happened?

**Candidate** — We accidentally stacked two freshness windows. Every derived ticket must inherit the earliest upstream expiry and bind the viewer, asset generation and allowed operation. A gateway that has observed revision 18 rejects an older approval even before expiry. A disconnected gateway cannot renew from another stale cache. If we lose the clock bound, we require a fresh authoritative check or omit the image.

Repeat the test for account privacy and post deletion using their own revisions. A relationship revision cannot represent a global post takedown.

## Minutes 33–39 · Let a delayed worker finish after deletion

The author deletes generation 6 while a job is creating a square thumbnail. Mark the post withdrawn and increment its revision before publishing cleanup work. The worker may finish writing a private object. Its conditional manifest update must fail. Record the orphan for cleanup and make the sweeper revisit the generation after outstanding uploads expire.

If image replacement is allowed, allocate generation 7 and target every cleanup operation at generation 6. A broad prefix deletion could erase the replacement. Reconcile the manifest against object inventory, including variants that were written but never registered. For a relationship-only change, retain the shared image for remaining followers.

For a requirement of zero post-commit admissions, move each admission decision to an authority ordered with revocation and give up disconnected private reads. Define whether the business measures decision time or first-byte release. Closing the gap between those points requires coordinating the release path too.

## Minutes 39–45 · Demonstrate the privacy boundary

Run `python3 photo_lab.py`. It varies the age of a parent decision, both clock offsets and the time of a derived grant. Compare the latest permitted response with and without inherited expiry. Then inspect how a late worker, a copied URL and a stale revision are handled.

In staging, warm every variant, disconnect one edge and remove a follower while a second approved viewer continues reading. Test the feed JSON, profile grid, old URL and thumbnail directly. Repeat after deleting the post. Record the last successful unauthorized response per path, policy age, denied legitimate requests during isolation and orphaned bytes. Keep sensitive URLs and captions out of telemetry.

**Closing recommendation** — Keep candidate generation asynchronous. Enforce privacy wherever a response can expose content. Give access withdrawal, feed cleanup and storage reclamation independent owners and completion metrics.

Further practice · [CDN design](cdn.md) · [Authentication during regional isolation](authentication.md)
