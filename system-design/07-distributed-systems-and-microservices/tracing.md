# Distributed tracing when a 500 ms request contains 610 ms of work

[Handbook](../README.md) · [← Disaster recovery](disaster-recovery.md) · [Trace exercise](tracing_lab.py) · [Client-server architecture →](../08-architectural-patterns/README.md)

**Interviewer** — A refund request takes 500 ms at the gateway. The trace shows 180 ms reading policy, 350 ms loading the order and 80 ms committing the decision. The policy team offers a 100 ms improvement. Will that get us below 450 ms?

> I would inspect the dependencies before accepting the estimate. If the policy and order reads start together and both must finish before commit, the order read determines when we can continue. Improving policy alone saves nothing on this request. I would also check what the gateway timer excludes and whether the customer is waiting for acceptance or settlement.

## 1. Name the outcome that the trace explains

A trace groups causally related operations. A span records a timed operation with its own identity, an optional parent, attributes and events. A trace graph describes how work relates. To calculate the latency of a particular response we still need to know which operations the caller awaited.

| Measurement | Start and finish | Question it answers |
| --- | --- | --- |
| Client interaction | Tap through visible confirmation | Did the customer wait on networking, retries or rendering? |
| Server request | Gateway receipt through response | Which synchronous work delayed acceptance? |
| Job delay | Durable job creation through worker start | Is the queue draining? |
| Business completion | Approval through confirmed settlement | Did the refund reach its intended outcome? |

A fast HTTP 202 and a two-hour settlement delay are compatible. Use population metrics to detect latency or error changes, traces to examine paths and structured logs for local diagnostic detail. Use the durable refund ledger for reconciliation. Sampled traces cannot account for every financial obligation.

## 2. Reconstruct the critical path

The [Python exercise](tracing_lab.py) uses one synthetic clock so that timing relationships are unambiguous.

| Operation | Interval in ms | Duration | Dependency |
| --- | --- | ---: | --- |
| Request setup | 0–20 | 20 | Before both reads |
| Policy read | 20–200 | 180 | Runs alongside order read |
| Order read | 20–370 | 350 | Both reads must finish |
| Prepare decision | 370–400 | 30 | After the join |
| Database transaction | 400–480 | 80 | After decision preparation |
| Encode and return | 480–500 | 20 | After commit |

The three instrumented child durations add to 610 ms. Their **union** occupies 430 ms because the shorter read overlaps the longer one. The remaining 70 ms lies outside those child spans. We know the breakdown only because the fixture defines it. In production those gaps could represent scheduling, pool wait, serialization or missing instrumentation. Calling all 70 ms CPU time would be speculation.

Run `python3 system-design/07-distributed-systems-and-microservices/tracing_lab.py` from the repository root.

| Policy read | Order read | Elapsed | Improvement |
| ---: | ---: | ---: | ---: |
| 180 ms | 350 ms | 500 ms | Baseline |
| 80 ms | 350 ms | 500 ms | 0 ms |
| 180 ms | 250 ms | 400 ms | 100 ms |
| 180 ms | 100 ms | 330 ms | 170 ms |

Here the model is 150 ms of serial work plus the longer read. Once the order read drops below 180 ms, policy becomes critical. To get strictly below 450 ms both branches must take less than 300 ms if serial work stays unchanged.

**What if the policy team can eliminate most of its database CPU?** That can still help shared capacity and reduce order latency under contention. The table isolates direct dependencies for one request. Validate the system-wide effect with peak-load experiments. Also avoid summing service p99 values. Their slowest requests may belong to different traces.

## 3. Preserve causality as the request moves

At HTTP boundaries, extract the incoming context, create the server span, then inject the current outgoing span’s context for the next call. The [W3C Trace Context specification](https://www.w3.org/TR/trace-context/) defines the interoperable headers. An illustrative incoming header follows.

```http
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

The fields identify the format version, trace ID, upstream parent span ID and flags. Create a distinct span ID for each new span. Check propagation across thread pools, asynchronous callbacks and HTTP clients. A worker reusing a thread must clear the previous request’s context. Validate external context at the boundary and apply local telemetry policy. A supplied trace ID confers no business authority.

For a refund approval, trace the incoming HTTP request, parallel reads and the transaction that creates the durable job. Preserve correlation through the outbox and broker. When a job is retried hours later, a new processing trace linked to the producer can be easier to inspect than a single trace spanning the entire day. A batch can link to several producers without inventing one privileged parent. See [OpenTelemetry messaging spans](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/).

| Identity | Behavior under retry |
| --- | --- |
| Trace ID | May change when the caller restarts or a background workflow begins |
| Span ID | New for each instrumented attempt |
| Message identity | Stable for retransmission of the same logical message |
| Refund operation ID | Stable across client retries, workers and provider reconciliation |

**Interview trap.** A client span lasts 350 ms and the remote server span lasts 80 ms. Is the network responsible for 270 ms? Check instrumentation boundaries first. A connection pool, DNS lookup, handshake, retries, proxy queue and response streaming can all contribute. Compare local elapsed durations, instrument the missing stages and avoid inferring one-way transit time from unsynchronized host clocks.

## 4. Make sampling an explicit statistical decision

At 10,000 requests/s, 12 spans/request and 800 bytes/span, raw generation is 96 MB/s or about 8.29 TB/day decimal before compression, indexing or replication. Uniform 1% head sampling reduces expected exported payload to roughly 83 GB/day under those assumptions. Rare incidents can disappear. For ten independent examples at 1%, the probability of retaining none is about 90.4%.

Head sampling decides early. Tail sampling can retain slow or failed traces after observing the outcome. It requires buffering, getting related spans to the same decision point and defining what happens to late arrivals. At 96 MB/s, a ten-second full-stream decision window holds roughly 960 MB of raw payload before overhead. Data discarded upstream cannot be recovered by a downstream sampler. See [OpenTelemetry sampling guidance](https://opentelemetry.io/docs/concepts/sampling/).

The lab creates 100 slow and 9,900 ordinary requests. It keeps every slow request and a seeded 1% sample of ordinary requests. The retained set contains 100 slow and 104 ordinary traces. **49.02% of the retained traces are slow while only 1% of traffic is slow.** Use independently aggregated request counts for the service objective. Use the enriched trace set to explain examples.

## 5. Plan for the tracing pipeline to fail

- **Control cardinality.** Name spans with stable route templates. Keep operation IDs out of metric dimensions. Use approved correlation fields in restricted diagnostic records and exclude credentials, payment details and raw request bodies.
- **Protect the request path.** Bound export queues, batch in the background and observe dropped spans, collector backlog and export failures. Disconnect the collector during a load test and verify checkout still meets its objective.
- **Find broken context.** Submit a synthetic request with a known call graph. Check sibling reads, linked consumer attempts and missing parents. Distinguish sampling decisions from propagation bugs.
- **Test misleading success.** Drop a response immediately after commit. The server can show a successful transaction while the client reports a disconnect. Inspect both attempts and the durable receipt before declaring a duplicate.

**Decision.** I would optimize the order branch first for the stated latency target, then verify the result across the workload. For a customer who saw a timeout after commit, the key question becomes whether another instance can recover the accepted operation. That is the [client-server design exercise](../08-architectural-patterns/README.md).
