# Design Netflix-style streaming when a regional premiere draws ten times the forecast

[Handbook](../README.md) · [← Reddit-style communities](reddit-communities.md) · [Problem index](README.md) · [Premiere exercise](premiere_lab.py) · [YouTube-style video →](youtube-video.md)

**Interviewer** — A regional release was forecast at 2,000 playback starts per second. We see 20,000. The CDN reports a 99% hit ratio, yet viewers stare at a spinner. Which system do you scale first?

**Candidate** — I would split the time from Play to first frame into stages. How many attempts receive playback permission, obtain a license, fetch a usable manifest, download the first segment and decode it? A viewer stuck before the first segment never contributes a cache miss. I would protect existing sessions while locating the first saturated stage.

This is a hypothetical subscription video service. The figures, release procedures and degradation policies are interview assumptions. [Netflix Open Connect](https://openconnect.netflix.com/en/) provides public background on bringing video delivery closer to viewers.

## Minutes 0–5 · Make a start measurable

Scope the case to a prerecorded episode released simultaneously across a region. Assume multiple audio tracks, subtitles, device capabilities and bitrate choices. The catalog and encoding pipeline are ready before launch. Exclude live production and advertising insertion.

A playback attempt begins when the user presses Play. Give it a stable ID across transport retries. End the attempt at the first rendered frame, explicit failure or abandonment. For the exercise, target 99% of eligible attempts rendering within five seconds on a defined broadband profile. Report failures and abandonment alongside latency. Measuring only successful starts can make an outage look fast.

Protect ongoing playback with separate budgets for segment traffic and license renewals. Agree on the degradation order with product owners. Drop speculative previews and optional personalization first. Reduce initial quality where that saves bandwidth. Never relax territorial availability or subscription checks to improve a graph.

## Minutes 5–10 · Calculate both the burst and the accumulating audience

Assume starts remain at 20,000/s for 60 seconds and nobody leaves during that minute. A forecast based on the first second alone misses the growth in concurrent viewers.

| Quantity | Calculation | Result |
| --- | --- | ---: |
| New sessions after one minute | 20,000 × 60 | 1.2 million |
| Video traffic at a mean 5 Mbit/s | 1.2M × 5 Mbit/s | 6 Tbit/s |
| Video segment requests at four seconds each | 1.2M ÷ 4 | 300,000/s |
| One four-second starting segment at 2 Mbit/s | 4 × 2 ÷ 8 | 1 MB |
| First-segment payload for new starts | 20,000 starts/s × 1 MB | 160 Gbit/s |

The last row describes the startup cohort within the video workload. Avoid counting those bytes twice. Audio, retransmissions and protocol overhead require separate headroom. A player downloading ahead can cause short bursts well above the media bitrate.

Suppose the region has 4.8 Tbit/s of spare video capacity after protecting existing viewers. At 5 Mbit/s, it supports 960,000 extra sessions. At full arrival rate that limit arrives after 48 seconds. Holding 1.2 million viewers within the same budget requires a mean of 4 Mbit/s or less. A lower first segment alone cannot enforce that sustained average.

## Minutes 10–16 · Separate playback permission from byte delivery

```mermaid
flowchart LR
    U[Player] --> P[Playback API]
    P --> E[Entitlement and regional rights]
    P --> S[Session and device limits]
    P --> R[Release catalog and routing]
    U --> L[License service]
    U --> C[Selected CDN edge]
    C --> H[Regional shield]
    H --> O[Versioned media origin]
    U --> T[Playback telemetry]
```

Publish an immutable release manifest after validating the required video, language and subtitle objects. Pin a playback session to a release revision so a mid-session catalog update cannot mix incompatible segments. [HTTP Live Streaming](https://www.rfc-editor.org/rfc/rfc8216.html#section-4.3.4.2) illustrates how a master playlist can identify alternative streams.

| Record | Fields that matter during the surge |
| --- | --- |
| Release | Title, region, effective window, revision, supported renditions and manifest digest |
| Playback attempt | Account, device, attempt ID, requested title, session reference and disposition |
| Session | Entitlement revision, release revision, expiry, device slot and renewal state |
| Delivery route | Edge group, eligible networks, measured throughput, spare capacity and fallback route |

Keep shared media immutable and avoid placing per-viewer identity in the internal object key when bytes are identical. Validate access before delivery. The [CDN case](cdn.md) covers cache fills and shield failure. This interview focuses on requests that never reach the CDN and the capacity needed after they do.

## Minutes 16–25 · Walk one viewer through startup

1. The player sends an attempt ID, title, capabilities and language preferences. The playback service checks the region and subscription and reserves a concurrent-stream slot atomically against the account limit. A retry with the same attempt and payload reuses that reservation.
2. Return a short-lived playback grant, compatible release and candidate delivery routes. Keep optional recommendation calls outside the critical path. A manifest cache hit cannot authorize a new subscription session.
3. Where device and packaging dependencies permit, fetch the manifest and start the license exchange in parallel. If initialization data is needed first, measure that serial dependency explicitly. A license timeout can consume a reserved slot. Expire abandoned reservations and make repeated cleanup safe.
4. Choose an initial rendition from recent throughput and buffer conditions. Request the first playable segment and report the time of the first decoded frame. If a chosen edge is slow, retry a compatible route within a bounded budget and preserve the playback session.
5. During playback, adapt quality based on measured download time and buffer depth. Renew permission before expiry with jitter. Resume progress updates asynchronously with a session sequence so delayed events within a session cannot overwrite newer progress.

For a five-second engineering budget, allocate 800 ms for session creation, 1,200 ms for manifest and license readiness, 2,000 ms for first media and 1,000 ms for decode and margin. These are design allocations. Measure the end-to-end distribution directly because component percentiles do not add up to a reliable end-to-end percentile.

## Minutes 25–33 · Identify the spinner before the network fills

Assume measured sustainable rates of 24,000 authorizations/s, 12,000 license starts/s after reserving renewal capacity and 30,000 manifest requests/s. Each new session needs one of each. At 20,000 starts/s, licenses constrain progress even when the CDN is warm.

A FIFO license queue grows by 8,000 requests/s. After 15 seconds it holds 120,000 requests, equivalent to ten seconds of service. A timeout-and-retry loop only deepens the queue. At 60 seconds, 720,000 sessions have started and 480,000 remain queued in the idealized model. The media load looks deceptively comfortable at 3.6 Tbit/s.

**Interviewer** — A second license pool is available. Should we route traffic there immediately?

**Candidate** — First verify that the pool can serve the required device schemes, keys and regions and that it has spare dependency capacity. Then calculate the new video demand. Removing the license bottleneck exposes the 4.8 Tbit/s delivery limit. I would raise the admission rate in stages and reserve renewal capacity in both pools.

Reject excess work early with a bounded retry interval and jitter when the estimated wait cannot fit the remaining startup budget. Keep the same attempt identity. Distinguish temporary capacity rejection from rights denial so the player can give a useful response. An explicit rejection still counts against the eligible-start objective.

## Minutes 33–39 · Handle a regional imbalance

One access network carries 40% of the audience but has only 1.2 Tbit/s available. Its 480,000 new viewers can average at most 2.5 Mbit/s. A region-wide 4 Mbit/s cap would still overload that path. Route some users to an independently provisioned path, negotiate a lower ladder for affected sessions or reduce new admissions. Moving between two hostnames sharing the same congested link achieves little.

Before launch, seed startup segments, common audio tracks and manifests in each delivery region. Validate their availability through real client routes. Warm the license and authentication dependencies separately. Run a canary by device type and access network. Keep release authorization closed until the agreed time even if encrypted objects are already present.

If the initial spike continues beyond one minute, recompute concurrency from arrivals minus departures. A 3.5 Mbit/s average buys margin for the modeled minute. It cannot sustain unbounded audience growth.

## Minutes 39–45 · Rehearse a staged recovery

Run `python3 premiere_lab.py`. Compare the constrained license pool, expanded licenses at full quality and expanded licenses at a lower sustained bitrate. Then check the access-network limit independently. The model counts sessions that clear licensing and estimates video demand. It does not simulate decoding, real adaptive players or successful first frames.

In staging, generate a tenfold arrival burst, delay license replies, remove a delivery route and continue renewals for existing sessions. Compare eligible attempts with first-frame events, cold versus warm edges, queue age, renewal failures, startup bitrate and rebuffering by network. Include clients that exit before a frame appears.

**Closing recommendation** — Scale startup services and delivery paths as a coordinated release. Raise admissions only when both can absorb the next cohort, and use first-frame success and ongoing playback health to decide whether to continue.

Further practice · [Offline audio and subscription changes](spotify-audio.md) · [Load balancer design](load-balancer.md)
