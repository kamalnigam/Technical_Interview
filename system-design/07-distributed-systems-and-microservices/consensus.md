# Consensus algorithms when two workers claim the same refund partition

[Handbook](../README.md) · [← Service discovery](discovery.md) · [Quorum exercise](consensus_lab.py) · [Distributed locking →](locking.md)

**Interviewer** — Five coordination servers manage the refund workers. A network fault separates A and B from C, D and E. A was the leader and still answers requests. C claims it can elect a replacement. Which side can move partition 17, and what keeps the original worker from issuing another refund?

> With a fixed five-voter majority configuration, C, D and E have enough members to elect an eligible leader and commit a transfer if they can communicate and persist the required records. A and B cannot commit a new transfer on their own. A may still believe it leads. I would require a committed ownership change and enforcement at the destination. A payment provider needs its own stable refund identity because a consensus decision cannot recall a request already sent.

## 1. Define the decision precisely

The coordination group stores a replicated sequence of commands. One command might read “move partition 17 from worker East at generation 7 to worker West at generation 8 if the current generation is 7.” Every replica applies committed commands in the same order using the same deterministic rules.

Two concurrent transfer requests can both enter the log. The first valid command changes the owner. The next command expecting generation 7 fails its precondition. Agreement on command order and a checked state transition together produce the business result. If the commands simply overwrite the owner, a delayed retry could undo a legitimate later transfer.

| Property | Interview test |
| --- | --- |
| Agreement | Can two correct replicas decide different values for the same log slot? |
| Validity | Does a decision correspond to a proposed command under the protocol’s rules? |
| Durability | After a restart, does the voter retain the history and promises required for safety? |
| Progress | Under what network and failure assumptions can a new command finish? |

Assume crash and recovery failures, delayed or duplicated messages, persistent voting state and no malicious voters. These majority calculations do not cover arbitrary Byzantine behavior. Under prolonged message delay a safe implementation may stop deciding. Eventual progress depends on sufficiently stable communication, an eligible leader and a reachable quorum. A [heartbeat timeout](README.md) can trigger an election without proving the previous leader died.

## 2. Explain what a majority buys

With five voters, a majority is three. Two groups of three must share at least one voter because 3 + 3 − 5 = 1. For example, A, B, C and C, D, E intersect at C. That member can carry evidence from one decision into the next. The protocol must specify what the next proposer does with that evidence.

| Voters | Majority | Unavailable voters tolerated while retaining a majority |
| ---: | ---: | ---: |
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |
| 7 | 4 | 3 |

Five voters placed three in one zone and one in each of two others lose their majority if the largest zone fails. A 2–2–1 placement can retain three after any single zone loss. That statement assumes the surviving zones can communicate and their storage remains healthy. A nonvoting replica improves neither count.

**What if A already replied before the partition?** Determine which acknowledgment the API returned. A local append alone can disappear after leadership changes. If a valid protocol committed the command, a later leader must preserve it even if the client never received the reply. Use a stable operation ID and a recorded result to resolve a retry. An unanswered call is an unknown outcome.

## 3. Work through one Paxos decision

For a single slot, a proposer chooses a unique increasing ballot. In the prepare phase, acceptors promise to reject lower ballots and report their highest accepted proposal for the slot. After a quorum replies, the proposer must carry forward the value associated with the highest accepted ballot it learned. If nobody reports an acceptance, it may propose its own value. In the accept phase, a quorum accepting the same proposal chooses the value. See Leslie Lamport’s [Paxos Made Simple](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf).

Assume ballot 1 chose East on A, B and C. Ballot 2 prepares on C, D and E. Only C reports East. D and E know nothing. The second proposer must still propose East for that slot. The absence of information from two voters cannot erase C’s evidence. A later business transfer to West belongs in a new slot.

**Why carry a value that only one voter reports?** The new proposer cannot tell whether that voter was the lone acceptor or the surviving witness of a prior majority. Preserving the highest accepted proposal avoids deciding differently in the second case. Persistent promises also prevent an earlier proposer from assembling a conflicting lower-ballot majority after the new prepare succeeds.

Run `python3 system-design/07-distributed-systems-and-microservices/consensus_lab.py`. The [exercise](consensus_lab.py) enumerates ordered pairs of voter sets. Five voters have ten possible triples and ten possible pairs. The first ballot succeeds on exactly its selected set. The second prepares and accepts on its selected set, preferring West when permitted.

| Rule under test | Conflicting choices across 100 ordered combinations | Explanation |
| --- | ---: | --- |
| Three votes, preserve earlier accepted value | 0 | Every second quorum encounters evidence and respects it |
| Two votes, preserve earlier accepted value | 30 | Each first pair leaves three disjoint second pairs |
| Three votes, ignore all earlier evidence | 100 | The second proposer always substitutes its own value |

These counts describe a deliberately restricted two-ballot model. They are neither production failure probabilities nor a proof for arbitrary executions. The lab omits concurrent prepares, durable storage failures, message reordering and recovery. The unsafe controls isolate why both intersection and protocol behavior matter.

## 4. Trace the same incident in Raft

Raft organizes a replicated log around leaders and numbered terms. A term identifies a leadership period. A log index identifies a command position. A refund ownership generation identifies an application-level assignment. A new leader need not transfer every refund partition.

1. **Before the split.** All five voters have committed index 80. A, leader in term 9, appends an ownership proposal at index 81 and replicates it only to B. Two copies cannot establish commitment. The application must not act on that proposal.
2. **Election.** C, D and E communicate. An eligible candidate can collect three votes in term 10. Voters persist their term and vote, grant at most one vote per term and compare candidate logs by last term, then last index. A minority can retain a longer uncommitted suffix.
3. **Commit.** The new leader replicates a term-10 entry at index 81 to the majority and advances its commit index. The state machine applies it after earlier entries. A client response that promises the resulting owner must wait for the operation’s outcome.
4. **Repair.** When A learns the higher term it steps down. The leader reconciles the conflicting suffix using the preceding log index and term. The old uncommitted proposal can be replaced. A committed command must survive leadership changes.

**Can a new leader commit an older-term entry just because it sees three copies?** Raft restricts direct commitment by replica counting to entries from the leader’s current term. Committing a current-term entry also commits the preceding prefix. A new leader may append a no-op to establish that boundary. The [Raft paper](https://raft.github.io/raft.pdf), especially sections 5.4 and 8, explains the safety argument and client interactions.

## 5. Challenge the read path

A still answers “East owns partition 17” after C has committed West. The old value may be useful for a historical display but cannot authorize a current write. A leader serving a linearizable read must establish that it still has authority and that the state machine has applied the required committed prefix. A quorum-confirmed read barrier is one approach, after establishing a current-term commitment. Lease-based shortcuts depend on timing assumptions that must be explicitly defended.

Even a linearizable ownership read leaves a gap before a separate database write. The worker could pause immediately after the read. Couple the owner check to the protected mutation or have the destination enforce a monotonically increasing generation. When coordination and data live in separate systems, design the transfer so the destination rejects the old generation before the new worker begins. Rehearse the transition using the [guarded-write lab](heartbeat_lab.py).

## 6. Change membership without creating two authorities

The old configuration is A, B, C, D, E. The proposed replacement is C, D, E, F, G. Three servers overlap, yet A, B, C form an old majority while E, F, G form a disjoint new majority. Locally replacing configuration files at different times could allow each side to act independently.

Under Raft joint consensus, the transition requires majorities of both configurations while the joint rules apply. Neither of those disjoint sets qualifies. C, D, E can satisfy both. The lab checks these sets. Use the implementation’s supported reconfiguration procedure, verify new replicas have caught up and monitor availability throughout the change. The set arithmetic alone does not implement the transition.

## 7. Price the coordination path

Suppose a five-voter leader persists locally in 3 ms. Durable follower responses arrive 4, 8, 35 and 50 ms after the same starting point. With parallel work, the leader plus the fastest two followers satisfy the majority around 8 ms. If the two fast followers disappear, the remaining majority needs about 50 ms. Add client transport, queueing and state-machine application to estimate user latency. Benchmark under correlated zone slowdown and disk stalls.

**Architecture decision.** Use the consensus group for assignment changes and durable generations. Keep routine refund processing on the authoritative data path with a checked generation and stable effect identity. If the group loses its majority, suspend new transfers. Define separately whether current workers may continue under their existing authority. A cached [service discovery](discovery.md) address can help locate a worker but cannot grant ownership.
