# Peer-to-peer architecture when the only complete source goes offline

[Handbook](../README.md) · [← Event-driven architecture](event-driven.md) · [Chunk distribution lab](p2p_lab.py) · [System design trade-offs →](../09-system-design-trade-offs/README.md)

**Interviewer** — One hundred distribution centers need a 4 GiB training video before the morning shift. The origin can upload 200 Mbit/s. A client-server rollout misses the deadline. Can we let the centers exchange pieces and shut off the original source once it has uploaded one file’s worth of data?

> I would let authorized centers share verified pieces if their networks and operating agreements permit it. Before shutting off the origin, I need evidence that every piece survives the failures we expect. Four GiB sent could be four copies of the same first GiB. Even one complete copy spread across peers can vanish when a single center disconnects.

## 1. Decide which responsibilities can move to peers

A peer can download content from one participant while serving verified content to another. It does not need to possess the whole file before contributing. For this rollout I would centralize release approval and keep a repair source. The high-volume transfer work can move to the participating centers.

| Responsibility | Initial design | Why |
| --- | --- | --- |
| Release identity | Publisher supplies an authenticated manifest with version, length, piece order and digests | Every peer needs the same definition of the approved file |
| Peer discovery | Regional tracker returns a bounded list of eligible contacts | Simplifies fleet membership, rollout control and network policy |
| Piece exchange | Each peer advertises verified inventory and pulls missing pieces | Useful upload capacity grows as the release spreads |
| Completion | Each center verifies the assembled file and reports the release version | The publisher can distinguish bytes transferred from usable installations |
| Repair | An origin or regional cache retains all pieces | A missing piece has an independent recovery path |

The tracker is a control-plane dependency. Existing peers with valid contact lists may keep exchanging data during its outage. New peers need a bootstrap route. A distributed hash table (DHT) can distribute contact lookup across nodes. It still needs initial contacts and maintenance under churn. In the [BitTorrent DHT design](https://www.bittorrent.org/beps/bep_0005.html), the lookup helps locate peers. It does not supply a proof that they currently hold every piece.

**Is a peer-to-peer design justified at all?** If every center already downloads cheaply from a nearby [CDN](../05-caching-fundamentals/cdn.md) and outbound connections are constrained, start with the CDN. If a hundred devices in one building need identical bytes, one local cache may be easier to operate. The peer design earns its complexity when independent upload paths are useful, demand overlaps and managed endpoints remain online long enough to contribute.

## 2. Derive the lower bound before simulating a swarm

Assume 100 recipients, an initially empty fleet, one origin, a 4 GiB file, a 200 Mbit/s origin uplink, 20 Mbit/s usable upload per recipient and 100 Mbit/s download per recipient. Use decimal network rates. Four GiB is about 34,360 megabits. Ignore protocol overhead, startup delays and shared bottlenecks for this first estimate.

| Constraint | Calculation | Ideal minimum |
| --- | --- | ---: |
| Origin alone sends all copies | 100 × 34,360 / 200 | 17,180 s, about 4 h 46 min |
| Origin injects every unique piece once | 34,360 / 200 | 172 s |
| Slowest recipient obtains a full copy | 34,360 / 100 | 344 s |
| Aggregate upload supplies 100 copies | 100 × 34,360 / (200 + 100 × 20) | 1,562 s, about 26 min |

The largest of the last three bounds limits the ideal peer-assisted rollout. A 30-minute deadline leaves roughly four minutes of theoretical headroom. At startup, empty peers have nothing useful to upload. Near completion, many peers want the same final pieces. Neither phase normally sustains peak aggregate throughput.

**What if only half the centers can upload?** Total capacity falls to 1,200 Mbit/s. The aggregate bound becomes about 2,863 seconds, almost 48 minutes. The 30-minute target is already impossible under those assumptions. For that deadline, the required average is about 1,909 Mbit/s. Even with the origin contributing 200 Mbit/s continuously, at least 86 peers must contribute the equivalent of 20 Mbit/s each on average. A shared WAN link can invalidate the arithmetic if the same bandwidth was counted at multiple sites.

## 3. Choose piece size, scheduling and verification

At 4 MiB each, the file has 1,024 pieces. A bitmap describing which pieces a peer holds takes 128 bytes before framing. A flat manifest of 32-byte SHA-256 digests takes 32 KiB for those digests. Smaller pieces let peers contribute sooner and reduce the cost of retrying damaged data. They increase inventory size, scheduling work and metadata. The [BitTorrent protocol specification](https://www.bittorrent.org/beps/bep_0003.html) illustrates piece-based distribution. The exercise uses its own simplified format.

A joining center obtains the approved manifest, finds contacts and requests pieces it lacks. Start with a quickly obtainable piece to become useful, then bias requests toward pieces with few observed holders. Randomize ties to avoid every newcomer asking the same node for the same piece. Near the end, a bounded duplicate request can avoid waiting for a stalled peer. Cancel redundant requests once a verified copy arrives and account for wasted bytes.

**Why verify each piece?** A corrupted piece copied onward can waste bandwidth across the fleet. Check the expected length and digest before advertising it. Verify file order and final release identity before activation. The trust anchor is the publisher-approved manifest. A digest provided solely by the same peer supplying the bytes cannot establish that the publisher approved them. Keep the previous release available for rollback.

## 4. Reproduce the last-piece failure

Run `python3 system-design/08-architectural-patterns/p2p_lab.py`. The [exercise](p2p_lab.py) creates eight small synthetic pieces and eight peers. In the first scenario peer 0 holds piece 0, peer 1 holds piece 1 and so on. The source disconnects and peer 0 leaves before any exchange. The remaining peers pull at most one piece per round, preferring the rarest observed piece.

| Initial copies per piece | Repair | Missing after departure | Complete peers | Peer transfers | Rounds |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | None | Piece 0 | 0 of 7 | 42 | 6 |
| 2 on distinct peers | None | None | 7 of 7 | 42 | 6 |
| 1 | Restore piece 0 to one survivor | Piece 0 before repair | 7 of 7 | 48 | 7 |

**Why do the first two rows both show 42 transfers?** With one initial copy, each survivor starts with one piece and can acquire only six more. Seven peers times six transfers gives 42, yet every file is incomplete. With two copies, each survivor starts with two and can acquire all six remaining pieces. The traffic graph is identical on that metric. The business outcome is completely different.

The repair scenario begins with seven surviving pieces and one extra copy injected from the repair source. The seven peers need 56 piece holdings in total. The remaining 48 arrive through peer exchange. The table excludes initial seeding and the repair transfer. Counting those too gives 50 successful transfers in the incomplete scenario, 58 with two initial copies and 57 with targeted repair. The intentionally damaged test payload is excluded from those counts.

The script rejects a damaged piece, verifies every accepted piece and compares the reassembled bytes with the original. It assumes complete visibility of peer inventories and unlimited sender capacity. It does not create network connections or measure realistic transfer time. The deterministic tie-breaker makes the experiment reproducible.

## 5. Decide when the origin may leave

For ordinary uncoded pieces, surviving any one peer departure without repair requires every piece to have at least two holders beforehand. With independent peer departures and no replacement during the interval, surviving any k departures requires at least k + 1 distinct holders per piece. This covers availability of the pieces. It does not establish that remaining peers can reach each other or finish before the deadline.

Two holders behind the same failed uplink provide little protection against site isolation. Track holder diversity by failure domain and the minimum reachable copy count across pieces. A high average can conceal a single fragile piece. Validate inventories with recent successful transfers. An old [gossip update](../07-distributed-systems-and-microservices/gossip.md) may describe a peer that has already departed.

A completed center may shut down immediately and take rare pieces with it. Use a managed seeding period, cap outbound traffic during operational hours and allocate regional repair capacity. Prefer local peers for ordinary transfers but periodically seek remote diversity. If a region is cut off, confirm that its reachable inventory covers every piece before allowing the central source to withdraw.

## 6. Make the rollout measurable

Record time to first verified piece, median and slowest completion, useful upload per site, duplicate bytes, repair traffic and the number of pieces with only one reachable holder. Track origin bytes saved separately from total network cost. Transferring fewer bytes from the publisher can still increase expensive cross-region traffic.

Rehearse an origin outage, simultaneous departure of one site, a corrupted piece and a late-joining center with no known peers. Compare the peer-assisted release with regional caches using the same deadline and network limits. For a training rollout, the decisive measure is how many centers can play the approved release before the shift.

**Decision.** Start with a managed tracker, regional repair copies and peer exchange for eligible centers. Keep the origin available until placement, connectivity and recovery measurements support withdrawal. If fewer than 86 equivalent uploaders are available in this scenario, change the distribution plan or start earlier.
