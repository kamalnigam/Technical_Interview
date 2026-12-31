# Principal architect study roadmap

[Handbook](README.md) · [Repository](../README.md)

**99 of 133 entries published** across 15 sections. Checkmarks link to published material. Open items are planned.

| Track | Published | Start here |
| --- | ---: | --- |
| Technical topics | 68 / 68 | [Nine technical sections](README.md#technical-sections) |
| Interview framework | 1 / 1 | [45-minute mock interview](10-interview-framework/practice.md) |
| Design problems | 30 / 45 | [Worked solutions and exercises](11-interview-problems/README.md) |
| Courses, books, articles and papers | 0 / 19 | Planned reading guides |

The [reference collection](https://github.com/ashishps1/awesome-system-design-resources) supplies the topic inventory. The exercises below are original interview prompts. Named products illustrate requirements and imply no knowledge of private implementations. Resource names identify proposed reading or analysis.

**How to use this list** — Pick a section, answer its opening challenge aloud and record one assumption that would reverse your decision. Revisit the design with a failure, a stricter latency objective or half the operating budget.

## 01 · Core Concepts

A service meets its average latency target but misses p99 during failover. Where is the bottleneck and what capacity should be reserved?

- [x] [Scalability under contention](01-core-concepts/README.md)
- [x] [Availability during checkout failover](01-core-concepts/availability.md)
- [x] [Reliability after confirmation](01-core-concepts/reliability.md)
- [x] [Single points of failure](01-core-concepts/spof.md)
- [x] [Latency, throughput and bandwidth](01-core-concepts/latency.md)
- [x] [Consistent hashing](01-core-concepts/consistent-hashing.md)
- [x] [CAP theorem and PACELC](01-core-concepts/cap-pacelc.md)
- [x] [Failover and recovery](01-core-concepts/failover.md)
- [x] [Fault tolerance during a dependency slowdown](01-core-concepts/fault-tolerance.md)

## 02 · Networking Fundamentals

Trace a slow request from DNS lookup to the application. Which timings would distinguish network delay from server saturation?

- [x] [OSI model and request tracing](02-networking-fundamentals/README.md)
- [x] [IP addressing, subnet sizing and NAT](02-networking-fundamentals/ip-addressing.md)
- [x] [DNS resolution and regional cutovers](02-networking-fundamentals/dns.md)
- [x] [Forward and reverse proxies](02-networking-fundamentals/proxies.md)
- [x] [HTTP, HTTPS, TLS, HTTP/2 and HTTP/3](02-networking-fundamentals/http-tls.md)
- [x] [TCP versus UDP for live tracking](02-networking-fundamentals/tcp-udp.md)
- [x] [Load balancing and uneven queues](02-networking-fundamentals/load-balancing.md)
- [x] [Checksums and data integrity](02-networking-fundamentals/checksums.md)

## 03 · API Fundamentals

A caller retries after a timeout. How will the API prevent a duplicate operation and let the caller recover the result?

- [x] [APIs and delivery confirmation contracts](03-api-fundamentals/README.md)
- [x] [API gateway architecture and capacity](03-api-fundamentals/api-gateway.md)
- [x] [REST vs GraphQL](03-api-fundamentals/rest-graphql.md)
- [x] [WebSockets and session recovery](03-api-fundamentals/websockets.md)
- [x] [Webhooks and durable event delivery](03-api-fundamentals/webhooks.md)
- [x] [Idempotency across payment ledgers](03-api-fundamentals/idempotency.md)
- [x] [Rate limiting and distributed quotas](03-api-fundamentals/rate-limiting.md)
- [x] [API design for concurrent edits](03-api-fundamentals/api-design.md)

## 04 · Database Fundamentals

An order is committed but absent from the confirmation screen. How do you guarantee read-your-writes while retaining replica capacity?

- [x] [Database types and the last unit of inventory](04-database-fundamentals/README.md)
- [x] [ACID transactions and uncertain commits](04-database-fundamentals/acid.md)
- [x] [SQL vs NoSQL for competing returns](04-database-fundamentals/sql-vs-nosql.md)
- [x] [Database scaling](04-database-fundamentals/scaling.md)
- [x] [Database indexes](04-database-fundamentals/indexes.md)
- [x] [Database partitioning](04-database-fundamentals/partitioning.md)
- [x] [Database sharding](04-database-fundamentals/sharding.md)
- [x] [Database replication](04-database-fundamentals/replication.md)
- [x] [Bloom filters](04-database-fundamentals/bloom-filters.md)

## 05 · Caching Fundamentals

A popular key expires during a sale. How do you protect the database and decide how stale a response may be?

- [x] [Caching 101](05-caching-fundamentals/README.md)
- [x] [Caching strategies](05-caching-fundamentals/strategies.md)
- [x] [Cache eviction policies](05-caching-fundamentals/eviction.md)
- [x] [Distributed caching](05-caching-fundamentals/distributed.md)
- [x] [Content delivery network (CDN)](05-caching-fundamentals/cdn.md)

## 06 · Asynchronous Communication

A consumer crashes after writing to a database but before acknowledging a message. How does replay work?

- [x] [Pub/Sub](06-asynchronous-communication/README.md)
- [x] [Message queues](06-asynchronous-communication/queues.md)
- [x] [Message brokers](06-asynchronous-communication/brokers.md)
- [x] [Change data capture (CDC)](06-asynchronous-communication/cdc.md)

## 07 · Distributed Systems and Microservices

A lease expires while a worker is paused. What stops that worker from overwriting a newer result?

- [x] [Heartbeats](07-distributed-systems-and-microservices/README.md)
- [x] [Service discovery](07-distributed-systems-and-microservices/discovery.md)
- [x] [Consensus algorithms](07-distributed-systems-and-microservices/consensus.md)
- [x] [Distributed locking](07-distributed-systems-and-microservices/locking.md)
- [x] [Gossip protocol](07-distributed-systems-and-microservices/gossip.md)
- [x] [Circuit breaker](07-distributed-systems-and-microservices/circuit-breaker.md)
- [x] [Disaster recovery](07-distributed-systems-and-microservices/disaster-recovery.md)
- [x] [Distributed tracing](07-distributed-systems-and-microservices/tracing.md)

## 08 · Architectural Patterns

Which boundaries justify independent deployments, and what would you keep together?

- [x] [Client-server architecture](08-architectural-patterns/README.md)
- [x] [Microservices architecture](08-architectural-patterns/microservices.md)
- [x] [Serverless architecture](08-architectural-patterns/serverless.md)
- [x] [Event-driven architecture](08-architectural-patterns/event-driven.md)
- [x] [Peer-to-peer (P2P) architecture](08-architectural-patterns/peer-to-peer.md)

## 09 · System Design Trade-offs

Revisit a previous decision after a change in cost, latency or availability targets. State the threshold that flips the choice.

- [x] [Fifteen architecture decisions to defend](09-system-design-trade-offs/README.md)
- [x] [Vertical vs horizontal scaling](09-system-design-trade-offs/scaling.md)
- [x] [Concurrency vs parallelism](09-system-design-trade-offs/concurrency.md)
- [x] [Long polling vs WebSockets](09-system-design-trade-offs/transports.md)
- [x] [Batch vs stream processing](09-system-design-trade-offs/processing.md)
- [x] [Stateful vs stateless design](09-system-design-trade-offs/state.md)
- [x] [Strong vs eventual consistency](09-system-design-trade-offs/consistency.md)
- [x] [Read-through vs write-through cache](09-system-design-trade-offs/cache-policies.md)
- [x] [Push vs pull architecture](09-system-design-trade-offs/push-pull.md)
- [x] [REST vs RPC](09-system-design-trade-offs/rest-rpc.md)
- [x] [Synchronous vs asynchronous communication](09-system-design-trade-offs/communication.md)
- [x] [Latency vs throughput](09-system-design-trade-offs/throughput.md)

## 10 · Interview Framework

[Try the 45-minute candidate brief](10-interview-framework/practice.md), then use the [scorecard](10-interview-framework/scorecard.md) before comparing your design with the worked answer.

- [x] [How to answer a system design interview problem](10-interview-framework/README.md)

## 11 · System Design Interview Problems

[Practice the published problems](11-interview-problems/README.md). Each prompt gets its own original design, capacity model, diagram, critical failure, follow-up and decision review. Product names describe interview scenarios.


### Easy

- [x] [Short links](11-interview-problems/short-links.md) · A redirect goes viral minutes after its owner revokes it. Bound stale redirects.
- [x] [Search suggestions](11-interview-problems/autocomplete.md) · Remove a prohibited suggestion globally while serving keystrokes from local memory.
- [x] [Load balancer](11-interview-problems/load-balancer.md) · Drain a host carrying long-lived connections without interrupting new requests.
- [x] [CDN](11-interview-problems/cdn.md) · Protect the origin when a trending video expires across edge locations.
- [x] [Parking garage](11-interview-problems/parking-garage.md) · Two offline entrances each believe the last space is free.
- [x] [Vending machine](11-interview-problems/vending-machine.md) · Power fails after charging a customer but before the product drops.
- [x] [Distributed key-value store](11-interview-problems/key-value-store.md) · Move a range during sustained writes without losing deletes.
- [x] [Distributed cache](11-interview-problems/distributed-cache.md) · One node disappears just as a popular key expires.
- [x] [Authentication](11-interview-problems/authentication.md) · Bound session revocation delay during a regional outage.
- [x] [UPI-style transfers](11-interview-problems/upi-transfers.md) · The payer sees a timeout and the recipient sees a credit.

### Medium

- [x] [WhatsApp-style chat](11-interview-problems/whatsapp-chat.md) · A user reconnects on two devices after a week offline.
- [x] [Spotify-style audio](11-interview-problems/spotify-audio.md) · Reconcile offline playback events after a subscription change.
- [x] [Instagram-style photos](11-interview-problems/instagram-photos.md) · Remove a private image from cached feeds and thumbnails.
- [x] [Notifications](11-interview-problems/notifications.md) · A provider accepts a send but its acknowledgment never arrives.
- [x] [Job scheduler](11-interview-problems/job-scheduler.md) · A worker pauses beyond its lease while another starts the same job.
- [x] [Tinder-style matching](11-interview-problems/tinder-matching.md) · Two users swipe concurrently. Emit exactly one match record.
- [x] [Facebook-style feeds](11-interview-problems/facebook-feed.md) · Propagate a privacy change through existing personalized feeds.
- [x] [Twitter-style timelines](11-interview-problems/twitter-timeline.md) · A celebrity post overwhelms fan-out workers.
- [x] [Reddit-style communities](11-interview-problems/reddit-communities.md) · Keep voting responsive while rankings lag on a breaking story.
- [x] [Netflix-style streaming](11-interview-problems/netflix-streaming.md) · A regional release exceeds expected playback starts by ten times.
- [x] [YouTube-style video](11-interview-problems/youtube-video.md) · Resume a failed transcode without publishing partial renditions.
- [x] [Web search](11-interview-problems/web-search.md) · Remove a deleted page from independently refreshed search shards.
- [x] [Amazon-style commerce](11-interview-problems/amazon-commerce.md) · Preserve the promised basket price during a promotion change.
- [x] [TikTok-style video](11-interview-problems/tiktok-video.md) · Limit wasted prefetch while keeping the next swipe smooth.
- [x] [Shopify-style commerce](11-interview-problems/shopify-commerce.md) · Keep a major tenant’s launch from starving smaller stores.
- [x] [Airbnb-style rentals](11-interview-problems/airbnb-rentals.md) · Prevent overlapping stays across date boundaries and cancellations.
- [x] [Rate limiter](11-interview-problems/rate-limiter.md) · Enforce a global quota when regions lose contact.
- [x] [Kafka-style messaging](11-interview-problems/kafka-messaging.md) · Change partition count while preserving ordering for a customer.
- [x] [Flight reservations](11-interview-problems/flight-reservations.md) · A seat hold expires while authorization is in progress.
- [x] [Online editor](11-interview-problems/online-editor.md) · Recover unsaved work after the execution environment restarts.
- [ ] Metrics and logs · A new high-cardinality label consumes the ingestion budget.
- [ ] Payments · Reconcile an ambiguous processor outcome before retrying.
- [ ] Wallet · Prove balances after a transfer reversal and a duplicate callback.

### Hard

- [ ] Yelp-style discovery · Rank nearby venues without missing results across cell boundaries.
- [ ] Uber-style dispatch · Resolve competing drivers and passengers under stale location updates.
- [ ] DoorDash-style delivery · Reassign a delayed order while preserving accurate customer estimates.
- [ ] Google Docs-style editing · Merge concurrent offline edits and explain undo semantics.
- [ ] Maps and routing · Reflect a road closure without rebuilding the entire routing graph.
- [ ] Zoom-style meetings · Maintain audio quality when a participant’s uplink collapses.
- [ ] Dropbox-style file sync · Reconcile a directory rename with an offline edit.
- [ ] BookMyShow-style ticketing · Keep seat ownership unambiguous during a waiting-room surge.
- [ ] Distributed crawler · Respect per-host budgets while recovering abandoned work.
- [ ] Deployment platform · Stop a rollout when early error signals are statistically weak.
- [ ] S3-style storage · Preserve read correctness while repairing missing fragments.
- [ ] Distributed locks · Prevent a former lease owner from writing after recovery.

## 12 · Courses

Map each course to prerequisites and an independent exercise.

- [ ] System Design Fundamentals
- [ ] System Design Interviews

## 13 · Books

Map reading themes to architecture decisions and practice questions.

- [ ] Designing Data-Intensive Applications

## 14 · Engineering Articles

Analyse the reported constraints and decisions. Separate published evidence from alternative designs.

- [ ] How Discord stores trillions of messages
- [ ] Building In-Video Search at Netflix
- [ ] How Canva scaled Media uploads from Zero to 50 Million per Day
- [ ] How Airbnb avoids double payments in a Distributed Payments System
- [ ] Stripe’s payments APIs - The first 10 years
- [ ] Real time messaging at Slack

## 15 · Distributed Systems Papers

Explain the problem, assumptions, mechanism, limitations and modern relevance. Close with a principal-level challenge.

- [ ] Paxos: The Part-Time Parliament
- [ ] MapReduce: Simplified Data Processing on Large Clusters
- [ ] The Google File System
- [ ] Dynamo: Amazon’s Highly Available Key-value Store
- [ ] Kafka: a Distributed Messaging System for Log Processing
- [ ] Spanner: Google’s Globally-Distributed Database
- [ ] Bigtable: A Distributed Storage System for Structured Data
- [ ] ZooKeeper: Wait-free coordination for Internet-scale systems
- [ ] The Log-Structured Merge-Tree (LSM-Tree)
- [ ] The Chubby lock service for loosely-coupled distributed systems
