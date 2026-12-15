# Design a CDN for the minute a viral video expires

[Handbook](../README.md) · [← Load balancer](load-balancer.md) · [Problem index](README.md) · [Origin exercise](origin_lab.py) · [Parking garage →](parking-garage.md)

**Interviewer** — A video is trending worldwide. Every edge cached it after the same launch event. At noon the entries expire together. The dashboard shows a 99.9% daily hit ratio, yet our origin falls over. How would you redesign delivery?

**Candidate** — First I would separate the mutable playlist from the bytes it references. Then I would calculate how many distinct fills can cross each layer in the busiest second. I want to bound that number even when a cache tier fails. Can we keep versioned segments addressable for the lifetime of a playback session, and which decisions require fresh authorization?

## Minutes 0–5 · Set the service boundary

Assume on-demand video, a global audience and a single publishing region. We operate the request router, points of presence (PoPs), regional cache tiers called shields and the publishing API. A separate team encodes video into multiple renditions. Uploaded objects stay private until the publisher commits a release.

Agree on a playback objective, for example p95 time to first frame below two seconds on a defined broadband profile. Track rebuffering by region, device and rendition. A fast error response cannot count as a successful startup. Ask the rights owner whether an old playlist may be served for 15 seconds during refresh. Assume yes for routine edits and no for a rights withdrawal.

Specify what withdrawal means. We can stop new edge deliveries once a policy deadline passes. We cannot retrieve bytes already buffered by a player. If the contract includes ongoing transfers, add cancellation checks and bound the amount sent between checks.

## Minutes 5–10 · Reconstruct the burst

Use an intentionally severe cold-fill test. In one second, each of 120 PoPs receives 500 viewers asking for the same four 2 MiB segments. All requests for each key overlap before the first fill completes. Each of six independent shields normally serves 20 PoPs. Ignore manifests, retries and protocol overhead for this calculation.

| Strategy | Origin fetches initiated in that second | Requested origin payload |
| --- | ---: | ---: |
| Every viewer misses independently | 240,000 | 468.75 GiB |
| One fill per key per PoP | 480 | 960 MiB |
| One fill per key per shield | 24 | 48 MiB |
| One shield fails and 20 PoPs bypass it | 100 | 200 MiB |
| Remap those PoPs to the five surviving shields with identical keys | 20 | 40 MiB |

The last row assumes the remapped requests join the same in-flight fills or hit their completed entries. Each survivor now handles 24 PoPs instead of 20. Fewer origin fetches come with 20% more downstream load per surviving shield. A failure halfway through a fill can waste partial transfers and produce extra attempts.

The origin grants this title 80 fetch starts and 128 MiB of payload per second. For 2 MiB objects, bytes limit us to 64 full fills in that interval. A direct bypass exceeds both budgets. The table represents demand, not guaranteed wire throughput. Even with perfect caching the edges still owe viewers 468.75 GiB. If delivered in two seconds that averages roughly 2.05 Tb/s globally. Check local peering capacity before promising startup time.

## Minutes 10–16 · Draw the publish path and the read path

```mermaid
flowchart LR
    U[Publisher] --> O[Private object store]
    U --> M[Release catalog]
    M --> R[Manifest origin]
    V[Player] --> E[Edge with access checks]
    E --> S[Regional shield]
    S --> O
    S --> R
    A[Rights service] --> E
```

Route a player to a nearby healthy PoP using measured network performance and load. Within the PoP assign each key to a cache owner so that multiple workers agree on who fills it. A second consistent assignment maps the PoP to a shield. Use explicit fallback assignments and limit how many owners can change during a rollout.

| Record | Example fields | Invariant |
| --- | --- | --- |
| Release | tenant, asset, revision, manifest digest, expected previous revision | Publish only after every segment and rendition is readable. |
| Segment | tenant, content digest, rendition, sequence, representation | A given object name always identifies the same bytes. |
| Access decision | subject, asset scope, policy generation, expiry | A cache hit still requires current authorization. |
| Fill | cache key, owner generation, deadline, waiter count | A superseded owner cannot overwrite a newer manifest. |

The publisher uploads immutable segments, verifies hashes and writes a versioned playlist. A conditional catalog update changes the current pointer. A failed upload leaves unreachable objects for cleanup. Retain old segments through the longest supported playback and retry window. Roll back by publishing a newer pointer to a known good release after checking rights.

## Minutes 16–25 · Walk one viewer through a miss

1. The edge validates the signed request, asset scope and locally available policy before accessing shared bytes. Strip a viewer-specific signature from the internal key only after validation and only when the representation is identical. Personalized ads or watermarks require distinct representations or a private response.
2. Resolve the mutable manifest with a short freshness lifetime. Use an ETag for conditional revalidation. A 304 response saves body bytes but still spends an origin request. Preserve upstream age across tiers so each hop cannot restart the freshness window. See [HTTP caching and validation](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.3).
3. The player requests versioned segments. Give those objects a long cache lifetime. For bounded 2 MiB objects, fill the whole object once and serve supported ranges from the verified copy. If seeks usually read a tiny fraction of a large file, switch to aligned blocks and include block identity in the key.
4. On a miss, install a pending fill atomically. The leader fetches from the shield. Followers wait with individual deadlines. Cap waiter counts and buffered bytes. A slow viewer must never stall the shared read. When a leader times out, elect one successor with backoff. Waking every waiter to retry recreates the incident.
5. The shield repeats coalescing, reserves origin capacity, fetches and verifies length and digest before committing the object. Discard incomplete fills. Keep authorization errors out of the shared object cache. Track the exact release and key on sampled traces without logging viewer credentials.

A shield adds a hop to a cold request. Measure whether it pays for itself by comparing first-frame latency and origin egress at equal traffic. [Origin Shield](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/origin-shield.html) illustrates an additional cache tier. The six independent regions in this exercise are a design assumption.

## Minutes 25–33 · Lose a shield at noon

Suppose a health check moves 20 PoPs straight to the origin. The other five shields generate 20 fills. The bypass adds another 80. An origin autoscaler triggered by CPU sees the traffic only after the requests have arrived.

Precompute a spread across healthy shields and reserve the extra 20% load capacity. Gate all paths at an origin ingress with a request budget, a byte budget and an in-flight limit. Reserve estimated bytes before starting a transfer and account for actual usage. Avoid giving every ingress replica the entire regional budget. Distribute bounded shares and keep their sum within the limit during membership changes.

Prioritize manifests and first segments over speculative prefetch. Reject excess background work early. Apply jitter to refresh times and warm the first segments ahead of known launches. If an object is truly absent, there is no stale copy to serve. A player may switch to an already cached lower rendition if the playlist permits it.

**Interviewer** — The keys now include a unique viewer token. Do we need more shields?

**Candidate** — Inspect distinct internal keys per content digest. If every viewer has a unique key, all 240,000 requests can reach the origin despite both layers. Verify byte equivalence and access isolation before normalizing. If personalization is required, separate shared video from private overlays where the playback model allows it.

## Minutes 33–39 · A rights withdrawal arrives during refresh

For an ordinary edit, a playlist with 30 seconds of freshness and a permitted 15-second stale-while-revalidate window can cover a brief refresh. At age 46 seconds require successful validation under this policy. A background request needs traffic to trigger it. See [RFC 5861 §3](https://www.rfc-editor.org/rfc/rfc5861.html#section-3).

For a withdrawal within ten seconds, keep access policy independent of playlist freshness. For example, issue policy leases valid for eight seconds from authoritative issuance and reserve two seconds for clock uncertainty and enforcement. Require a bounded clock error and a source that stops issuing old grants when withdrawal commits. Otherwise the arithmetic gives no guarantee.

Push an immediate deny event, reject older generations and check the lease again before releasing a waiting fill. A disconnected PoP stops serving protected content at lease expiry. Purge cached copies asynchronously. A late fill may never restore permission. If clients can contact a public origin directly, this whole design fails. Restrict origin reads to the delivery service.

## Minutes 39–45 · Prove recovery under load

Run `python3 origin_lab.py`. The exercise counts distinct simultaneous fills and checks the two budgets. Change the number of renditions requested by each PoP. With three disjoint sets of four segments across six shields, 72 fetches pass the request limit but require 144 MiB. Which traffic would you defer?

In staging, replay synchronized expiry, remove a shield mid-transfer and delay policy distribution to one PoP. Graph origin starts, bytes, concurrent reads, waiters per fill, stale responses, playback starts and denials after lease expiry. Verify a withdrawn asset never begins a new delivery after the deadline. Compare cold and warm cohorts separately.

Restore the failed shield gradually. Seed popular objects from healthy peers under a separate budget. Ramp one PoP at a time while watching miss latency and saturation. Rolling back a routing change must preserve newer rights decisions.

**Closing recommendation** — Keep the versioned bytes cheap to reuse, enforce rights at every delivery and budget the worst bypass path. I would approve the launch after a cold-cache failure drill meets both origin limits and the playback objective.

Further practice · [CDN fundamentals](../05-caching-fundamentals/cdn.md)
