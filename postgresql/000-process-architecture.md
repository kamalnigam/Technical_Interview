# Concept 1 — PostgreSQL Process and Shared-Memory Architecture

## The architectural answer

PostgreSQL is primarily a process-based database server. A client connection is normally served by a dedicated backend process, while a set of background processes coordinate shared responsibilities such as WAL writing, checkpointing, vacuuming and replication. These processes use private memory for session and execution state, and shared memory for database-wide coordination and cached pages.

The important consequence is that PostgreSQL does not scale connections like a lightweight thread pool. Each active backend has operating-system and private-memory cost. At scale, connection management, transaction duration and workload concurrency become architectural concerns rather than merely deployment settings.

## The process model

A simplified request path is:

~~~text
Client
  |
  | PostgreSQL wire protocol
  v
Connection supervisor
  |
  | authenticate, establish session
  v
Backend process
  |
  +--> parser and analyzer
  +--> rewrite system
  +--> planner / optimizer
  +--> executor
          |
          +--> shared buffer manager
          +--> WAL subsystem
          +--> lock manager
          +--> storage manager
~~~

The connection supervisor accepts a connection and starts or assigns a backend process. The backend owns the session: prepared statements, temporary objects, session parameters, transaction state and private memory. It executes SQL on behalf of that client and communicates with other processes through shared memory, lightweight synchronization and operating-system facilities.

Background processes have different responsibilities:

| Process or subsystem | Responsibility |
|---|---|
| Client backend | Parse, plan, execute and return results for one session |
| WAL writer | Flush WAL buffers opportunistically |
| Checkpointer | Drive checkpoint-related data-page writeback |
| Background writer | Smooth dirty-buffer writeback |
| Autovacuum launcher/workers | Detect and clean eligible relations |
| WAL sender/receiver | Stream WAL between primary and standby |
| Archiver | Copy completed WAL segments to archive storage |
| Startup process | Replay WAL during recovery or standby operation |

Exact process names and implementation details vary by PostgreSQL version, but the separation of duties is the stable design idea.

## Private memory versus shared memory

Each backend has private memory that other backends cannot directly use. Typical private allocations include:

- executor state and expression evaluation state;
- sort and hash memory controlled partly by work_mem;
- temporary tables and temporary buffers;
- catalog and metadata caches;
- protocol and session state;
- memory contexts used to manage object lifetimes safely.

PostgreSQL also allocates shared memory visible to cooperating server processes. Important shared areas include:

- shared_buffers, which cache relation pages;
- WAL buffers, which stage WAL records;
- lock tables and predicate-lock state;
- the process array and transaction visibility coordination;
- shared statistics and synchronization structures;
- SLRU areas used by transaction and multixact metadata.

A useful distinction is:

~~~text
Shared memory answers:
  "What must all server processes coordinate through?"

Private memory answers:
  "What does this backend need while executing this session?"
~~~

This distinction explains why increasing shared_buffers does not solve every memory problem. A workload can fit comfortably in the shared page cache and still exhaust memory through many concurrent sorts, hashes, parallel workers, temporary objects and backend processes.

## One query across the subsystems

Consider:

~~~sql
SELECT customer_id, sum(amount)
FROM orders
WHERE created_at >= DATE '2026-01-01'
GROUP BY customer_id;
~~~

The backend handling the session performs the visible work, but it relies on shared infrastructure:

1. The parser and analyzer turn protocol text into a validated internal representation.
2. The planner estimates costs and selects scans, joins and aggregation strategies.
3. The executor requests heap and index pages from the buffer manager.
4. The buffer manager locates pages in shared_buffers or reads them through the operating-system I/O path.
5. The executor uses private memory for hash tables or sort state.
6. Shared catalog and transaction state determine metadata and tuple visibility.
7. Other processes may be writing dirty pages or WAL concurrently.

The query is therefore not a single isolated function call. It is a coordinated execution across per-session state, shared memory, the kernel and durable storage.

## Coordination mechanisms

PostgreSQL uses several different coordination mechanisms because they solve different problems:

| Mechanism | Main purpose |
|---|---|
| Heavyweight locks | SQL-visible locks on relations, transactions and other lockable objects |
| Row-level locks | Coordinate conflicting row operations |
| LWLocks | Protect shared internal structures such as buffer and WAL state |
| Spinlocks | Very short critical sections |
| Pins and content locks | Keep a shared buffer in use and protect page contents |
| Latches | Wake a process when an event requires attention |
| Predicate locks | Support SERIALIZABLE isolation and SSI dependency tracking |

Do not collapse these into one generic notion of “a lock.” A query can be waiting on a heavyweight relation lock, a row lock, an LWLock, I/O or a client that is not reading results. Each wait has a different operational response.

## Why PostgreSQL chose a process model

The process model provides meaningful isolation boundaries:

- a backend crash is less likely to corrupt another backend's private execution state;
- operating-system tools expose CPU, memory and I/O at process granularity;
- background work can proceed independently of any one client session;
- shared state is explicit and synchronized rather than hidden inside a large thread runtime.

The cost is heavier connection setup and larger per-connection memory overhead than a highly lightweight thread model. PostgreSQL therefore expects connection pooling and controlled concurrency in serious deployments.

This is the architectural point: PostgreSQL's maximum connection count is not the same as its sustainable workload concurrency. A server may accept thousands of mostly idle sessions but only sustain a much smaller number of CPU-, memory- or I/O-intensive active queries.

## Connection scaling and pooling

A connection pooler changes the relationship between application concurrency and database concurrency:

~~~text
Many application requests
          |
          v
Application or external pooler
          |
          v
Bounded PostgreSQL backend sessions
          |
          v
CPU, memory and I/O budget
~~~

Pooling helps with connection startup cost and limits active database work, but it does not make transactions cheaper. A transaction that remains open while waiting on an HTTP call still holds transaction state and may prevent cleanup or retain an old snapshot.

Architectural controls should include:

- a bounded pool sized against CPU, memory and storage throughput;
- separate pools or roles for interactive traffic, jobs and reporting where appropriate;
- statement, lock and idle-in-transaction timeouts;
- back-pressure at the application boundary;
- observability for pool wait time as well as database execution time.

## Memory budgeting example

Suppose a host has 64 GiB of RAM and 200 active sessions. A setting of work_mem = 32 MiB does not imply a 6.4 GiB hard ceiling. A single query can use work_mem for multiple sort or hash nodes, and parallel workers can create additional consumers. The backend itself, shared memory, extensions, the operating system and filesystem cache also need headroom.

The correct model is a concurrency envelope:

~~~text
Total memory
  = shared memory
  + backend private memory
  + per-operation work_mem consumers
  + parallel workers
  + temporary objects
  + operating-system and filesystem headroom
~~~

Capacity planning must use the peak number of simultaneously active operations, not just max_connections and not just the average query count.

## Observability

The process architecture is visible through PostgreSQL statistics:

~~~sql
SELECT pid, backend_type, usename, state,
       wait_event_type, wait_event,
       now() - query_start AS query_age,
       query
FROM pg_stat_activity
ORDER BY query_start NULLS LAST;
~~~

Useful questions include:

- Is the session active, idle, or idle in transaction?
- Is it waiting for a lock, I/O, a client, or an internal synchronization primitive?
- Are many sessions executing the same expensive plan concurrently?
- Is the connection pool queue hiding the real database concurrency?
- Are background processes keeping up with WAL, checkpoints and vacuum?

At the host level, correlate these views with process CPU, RSS, I/O wait, file-descriptor usage, cgroup limits and storage latency. A database-only view is insufficient when the architecture crosses the PostgreSQL/kernel boundary.

## Failure and recovery implications

A backend process can fail while the cluster remains available, but shared-memory and on-disk state must still be protected. WAL, transaction status and crash recovery provide the durable coordination mechanism. Background processes are restarted or resumed according to their roles, and recovery reconstructs pages from WAL when necessary.

This separation also clarifies incident analysis:

- a backend crash is primarily a session/process failure;
- a postmaster or cluster failure is a service-availability event;
- a storage failure is a durability and recovery event;
- a runaway connection population is a resource-governance failure.

Different failure classes require different controls and runbooks.

## Architect decisions

For a production architecture, I would make these decisions explicit:

- Treat database connections as a scarce execution resource, not as a free cache of application objects.
- Size pool limits from measured CPU, memory, I/O and latency behavior.
- Keep transactions short and never hold them across remote calls unless the design explicitly accepts the consequences.
- Budget work_mem for concurrent operators and parallel workers, not per server in isolation.
- Separate latency-sensitive traffic from batch and analytical traffic when workload interference threatens SLOs.
- Monitor wait-event classes and pool queue time, not only query duration.
- Test failure behavior with connection storms, backend termination, storage latency and replica lag.
- Document which settings are cluster-wide, session-scoped, transaction-scoped or per-operation.

## Follow-up questions

| Question | Answer |
|---|---|
| Is PostgreSQL one process? | No. It is a cooperating process architecture with client backends and background processes. |
| Is one backend shared by all clients? | Normally no; each client session is served by its own backend process. |
| Is shared_buffers all of PostgreSQL's memory? | No. Backends, extensions, temporary objects and the OS also consume memory. |
| Does max_connections define safe concurrency? | No. It defines an upper connection limit, not sustainable active-query capacity. |
| Does a connection pool remove database contention? | No. It can bound and shape contention; it cannot remove expensive work. |
| Are all waits locks? | No. A session can wait on locks, I/O, latches, clients or internal synchronization. |
| Why can idle-in-transaction be harmful? | It can retain snapshots and transactional resources while doing no useful work. |

**Architect takeaway:** PostgreSQL performance is an emergent property of cooperating processes, shared memory, private memory, kernel caching, synchronization and durable storage. Connection count, memory settings and query concurrency must be designed as one system.

References: [PostgreSQL architectural overview](https://www.postgresql.org/docs/current/tutorial-arch.html), [server processes](https://www.postgresql.org/docs/current/tutorial-arch.html), [resource consumption](https://www.postgresql.org/docs/current/runtime-config-resource.html), [monitoring statistics](https://www.postgresql.org/docs/current/monitoring-stats.html). Examples are illustrative and have not been executed against a live instance.
