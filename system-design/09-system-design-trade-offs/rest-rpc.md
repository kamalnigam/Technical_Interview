# REST vs RPC when a merchant retries through a different interface

[Handbook](../README.md) · [← Push vs pull](push-pull.md) · [Loopback HTTP lab](interface_lab.py) · [Synchronous vs asynchronous →](communication.md)

**Interviewer** — Merchants use a public HTTP API. Internal callers want generated gRPC clients. A merchant submits a 2,000-cent refund, the connection drops and support retries through an internal method. Can both interfaces coexist without reserving another 2,000 cents? Would converting the public API to RPC solve this?

> I would put one reservation authority behind both interfaces. The public contract identifies a refund resource and the internal contract names a business operation. Both must carry the same authorized intent identity, amount and order. If a retry reaches another interface, the service must recover the first decision before checking the remaining balance. A protocol migration alone cannot create that guarantee.

## 1. Separate interface style from transport and encoding

REST is an architectural style with constraints including a uniform interface, stateless interactions, cacheability and layering. Resource identification, representations, self-describing messages and hypermedia are part of that uniform interface. Many production APIs adopt only a subset. The exercise uses resource-oriented HTTP for the comparison and makes no claim of full REST conformance. See [Fielding’s description of REST](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm).

RPC exposes operations that callers invoke remotely. A method can take a structured request and return a structured result or a stream. RPC can use JSON over HTTP. Resource-oriented APIs can use binary representations and generated clients. Comparing a public HTTP/JSON endpoint with a gRPC/Protobuf endpoint changes several independent variables.

| Decision | Resource-oriented HTTP example | Typed RPC example |
| --- | --- | --- |
| Primary abstraction | A refund, its status and permitted transitions | ReserveRefund, GetRefund and WatchRefunds |
| Contract distribution | HTTP semantics, schemas, examples and optional generated SDKs | Service definitions, generated stubs and compatibility rules |
| Failure vocabulary | HTTP status, headers and structured domain details | Transport status, typed response and error details |
| Intermediaries | Gateways can reason about methods, resource paths and cache directives | Proxies need method-aware support for deadlines, trailers and streams |
| Evolution pressure | Public clients may remain on old representations for years | Shared schemas make changes visible but clients still deploy independently |

**Can RPC be stateless?** Yes. A handler can receive all request context and read durable state from a shared store. Conversely, an HTTP endpoint can depend on hidden server session state. Analyze the actual request contract and recovery behavior.

## 2. Put the same operation on the board

A public merchant creates a refund request under order 981. The server accepts responsibility for processing and returns a reference to the pending operation.

```http
POST /orders/981/refunds HTTP/1.1
Host: returns.example
Content-Type: application/json
Idempotency-Key: K1

{"cents":2000}
```

```http
HTTP/1.1 202 Accepted
Location: /refunds/1
Content-Type: application/json

{"id":1}
```

The production API should support an authorized status lookup at the returned location. A client-chosen resource URI with PUT is another option when the client actually controls resource identity and the operation has appropriate replacement semantics. HTTP defines idempotency in terms of intended effect. Repeating a POST needs an explicit application agreement for safe replay. See [RFC 9110 on idempotent methods](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2).

The lab’s alternate interface sends a simple method envelope to the same server. It deliberately uses a custom JSON convention so both experiments share the same transport, parser and storage engine.

```http
POST /rpc HTTP/1.1
Host: returns.example
Content-Type: application/json

{"method":"ReserveRefund","params":{"request_id":"K1","cents":2000}}
```

```json
{"outcome":"accepted","job_id":1}
```

For a real typed internal boundary, the request might look like this. Unlike the single-order fixture, the contract includes order and currency explicitly.

```protobuf
syntax = "proto3";
package returns.v1;

service Refunds {
  rpc ReserveRefund(ReserveRequest) returns (Reservation);
}
message ReserveRequest {
  string request_id = 1;
  string order_id = 2;
  int64 amount_minor = 3;
  string currency = 4;
}
message Reservation {
  string refund_id = 1;
  string state = 2;
}
```

A generated stub makes the call convenient. It cannot conceal that the reply may disappear after the operation commits. Use a stable intent ID scoped to the originating merchant and operation. When a support agent acts on behalf of that merchant, validate the delegation independently and record the acting identity. Never allow a caller to obtain another merchant’s result merely by supplying a matching key.

## 3. Decide what a successful call means

The following mapping is one policy for this workflow. The JSON method envelope in the exercise returns HTTP 200 for a handled application outcome. Native gRPC has a separate status vocabulary. Use an explicit mapping in both adapters.

| Situation | Resource HTTP exercise | Method envelope exercise | Possible native gRPC contract |
| --- | --- | --- | --- |
| Reservation accepted | 202 with Location | accepted plus job ID | OK with pending reservation |
| Negative amount | 400 | invalid | INVALID_ARGUMENT |
| Same intent ID, changed amount | 409 | conflict | ALREADY_EXISTS with a conflict reason |
| Remaining balance insufficient | 422 | insufficient | FAILED_PRECONDITION |
| Reply lost after commit | No usable response | No usable response | Deadline or transport failure with uncertain outcome |

A gateway metric that counts every HTTP 200 as a successful refund would hide every handled rejection on the method endpoint. Even 202 means acceptance, not settlement. Capture separate counters for transport completion, business acceptance and confirmed provider outcome. Preserve machine-readable reasons when translating errors.

**Should we retry a timeout?** First determine whether the method is safe to replay. A server can finish a mutation before a caller observes DEADLINE_EXCEEDED. Give the request an explicit deadline, propagate the remaining budget and keep the same identity for an eligible retry. Avoid retrying permanent input errors. See [gRPC status codes](https://grpc.io/docs/guides/status-codes/) and [deadline guidance](https://grpc.io/docs/guides/deadlines/).

## 4. Run the cross-interface failure exercise

Run `python3 system-design/09-system-design-trade-offs/interface_lab.py`. The [script](interface_lab.py) starts an ephemeral loopback HTTP server. The two adapters share a SQLite transaction that claims a unique request key and conditionally reduces a balance of 3,000 cents. The first response is deliberately dropped after commit.

| Experiment | Verified result |
| --- | --- |
| Submit K1 over resource HTTP and retry through RPC | The method returns accepted with job 1 |
| Submit K1 through RPC and retry over resource HTTP in a fresh fixture | HTTP returns 202 and the original location |
| Retry K1 with 2,100 cents | Both adapters classify it as a conflict |
| Submit K2 for another 2,000 cents | Both reject insufficient funds |
| Submit a negative amount | Both reject invalid input |

Each direction finishes with one job and 1,000 cents available. A subtle part of the test is the lookup order. The remaining balance cannot accommodate 2,000 after the first reservation. Rechecking affordability before the stored intent would reject a valid replay even if no second debit occurred.

The script models one order, currency and principal, stores successful intents and handles requests sequentially. It uses actual loopback HTTP and SQLite, with no native gRPC runtime, status GET implementation, authentication or provider call. It tests contract equivalence under a dropped response. It cannot compare wire performance, concurrent transactions or production durability.

## 5. Challenge the performance argument

**Interviewer** — The team reports that Protobuf encoding takes 1 ms compared with 4 ms for JSON. Do we migrate?

If a 120 ms call spends 4 ms on that stage, reducing it to 1 ms yields 117 ms with other costs fixed. The improvement is 2.5%. It misses a 90 ms target by 27 ms. But if the measured difference is also three milliseconds of CPU per request at 4,000 requests/s, the fleet could save 12 CPU seconds per second. That may justify a change for capacity even when the individual latency improvement is small.

Measure CPU time separately from elapsed time. Benchmark equivalent payloads with connection reuse, compression, concurrency, gateways and TLS settings held constant. Include small and large payloads, cold starts, cancellations and error responses. Compare p99, bytes per useful result, CPU per completion and client upgrade cost. A method that fetches one order line at a time can lose to a single batch request regardless of encoding.

For a high-frequency agent feed, a streaming RPC may simplify flow control and typed messages. It still requires cursor recovery, cancellation and backpressure. A merchant needing only occasional changes may prefer a resumable HTTP feed plus [push notifications](push-pull.md). Choose the interaction pattern before benchmarking the serialization library.

## 6. Migrate without creating two refund systems

1. Define one canonical reservation command and one outcome model. Translate both adapters into the same domain operation and durable receipt scope.
2. Publish compatibility fixtures covering missing fields, unknown states, conflicting retries, out-of-range amounts and lost responses. For Protobuf, preserve field numbers and reserve removed identifiers as described in the [proto3 guide](https://protobuf.dev/programming-guides/proto3/).
3. Compare read-only results and validate proposed commands in shadow mode. Never issue a second provider request merely to compare endpoints.
4. Migrate a bounded client cohort. Measure semantic mismatches, retries per logical intent and incident diagnosis time. Keep the old adapter available until its supported clients have moved.
5. Exercise rollback with a request committed on the new interface and retried through the old one. Verify the same operation ID, reservation and settlement history.

**Decision.** Keep a resource-oriented public API for merchant interoperability. Add a typed RPC adapter when measured internal call volume, streaming needs or schema tooling pays for the second interface. If the benefit is marginal, invest first in fewer round trips and a single reliable business contract.
