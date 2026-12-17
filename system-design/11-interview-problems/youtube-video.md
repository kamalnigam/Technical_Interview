# Design YouTube-style video processing when a transcode fails halfway

[Handbook](../README.md) · [← Netflix-style streaming](netflix-streaming.md) · [Problem index](README.md) · [Transcode exercise](transcode_lab.py) · [Web search →](web-search.md)

**Interviewer** — A creator uploads a 40-minute lecture. The 360p and 720p versions finish. A 1080p worker crashes after writing its last segment but before reporting success. Can we make the video available now? How much work must we repeat?

**Candidate** — I would ask what we promised the creator. If 720p is the minimum launch quality, publish a complete release containing the two verified qualities and audio. Add 1080p through another release once it passes validation. If all three are mandatory, keep the video in processing. In either case I want to recover the failed unit without trusting a directory full of files.

The workload and release rules below describe a hypothetical creator platform. The [streaming case](netflix-streaming.md) covers playback capacity after publication.

## Minutes 0–5 · Define a playable release

Scope the service to resumable uploads, prerecorded video, adaptive playback, thumbnails and processing status. Assume a landscape source capable of all three qualities. For lower-resolution sources, compute the required set after probing the input. A fixed requirement to produce 1080p from every upload would waste compute and could block publication.

| State | Durable evidence | User experience |
| --- | --- | --- |
| Uploading | Session and acknowledged part checksums | Creator can resume |
| Processing | Sealed source and versioned task plan | Creator sees completed stages |
| Ready | One approved release references complete, compatible media | Viewers can start and seek |
| Improving | A ready release exists while optional work continues | Current playback continues |
| Withdrawn | Catalog has closed publication for the source generation | New playback grants stop |

An upload acknowledgment means we can recover the source. A ready acknowledgment means every advertised media path is retrievable and approved. Track time to first playable release separately from time to highest quality. Ask whether captions, moderation or a particular audio language are launch requirements.

## Minutes 5–10 · Size the work in media seconds

Assume 60 hours of source video arrive each minute. That is 3,600 source seconds per wall-clock second. A benchmark on representative clips gives the following speeds for a dedicated worker slot.

| Output | Media seconds processed per slot-second | Slots at average arrival |
| --- | ---: | ---: |
| 360p | 6 | 600 |
| 720p | 3 | 1,200 |
| 1080p | 1.5 | 2,400 |

The fleet needs 4,200 equivalent slots just to keep up. Targeting 70% utilization gives 6,000 slots before audio, packaging, retries and redundancy. Benchmark high-motion video and difficult codecs independently. Queue depth in files hides the difference between a short clip and a lecture.

A twofold spike lasting ten minutes produces 2,400 excess slot-seconds per second against that fleet. It leaves 1.44 million slot-seconds of work. Once arrivals normalize, 1,800 spare slots clear that debt in about 800 seconds. Reserve capacity for required outputs so optional upgrades do not dominate first-play latency. This estimate assumes interchangeable slots and no storage bottleneck.

## Minutes 10–16 · Draw the publication boundary

```mermaid
flowchart LR
    C[Creator] --> U[Upload API]
    C --> S[Private source store]
    U --> P[Probe and plan]
    S --> P
    P --> Q[Task queues by output]
    Q --> W[Encode workers]
    W --> T[Private attempt objects]
    W --> L[(Task ledger)]
    T --> V[Package and verify]
    L --> V
    V --> R[Immutable release manifests]
    R --> A[(Catalog release pointer)]
    A --> G[Playback gateway]
```

The creator uploads directly to a private object store. The API owns the session, part identities, expiry and expected integrity checks. Complete the multipart upload, verify the source and record its immutable version before issuing compute work. A lost completion response should trigger a status lookup. [Amazon S3 multipart upload guidance](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html) illustrates part tracking and checksum handling.

| Record | Identity and decision |
| --- | --- |
| Source | Video ID, source generation, object version and digest |
| Plan | Source generation, encoder settings, timeline boundaries and required outputs |
| Task | Plan, rendition, time range, attempt generation and accepted output digest |
| Release | Immutable manifest digest, approved track set, validation record and source generation |
| Catalog | Video ID, active source, visibility revision and current release |

## Minutes 16–25 · Trace the lecture through the pipeline

1. Probe duration, dimensions, timestamps and audio layout. Produce a common timeline. For this lecture use 40 one-minute work units per rendition. Each unit emits shorter playback segments. Choose independently decodable boundaries or decode from an earlier keyframe and trim at the planned timestamp.
2. Persist the 120 video tasks and dispatch work through an outbox. Audio and thumbnails have separate dependencies. Workers claim tasks with increasing attempt numbers. Write to immutable attempt-specific paths so a delayed worker cannot overwrite its replacement.
3. Each worker records a result manifest containing the input digest, encoder configuration, segment checksums and actual start and end timestamps. Accept a result only for the current task attempt and plan. Once accepted, an identical completion retry returns the same receipt.
4. The packager verifies exact coverage of the planned intervals for each rendition. Check decodability at switch points, timestamp continuity, audio alignment and referenced object availability. A count of 40 files can hide one duplicate and one missing interval. [HLS variant requirements](https://www.rfc-editor.org/rfc/rfc8216.html#section-6.2.4) explain why corresponding content needs matching timestamps.
5. Build immutable media playlists and a master playlist referencing only approved tracks. Verify through the delivery path using a restricted test identity. Keep unapproved objects inaccessible through direct URLs.
6. Atomically update the catalog pointer only if the expected source, policy revision and previous release still match. Write the publication event in that transaction. If another publisher wins, reread its release before deciding whether another upgrade adds value.

## Minutes 25–33 · Crash after the last write

Suppose task 1080p/39 uses zero-based numbering and crashes on its final minute. The other 119 video tasks have durable receipts. The object store shows segments for attempt 7, but the ledger has no completion.

**Interviewer** — The objects are right there. Why encode anything twice?

**Candidate** — If attempt 7 also wrote a complete result manifest, a recovery worker can verify its provenance, coverage and digests and adopt it through a conditional ledger update. A list of segment names alone gives weaker evidence. If verification fails, rerun that minute under attempt 8. The other 119 tasks remain reusable. At 1.5 times real time, a one-minute encode costs roughly 40 slot-seconds versus 1,600 for that entire rendition.

Once attempt 8 owns the task, reject any direct completion from attempt 7. Keep stale objects private until a sweeper confirms that no live release or recovery operation references them. Repeated failures on the same source interval should trigger input diagnostics and a bounded retry policy. A deterministic decoder error will not improve by consuming the entire fleet.

## Minutes 33–39 · Replace the source during recovery

The creator uploads a corrected lecture while the old 1080p job is still running. Allocate a new source generation and a new plan. Even if duration and title match, a completion for the earlier generation cannot satisfy a new task. Decide explicitly whether viewers may continue seeing the previous approved version during replacement.

For an ordinary quality upgrade, pin existing viewers to their original manifest and retain its objects through the supported session window. New sessions resolve the upgraded pointer. For withdrawal, deny new access independently of garbage collection. A rollback can select an earlier release only if its source and policy remain eligible.

If the packager commits the pointer but loses its reply, retry by release ID. A report of success must correspond to the committed release. A later, richer release must never be overwritten by a delayed retry of the earlier one.

## Minutes 39–45 · Prove recovery

Run `python3 transcode_lab.py`. Interrupt one of 120 tasks, compare strict and progressive release rules, and deliver late completions after takeover. The model checks task identity and publication rules. It assumes valid audio and approved policy and does not encode real video.

In staging, kill a worker after its final segment, truncate an audio object and introduce a timestamp overlap. Attempt seeks immediately before and after every boundary. Verify that an old session can continue during an upgrade and that withdrawal prevents a delayed publication. Track time to first playable quality, retry slot-seconds, invalid manifests, orphan bytes and playback failures by release.

**Closing recommendation** — Make the recovery unit small enough to repeat cheaply and the publication unit complete enough to play independently. Let creators see processing progress while viewers see only validated releases.
