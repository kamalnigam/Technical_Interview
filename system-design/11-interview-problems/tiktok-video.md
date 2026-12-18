# Design TikTok-style video when the next swipe wastes bandwidth

[Handbook](../README.md) · [← Amazon-style commerce](amazon-commerce.md) · [Problem index](README.md) · [Prefetch exercise](prefetch_lab.py) · [Shopify-style commerce →](shopify-commerce.md)

**Interviewer** — A team preloads the next three short videos. Median swipe latency improves, but mobile data usage jumps and viewers on slow connections see more stalls. Would you roll it back?

**Candidate** — I would disable deep prefetch for the affected network cohort while preserving the experiment elsewhere. I want to measure how many bytes helped the next start, how many helped a later start and how many were discarded. I would also check whether speculative transfers delayed the clip already playing. A faster transition is a poor trade if the viewer cannot finish the current clip.

This is a hypothetical short-video feed. Assume prerecorded vertical clips, adaptive playback, a continuously changing recommendation order and a mobile data-saver setting.

## Minutes 0–5 · Define a good swipe

A swipe starts when the user commits to advancing the feed. It ends at the first rendered frame of the selected clip. Track audio readiness separately. A poster image can mask delay without improving playback. Include failed and abandoned starts in the denominator and distinguish the first app launch from subsequent swipes.

| Signal | Definition | Failure it exposes |
| --- | --- | --- |
| Fast-start share | Eligible swipes rendering a frame within 300 ms divided by all eligible swipes | Slow transitions hidden by a median |
| Current-playback stalls | Rebuffer time per minute played, excluding deliberate pauses | Speculation competing with visible playback |
| Unused speculative bytes | Prefetched bytes evicted or expired without playback consumption | Abandonment, reranking and overfetch |
| Data cost | Total transferred bytes per minute watched by network class | Higher quality or repeated downloads masking waste |

Agree that data saver can disable speculation entirely. In the exercise, a metered connection without an explicit opt-out uses a smaller budget. Always recheck whether a clip is still eligible before starting it.

## Minutes 5–10 · Derive a byte budget from the latency target

Assume a clip needs a 200 kB independently playable prefix including initialization data. Reserve 80 ms for request overhead and decoder startup. On a path delivering 500 kB/s, the remaining 220 ms can transfer 110 kB. At least 90 kB must already be reusable to meet a 300 ms target. With no prefetch the estimate is 480 ms.

Suppose current playback needs 300 kB/s, conservative measured throughput is 600 kB/s and the client reserves another 100 kB/s for variability. Speculation gets 200 kB/s. If the viewer swipes after 250 ms, only 50 kB arrives. Starting three competing downloads can leave every candidate short of its threshold.

At one million concurrent viewers averaging one swipe every five seconds, 200,000 transitions/s generate 40 GB/s of prefix demand at 200 kB each. If every transition independently fetches three prefixes without reuse, that becomes 120 GB/s. Treat this as a stress bound. In a stable feed, the third candidate may become the next candidate on a later swipe. Measure actual byte reuse before forecasting delivery costs.

## Minutes 10–16 · Draw the server and device separately

```mermaid
flowchart LR
    E[Engagement events] --> R[Candidate retrieval and ranking]
    R --> F[Feed API and eligibility checks]
    F --> D[Device feed window]
    D --> S[Local playback scheduler]
    S --> C[CDN]
    C --> B[Bounded media cache]
    B --> P[Foreground player]
    P --> S
    P --> E
```

The server retrieves candidates, checks policy, removes recent repeats and ranks a small page. Return stable clip IDs, media revisions, available renditions, estimated startup sizes and a continuation token. Allow the server to revise later candidates. Keep the visible clip stable across routine reranking.

The device knows the actual buffer, recent throughput, memory pressure, battery and current gesture. It chooses what to fetch. [Android Media3's preload manager](https://developer.android.com/media/media3/exoplayer/preloading-media/preloadmanager) illustrates client-side prioritization for upcoming media.

| Device record | What it protects |
| --- | --- |
| Feed window | Session, ranking generation, ordered clip IDs and current position |
| Cached media | Clip, asset revision, rendition, initialization identity and verified byte intervals |
| Fetch | Request ID, candidate generation, priority, transferred bytes and cancellation state |
| Playback attempt | Attempt ID, selected clip, swipe time, first frame and terminal outcome |

A position such as index 4 cannot identify the cached bytes. The next ranking response might put a completely different clip there.

## Minutes 16–25 · Select one useful prefix

1. Reserve the foreground stream's expected bitrate and a safety margin. If the current buffer falls below two seconds, suspend speculative work. Resume only after it recovers above four seconds to avoid rapid start-stop cycles. Tune both thresholds against real device traces.
2. Prioritize the immediate next eligible clip. Estimate the bytes needed to cross the startup target using the likely foreground rate. If another 10 kB makes the nearest candidate playable, finish it before opening a distant request.
3. Choose a compatible starting rendition. A segment boundary, initialization data and a decodable frame matter more than a fixed byte count. [HLS independent segments](https://www.rfc-editor.org/rfc/rfc8216.html#section-4.3.5.1) describe one useful packaging property. The 200 kB prefix is a simplifying assumption for the model.
4. Fetch through the same cache used by the foreground player. On a swipe, promote an in-flight request or resume from a verified range if supported. A player that starts an unrelated request from zero throws away the expected latency benefit.
5. Consider a second candidate only when the first has enough data, playback remains healthy and the incremental expected benefit justifies its cost. Count speculative bytes across all requests in a rolling session budget. A fresh recommendation page must never reset that allowance.

For a first approximation, multiply the probability of selecting a clip before eviction by the expected milliseconds saved. Divide by additional kB to compare candidates. An 80% chance of saving 200 ms with 100 kB gives 1.6 expected ms/kB. A 20% chance of saving 300 ms with 150 kB gives 0.4. Apply eligibility and data limits before scoring.

## Minutes 25–33 · Change the next clip mid-download

The feed shows A, followed by B and C. The device has fetched 120 kB of B. A ranking update replaces B with D. At nearly the same instant the viewer swipes.

Capture the selected clip ID and window generation when the gesture commits. If B was already selected, keep it stable unless a policy decision forbids playback. If D was selected, cancel or demote B. Late bytes for B remain attributed to B. The old completion callback may populate its own cache entry but must never switch the visible player to B.

**Interviewer** — The client reports zero wasted bytes because it cancelled the request. Why does the network team disagree?

**Candidate** — Cancellation does not erase traffic already transferred. Measure bytes received before cancellation and late bytes delivered afterward. Reconcile player consumption with transport counters and CDN logs. Keep an attribution record long enough to credit reuse if B returns later. Track retries and abandoned downloads independently.

A policy withdrawal differs from ordinary reranking. Stop playback as required, invalidate access and remove protected local entries. Rechecking a feed position alone cannot establish authorization for cached content.

## Minutes 33–39 · Compare policies on one trace

Run `python3 prefetch_lab.py`. Eight independent windows contain seven swipes and one exit. Each window ends after the next start or exit, so there is no later reuse. The deep policy fetches up to three prefixes in sequence. The bounded policy caps metered speculation at 50 kB.

| Policy | Starts within 300 ms | Speculative kB | kB unused for next start |
| --- | ---: | ---: | ---: |
| None | 2 / 7 | 0 | 0 |
| Three prefixes | 4 / 7 | 2,340 | 1,600 |
| One prefix | 4 / 7 | 1,140 | 400 |
| One with metered cap | 3 / 7 | 1,090 | 400 |

The metered cap saves 50 kB of speculation but every saved byte in this trace was useful. One transition now misses the target. Total traffic may remain unchanged because the player downloads the missing bytes after the swipe. The slowest start stays at 880 ms under every policy because that window has no spare capacity. Test a smaller starting rendition for that cohort.

## Minutes 39–45 · Decide whether to launch

The exercise assumes partial bytes are reusable, spare bandwidth is known and the decoder has a fixed cost. It cannot establish a production improvement. Replay longer sessions with backward swipes, candidate reuse, network transitions and cancelled downloads. Compare immediate benefit with eventual waste after eviction.

Randomize by device or account so consecutive swipes do not mix policies. Segment by connection quality, device memory and data-saver preference. Use fast-start share as the primary outcome with limits on current playback stalls, total bytes per watched minute and battery consumption. Stop the rollout for a cohort if foreground stalls regress beyond its agreed threshold.

**Closing recommendation** — Start with one prioritized prefix and a foreground buffer guard. Fund a second candidate only where measured later reuse or rapid consecutive swipes justify it. Keep data saver under the viewer's control.

Further practice · [Video processing](youtube-video.md) · [Streaming capacity](netflix-streaming.md)
