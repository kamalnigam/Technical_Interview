# Latency, throughput and bandwidth during a flash sale

[Handbook](../README.md) · [← Single points of failure](spof.md) · [Consistent hashing →](consistent-hashing.md) · [Python lab](latency.py)

**Interview prompt** — The retailer serves 10,800 product reads per second. A richer product card increases the average response from 8 KiB to 12 KiB. CPU stays below 50%, completed requests flatten and product-page p99 exceeds 150 ms. One team proposes more Java instances. Another wants a larger cache. What do you approve?

> First I would identify the shared path carrying those responses. If all payloads cross a single 1 Gbit/s outbound link, 12 KiB at that rate requires 1.062 Gbit/s before transport overhead. Even a perfect cache hit rate cannot deliver the requested bytes through that link. I would restore the smaller response for a control group, check egress and queue delay, then decide whether to shrink the representation, move delivery closer to buyers or buy capacity.

The numbers describe a hypothetical continuation of the [scalability case](README.md). The calculations are bounds. The Python exercise below uses a separate, deliberately small queue to isolate burst behavior.

## 1. Make the performance claim precise

| Quantity | Measurement boundary | Question to ask |
| --- | --- | --- |
| Latency | Elapsed time from a defined start to a defined end, in ms | Does the clock include queueing, retries and the last byte? |
| Throughput | Completed units of work per second at a named stage | Are these attempts, successful product reads or complete page views? |
| Bandwidth | Available data transfer capacity on a specific path and direction, in bits/s | Which requests share it and where is it enforced? |
| Goodput | Useful payload delivered per second, excluding retransmissions and protocol overhead | How many bytes actually reached the client? |
| Timely completions | Distinct valid operations completed successfully by their deadline per second | Did the extra throughput improve the buyer experience? |

Clarify whether 150 ms applies to an edge API call or to the rendered page. In this case it applies to product reads measured from edge receipt to final response byte at the edge. Browser rendering, connection setup and mobile network delay need a second user-facing measurement. A fast server log can coexist with slow pages.

Count offered, admitted, rejected, completed and timed-out operations together. If a service rejects 20% of traffic quickly, its latency distribution over successful requests may improve as the customer experience deteriorates. Keep the [availability denominator](availability.md) visible beside latency.

## 2. Establish a physical lower bound

Assume decimal network units, binary payload units and **one** response per product read. Count transferred payload bytes after compression. A TLS terminator, regional gateway, service mesh proxy and client interface may each see a different representation.

| Average response | Calculation at 10,800 reads/s | Useful output | Share of 1 Gbit/s |
| --- | --- | ---: | ---: |
| 8 KiB | 10,800 × 8 × 1,024 × 8 | 707.79 Mbit/s | 70.78% |
| 12 KiB | 10,800 × 12 × 1,024 × 8 | 1,061.68 Mbit/s | 106.17% |

At 12 KiB the theoretical ceiling is 1,000,000,000 / 98,304 ≈ **10,173 responses/s**. Ignoring overhead, at least 627 requests/s cannot finish at the offered rate. Unbounded buffering would accumulate about 463 MB of excess payload in one minute. Real systems apply backpressure, time out or drop work first.

If the team budgets 80% of nominal capacity for this payload class, its maximum average size is about 9,259 bytes, or 9.04 KiB. The 80% figure is an assumed planning threshold. Measure the actual operating margin with competing traffic and realistic response sizes. If the link is shared by checkout, reserve capacity for checkout first.

**Interviewer — The network dashboard shows only 55%.** Ask whether it averages across interfaces, directions, tenants or minutes. One saturated queue can disappear in a fleet average. Align packet drops, retransmissions, socket write waits and bytes/s with the affected path and time interval. If those remain healthy and the traffic uses two independent links, revisit the single-link premise.

## 3. Read a trace as a critical path

```mermaid
flowchart LR
    E[Edge queue 12 ms] --> S[Session check 8 ms]
    S --> C[Catalogue 38 ms]
    S --> P[Price 62 ms]
    S --> R[Recommendations 105 ms]
    C --> J[Join and encode 9 ms]
    P --> J
    R --> J
    J --> T[Transmit 24 ms]
```

For this individual trace the parallel calls start together and the join waits for all three. Total latency is 12 + 8 + max(38, 62, 105) + 9 + 24 = **158 ms**. Saving 20 ms on catalogue leaves the trace unchanged. If product accepts a response without recommendations, bypassing that branch yields 115 ms with the other timings held fixed. Persistently launching abandoned calls can still overload the recommendation service. Cancel work where supported and bound its concurrency.

A deadline should travel with the operation. At the fork, 130 ms remain from a 150 ms budget. Reserving 33 ms for the measured join and transmission leaves 97 ms for the branches, with no safety margin. A fresh 150 ms timeout at every hop violates the end-to-end contract. Reserve margin using measured distributions and cap optional work earlier. Never replace an authoritative price with an invented value to meet a deadline.

### Why the p99 of a page differs from the p99 of a call

If each of 20 independent calls has a 1% chance of exceeding a fixed threshold and all are required, the chance that at least one exceeds it is 1 − 0.99²⁰ ≈ **18.21%**. Perfectly correlated slow events would instead yield 1% under the same marginals. Shared pauses can affect many buyers simultaneously. Inspect joint traces before relying on either model. [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) discusses this effect in large services.

Do not sum component p99s or average instance p99s. The slowest 1% may involve different requests at each stage. For a fleet percentile, aggregate compatible histogram buckets over the same population and window, then estimate the quantile. For a 150 ms objective, include a bucket at 150 ms and calculate the fraction within it directly. See [Prometheus histogram guidance](https://prometheus.io/docs/practices/histograms/).

## 4. How averages hide a queue

Run `python3 system-design/01-core-concepts/latency.py` from the repository root. The [lab](latency.py) uses a single FIFO server taking exactly 1 ms per request, no drops, no retries and an initially empty queue. Both schedules offer 8,000 requests over ten seconds.

| Arrival schedule | Median | p99 | Maximum | Within 150 ms |
| --- | ---: | ---: | ---: | ---: |
| 800/s throughout | 1 ms | 1 ms | 1 ms | 8,000 |
| 1,600/s for 1 s, then 6,400 over 9 s | 1 ms | 585.25 ms | 601 ms | 5,687 |

The first second of the burst builds about 600 requests of backlog. The next arrival can spend 600 ms waiting plus 1 ms executing. With about 711 arrivals/s afterward, the queue drains at roughly 289/s and takes about 2.08 seconds to clear. Both schedules average 80% utilization, and both medians look excellent. The customer facing the burst has a different experience.

The code measures completion minus scheduled arrival and uses nearest-rank percentiles. A closed-loop generator with a fixed number of clients may slow its submissions as responses slow. That is useful for a fixed user population, but it can conceal overload when arrivals are independent. In an open-arrival test, record missed start times and generator saturation as well as server results. See [Grafana k6 workload models](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/open-vs-closed/).

## 5. Decide which experiment to fund

| Intervention | Prediction if the diagnosis is correct | What would change the decision? |
| --- | --- | --- |
| Restore 8 KiB responses on a comparable route | Bytes per completion fall by one third and send queues drain if enough traffic changes | Small cohorts share congestion with the old route. Isolate the path or measure aggregate load before rejecting the hypothesis |
| Compress larger cards | Fewer transmitted bytes at the expense of CPU and encoding time | Stop if CPU throttling or encoding p99 consumes the savings |
| Serve immutable assets nearer clients | Less traffic traverses the regional path | Verify actual cacheability, invalidation and origin surge on cold starts |
| Add application instances | Worker queues fall if compute is the bottleneck | If every instance shares the same full link, extra concurrency adds queueing |
| Increase cache capacity | Fewer expensive origin calls when the working set is too large | A hit returning the same bytes through the same gateway cannot repair the egress deficit |

**Interviewer — Can we fix it by batching?** Batching can amortize fixed call overhead while increasing the wait for the first item. At a low arrival rate a large batch may never fill before the deadline. Bound both bytes and wait time. Compare completed product views within deadline, memory and cancellation waste. A larger payload can make a bandwidth bottleneck worse.

**Launch recommendation.** Restore the smaller card while collecting path-specific measurements. Reintroduce richer fields behind a rollout with an explicit byte budget. Test steady load, a burst, a zone loss and cold caches. Approve the expansion only if the 150 ms objective, error rate and useful throughput all hold. If origin pressure remains after egress is fixed, [review the cost of adding a cache node](consistent-hashing.md).
