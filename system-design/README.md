# System design for principal architects

[Repository](../README.md) · [Full roadmap and progress](ROADMAP.md) · [45-minute mock interview](10-interview-framework/practice.md) · [Design problems](11-interview-problems/README.md)

Start with a decision you can defend under pressure. The first set of labs follows a retailer through a flash sale, checkout failures and refunds. The later interviews cover independent systems from URL shorteners to distributed schedulers.

| Goal | Starting point |
| --- | --- |
| Practice under time pressure | [Candidate brief](10-interview-framework/practice.md) · [Worked solution](10-interview-framework/README.md) · [Scorecard](10-interview-framework/scorecard.md) |
| Choose a design problem | [Easy and medium walkthroughs](11-interview-problems/README.md) with diagrams, follow-up questions and runnable exercises |
| Browse by failure | [Scenario index](#scenario-index) · [Learning sequence](#learning-sequence) · [Publication status](ROADMAP.md) |

## Technical sections

| Foundation | Data and delivery | Architecture |
| --- | --- | --- |
| [01 · Core concepts](01-core-concepts/README.md) | [04 · Databases](04-database-fundamentals/README.md) | [07 · Distributed systems](07-distributed-systems-and-microservices/README.md) |
| [02 · Networking](02-networking-fundamentals/README.md) | [05 · Caching](05-caching-fundamentals/README.md) | [08 · Architectural patterns](08-architectural-patterns/README.md) |
| [03 · APIs](03-api-fundamentals/README.md) | [06 · Asynchronous communication](06-asynchronous-communication/README.md) | [09 · Design trade-offs](09-system-design-trade-offs/README.md) |

## Scenario index

<details>
<summary>Browse the 34 paired scenarios from the technical labs</summary>

| Interview scenario | First discussion | Follow-up |
| --- | --- | --- |
| Two buyers compete for the last unit | [Scalability](01-core-concepts/README.md) | [Database selection](04-database-fundamentals/README.md) |
| The writer fails for 45 seconds | [Availability](01-core-concepts/availability.md) | [ACID transactions](04-database-fundamentals/acid.md) |
| Confirmed orders go missing | [Reliability](01-core-concepts/reliability.md) | [Single points of failure](01-core-concepts/spof.md) |
| A richer product card slows browsing | [Latency and throughput](01-core-concepts/latency.md) | [Consistent hashing](01-core-concepts/consistent-hashing.md) |
| Two regions lose contact | [CAP and PACELC](01-core-concepts/cap-pacelc.md) | [Failover](01-core-concepts/failover.md) |
| A slow widget blocks checkout | [Fault tolerance](01-core-concepts/fault-tolerance.md) | [OSI model](02-networking-fundamentals/README.md) |
| A zone fails during deployment | [IP addressing and NAT](02-networking-fundamentals/ip-addressing.md) | [DNS cutover](02-networking-fundamentals/dns.md) |
| A buyer gets a 504 after checkout | [Forward and reverse proxies](02-networking-fundamentals/proxies.md) | [HTTP and TLS](02-networking-fundamentals/http-tls.md) |
| A courier map freezes and backend queues diverge | [TCP versus UDP](02-networking-fundamentals/tcp-udp.md) | [Load balancing](02-networking-fundamentals/load-balancing.md) |
| A courier retries proof of delivery after losing the reply | [Checksums and integrity](02-networking-fundamentals/checksums.md) | [API fundamentals](03-api-fundamentals/README.md) |
| Status polling surges and delivery dashboards slow down | [API gateway](03-api-fundamentals/api-gateway.md) | [REST vs GraphQL](03-api-fundamentals/rest-graphql.md) |
| A dashboard disconnects and the warehouse receives a duplicate event | [WebSockets](03-api-fundamentals/websockets.md) | [Webhooks](03-api-fundamentals/webhooks.md) |
| A payment reply disappears and retries consume the partner quota | [Idempotency](03-api-fundamentals/idempotency.md) | [Rate limiting](03-api-fundamentals/rate-limiting.md) |
| A buyer and an agent submit conflicting returns | [API design](03-api-fundamentals/api-design.md) | [SQL vs NoSQL](04-database-fundamentals/sql-vs-nosql.md) |
| A slow support dashboard competes with checkout | [Database scaling](04-database-fundamentals/scaling.md) | [Database indexes](04-database-fundamentals/indexes.md) |
| Retire old history and move a busy merchant safely | [Database partitioning](04-database-fundamentals/partitioning.md) | [Database sharding](04-database-fundamentals/sharding.md) |
| A confirmed return disappears after a retry | [Database replication](04-database-fundamentals/replication.md) | [Bloom filters](04-database-fundamentals/bloom-filters.md) |
| A cached draft reappears after approval | [Caching 101](05-caching-fundamentals/README.md) | [Caching strategies](05-caching-fundamentals/strategies.md) |
| A report displaces hot orders before a cache node fails | [Cache eviction policies](05-caching-fundamentals/eviction.md) | [Distributed caching](05-caching-fundamentals/distributed.md) |
| A policy changes worldwide while a subscriber restarts | [CDN design](05-caching-fundamentals/cdn.md) | [Pub/Sub](06-asynchronous-communication/README.md) |
| Refunds back up and publisher confirmations exceed settlements | [Message queues](06-asynchronous-communication/queues.md) | [Message brokers](06-asynchronous-communication/brokers.md) |
| A dashboard rebuild stalls and the old worker returns | [Change data capture](06-asynchronous-communication/cdc.md) | [Heartbeats](07-distributed-systems-and-microservices/README.md) |
| Retired workers still receive traffic during a network split | [Service discovery](07-distributed-systems-and-microservices/discovery.md) | [Consensus algorithms](07-distributed-systems-and-microservices/consensus.md) |
| A refund lease expires while half the fleet loses connectivity | [Distributed locking](07-distributed-systems-and-microservices/locking.md) | [Gossip protocol](07-distributed-systems-and-microservices/gossip.md) |
| Refund calls stall and a region fails during settlement | [Circuit breaker](07-distributed-systems-and-microservices/circuit-breaker.md) | [Disaster recovery](07-distributed-systems-and-microservices/disaster-recovery.md) |
| A client retries after a successful commit and a lost response | [Distributed tracing](07-distributed-systems-and-microservices/tracing.md) | [Client-server architecture](08-architectural-patterns/README.md) |
| Refund dispatch needs independent releases and bounded scaling | [Microservices architecture](08-architectural-patterns/microservices.md) | [Serverless architecture](08-architectural-patterns/serverless.md) |
| Prove a replay or file distribution is complete | [Event-driven architecture](08-architectural-patterns/event-driven.md) | [Peer-to-peer architecture](08-architectural-patterns/peer-to-peer.md) |
| Defend a fleet purchase after a zone failure | [Fifteen architecture decisions](09-system-design-trade-offs/README.md) | [Vertical vs horizontal scaling](09-system-design-trade-offs/scaling.md) |
| Workers wait on I/O while buyers wait for status updates | [Concurrency vs parallelism](09-system-design-trade-offs/concurrency.md) | [Long polling vs WebSockets](09-system-design-trade-offs/transports.md) |
| Yesterday’s refund changes after a late correction and a restart | [Batch vs stream processing](09-system-design-trade-offs/processing.md) | [Stateful vs stateless design](09-system-design-trade-offs/state.md) |
| A settled refund appears to move backward | [Strong vs eventual consistency](09-system-design-trade-offs/consistency.md) | [Read-through vs write-through cache](09-system-design-trade-offs/cache-policies.md) |
| A merchant falls behind and retries through a second interface | [Push vs pull architecture](09-system-design-trade-offs/push-pull.md) | [REST vs RPC](09-system-design-trade-offs/rest-rpc.md) |
| A fast refund acknowledgment hides a slow ledger | [Synchronous vs asynchronous communication](09-system-design-trade-offs/communication.md) | [Latency vs throughput](09-system-design-trade-offs/throughput.md) |

</details>

## Interview lab 01 · Flash sale

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 5 min | Clarify what “confirmed” means and whether buyers can wait | A customer promise and measurable objectives |
| 15 min | [Scalability under contention](01-core-concepts/README.md) | A capacity estimate for a lost zone, cold cache and hot product |
| 15 min | [Database types and the last unit of inventory](04-database-fundamentals/README.md) | A storage decision and the transaction boundary |
| 10 min | Drop the response after commit, then lose the writer | A recovery sequence and a list of unresolved business decisions |
| 5 min | Present your recommendation to the launch owner | A go or no-go decision, rollback trigger and cost of the alternative |

**Practice files** · [Python capacity model](01-core-concepts/capacity.py) · [PostgreSQL reservation lab](04-database-fundamentals/reservation.sql)

### What a strong answer demonstrates

- **Quantitative reasoning.** Distinguish logical orders from attempts, average load from skew, and observed limits from assumed inputs.
- **Correctness.** Identify the component authorized to allocate stock. Explain why a timeout leaves the outcome uncertain and how a retry recovers it.
- **Operational judgment.** Show how to reproduce the failure and identify the metric that would halt rollout.
- **Ownership.** State which changes engineering can make independently and which alter what customers are promised.

A useful final challenge is to halve the budget. Ask which guarantee the candidate would preserve, which feature they would defer and what evidence would change their mind.

## Interview lab 02 · Checkout during failover

A buyer loses the commit reply just before another server takes over. The database team reports recovery in 45 seconds. Decide whether to reopen checkout.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Availability and error budgets](01-core-concepts/availability.md) | Define a good reservation and price the incident in missed decisions |
| 10 min | Lose the synchronous standby, then isolate the original writer | A promotion rule, fencing evidence and a traffic restoration plan |
| 15 min | [ACID transactions and ambiguous commits](04-database-fundamentals/acid.md) | Trace what the buyer, writer, standby and payment provider know |
| 10 min | Inject an outbox failure and replay a committed request | Show why a function result can differ from the committed outcome |
| 5 min | Defend the recommendation | State the customer promise that would change the decision |

**Practice files** · [Availability calculator](01-core-concepts/availability.py) · [SQL setup](04-database-fundamentals/reservation.sql) · [Failure exercise](04-database-fundamentals/acid-lab.sql)

## Interview lab 03 · Can we close the incident?

The broker reports zero lag, but some buyers have no warehouse allocation. The platform team believes three zones eliminate single points of failure. Review both claims.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 15 min | [Reliability after confirmation](01-core-concepts/reliability.md) | Score five releases and distinguish a repeated delivery from a second allocation |
| 10 min | Recover eight minutes of backlog | A repair rate that protects fresh traffic and a stop condition |
| 15 min | [Single points of failure](01-core-concepts/spof.md) | Identify the smallest failure combinations for warm workers, credential renewal and reduced capacity |
| 10 min | Present the launch decision | Separate assumptions, measured evidence and unresolved risks |

**Practice files** · [Reconciliation exercise](01-core-concepts/reconciliation.py) · [Failure combinations](01-core-concepts/failure_sets.py)

## Interview lab 04 · Slow pages and a ninth cache node

Product cards grow from 8 KiB to 12 KiB during a sale. The team wants to add cache capacity. Decide which problem that solves and how to change routing safely.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Latency, throughput and bandwidth](01-core-concepts/latency.md) | Bound the response rate and identify the critical path |
| 10 min | Compare two arrival schedules with the same average load | Explain why the median hides a deadline breach |
| 15 min | [Consistent hashing](01-core-concepts/consistent-hashing.md) | Compare modulo placement with virtual nodes over 100,000 keys |
| 15 min | Move a hot product to the new node | Set a refill budget, rollout gates and rollback conditions |

**Practice files** · [FIFO queue experiment](01-core-concepts/latency.py) · [Cache placement experiment](01-core-concepts/placement.py)

## Interview lab 05 · Regional isolation and writer recovery

Two regions each show one remaining unit. After the primary goes silent, the first reachable replica is missing part of the acknowledged history. Decide what the retailer can promise before and after promotion.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [CAP and PACELC](01-core-concepts/cap-pacelc.md) | Two histories that look identical to an isolated reader but require different answers |
| 10 min | Review overlapping reads and reservations | A legal ordering or proof that none exists |
| 15 min | [Failover and recovery](01-core-concepts/failover.md) | Select a candidate and identify the evidence needed to accept new writes |
| 15 min | Defend the recovery decision | Quantify the missed recovery target and propose a safe failback |

**Practice files** · [History checker](01-core-concepts/history.py) · [Recovery exercise](01-core-concepts/recovery.py)

## Interview lab 06 · A slow dependency and a healthy backend

Checkout takes 500 ms to fetch recommendations. The service team reports 20 ms. Protect the transaction first, then explain what the dashboards missed.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Fault tolerance](01-core-concepts/fault-tolerance.md) | Define which work can be skipped and which business guarantees must hold |
| 15 min | Compare four concurrency and timeout policies | Count rejected requests, late responses and omitted widgets |
| 15 min | [OSI model and request tracing](02-networking-fundamentals/README.md) | Account for 480 ms outside the backend handler |
| 10 min | Diagnose five equally slow requests | Select the next measurement for each delay |

**Practice files** · [Isolation experiment](01-core-concepts/isolation.py) · [Request timing exercise](02-networking-fundamentals/timings.py)

## Interview lab 07 · Zone evacuation and DNS cutover

A rollout overlaps a zone failure. Some workers cannot start, others cannot reach the payment provider, and traffic continues arriving in the old region.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [IP addressing and subnet sizing](02-networking-fundamentals/ip-addressing.md) | An address plan for 3,600 workers across three zones |
| 10 min | Check outbound connection capacity | A per-destination NAT budget during deployment overlap |
| 15 min | [DNS cutover](02-networking-fundamentals/dns.md) | A timeline separating resolver expiry, Java caching and pooled connections |
| 15 min | Defend the migration | A traffic limit, drain criteria and a rollback that preserves write ownership |

**Practice files** · [Address capacity planner](02-networking-fundamentals/addressing.py) · [DNS cutover model](02-networking-fundamentals/dns_cutover.py)

## Interview lab 08 · A gateway timeout after commit

A buyer receives a 504, the service reports a successful order and a vendor recommends HTTP/3. Decide how to recover the order and which connection deserves attention.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Forward and reverse proxies](02-networking-fundamentals/proxies.md) | Identify each intermediary’s role and where TLS terminates |
| 15 min | Reconstruct two identical 504 responses | A deadline budget and retry policy that preserve one business outcome |
| 15 min | [HTTP, HTTPS and TLS](02-networking-fundamentals/http-tls.md) | Compare cold setup, reuse, replay risk and stream ordering |
| 10 min | Simulate a lost image chunk | Explain when faster delivery improves the buyer’s experience |

**Practice files** · [Proxy deadlines](02-networking-fundamentals/proxy_deadlines.py) · [Stream delivery](02-networking-fundamentals/stream_delivery.py)

## Interview lab 09 · Live tracking and uneven backend load

A courier map freezes despite fresh location updates reaching the device. Checkout latency also rises even though all four backends receive equal traffic. Decide what to measure before changing the transport or routing policy.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [TCP versus UDP](02-networking-fundamentals/tcp-udp.md) | Separate live positions from durable proof of delivery |
| 10 min | Replay a missing update | Measure displayed age and identify what coarse sampling misses |
| 15 min | [Load balancing](02-networking-fundamentals/load-balancing.md) | Compare three policies and repeat after the slow backend changes |
| 15 min | Drain a target and lose a region | Define health signals, remaining capacity and safe retry behavior |

**Practice files** · [Location freshness](02-networking-fundamentals/freshness.py) · [Backend routing](02-networking-fundamentals/balancing.py)

## Interview lab 10 · Proof of delivery and a lost response

A courier uploads a photo, then loses the response to a delivery confirmation. Establish which bytes arrived and how many business effects occurred.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Checksums and data integrity](02-networking-fundamentals/checksums.md) | Identify what each integrity check covers |
| 10 min | Reorder uploaded parts | Explain why the length and Internet checksum still agree |
| 15 min | [API fundamentals](03-api-fundamentals/README.md) | Define durable acceptance, status lookup and terminal outcomes |
| 15 min | Retry with matching and conflicting keys | Enforce one confirmation per delivery and estimate polling load |

**Practice files** · [Integrity exercise](02-networking-fundamentals/integrity.py) · [SQLite confirmation exercise](03-api-fundamentals/confirmations.py)

## Interview lab 11 · A polling surge and a delivery dashboard

Verification slows down while the courier, support and operations teams request different views of the same deliveries. Decide where to limit traffic and how to serve each screen.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [API gateway architecture](03-api-fundamentals/api-gateway.md) | Separate gateway responsibilities from domain decisions |
| 10 min | Recalculate capacity after a zone loss | A polling interval and admission budget for the status store |
| 15 min | [REST vs GraphQL](03-api-fundamentals/rest-graphql.md) | Two comparable contracts with a defined partial-failure policy |
| 15 min | Compare four query plans | A recommendation based on backend work, correctness and client evolution |

**Practice files** · [Gateway capacity](03-api-fundamentals/gateway_capacity.py) · [SQLite query comparison](03-api-fundamentals/query_shapes.py)

## Interview lab 12 · One delivery, two recovery paths

A gateway restart interrupts live tracking while the warehouse partner loses an acknowledgment. Recover the dashboard and the business effect independently.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [WebSocket architecture](03-api-fundamentals/websockets.md) | Size the fleet for 120,000 viewers and a reconnect burst |
| 15 min | Recover a disconnected session | A gap-free handoff from retained history or a snapshot to live updates |
| 10 min | [Webhook architecture](03-api-fundamentals/webhooks.md) | Define event identity, signed attempts and durable acceptance |
| 15 min | Replay a warehouse event after an interrupted transaction | One receipt and a recovery plan for an offline partner |

**Practice files** · [Session recovery](03-api-fundamentals/resume.py) · [Signed webhook inbox](03-api-fundamentals/webhook_inbox.py)

## Interview lab 13 · Lost payment replies and a shared partner quota

A processor completes a capture but the merchant loses the response. Three gateways and a retry worker share one provider allowance.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Idempotency across payment ledgers](03-api-fundamentals/idempotency.md) | Identify the request, business effect, provider reference and individual attempts |
| 15 min | Interrupt local finalization after the provider commits | Reconcile one capture, one merchant decision and one outbox record |
| 10 min | [Rate limiting](03-api-fundamentals/rate-limiting.md) | Compare four algorithms using one boundary burst |
| 15 min | Enforce a shared quota during a partition | Define grant ownership, admission rules and a recovery procedure |

**Practice files** · [Simulated payment recovery](03-api-fundamentals/capture_recovery.py) · [Rate-limit comparison](03-api-fundamentals/rate_limits.py)

## Interview lab 14 · Two returns against three purchased units

A customer changes the return method while an agent edits an older draft. Two separate submissions then compete for the same order-line balance.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [API design](03-api-fundamentals/api-design.md) | Separate version checks, replay identity and the business constraint |
| 10 min | Insert a new draft between list requests | Explain where a cursor helps and when a snapshot is required |
| 15 min | [SQL vs NoSQL](04-database-fundamentals/sql-vs-nosql.md) | Defend the atomic write boundary in each model |
| 15 min | Reconcile duplicate requests and out-of-order snapshots | A migration plan preserving both decisions and available units |

**Practice files** · [Return contract](03-api-fundamentals/return_contract.py) · [Competing storage models](04-database-fundamentals/return_models.py)

## Interview lab 15 · Can an index replace two readers?

Support requests three more replicas before a sale. Checkout shares the writer, and traffic is expected to double.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Database scaling](04-database-fundamentals/scaling.md) | Classify reads by freshness and calculate the writer budget |
| 10 min | Lose a reader at peak and then lose the entire read tier | Size the surviving tier and bound fallback traffic |
| 15 min | [Database indexes](04-database-fundamentals/indexes.md) | Explain when the scan stops and why heap fetches change |
| 15 min | Double traffic and add a write penalty | Defend an index choice, writer capacity and rollback criteria |

**Practice files** · [Capacity calculator](04-database-fundamentals/scaling.py) · [PostgreSQL plans](04-database-fundamentals/index_lab.sql)

## Interview lab 16 · One merchant outgrows a single writer

The team wants to retire two years of history month by month. A merchant now generates 40% of all submissions and a client retries during a move.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Database partitioning](04-database-fundamentals/partitioning.md) | Pick a retention key and explain which queries can skip children |
| 10 min | Reuse an event ID on another date | Preserve deduplication across monthly boundaries |
| 15 min | [Database sharding](04-database-fundamentals/sharding.md) | Size the busiest group and keep the order balance local |
| 15 min | Lose a response during a move and reverse the move | Prove the original decision survives both switches |

**Practice files** · [Partition plans](04-database-fundamentals/partition_lab.sql) · [Shard migration](04-database-fundamentals/shard_move.py)

## Interview lab 17 · Can you trust a missing receipt?

A successful submission disappears from the confirmation page. The writer then fails and an archive filter reports that the request ID is absent.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Database replication](04-database-fundamentals/replication.md) | Identify which standby can recover the commit and which can serve it |
| 15 min | Fail the writer during a retry | Defend a promotion decision and a recovery budget |
| 10 min | [Bloom filters](04-database-fundamentals/bloom-filters.md) | Estimate memory, error rate and reads saved for a billion receipts |
| 15 min | Double the key count and delay a receipt update | Distinguish saturation from stale coverage and preserve the unique claim |

**Practice files** · [Replica positions](04-database-fundamentals/replica_lab.py) · [Bloom filter experiment](04-database-fundamentals/bloom_lab.py)

## Interview lab 18 · A draft reappears after approval

A returns dashboard handles 24,000 reads per second with room for only 1,800 database reads. One order becomes popular just as its approval commits.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Caching 101](05-caching-fundamentals/README.md) | Calculate the minimum usable hit rate and refresh budget |
| 10 min | Expire one hot key across 40 processes | Compare source demand under three coordination policies |
| 15 min | [Caching strategies](05-caching-fundamentals/strategies.md) | Reproduce the stale fill and defend a publication rule |
| 15 min | Restart the cache while a replica lags | Preserve confirmation freshness when the cache loses its version history |

**Practice files** · [Capacity and expiry](05-caching-fundamentals/cache_capacity.py) · [Concurrent fill exercise](05-caching-fundamentals/cache_race.py)

## Interview lab 19 · A report and a failed cache node

Support traffic shifts to a new set of orders after a bulk export. The busiest cache owner disappears before the fleet stabilizes.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Cache eviction policies](05-caching-fundamentals/eviction.md) | Trace which entries survive a one-time scan |
| 10 min | Replace the entire popular set | Explain frequency aging and the cost of admission history |
| 15 min | [Distributed caching](05-caching-fundamentals/distributed.md) | Compare key movement with traffic movement and size the busiest survivor |
| 15 min | Lose both copies of a partition | Calculate fallback demand and define who can wait |

**Practice files** · [Policy replay](05-caching-fundamentals/eviction_lab.py) · [Node loss exercise](05-caching-fundamentals/distributed_lab.py)

## Interview lab 20 · A global policy update and a lost acknowledgment

A public return policy must change within one minute. Meanwhile a consumer crashes after committing a buyer’s approval to the dashboard.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Content delivery networks](05-caching-fundamentals/cdn.md) | Separate public variants from buyer-specific responses |
| 10 min | Test 40 locations and three languages | Explain the incorrect hit rate and allocate the freshness budget |
| 15 min | [Publish/subscribe](06-asynchronous-communication/README.md) | Place the outbox, consumer receipt and acknowledgment boundaries |
| 15 min | Replay an approval and deliver an older draft | Preserve both audit history and the latest visible state |

**Practice files** · [Edge cache replay](05-caching-fundamentals/cdn_lab.py) · [SQLite consumer replay](06-asynchronous-communication/pubsub_lab.py)

## Interview lab 21 · The refund backlog

The provider returns after ten minutes offline. Operations expects recovery in six minutes, but the publisher has more confirmations than finance has settlements.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Message queues](06-asynchronous-communication/queues.md) | Calculate recovery with continued intake and partial failures |
| 10 min | Empty the ready queue while delayed retries remain | Separate customer delay from backlog drain |
| 15 min | [Message brokers](06-asynchronous-communication/brokers.md) | Trace an unroutable command and two lost acknowledgments |
| 15 min | Reconcile settlement evidence | Defend replay criteria, broker topology and storage headroom |

**Practice files** · [Queue recovery](06-asynchronous-communication/queue_lab.py) · [Broker failure cases](06-asynchronous-communication/broker_lab.py)

## Interview lab 22 · A stalled rebuild and two workers

A refund dashboard needs a fresh copy of 400 million orders. During catch-up, the original worker stops responding and returns after its replacement takes over.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Change data capture](06-asynchronous-communication/cdc.md) | Pair a snapshot with a change stream and size log retention |
| 15 min | Interrupt a transaction and lose an acknowledgment | Demonstrate recovery across partial writes, deletes and replay |
| 10 min | [Heartbeats](07-distributed-systems-and-microservices/README.md) | Compare a paused worker with a crashed worker and budget detection time |
| 15 min | Resume the old worker before its replacement writes | Defend the ownership check at the destination |

**Practice files** · [SQLite projection recovery](06-asynchronous-communication/cdc_lab.py) · [Heartbeat and ownership simulation](07-distributed-systems-and-microservices/heartbeat_lab.py)

## Interview lab 23 · A retired endpoint and two leaders

The refund service retires an instance while its coordination cluster splits. A client can still reach the former leader.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Service discovery](07-distributed-systems-and-microservices/discovery.md) | Trace membership, endpoint selection and connection reuse |
| 10 min | Compare three drain policies | Explain nine timeouts and size the shutdown window |
| 15 min | [Consensus algorithms](07-distributed-systems-and-microservices/consensus.md) | Defend a five-voter decision using Paxos and Raft |
| 15 min | Replace two voters and resume the former owner | Check joint majorities and enforce the new generation at the destination |

**Practice files** · [Drain timeline](07-distributed-systems-and-microservices/discovery_lab.py) · [Quorum combinations](07-distributed-systems-and-microservices/consensus_lab.py)

## Interview lab 24 · A lease expires during a network split

The original refund worker returns after a takeover. Two groups of 128 workers disagree about who is reachable.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Distributed locking](07-distributed-systems-and-microservices/locking.md) | Separate the refund ID, grant generation and record revision |
| 15 min | Delay an unlock until the same worker acquires a new grant | Prove the new claim and the settled state survive |
| 10 min | [Gossip protocol](07-distributed-systems-and-microservices/gossip.md) | Compare propagation time and attempted sends under loss |
| 15 min | Heal a network split and replay old suspicions | Define rejoin, routing and ownership checks |

**Practice files** · [SQLite lease exercise](07-distributed-systems-and-microservices/locking_lab.py) · [Gossip simulation](07-distributed-systems-and-microservices/gossip_lab.py)

## Interview lab 25 · The backup says pending, the provider says paid

A provider slows down during a sale. While jobs wait to retry, the primary region becomes unreachable.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Circuit breaker](07-distributed-systems-and-microservices/circuit-breaker.md) | Calculate concurrency pressure and separate route failures from business refusals |
| 10 min | Replay a twenty-second provider outage | Explain probe timing, failed attempts and deferred work |
| 15 min | [Disaster recovery](07-distributed-systems-and-microservices/disaster-recovery.md) | Defend the recovery point and the critical path for a fifteen-minute objective |
| 15 min | Restore four refund obligations from incomplete state | Reconcile settlements and isolate ambiguous outcomes before dispatch |

**Practice files** · [Breaker simulation](07-distributed-systems-and-microservices/breaker_lab.py) · [SQLite restore and reconciliation](07-distributed-systems-and-microservices/recovery_lab.py)

## Interview lab 26 · The server committed, but the buyer saw a timeout

A 500 ms request contains 610 ms of child spans. The client loses the response and retries on another instance.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Distributed tracing](07-distributed-systems-and-microservices/tracing.md) | Reconstruct the critical path and identify uncovered time |
| 10 min | Keep every slow trace and sample ordinary traffic | Explain why trace proportions differ from service metrics |
| 15 min | [Client-server architecture](08-architectural-patterns/README.md) | Define durable acceptance, retry identity and status lookup |
| 15 min | Drop the response after commit and retry on a second instance | Verify the operation identity and remaining balance |

**Practice files** · [Trace timing and sampling](07-distributed-systems-and-microservices/tracing_lab.py) · [HTTP disconnect and retry](08-architectural-patterns/client_server_lab.py)

## Interview lab 27 · Split refund dispatch and survive a seasonal burst

Payments needs independent releases. Dispatch traffic triples for one minute while the database can spare only 48 active sessions.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Microservices architecture](08-architectural-patterns/microservices.md) | Choose a service boundary that preserves the refundable balance |
| 15 min | Lose a dispatch acknowledgment and duplicate a decline | Demonstrate one job and one compensation across two stores |
| 10 min | [Serverless architecture](08-architectural-patterns/serverless.md) | Calculate a concurrency ceiling and expected queue delay |
| 15 min | Slow the database and retry one failed record | Recalculate recovery time and defend the deployment choice |

**Practice files** · [Two-database handoff](08-architectural-patterns/microservices_lab.py) · [Burst and retry model](08-architectural-patterns/serverless_lab.py)

## Interview lab 28 · What is missing?

A refund projection has seen the latest settlement but missed a release. A distribution center has received nearly every piece of a new training video.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Event-driven architecture](08-architectural-patterns/event-driven.md) | Choose a contract for state, deltas and business effects |
| 15 min | Replay a duplicated settlement in every arrival order | Preserve balances and prevent historical notifications |
| 10 min | [Peer-to-peer architecture](08-architectural-patterns/peer-to-peer.md) | Calculate the minimum upload capacity for 100 centers |
| 15 min | Lose a peer and the origin | Compare extra copies with targeted repair and define completion evidence |

**Practice files** · [Refund replay](08-architectural-patterns/event_lab.py) · [Piece distribution](08-architectural-patterns/p2p_lab.py)

## Interview lab 29 · The cheaper fleet changes after failover

A returns API must sustain 12,000 requests/s after losing a zone. The database allows 210 sessions across the fleet.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Fifteen architecture decisions](09-system-design-trade-offs/README.md) | Choose three cases and state what would reverse each decision |
| 10 min | Change one product promise | Trace its effect on a second architectural choice |
| 15 min | [Vertical vs horizontal scaling](09-system-design-trade-offs/scaling.md) | Price two fleet sizes under 50/50, 55/45 and 60/40 traffic splits |
| 15 min | Increase connection hold time and drain one node | Reconcile local pool capacity with the global session limit |

**Practice files** · [Question picker](09-system-design-trade-offs/practice.py) · [Fleet calculator](09-system-design-trade-offs/scaling_lab.py)

## Interview lab 30 · Waiting workers and reconnecting buyers

A four-core refund worker has a backlog while a deployment disconnects 60,000 buyers. Separate the processing limit from the delivery limit.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Concurrency vs parallelism](09-system-design-trade-offs/concurrency.md) | Calculate the CPU, worker and provider ceilings |
| 15 min | Double concurrency and then increase external wait | Explain the throughput plateau and select admission limits |
| 10 min | [Long polling vs WebSockets](09-system-design-trade-offs/transports.md) | Choose a transport for quiet buyers and busy agents |
| 15 min | Replay a timeout boundary and a reconnect wave | Define cursor recovery and size authentication and replay demand |

**Practice files** · [Worker scheduler](09-system-design-trade-offs/concurrency_lab.py) · [Poll timing and reconnects](09-system-design-trade-offs/transport_lab.py)

## Interview lab 31 · A late correction and a lost checkpoint

Finance published a daily close of 3,200 cents. A correction arrives seven minutes later. After a worker restart the dashboard shows 1,800 cents.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Batch vs stream processing](09-system-design-trade-offs/processing.md) | Separate effective time, ingestion time and publication cutoff |
| 15 min | Compare four cutoffs and inject a duplicate | Explain which changes require a revised report |
| 10 min | [Stateful vs stateless design](09-system-design-trade-offs/state.md) | Locate the authority for balances and progress |
| 15 min | Restore from an older snapshot with a newer cursor | Identify skipped movements and calculate the maximum checkpoint age |

**Practice files** · [Late-data reconciliation](09-system-design-trade-offs/processing_lab.py) · [Checkpoint recovery](09-system-design-trade-offs/state_lab.py)

## Interview lab 32 · A settled refund moves backward

A buyer sees an older order after switching replicas. A retry follows a database commit whose cache update timed out.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Strong vs eventual consistency](09-system-design-trade-offs/consistency.md) | Predict five reads under three contracts |
| 15 min | Disconnect the writer after the buyer observes settlement | Defend the minimum version and fallback budget |
| 10 min | [Read-through vs write-through cache](09-system-design-trade-offs/cache-policies.md) | Calculate the break-even reuse fraction |
| 15 min | Lose a cache acknowledgment and delay a repair | Preserve one business decision and the newer cache entry |

**Practice files** · [Replica timeline](09-system-design-trade-offs/consistency_lab.py) · [SQLite cache policies](09-system-design-trade-offs/cache_policy_lab.py)

## Interview lab 33 · A slow merchant and a lost response

A merchant can accept only 100 movements/s during a 600/s burst. Support retries a refund through a second interface after the first response disappears.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Push vs pull architecture](09-system-design-trade-offs/push-pull.md) | Calculate backlog and drain time under a receiver outage |
| 15 min | Lose the final notification and replay a page | Recover all movements without duplicating effects |
| 10 min | [REST vs RPC](09-system-design-trade-offs/rest-rpc.md) | Map transport and business outcomes across adapters |
| 15 min | Drop the response and switch interfaces | Prove one reservation survives both retry directions |

**Practice files** · [Delivery model](09-system-design-trade-offs/delivery_lab.py) · [Loopback HTTP and SQLite exercise](09-system-design-trade-offs/interface_lab.py)

## Interview lab 34 · A fast acknowledgment and a slow ledger

Buyers expect an answer in 300 ms. A separate ledger writer must commit 99% of records within 50 ms.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Synchronous vs asynchronous communication](09-system-design-trade-offs/communication.md) | Define the acceptance boundary and the settlement objective |
| 15 min | Compare three reply policies for 4,000 jobs | Explain pending responses, timeouts and unchanged settlement latency |
| 10 min | [Latency vs throughput](09-system-design-trade-offs/throughput.md) | Derive feasible batch sizes for the writer |
| 15 min | Raise arrivals to 900/s and split traffic across writers | Check the deadline, queue growth and partition assumptions |

**Practice files** · [Response policies](09-system-design-trade-offs/communication_lab.py) · [Batch timing](09-system-design-trade-offs/batching_lab.py)

## Interview lab 35 · Publish a nationwide flash-sale price list

Design a release for 400 stores. A buyer’s basket crosses a price change, a store restarts and twenty stores lose connectivity before an emergency reversal.

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 10 min | [Open the candidate brief](10-interview-framework/practice.md) | Clarify the customer promise and size distribution |
| 15 min | Draw the publish and checkout paths | Define ownership, revision identity and one atomic transition |
| 14 min | Handle a delayed activation and an offline store | Revise the design under a stricter pricing rule |
| 6 min | Defend rollout and close | State the decision, cost, risk and evidence required for launch |

**Practice files** · [Timed prompts](10-interview-framework/rehearse.py) · [Scorecard](10-interview-framework/scorecard.md) · [Worked answer](10-interview-framework/README.md) · [SQLite release exercise](10-interview-framework/release_lab.py)

## Interview lab 36 · Two global removal deadlines

Choose one of the [design problems](11-interview-problems/README.md) per 45-minute session. Use the [scorecard](10-interview-framework/scorecard.md) to compare both designs after the second session.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| Stop issuing redirects for a revoked campaign | [URL shortener](11-interview-problems/short-links.md) | [Code collision and stale redirect](11-interview-problems/short_links_lab.py) |
| Remove a suggestion without rebuilding every index | [Search autocomplete](11-interview-problems/autocomplete.md) | [Unicode variants and policy expiry](11-interview-problems/autocomplete_lab.py) |

## Interview lab 37 · Traffic during maintenance and failure

Allow 45 minutes per [design problem](11-interview-problems/README.md). Calculate the surviving capacity before running each exercise.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| Retire a host while clients are connected | [Load balancer](11-interview-problems/load-balancer.md) | [Late admissions and forced disconnects](11-interview-problems/drain_lab.py) |
| Lose a shield during a viral video launch | [CDN](11-interview-problems/cdn.md) | [Origin requests and byte budgets](11-interview-problems/origin_lab.py) |

## Interview lab 38 · Physical actions and incomplete records

Allow 45 minutes per [design problem](11-interview-problems/README.md). Mark the last durable record before each failure and explain what the operator can safely do next.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| Two offline entrances see one remaining space | [Parking garage](11-interview-problems/parking-garage.md) | [Concurrent admissions](11-interview-problems/parking_lab.py) |
| Power fails after the customer pays | [Vending machine](11-interview-problems/vending-machine.md) | [Payment and delivery recovery](11-interview-problems/vending_lab.py) |

## Interview lab 39 · Ownership changes under load

Allow 45 minutes per [design problem](11-interview-problems/README.md). Draw what happens when a delayed response arrives after the new owner takes over.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| Preserve a delete while moving live data | [Distributed key-value store](11-interview-problems/key-value-store.md) | [Out-of-order migration](11-interview-problems/range_lab.py) |
| Lose the owner of an expiring hot key | [Distributed cache](11-interview-problems/distributed-cache.md) | [Database refill limits](11-interview-problems/refill_lab.py) |

## Interview lab 40 · Missing confirmations

Allow 45 minutes per [design problem](11-interview-problems/README.md). Identify who can confirm each outcome and what the customer sees when confirmation is delayed.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| Revoke access during regional isolation | [Authentication](11-interview-problems/authentication.md) | [Delayed session decisions](11-interview-problems/revocation_lab.py) |
| Resolve a timeout after beneficiary credit | [UPI-style transfers](11-interview-problems/upi-transfers.md) | [Out-of-order evidence](11-interview-problems/transfer_lab.py) |

## Interview lab 41 · A week offline

Allow 45 minutes per [design problem](11-interview-problems/README.md). Draw the device and server timelines separately before reconciling them.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| Recover chat on a phone and laptop | [WhatsApp-style chat](11-interview-problems/whatsapp-chat.md) | [Out-of-order deliveries](11-interview-problems/chat_lab.py) |
| Classify late listening events after a downgrade | [Spotify-style audio](11-interview-problems/spotify-audio.md) | [Playback reconciliation](11-interview-problems/playback_lab.py) |

## Interview lab 42 · Access withdrawal and uncertain sends

Allow 45 minutes per [design problem](11-interview-problems/README.md). Identify the last point where the service can prevent exposure or duplicate contact.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| A thumbnail outlives the viewer's permission | [Instagram-style photos](11-interview-problems/instagram-photos.md) | [Inherited authorization deadlines](11-interview-problems/photo_lab.py) |
| A provider loses the acknowledgment of a send | [Notifications](11-interview-problems/notifications.md) | [Retry and failover outcomes](11-interview-problems/notification_lab.py) |

## Interview lab 43 · Concurrent decisions and retries

Allow 45 minutes per [design problem](11-interview-problems/README.md). Show which transaction decides the outcome and how a delayed worker learns that its work is obsolete.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| Two attempts finish the same scheduled report | [Job scheduler](11-interview-problems/job-scheduler.md) | [Lease takeover and cancellation](11-interview-problems/scheduler_lab.py) |
| Concurrent likes race with a block | [Tinder-style matching](11-interview-problems/tinder-matching.md) | [Match creation and replay](11-interview-problems/matching_lab.py) |

## Interview lab 44 · Privacy and freshness in social feeds

Allow 45 minutes per [design problem](11-interview-problems/README.md). Trace one post from publication to page two, then change its audience or distribution path.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| A private post remains visible through a reshare | [Facebook-style feed](11-interview-problems/facebook-feed.md) | [Visibility across pages](11-interview-problems/feed_lab.py) |
| A celebrity post delays ordinary updates | [Twitter-style timeline](11-interview-problems/twitter-timeline.md) | [Queue isolation and merging](11-interview-problems/timeline_lab.py) |

## Interview lab 45 · Breaking news and a regional premiere

Allow 45 minutes per [design problem](11-interview-problems/README.md). Calculate how quickly the backlog grows and explain what a user experiences while it clears.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| Votes arrive faster than scores can update | [Reddit-style communities](11-interview-problems/reddit-communities.md) | [Reordered votes](11-interview-problems/vote_lab.py) |
| Playback starts exceed the forecast tenfold | [Netflix-style streaming](11-interview-problems/netflix-streaming.md) | [License queues and video capacity](11-interview-problems/premiere_lab.py) |

## Interview lab 46 · Publication and withdrawal

Allow 45 minutes per [design problem](11-interview-problems/README.md). Identify the decision that makes content visible and prove an old worker cannot reverse it.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| An encoder crashes just before reporting success | [YouTube-style video](11-interview-problems/youtube-video.md) | [Partial recovery and publication](11-interview-problems/transcode_lab.py) |
| A deleted page reappears after a rebuild | [Web search](11-interview-problems/web-search.md) | [Reordered removal events](11-interview-problems/search_lab.py) |

## Interview lab 47 · Checkout and short video

Allow 45 minutes per [design problem](11-interview-problems/README.md). Trace the user's decision, then change the underlying price or feed order while work is still in progress.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| A promotion expires during checkout | [Amazon-style commerce](11-interview-problems/amazon-commerce.md) | [Quote expiry and retries](11-interview-problems/checkout_lab.py) |
| A swipe races a recommendation change | [TikTok-style video](11-interview-problems/tiktok-video.md) | [Prefetch budgets](11-interview-problems/prefetch_lab.py) |

## Interview lab 48 · Shared capacity and rental inventory

Allow 45 minutes per [design problem](11-interview-problems/README.md). Identify the resource being allocated and explain when another customer can safely use it.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| A product launch crowds out smaller merchants | [Shopify-style commerce](11-interview-problems/shopify-commerce.md) | [Database capacity allocation](11-interview-problems/tenant_lab.py) |
| A duplicate cancellation races a new stay | [Airbnb-style rentals](11-interview-problems/airbnb-rentals.md) | [Overlapping reservations](11-interview-problems/calendar_lab.py) |

## Interview lab 49 · Regional quotas and partition changes

Allow 45 minutes per [design problem](11-interview-problems/README.md). Identify what each participant can decide locally and where it must wait for coordination.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| An isolated region retains unused API capacity | [Distributed rate limiter](11-interview-problems/rate-limiter.md) | [Quota transfer and replay](11-interview-problems/quota_lab.py) |
| A customer's events arrive from two partitions | [Kafka-style messaging](11-interview-problems/kafka-messaging.md) | [Ordered recovery](11-interview-problems/partition_lab.py) |

## Interview lab 50 · Late approvals and lost acknowledgments

Allow 45 minutes per [design problem](11-interview-problems/README.md). Identify the durable record that resolves each uncertain outcome and trace a retry after ownership changes.

| Scenario | Worked answer | Exercise |
| --- | --- | --- |
| A bank approves payment after seat expiry | [Flight reservations](11-interview-problems/flight-reservations.md) | [Competing seat holds](11-interview-problems/flight_lab.py) |
| A code runner restarts after an uncertain save | [Online code editor](11-interview-problems/online-editor.md) | [Revision and receipt recovery](11-interview-problems/editor_lab.py) |

## Learning sequence

| Stage | Scope | Design review |
| --- | --- | --- |
| 1 | Core concepts, networking and APIs | Trace a request from DNS through deadlines, retries and failure handling |
| 2 | Databases, caching and asynchronous communication | Establish ownership, replay rules and staleness budgets |
| 3 | Distributed systems, architectural patterns and trade-offs | Defend a deployment boundary under a regional outage |
| 4 | Interview framework and [published walkthroughs](11-interview-problems/README.md) | Produce a timed design and revise it under new constraints |
| 5 | Planned courses, books, engineering cases and papers | Compare public evidence with the assumptions in your design |

The [coverage checklist](ROADMAP.md) tracks the selected topics and resources. The first nine sections cover all 68 technical topics. The [interview framework](10-interview-framework/README.md) prepares you for 45 design problems. The next problems are metrics and logs, followed by payments.

## Related guides

[System design for Java](../Java_System_desing.md) · [Software architecture](../Software_Architecture.md) · [Microservices patterns](../microservices/README.md) · [PostgreSQL for principal architects](../postgresql/01_PostgreSQL_QA_Principal_Architect.md) · [Database performance](../DatabasePerformance.md)
