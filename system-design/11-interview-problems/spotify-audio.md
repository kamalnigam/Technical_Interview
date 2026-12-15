# Design Spotify-style audio when a subscription changes offline

[Handbook](../README.md) · [← WhatsApp-style chat](whatsapp-chat.md) · [Problem index](README.md) · [Playback exercise](playback_lab.py) · [Instagram-style photos →](instagram-photos.md)

**Interviewer** — Leena downloads an album on Sunday. Her subscription changes on Tuesday while the phone is offline. On Friday the phone uploads a week of listening history, twice. What can she play now, and which earlier plays should count?

**Candidate** — I need three decisions. Can the device start a new play? Was an earlier play covered by the grant issued to that device? Which business reports should include that event? Looking up Friday's plan answers only part of the first question. I would preserve the original evidence so we can revise a classification without counting a second listen.

This is an original subscription audio design. The grant duration, eligibility rules and reporting windows are hypothetical. No assumptions about Spotify's internal contracts or royalty calculations are required.

## Minutes 0–5 · Write the offline promise before drawing the CDN

Assume on-demand music, multiple renditions, offline downloads on registered devices and listening history across devices. Exclude live radio, advertising auctions and commercial payout formulas. Ask when a subscription change takes effect. A cancellation request and the end of a paid period may occur on different dates.

For this exercise, a previously issued offline grant remains valid until its own expiry. A downgrade blocks new premium grants at the effective time. Existing grants can last another 72 hours at most from issuance. The business accepts this bounded delay for ordinary downgrades. Expiry is exclusive. A device must renew before starting another protected play at or beyond that boundary.

| Decision | Evidence needed | Result when evidence is incomplete |
| --- | --- | --- |
| Start a new online stream | Current plan, territory and track rights | Offer permitted alternatives or defer |
| Start a downloaded track offline | Valid device-bound grant, asset version and trustworthy time | Require online renewal if validity cannot be established |
| Update listening history | Authenticated device event and user history preferences | Hold ambiguous events separately |
| Include an event in a usage report | Historical grant, effective policy, event evidence and report version | Queue for review or later correction |

A downloaded file and permission to play it have different lifetimes. If a rights owner requires immediate offline withdrawal, offer online-only access for that catalog. No server can deliver a new decision instantly to an unreachable phone.

## Minutes 5–10 · Size three independent workloads

Suppose two million concurrent listeners average 160 kbit/s. Audio delivery requires roughly 320 Gbit/s before overhead. At four seconds per segment and steady playback, edges serve about 500,000 segment requests/s. A four-second segment averages 80 kB at that bitrate. A 98% byte hit ratio leaves about 6.4 Gbit/s upstream, assuming the misses have the same time distribution.

Now assume 100,000 devices reconnect in five minutes with 600 events each. That is 60 million events, or 200,000 events/s on average. Batching 100 events per upload reduces HTTP traffic to about 2,000 requests/s. The deduplication store still evaluates every event. At 300 bytes per event the burst carries about 18 GB before indexing and replication.

Separate the admission queues for playback grants, media downloads and history uploads. When capacity is tight, slow background synchronization first. Measure backlog age so the reporting team can see the cost of that choice.

## Minutes 10–16 · Draw the playback and evidence paths

```mermaid
flowchart LR
    E[Encoder] --> O[Versioned audio origin]
    O --> C[CDN]
    C --> P[Player and offline storage]
    P --> G[Playback grant service]
    G --> H[Plan and rights history]
    P --> J[Local event journal]
    J --> I[Batch ingestion]
    I --> L[Immutable event log]
    L --> R[Usage classifier]
    H --> R
    G --> A[Grant archive]
    A --> R
    R --> V[History and reporting views]
```

Encode tracks into immutable renditions and publish a manifest only after validating its referenced objects. Keep the stable catalog track ID separate from an audio revision. A remaster can change the bytes without changing a playlist entry. [HTTP Live Streaming](https://www.rfc-editor.org/rfc/rfc8216.html#section-3) provides one example of segmented media delivery.

A player starts with a conservative bitrate, estimates throughput, and increases quality as the buffer fills. Track time to first audio, rebuffer time and wasted bytes after skips. Prefetch the next track only when the current buffer and connection budget permit. Downloads use resumable segment fetches, integrity checks and an atomic local completion marker.

## Minutes 16–25 · Follow one offline play

| Record | Essential fields |
| --- | --- |
| Plan interval | Account, plan, effective start and end, recorded time, revision |
| Grant | Grant ID, account, device incarnation, permitted assets, validity interval, rights policy version |
| Playback fact | Device incarnation, durable sequence, playback ID, track revision, grant ID, measured listening duration, estimated time interval |
| Derived decision | Event identity, classifier version, evidence revision, classification, reason, superseded decision |

1. At download time evaluate the plan and applicable content rights. Issue a device-bound offline license with an expiry no later than the known rights deadline. Archive the decision so the classifier can reconstruct it after the catalog changes. Store protected audio and license state separately.
2. Before playback, the client checks the applicable license through the platform's playback protection facilities. If the platform cannot establish trustworthy elapsed time after a reboot, require online verification for that content. Ordinary wall-clock timestamps are weak historical evidence.
3. Generate a playback ID when the listener starts a track. Record actual listening intervals. Seeking from second 10 to second 180 does not imply 170 seconds of listening. For this exercise emit one finalized event per attempt. A deliberate replay gets a new ID.
4. Persist each event and its sequence atomically. Upload batches with the original identities. Acknowledge only durably stored events, returning per-event outcomes or a contiguous watermark with explicit gaps. A lost response allows retransmission of the same batch.
5. Deduplicate on device incarnation and sequence. Compare payload digests on repeated identities. Enforce one final fact per playback ID within the device incarnation as a second constraint. A conflicting payload goes to review. Reinstalling the app creates a new incarnation so sequence 1 cannot collide with last month's sequence 1.

## Minutes 25–33 · Reconstruct the week

Use UTC throughout. The grant starts Sunday at 12:00 and expires Wednesday at 12:00. The downgrade takes effect Tuesday at 12:00. At Friday upload, the service retains both the effective plan history and the grant that survived the downgrade.

| Reported start | Decision for the exercise | Reason |
| --- | --- | --- |
| Monday 09:00 | Covered | Premium plan and grant were active |
| Tuesday 18:00 | Covered under prior grant | The downgrade blocked renewal while the existing offline grant remained valid |
| Wednesday 11:59:55 with ±10 s uncertainty | Review | The plausible start interval crosses expiry |
| Wednesday 12:00 exactly | Outside grant | The upper boundary is exclusive |
| Friday replay of Monday's upload | No new contribution | The device event identity is unchanged |

A reported play outside the grant deserves investigation even if compliant clients should have blocked it. Record the evidence separately from accepted usage. The example classifies the start instant. If the contract instead requires coverage throughout playback, split intervals at the boundary and evaluate the permitted duration.

**Interviewer** — Can we simply trust a signed device event?

**Candidate** — A signature can establish which credential submitted the report. It cannot establish that the listener heard the track or that the device clock was accurate. Retain time uncertainty and classify questionable evidence explicitly. A consumer's recent-history display and an audited usage report can have different inclusion criteria.

## Minutes 33–39 · Reopen a closed reporting day

Suppose Monday's report closed on Thursday. A Friday upload belongs to Monday by event time and to Friday by ingestion time. Publish a correction referencing the earlier reporting period and preserve the original report. [Apache Beam's discussion of late data](https://beam.apache.org/documentation/programming-guide/#watermarks-and-late-data) explains how processing can advance before all earlier events arrive.

If a corrected rights record changes an earlier decision, rerun only the affected grant and time range. Write a replacement decision and a uniquely identified adjustment in one transaction. A change from included to excluded produces a delta of minus one. Repeating that correction must contribute zero additional change. Compare the sum of original decisions and adjustments with a clean rebuild from the same evidence revision.

Retain event identities through the supported replay window. If offline uploads can arrive after the deduplication index expires, consult archived identities or route those batches to reconciliation. Otherwise an old device backup can silently inflate the totals.

## Minutes 39–45 · Prove both paths survive reconnect

Run `python3 playback_lab.py`. Predict how many events would survive if Friday's free plan were applied to every event. The exercise permutes four facts and a duplicate, checks the expiry boundary, and reapplies a reporting correction. It models policy decisions with supplied time intervals. It does not validate actual device licenses.

In staging, disconnect a device, downgrade the plan, advance past expiry, reinstall on another device and interrupt upload after durable ingestion. Restore connectivity with an old batch and a new grant request. Verify that new premium access is denied, eligible historical plays survive and the duplicate adds no usage.

Watch playback startup latency during the upload storm, renewal failures by platform, oldest unclassified event, conflicting identities and reporting adjustments by cause. A low duplicate rate alone cannot reveal that a current-plan join silently dropped a week of valid history.

**Closing recommendation** — Make offline availability a time-bounded product promise. Preserve enough historical evidence to explain an individual play after that promise changes, and keep the cost of rebuilding reports away from the listener's startup path.

Further practice · [CDN design](cdn.md) · [Session expiry during isolation](authentication.md)
