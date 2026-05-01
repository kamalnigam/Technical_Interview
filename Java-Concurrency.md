# 100 Java Concurrency & Threading Interview Questions & Answers

> Covers: Threads, Synchronization, volatile, ExecutorService, BlockingQueue,
> Atomic Variables, Synchronizers, Deadlock, CompletableFuture, and more.
> Each answer is interview-ready with code snippets, edge cases, and gotchas.

---

## SECTION 1: Thread Basics (Q1–Q10)

---

### Q1. What is the difference between a Process and a Thread?

**Answer:**

| Aspect | Process | Thread |
|--------|---------|--------|
| Memory | Own memory space | Shares memory with other threads in the same process |
| Creation cost | Heavy (expensive) | Lightweight (cheap) |
| Communication | IPC (pipes, sockets) | Shared memory (direct) |
| Crash impact | Isolated | One thread crash can bring down the whole process |

A **process** is an independent program in execution. A **thread** is the smallest unit of execution within a process. Java's `Thread` maps to OS-level threads (platform threads).

---

### Q2. What are the ways to create a thread in Java?

**Answer:**

**Way 1 – Extend `Thread`:**
```java
class MyThread extends Thread {
    @Override
    public void run() {
        System.out.println("Thread running: " + Thread.currentThread().getName());
    }
}
new MyThread().start();
```

**Way 2 – Implement `Runnable`:**
```java
Runnable task = () -> System.out.println("Runnable running");
new Thread(task).start();
```

**Way 3 – Implement `Callable` (returns a value):**
```java
Callable<Integer> task = () -> 42;
FutureTask<Integer> future = new FutureTask<>(task);
new Thread(future).start();
System.out.println(future.get()); // 42
```

**Way 4 – `ExecutorService` (preferred in production):**
```java
ExecutorService exec = Executors.newFixedThreadPool(2);
exec.submit(() -> System.out.println("Submitted task"));
exec.shutdown();
```

> **Best Practice:** Prefer `Runnable` + `ExecutorService` over extending `Thread`. It separates task logic from thread management.

---

### Q3. What is the difference between `start()` and `run()`?

**Answer:**

| Method | Effect |
|--------|--------|
| `start()` | Creates a new OS thread, then calls `run()` on it |
| `run()` | Executes in the **calling thread** — no new thread is created |

```java
Thread t = new Thread(() -> System.out.println(Thread.currentThread().getName()));
t.run();    // prints "main"  — runs in main thread
t.start();  // prints "Thread-0" — runs in new thread
```

> **Edge Case:** Calling `start()` twice on the same thread throws `IllegalThreadStateException`.

---

### Q4. What are the different states in the Thread lifecycle?

**Answer:**

```
NEW → RUNNABLE → (BLOCKED / WAITING / TIMED_WAITING) → TERMINATED
```

| State | When |
|-------|------|
| `NEW` | Thread created but `start()` not called |
| `RUNNABLE` | Eligible to run (may or may not be on CPU) |
| `BLOCKED` | Waiting to acquire a monitor lock |
| `WAITING` | Waiting indefinitely (`wait()`, `join()` with no timeout) |
| `TIMED_WAITING` | Waiting with timeout (`sleep(n)`, `wait(n)`, `join(n)`) |
| `TERMINATED` | `run()` completed or exception thrown |

```java
Thread t = new Thread(() -> {});
System.out.println(t.getState()); // NEW
t.start();
System.out.println(t.getState()); // RUNNABLE or TERMINATED
```

---

### Q5. What is a Daemon Thread? How is it different from a User Thread?

**Answer:**

| Aspect | User Thread | Daemon Thread |
|--------|-------------|---------------|
| JVM exit | JVM waits for all user threads to finish | JVM does NOT wait; kills daemon threads when all user threads finish |
| Example | `main` thread | Garbage collector, `Timer` tasks |
| Set via | default | `t.setDaemon(true)` (must be called BEFORE `start()`) |

```java
Thread daemon = new Thread(() -> {
    while (true) {
        System.out.println("Daemon running...");
        try { Thread.sleep(500); } catch (InterruptedException e) { break; }
    }
});
daemon.setDaemon(true);
daemon.start();
// JVM exits after main() finishes, killing the daemon thread
```

> **Edge Case:** Calling `setDaemon(true)` after `start()` throws `IllegalThreadStateException`.

---

### Q6. What does `Thread.join()` do?

**Answer:**

`join()` makes the calling thread **wait** until the target thread terminates.

```java
Thread t = new Thread(() -> {
    try { Thread.sleep(1000); } catch (InterruptedException e) {}
    System.out.println("Worker done");
});
t.start();
t.join();  // main thread waits here until t finishes
System.out.println("Main continues after worker");
```

**Variants:**
- `t.join()` — wait indefinitely
- `t.join(timeout)` — wait at most `timeout` milliseconds

> **Edge Case:** If the thread hasn't started yet, `join()` returns immediately.

---

### Q7. What is `Thread.sleep()` and what are its edge cases?

**Answer:**

`Thread.sleep(ms)` pauses the current thread for at least `ms` milliseconds. The thread does NOT release any monitors it holds.

```java
try {
    Thread.sleep(1000); // sleep 1 second
} catch (InterruptedException e) {
    Thread.currentThread().interrupt(); // ALWAYS restore interrupt flag!
}
```

**Edge Cases:**
- Accuracy is not guaranteed — OS scheduler may wake the thread later.
- `sleep(0)` hints the scheduler to yield CPU but is not reliable.
- Does **not** release `synchronized` locks (unlike `wait()`).
- Must handle `InterruptedException`.

---

### Q8. What is Thread Priority and does it guarantee execution order?

**Answer:**

Java threads have priorities from `Thread.MIN_PRIORITY (1)` to `Thread.MAX_PRIORITY (10)`, default is `Thread.NORM_PRIORITY (5)`.

```java
Thread t = new Thread(() -> System.out.println("High priority"));
t.setPriority(Thread.MAX_PRIORITY);
t.start();
```

> **No, priority does NOT guarantee execution order.** Thread scheduling is OS-dependent (especially on Linux with CFS scheduler). Priority is a *hint*, not a command. Never write correctness-critical code that relies on thread priority.

---

### Q9. What is the difference between `sleep()` and `wait()`?

**Answer:**

| Aspect | `Thread.sleep()` | `Object.wait()` |
|--------|-----------------|-----------------|
| Class | `Thread` (static) | `Object` (instance) |
| Lock released? | **No** | **Yes** |
| Called from | Anywhere | Inside `synchronized` block only |
| Woken up by | Time expiry or interrupt | `notify()` / `notifyAll()` / interrupt |
| Purpose | Pause for time | Inter-thread communication |

```java
// wait() releases the lock, allowing other threads to enter synchronized block
synchronized (lock) {
    while (!condition) {
        lock.wait(); // releases lock and waits
    }
}
```

---

### Q10. What is `Thread.yield()` and when should you use it?

**Answer:**

`Thread.yield()` is a hint to the scheduler that the current thread is willing to yield its CPU. The scheduler may or may not honor it.

```java
Thread.yield(); // hint: I'm willing to give up CPU
```

**When to use:**
- In CPU-intensive loops where you want to give other threads a chance.
- In test code to trigger race conditions for debugging.

> **Important:** `yield()` is platform-dependent and almost never needed in production code. Prefer `wait()`/`notify()` or `ExecutorService` for proper thread coordination.

---

## SECTION 2: Synchronization & Locks (Q11–Q20)

---

### Q11. What is the `synchronized` keyword and how does it work?

**Answer:**

`synchronized` ensures that only one thread can execute a block/method at a time by acquiring an **intrinsic lock (monitor)** on an object.

```java
// Synchronized method — lock is on 'this'
public synchronized void increment() {
    count++;
}

// Synchronized block — explicit lock object (preferred; more granular)
private final Object lock = new Object();
public void increment() {
    synchronized (lock) {
        count++;
    }
}
```

**How it works:**
1. Thread enters → acquires the monitor lock.
2. Other threads trying to enter → blocked in `BLOCKED` state.
3. Thread exits → releases the lock → one blocked thread wakes up.

---

### Q12. What is a ReentrantLock and how is it different from synchronized?

**Answer:**

`ReentrantLock` (in `java.util.concurrent.locks`) is an explicit lock with more features:

| Feature | `synchronized` | `ReentrantLock` |
|---------|---------------|-----------------|
| Fairness | No | Yes (`new ReentrantLock(true)`) |
| Try locking | No | `tryLock()`, `tryLock(timeout)` |
| Interruptible | No | `lockInterruptibly()` |
| Condition variables | Single (`wait/notify`) | Multiple (`newCondition()`) |
| Must unlock manually | No (automatic) | **Yes** (must call `unlock()` in finally) |

```java
ReentrantLock lock = new ReentrantLock();
lock.lock();
try {
    // critical section
} finally {
    lock.unlock(); // ALWAYS unlock in finally to prevent deadlock
}
```

---

### Q13. What is a ReentrantReadWriteLock?

**Answer:**

Allows **multiple concurrent readers** but **exclusive writers**. Ideal when reads are far more frequent than writes.

```java
ReadWriteLock rwLock = new ReentrantReadWriteLock();
Lock readLock  = rwLock.readLock();
Lock writeLock = rwLock.writeLock();

// Multiple threads can hold readLock simultaneously
readLock.lock();
try { /* read shared data */ }
finally { readLock.unlock(); }

// Only one thread can hold writeLock; blocks all readers/writers
writeLock.lock();
try { /* modify shared data */ }
finally { writeLock.unlock(); }
```

> **Edge Case:** If a writer is waiting, new reader lock requests may be queued (write-starvation protection in fair mode).

---

### Q14. What is Lock Fairness?

**Answer:**

A **fair lock** grants access to the longest-waiting thread first (FIFO order). An **unfair lock** (default) allows barging — a newly arriving thread may acquire the lock before waiting threads.

```java
// Unfair (default, higher throughput)
ReentrantLock unfair = new ReentrantLock(false);

// Fair (lower throughput, prevents starvation)
ReentrantLock fair = new ReentrantLock(true);
```

> **Trade-off:** Fair locks prevent starvation but have lower throughput (due to overhead of maintaining a queue). Only use fair locks if starvation is actually observed.

---

### Q15. What is a `tryLock()` and when would you use it?

**Answer:**

`tryLock()` attempts to acquire the lock **without blocking**. Returns `true` if successful, `false` otherwise. Prevents deadlock in complex lock scenarios.

```java
ReentrantLock lock1 = new ReentrantLock();
ReentrantLock lock2 = new ReentrantLock();

boolean got1 = lock1.tryLock();
boolean got2 = lock2.tryLock();

if (got1 && got2) {
    try {
        // do work
    } finally {
        lock2.unlock();
        lock1.unlock();
    }
} else {
    // Release whatever we have and retry later — breaks deadlock cycle
    if (got1) lock1.unlock();
    if (got2) lock2.unlock();
}
```

**With timeout:**
```java
if (lock.tryLock(500, TimeUnit.MILLISECONDS)) {
    try { /* ... */ }
    finally { lock.unlock(); }
}
```

---

### Q16. What is intrinsic locking (monitor lock)?

**Answer:**

Every Java object has an **intrinsic lock** (monitor). When a thread enters a `synchronized` block/method, it acquires this lock. The lock is released when the thread exits the block or throws an exception.

```java
Object obj = new Object();
synchronized (obj) {        // acquires obj's intrinsic lock
    // critical section
}                           // releases obj's intrinsic lock
```

> **Key property:** Intrinsic locks are **reentrant** — a thread can re-acquire a lock it already holds (prevents self-deadlock).

```java
synchronized void outer() {
    inner(); // OK — same thread re-acquires the same lock
}
synchronized void inner() { /* ... */ }
```

---

### Q17. What is a StampedLock (Java 8+)?

**Answer:**

`StampedLock` is an advanced lock with three modes: **write**, **read**, and **optimistic read**. It does NOT support reentrancy.

```java
StampedLock sl = new StampedLock();

// Optimistic read (no lock acquired — fastest)
long stamp = sl.tryOptimisticRead();
int x = this.x; // read
int y = this.y;
if (!sl.validate(stamp)) {
    // A write happened — fall back to real read lock
    stamp = sl.readLock();
    try { x = this.x; y = this.y; }
    finally { sl.unlockRead(stamp); }
}

// Write lock
long wStamp = sl.writeLock();
try { this.x = newX; this.y = newY; }
finally { sl.unlockWrite(wStamp); }
```

> **Best for:** High-contention read-heavy scenarios where optimistic reads avoid locking in the common case.

---

### Q18. What is the double-checked locking pattern and why is `volatile` required?

**Answer:**

Used for lazy initialization of singletons in a thread-safe way:

```java
public class Singleton {
    // volatile is REQUIRED to prevent instruction reordering
    private static volatile Singleton instance;

    private Singleton() {}

    public static Singleton getInstance() {
        if (instance == null) {              // First check (no lock)
            synchronized (Singleton.class) {
                if (instance == null) {      // Second check (with lock)
                    instance = new Singleton();
                }
            }
        }
        return instance;
    }
}
```

Without `volatile`, the JVM/CPU can reorder `instance = new Singleton()` into:
1. Allocate memory
2. Assign reference to `instance` ← another thread sees non-null but uninitialized object!
3. Call constructor

`volatile` prevents this reordering via a **memory barrier**.

---

### Q19. What is object-level vs class-level locking?

**Answer:**

**Object-level lock** (`this`) — each instance has its own lock:
```java
public synchronized void method() { }          // lock on 'this'
synchronized (this) { }                        // same
```

**Class-level lock** (`ClassName.class`) — shared across all instances:
```java
public static synchronized void method() { }   // lock on Singleton.class
synchronized (MyClass.class) { }               // same
```

> **Important:** A thread holding an object-level lock does NOT prevent other threads from entering static synchronized methods (different lock objects).

---

### Q20. What is lock striping and where is it used?

**Answer:**

**Lock striping** divides data into segments, each protected by its own lock. This reduces contention compared to a single global lock.

```
[Segment 0] → lock0
[Segment 1] → lock1
[Segment 2] → lock2
...
[Segment N] → lockN
```

`ConcurrentHashMap` (pre-Java 8) used 16 segments, each with its own `ReentrantLock`. Java 8+ uses CAS + node-level locking for even finer granularity.

---

## SECTION 3: volatile & Java Memory Model (Q21–Q30)

---

### Q21. What does the `volatile` keyword guarantee?

**Answer:**

`volatile` provides two guarantees:

1. **Visibility:** Changes to a `volatile` variable are immediately visible to all threads (not cached in CPU registers or local caches).
2. **Ordering:** Prevents instruction reordering around `volatile` reads/writes (memory barrier).

```java
class SharedFlag {
    private volatile boolean running = true;

    public void stop() {
        running = false; // visible to all threads immediately
    }

    public void run() {
        while (running) { // reads fresh value every iteration
            // do work
        }
    }
}
```

> **Does NOT guarantee atomicity of compound operations!**
> `volatile int count; count++;` is still NOT atomic (it's read-modify-write).

---

### Q22. What is the Java Memory Model (JMM)?

**Answer:**

The **JMM** defines rules about how threads interact through memory. Key concepts:

- **Main memory:** Shared storage for all variables.
- **Working memory (CPU cache/registers):** Thread-local cache of variables.
- Without synchronization, a thread may see stale values from its working memory.

**Happens-before relationship:** A guarantee that memory writes by action A are visible to action B.

Happens-before rules:
1. Program order within a thread.
2. Monitor unlock → subsequent lock on the same monitor.
3. `volatile` write → subsequent `volatile` read of the same variable.
4. `Thread.start()` → actions in the started thread.
5. All actions in a thread → `Thread.join()` returns.

---

### Q23. What is visibility and why is it a problem in multi-threading?

**Answer:**

In a multi-core system, each CPU core has its own L1/L2 cache. A thread running on Core 1 may cache a variable in its register. A write from Core 2 may not be visible to Core 1 until a cache flush occurs.

```java
// WITHOUT volatile — may loop forever on some JVMs/hardware
private boolean stop = false;

// Thread 1
while (!stop) { }    // might read cached 'stop = false' forever

// Thread 2
stop = true;         // write may only be in Thread 2's cache
```

Fix: declare `private volatile boolean stop = false;`

---

### Q24. What is the difference between `volatile` and `synchronized`?

**Answer:**

| Aspect | `volatile` | `synchronized` |
|--------|-----------|---------------|
| Atomicity | No (only for single reads/writes) | Yes |
| Visibility | Yes | Yes |
| Mutual exclusion | No | Yes |
| Performance | Lightweight | Heavier (lock acquire/release) |
| Use case | Flags, single state variables | Compound operations, critical sections |

**Use `volatile` when:** A single variable is written by one thread and read by others.
**Use `synchronized` when:** Multiple variables must be updated atomically, or compound operations (check-then-act) are needed.

---

### Q25. Can `volatile` replace `synchronized`?

**Answer:**

No. `volatile` only ensures visibility and prevents reordering. It does NOT provide mutual exclusion.

```java
volatile int counter = 0;

// Thread-1 and Thread-2 both execute:
counter++;  // Read-Modify-Write — NOT atomic even with volatile!
// Race condition: both threads may read 0, both increment to 1, final result = 1 (not 2)
```

Use `AtomicInteger` for thread-safe counter operations.

---

### Q26. What is instruction reordering and how does `volatile` prevent it?

**Answer:**

Modern CPUs and JIT compilers reorder instructions for performance optimization, as long as single-threaded behavior is preserved. But this can break multi-threaded correctness.

```java
// Without volatile, JVM may reorder these:
instance = new Singleton();
// Could become:
// 1. Allocate memory
// 2. Store reference in 'instance' (another thread sees non-null!)
// 3. Initialize fields via constructor
```

`volatile` inserts a **memory barrier** (fence):
- **Write barrier** before a volatile write: all preceding writes are flushed to main memory.
- **Read barrier** after a volatile read: all subsequent reads see fresh values.

---

### Q27. What is a happens-before relationship? Give examples.

**Answer:**

A **happens-before** relationship is a guarantee: if action A happens-before action B, then all memory writes of A are visible to B.

```java
// Example 1: volatile write → read
volatile int x = 0;
// Thread 1:
x = 42;             // volatile write
// Thread 2:
int val = x;        // volatile read — guaranteed to see 42

// Example 2: synchronized unlock → lock
synchronized (lock) { x = 42; }   // Thread 1 unlocks
synchronized (lock) { val = x; }  // Thread 2 locks — sees 42

// Example 3: Thread.start()
x = 10;
thread.start();
// Thread sees x = 10 (start() establishes happens-before)
```

---

### Q28. What is false sharing and how can you avoid it?

**Answer:**

**False sharing** occurs when two threads write to different variables that reside on the **same CPU cache line** (typically 64 bytes). Updating one invalidates the entire cache line for the other core, causing excessive cache traffic.

```java
// Prone to false sharing — x and y likely on same cache line
class Counter {
    volatile long x = 0;
    volatile long y = 0;
}

// Fix: pad with dummy fields to push x and y to different cache lines
class PaddedCounter {
    volatile long x = 0;
    long p1, p2, p3, p4, p5, p6, p7; // padding
    volatile long y = 0;
}
```

Java 8+ fix: Use `@Contended` annotation (requires JVM flag `-XX:-RestrictContended`):
```java
@jdk.internal.vm.annotation.Contended
volatile long x;
```

---

### Q29. What is a memory barrier (fence)?

**Answer:**

A **memory barrier** is a CPU instruction that enforces ordering of memory operations:
- **Store barrier (write fence):** All writes before the barrier are committed to main memory before any write after the barrier.
- **Load barrier (read fence):** All reads after the barrier see values from main memory, not stale caches.
- **Full barrier:** Both store + load ordering.

`volatile` writes emit a **store barrier**; volatile reads emit a **load barrier**.
`synchronized` uses full barriers at lock acquisition and release.

---

### Q30. When would you choose `volatile long` over `AtomicLong`?

**Answer:**

| Scenario | Choice |
|----------|--------|
| One writer, many readers (simple flag/state) | `volatile long` |
| Multiple writers, or compound operations | `AtomicLong` |
| Atomic increment/decrement/CAS | `AtomicLong` |
| High write contention | `LongAdder` (even better than `AtomicLong`) |

```java
// volatile — simple visibility, no atomicity
volatile long timestamp = System.currentTimeMillis();

// AtomicLong — atomic increment
AtomicLong counter = new AtomicLong(0);
counter.incrementAndGet(); // thread-safe
```

---

## SECTION 4: Thread Communication (Q31–Q40)

---

### Q31. What is `wait()` and `notify()` and how do they work?

**Answer:**

`wait()` and `notify()` are **inter-thread communication** mechanisms defined in `Object`.

- `wait()` — releases the monitor lock and puts the thread in `WAITING` state.
- `notify()` — wakes up one waiting thread (chosen arbitrarily).
- `notifyAll()` — wakes up all waiting threads.

**MUST be called inside a `synchronized` block.**

```java
// Producer
synchronized (lock) {
    data = produce();
    lock.notifyAll(); // tell consumers data is ready
}

// Consumer
synchronized (lock) {
    while (data == null) {    // ALWAYS use while, not if!
        lock.wait();          // releases lock and waits
    }
    consume(data);
}
```

---

### Q32. Why must `wait()` always be called inside a `while` loop, not an `if`?

**Answer:**

**Spurious wakeups** — a thread can wake from `wait()` without being notified, due to OS-level signals. Using `while` re-checks the condition after every wakeup.

```java
// WRONG — vulnerable to spurious wakeups
synchronized (lock) {
    if (!conditionMet) {
        lock.wait();       // may return without notify!
    }
    process(); // might execute when condition is still false
}

// CORRECT — always use while
synchronized (lock) {
    while (!conditionMet) {
        lock.wait();       // re-checks condition after each wakeup
    }
    process(); // safe
}
```

---

### Q33. What is `notify()` vs `notifyAll()`? When to use which?

**Answer:**

| Method | Effect |
|--------|--------|
| `notify()` | Wakes **one** arbitrary waiting thread |
| `notifyAll()` | Wakes **all** waiting threads |

**Use `notify()` when:**
- All waiting threads are equivalent (same condition, same task).
- Only one thread needs to proceed.

**Use `notifyAll()` (safer default) when:**
- Waiting threads may have different conditions.
- You're not sure which thread should proceed.

> **Gotcha:** `notify()` can cause missed signals — if the wrong thread is woken, it may go back to wait, and the thread that should have acted never wakes up. `notifyAll()` is safer.

---

### Q34. What is a `Condition` object and how is it better than `wait/notify`?

**Answer:**

`Condition` (from `java.util.concurrent.locks`) allows multiple wait sets per lock, unlike `synchronized` which has only one `wait()` set.

```java
ReentrantLock lock = new ReentrantLock();
Condition notFull  = lock.newCondition();
Condition notEmpty = lock.newCondition();

// Producer
lock.lock();
try {
    while (queue.isFull()) notFull.await();
    queue.add(item);
    notEmpty.signal(); // only wake consumers, not producers
} finally { lock.unlock(); }

// Consumer
lock.lock();
try {
    while (queue.isEmpty()) notEmpty.await();
    item = queue.remove();
    notFull.signal();  // only wake producers
} finally { lock.unlock(); }
```

> **Advantage:** `Condition` allows you to wake only the relevant threads (producers vs consumers), preventing unnecessary wakeups.

---

### Q35. Implement a thread-safe Producer-Consumer using `wait/notify`.

**Answer:**

```java
import java.util.LinkedList;
import java.util.Queue;

public class ProducerConsumer {
    private final Queue<Integer> buffer = new LinkedList<>();
    private final int CAPACITY = 5;

    public synchronized void produce(int item) throws InterruptedException {
        while (buffer.size() == CAPACITY) {
            wait(); // buffer full — producer waits
        }
        buffer.add(item);
        System.out.println("Produced: " + item + " | Size: " + buffer.size());
        notifyAll(); // wake up consumers
    }

    public synchronized int consume() throws InterruptedException {
        while (buffer.isEmpty()) {
            wait(); // buffer empty — consumer waits
        }
        int item = buffer.poll();
        System.out.println("Consumed: " + item + " | Size: " + buffer.size());
        notifyAll(); // wake up producers
        return item;
    }
}
```

---

### Q36. What is a `BlockingQueue` and how does it simplify Producer-Consumer?

**Answer:**

`BlockingQueue` is a thread-safe queue that **blocks** the producer when full and **blocks** the consumer when empty — eliminating the need for manual `wait/notify`.

```java
BlockingQueue<Integer> queue = new ArrayBlockingQueue<>(5);

// Producer
new Thread(() -> {
    try {
        for (int i = 0; i < 10; i++) {
            queue.put(i);   // blocks if full
            System.out.println("Produced: " + i);
        }
    } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
}).start();

// Consumer
new Thread(() -> {
    try {
        for (int i = 0; i < 10; i++) {
            int val = queue.take(); // blocks if empty
            System.out.println("Consumed: " + val);
        }
    } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
}).start();
```

**Implementations:**
- `ArrayBlockingQueue` — bounded, backed by array, FIFO
- `LinkedBlockingQueue` — optionally bounded, backed by linked nodes
- `PriorityBlockingQueue` — unbounded, priority-ordered
- `SynchronousQueue` — no storage; each put must be matched by a take
- `DelayQueue` — elements only available after a delay

---

### Q37. What is the difference between `put()`, `offer()`, and `add()` in BlockingQueue?

**Answer:**

| Method | Queue Full Behavior | Throws? |
|--------|--------------------:|---------|
| `add(e)` | Throws `IllegalStateException` | Yes |
| `offer(e)` | Returns `false` | No |
| `offer(e, time, unit)` | Waits up to timeout, returns false | No |
| `put(e)` | **Blocks** indefinitely | Throws `InterruptedException` |

```java
BlockingQueue<Integer> q = new ArrayBlockingQueue<>(2);
q.add(1);
q.add(2);
q.add(3);                     // throws IllegalStateException
boolean ok = q.offer(3);      // returns false
q.put(3);                     // blocks until space available
```

---

### Q38. What is a `SynchronousQueue`?

**Answer:**

`SynchronousQueue` has **zero capacity**. A `put()` blocks until another thread calls `take()`, and vice versa. It acts as a **handoff mechanism** between threads.

```java
SynchronousQueue<String> sq = new SynchronousQueue<>();

// Thread 1 (producer)
sq.put("hello"); // blocks until Thread 2 takes it

// Thread 2 (consumer)
String val = sq.take(); // receives "hello" directly from Thread 1
```

> Used internally by `Executors.newCachedThreadPool()` — tasks are handed directly to waiting threads.

---

### Q39. What is `ThreadLocal` and when should you use it?

**Answer:**

`ThreadLocal` provides a separate copy of a variable for each thread — eliminating sharing entirely.

```java
ThreadLocal<SimpleDateFormat> dateFormat =
    ThreadLocal.withInitial(() -> new SimpleDateFormat("yyyy-MM-dd"));

// Each thread gets its own SimpleDateFormat instance
String formatted = dateFormat.get().format(new Date());
```

**Use cases:**
- Database connections per thread.
- User sessions in web frameworks.
- Non-thread-safe objects like `SimpleDateFormat`.

> **Memory Leak Warning:** In thread pool environments, always call `threadLocal.remove()` when done, or the value stays in the thread's map permanently (memory leak).

```java
try {
    // use threadLocal.get()
} finally {
    threadLocal.remove(); // prevent memory leak in thread pools
}
```

---

### Q40. What is `InheritableThreadLocal`?

**Answer:**

`InheritableThreadLocal` allows child threads to **inherit** the value from the parent thread at the time of creation.

```java
InheritableThreadLocal<String> itl = new InheritableThreadLocal<>();
itl.set("parent-value");

Thread child = new Thread(() -> {
    System.out.println(itl.get()); // prints "parent-value"
});
child.start();
```

> **Limitation:** Works only at thread creation time — later changes in parent are NOT seen by child. Use frameworks like [Transmittable Thread Local (TTL)](https://github.com/alibaba/transmittable-thread-local) for thread pool propagation.

---

## SECTION 5: Concurrent Collections (Q41–Q50)

---

### Q41. Why is `HashMap` not thread-safe? What can go wrong?

**Answer:**

`HashMap` has no synchronization. In multi-threaded scenarios:

1. **Infinite loop (Java 6/7):** Concurrent `put()` during resize causes a circular linked list → infinite loop in `get()`.
2. **Data loss:** Two threads `put()` simultaneously — one entry may be lost.
3. **Corrupt state:** Partial updates visible to other threads.

**Thread-safe alternatives:**
- `Collections.synchronizedMap(new HashMap<>())` — coarse-grained lock
- `Hashtable` — fully synchronized (legacy, avoid)
- `ConcurrentHashMap` — fine-grained, high-performance (preferred)

---

### Q42. How does `ConcurrentHashMap` achieve thread safety?

**Answer:**

**Java 7:** Used **lock striping** — divided the map into 16 segments, each with its own `ReentrantLock`. Up to 16 threads could write concurrently.

**Java 8+:** Uses **CAS (Compare-And-Swap) operations** + **node-level `synchronized`** for the first insertion, and CAS for subsequent insertions. Provides near lock-free performance.

```java
ConcurrentHashMap<String, Integer> map = new ConcurrentHashMap<>();
map.put("key", 1);
map.computeIfAbsent("key2", k -> 42); // atomic
map.merge("key", 1, Integer::sum);    // atomic increment
```

> **Note:** `ConcurrentHashMap` does NOT allow null keys or null values (unlike `HashMap`).

---

### Q43. What is the difference between `ConcurrentHashMap` and `Collections.synchronizedMap()`?

**Answer:**

| Aspect | `ConcurrentHashMap` | `synchronizedMap` |
|--------|--------------------|--------------------|
| Locking | Fine-grained (node/CAS) | Single lock for the entire map |
| Concurrency | High (many threads) | Low (one thread at a time) |
| Iteration | Weakly consistent (no `ConcurrentModificationException`) | Must manually lock during iteration |
| Null keys/values | Not allowed | Allowed |

---

### Q44. What is `CopyOnWriteArrayList`?

**Answer:**

`CopyOnWriteArrayList` creates a **fresh copy of the underlying array** on every write operation. Reads are completely lock-free.

```java
CopyOnWriteArrayList<String> list = new CopyOnWriteArrayList<>();
list.add("A"); // creates new copy of array
list.add("B");

// Iteration is safe and doesn't throw ConcurrentModificationException
for (String s : list) {
    list.remove(s); // modifies a new copy; iterator sees old snapshot
}
```

**When to use:**
- Reads vastly outnumber writes.
- Iteration must be safe without explicit locking.

**When NOT to use:**
- Frequent writes — every write is O(n) memory + copy cost.

---

### Q45. What is the difference between `ArrayBlockingQueue` and `LinkedBlockingQueue`?

**Answer:**

| Aspect | `ArrayBlockingQueue` | `LinkedBlockingQueue` |
|--------|---------------------|-----------------------|
| Backing | Fixed-size array | Linked nodes |
| Capacity | Bounded (must specify) | Optionally bounded (default `Integer.MAX_VALUE`) |
| Memory | Pre-allocated | Allocated per node |
| Locking | Single lock | Separate put/take locks (higher throughput) |
| Fairness option | Yes | No |

```java
// Bounded queue of size 10
BlockingQueue<Task> q1 = new ArrayBlockingQueue<>(10);

// Effectively unbounded (dangerous — can cause OutOfMemoryError)
BlockingQueue<Task> q2 = new LinkedBlockingQueue<>();

// Bounded linked queue
BlockingQueue<Task> q3 = new LinkedBlockingQueue<>(100);
```

---

### Q46. What is `PriorityBlockingQueue`?

**Answer:**

An unbounded `BlockingQueue` that orders elements by **natural ordering** or a custom `Comparator`. Elements with higher priority are dequeued first.

```java
PriorityBlockingQueue<Task> queue = new PriorityBlockingQueue<>(
    10,
    Comparator.comparingInt(Task::getPriority).reversed() // high priority first
);

queue.put(new Task(3, "Low"));
queue.put(new Task(1, "High"));
queue.put(new Task(2, "Medium"));

queue.take(); // returns Task(1, "High") first
```

> **Note:** `PriorityBlockingQueue` is **unbounded** — producers are never blocked. Only consumers block when empty.

---

### Q47. What is `ConcurrentLinkedQueue`?

**Answer:**

An **unbounded, thread-safe, non-blocking** queue based on a **lock-free** CAS algorithm (Michael & Scott queue).

```java
ConcurrentLinkedQueue<String> queue = new ConcurrentLinkedQueue<>();
queue.offer("A");
queue.offer("B");
String head = queue.poll(); // "A" — returns null if empty (does NOT block)
```

**vs `LinkedBlockingQueue`:**
- `ConcurrentLinkedQueue` — lock-free, non-blocking, unbounded
- `LinkedBlockingQueue` — blocking (`put/take`), optionally bounded

Use `ConcurrentLinkedQueue` when you don't need blocking behavior and want maximum throughput.

---

### Q48. What is `DelayQueue`?

**Answer:**

An unbounded `BlockingQueue` where elements can only be **dequeued after their delay has expired**. Elements must implement `Delayed`.

```java
class DelayedTask implements Delayed {
    private final String name;
    private final long triggerTime; // nanoTime when task can be dequeued

    DelayedTask(String name, long delayMs) {
        this.name = name;
        this.triggerTime = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(delayMs);
    }

    @Override
    public long getDelay(TimeUnit unit) {
        return unit.convert(triggerTime - System.nanoTime(), TimeUnit.NANOSECONDS);
    }

    @Override
    public int compareTo(Delayed o) {
        return Long.compare(this.triggerTime, ((DelayedTask) o).triggerTime);
    }
}

DelayQueue<DelayedTask> dq = new DelayQueue<>();
dq.put(new DelayedTask("Task-A", 3000)); // available after 3 seconds
DelayedTask task = dq.take();            // blocks until delay expires
```

---

### Q49. What is `ConcurrentSkipListMap`?

**Answer:**

A **sorted, concurrent map** (NavigableMap) backed by a **skip list** structure. Lock-free for reads and writes using CAS.

```java
ConcurrentSkipListMap<Integer, String> map = new ConcurrentSkipListMap<>();
map.put(3, "C");
map.put(1, "A");
map.put(2, "B");

System.out.println(map.firstKey());    // 1
System.out.println(map.floorKey(2));   // 2
System.out.println(map.headMap(2));    // {1=A}
```

**Time Complexity:** O(log n) for get, put, remove.
**vs `TreeMap`:** `TreeMap` is not thread-safe; `ConcurrentSkipListMap` is.
**vs `ConcurrentHashMap`:** No ordering in `ConcurrentHashMap`; `ConcurrentSkipListMap` is always sorted.

---

### Q50. What is `Collections.synchronizedList()` and when to prefer it?

**Answer:**

```java
List<String> syncList = Collections.synchronizedList(new ArrayList<>());
```

Wraps every method in a `synchronized(mutex)` block. **All mutations are thread-safe.**

> **Critical:** Iteration is NOT automatically thread-safe. You must manually synchronize:

```java
synchronized (syncList) {     // lock explicitly during iteration
    for (String s : syncList) {
        System.out.println(s);
    }
}
```

**Prefer `CopyOnWriteArrayList`** if iterations are frequent and mutations are rare.
**Prefer `synchronizedList`** when writes are frequent but you always lock manually during iteration.

---

## SECTION 6: ExecutorService & Thread Pools (Q51–Q60)

---

### Q51. What is an `ExecutorService` and why use it over raw threads?

**Answer:**

`ExecutorService` manages a pool of threads, reusing them for multiple tasks — avoiding the overhead of creating/destroying threads.

```java
ExecutorService exec = Executors.newFixedThreadPool(4);
exec.submit(() -> System.out.println("Task 1"));
exec.submit(() -> System.out.println("Task 2"));
exec.shutdown(); // graceful shutdown — waits for submitted tasks to finish
```

**Benefits over raw `new Thread()`:**
- Thread reuse — avoids creation overhead.
- Task queue — handles more tasks than threads gracefully.
- Lifecycle management — shutdown, await termination.
- Return values via `Future<T>`.
- Exception handling.

---

### Q52. What are the common thread pool types in `Executors`?

**Answer:**

```java
// Fixed pool — n threads, unbounded queue
ExecutorService fixed = Executors.newFixedThreadPool(4);

// Single thread — 1 thread, tasks run sequentially
ExecutorService single = Executors.newSingleThreadExecutor();

// Cached pool — unlimited threads, SynchronousQueue (tasks spawn new threads)
ExecutorService cached = Executors.newCachedThreadPool();

// Scheduled pool — for delayed/periodic tasks
ScheduledExecutorService scheduled = Executors.newScheduledThreadPool(2);
scheduled.scheduleAtFixedRate(() -> System.out.println("Tick"), 0, 1, TimeUnit.SECONDS);
```

> **Production Warning:** `newCachedThreadPool()` and `newFixedThreadPool()` both use **unbounded queues** — can cause `OutOfMemoryError` under high load. Always use `ThreadPoolExecutor` with explicit bounds in production.

---

### Q53. What is `ThreadPoolExecutor` and what are its core parameters?

**Answer:**

```java
ThreadPoolExecutor executor = new ThreadPoolExecutor(
    2,                       // corePoolSize — always alive
    4,                       // maximumPoolSize — max when queue is full
    60L, TimeUnit.SECONDS,   // keepAliveTime — idle extra threads die after this
    new ArrayBlockingQueue<>(100),  // workQueue — bounded!
    new ThreadPoolExecutor.CallerRunsPolicy() // rejection policy
);
```

**Queue + Pool Size behavior:**
1. Task arrives → if `active < corePoolSize`, create new thread.
2. `active == corePoolSize` → queue the task.
3. Queue full and `active < maxPoolSize` → create new thread.
4. Queue full and `active == maxPoolSize` → apply **rejection policy**.

**Rejection Policies:**
| Policy | Behavior |
|--------|----------|
| `AbortPolicy` (default) | Throws `RejectedExecutionException` |
| `CallerRunsPolicy` | Caller thread runs the task |
| `DiscardPolicy` | Silently discards the task |
| `DiscardOldestPolicy` | Discards oldest queued task, retries |

---

### Q54. What is the difference between `submit()` and `execute()`?

**Answer:**

| Aspect | `execute(Runnable)` | `submit(Callable/Runnable)` |
|--------|--------------------|-----------------------------|
| Return | `void` | `Future<?>` / `Future<T>` |
| Exceptions | Uncaught exceptions go to UncaughtExceptionHandler | Stored in `Future`, thrown when `get()` is called |
| Use case | Fire-and-forget | When you need the result or exception |

```java
// execute — no result, exception is swallowed or sent to UncaughtExceptionHandler
executor.execute(() -> { throw new RuntimeException("oops"); });

// submit — exception stored in Future
Future<?> f = executor.submit(() -> { throw new RuntimeException("oops"); });
try {
    f.get(); // throws ExecutionException wrapping the RuntimeException
} catch (ExecutionException e) {
    System.out.println("Caught: " + e.getCause().getMessage());
}
```

---

### Q55. What is a `Future` and what are its methods?

**Answer:**

`Future<T>` represents the result of an asynchronous computation.

```java
Future<Integer> future = executor.submit(() -> {
    Thread.sleep(1000);
    return 42;
});

System.out.println(future.isDone());         // false
System.out.println(future.get());            // blocks until result ready → 42
System.out.println(future.get(500, TimeUnit.MILLISECONDS)); // timeout
future.cancel(true);                         // attempt to cancel (interrupt)
System.out.println(future.isCancelled());    // true if successfully cancelled
```

**Limitations of `Future`:**
- `get()` is blocking.
- Can't chain multiple futures.
- No way to combine multiple futures.
→ Solution: **`CompletableFuture`**

---

### Q56. What is `CompletableFuture` and how is it better than `Future`?

**Answer:**

`CompletableFuture<T>` (Java 8+) allows **non-blocking, composable async pipelines**.

```java
CompletableFuture<String> cf = CompletableFuture
    .supplyAsync(() -> fetchUser(userId))            // async, runs in ForkJoinPool
    .thenApply(user -> enrichUser(user))             // transform result
    .thenCompose(user -> fetchOrders(user))          // flat-map (returns CF)
    .thenCombine(fetchInventory(), this::merge)      // combine two CFs
    .exceptionally(ex -> "default")                  // handle error
    .whenComplete((result, ex) -> log(result, ex));  // always runs

// Get result (blocking)
String result = cf.get();
```

**Key methods:**

| Method | Description |
|--------|-------------|
| `supplyAsync()` | Start async task with result |
| `runAsync()` | Start async task, no result |
| `thenApply()` | Transform result synchronously |
| `thenApplyAsync()` | Transform result asynchronously |
| `thenCompose()` | Flat-map (chain dependent CFs) |
| `thenCombine()` | Combine two independent CFs |
| `allOf()` | Wait for all CFs to complete |
| `anyOf()` | Return when any CF completes |
| `exceptionally()` | Recover from exception |

---

### Q57. What is `ScheduledExecutorService` and how do you schedule tasks?

**Answer:**

```java
ScheduledExecutorService scheduler = Executors.newScheduledThreadPool(2);

// Run once after delay
scheduler.schedule(() -> System.out.println("Delayed!"), 3, TimeUnit.SECONDS);

// Run repeatedly at fixed RATE (starts at 0, 1s, 2s... regardless of task duration)
scheduler.scheduleAtFixedRate(() -> System.out.println("Fixed rate"), 0, 1, TimeUnit.SECONDS);

// Run repeatedly at fixed DELAY (waits 1s AFTER previous task FINISHES)
scheduler.scheduleWithFixedDelay(() -> System.out.println("Fixed delay"), 0, 1, TimeUnit.SECONDS);

scheduler.shutdown();
```

> **`scheduleAtFixedRate` vs `scheduleWithFixedDelay`:**
> If your task takes 2s and period is 1s:
> - `atFixedRate`: overlapping (or queued, no overlap with fixed thread pool).
> - `withFixedDelay`: always 1s gap between task completion and next start.

---

### Q58. How do you properly shut down an ExecutorService?

**Answer:**

```java
ExecutorService exec = Executors.newFixedThreadPool(4);

// Graceful shutdown
exec.shutdown(); // stop accepting new tasks; wait for submitted tasks

try {
    if (!exec.awaitTermination(60, TimeUnit.SECONDS)) {
        exec.shutdownNow(); // force stop — interrupts running tasks

        if (!exec.awaitTermination(60, TimeUnit.SECONDS)) {
            System.err.println("Executor did not terminate!");
        }
    }
} catch (InterruptedException e) {
    exec.shutdownNow();
    Thread.currentThread().interrupt();
}
```

| Method | Effect |
|--------|--------|
| `shutdown()` | No new tasks; waits for running tasks |
| `shutdownNow()` | Interrupts running tasks; returns pending tasks |
| `awaitTermination(t, u)` | Blocks until terminated or timeout |

---

### Q59. What is `invokeAll()` and `invokeAny()`?

**Answer:**

```java
List<Callable<Integer>> tasks = List.of(
    () -> compute(1),
    () -> compute(2),
    () -> compute(3)
);

// invokeAll — submits all, waits for ALL to complete
List<Future<Integer>> futures = executor.invokeAll(tasks);
for (Future<Integer> f : futures) {
    System.out.println(f.get()); // each is already done
}

// invokeAny — submits all, returns result of FIRST successful one, cancels rest
Integer firstResult = executor.invokeAny(tasks);
System.out.println("First result: " + firstResult);
```

---

### Q60. How do you set a custom thread factory for an ExecutorService?

**Answer:**

`ThreadFactory` lets you customize thread names, priorities, and daemon status.

```java
ThreadFactory factory = new ThreadFactory() {
    private final AtomicInteger count = new AtomicInteger(0);

    @Override
    public Thread newThread(Runnable r) {
        Thread t = new Thread(r, "worker-" + count.incrementAndGet());
        t.setDaemon(true);
        t.setPriority(Thread.NORM_PRIORITY);
        t.setUncaughtExceptionHandler((thread, ex) ->
            System.err.println(thread.getName() + " threw: " + ex.getMessage()));
        return t;
    }
};

ExecutorService exec = Executors.newFixedThreadPool(4, factory);
```

Using **Guava** (simpler):
```java
ThreadFactory factory = new ThreadFactoryBuilder()
    .setNameFormat("worker-%d")
    .setDaemon(true)
    .build();
```

---

## SECTION 7: Atomic Variables & CAS (Q61–Q70)

---

### Q61. What is the `java.util.concurrent.atomic` package?

**Answer:**

Provides lock-free, thread-safe operations on single variables using **hardware-level CAS (Compare-And-Swap)** instructions.

Key classes:
- `AtomicInteger`, `AtomicLong`, `AtomicBoolean`
- `AtomicReference<V>`
- `AtomicIntegerArray`, `AtomicLongArray`
- `AtomicStampedReference<V>` (solves ABA problem)
- `LongAdder`, `LongAccumulator` (high-concurrency counters)

---

### Q62. What is Compare-And-Swap (CAS)?

**Answer:**

CAS is an atomic CPU instruction: **"If the current value equals the expected value, set it to the new value; otherwise, do nothing."**

```
CAS(address, expected, newValue) → boolean
```

```java
AtomicInteger ai = new AtomicInteger(5);

// CAS: if current == 5, set to 10
boolean success = ai.compareAndSet(5, 10);  // true
boolean fail    = ai.compareAndSet(5, 20);  // false — current is now 10

// Atomic increment using CAS loop (what incrementAndGet does internally)
int newVal;
int current;
do {
    current = ai.get();
    newVal  = current + 1;
} while (!ai.compareAndSet(current, newVal));
```

---

### Q63. What is the ABA Problem and how does `AtomicStampedReference` solve it?

**Answer:**

**ABA Problem:** Thread reads value `A`. Another thread changes it `A → B → A`. Thread does CAS, sees `A`, thinks nothing changed — but it did!

```
Thread 1 reads A
Thread 2 changes A → B
Thread 2 changes B → A  (back to A)
Thread 1 CAS succeeds (thinks nothing changed) — BUG!
```

**Solution: `AtomicStampedReference`** adds a **version stamp**:

```java
AtomicStampedReference<Integer> ref = new AtomicStampedReference<>(100, 1);

int[] stamp = new int[1];
Integer val = ref.get(stamp); // get value and stamp together

// CAS only succeeds if BOTH value AND stamp match
boolean success = ref.compareAndSet(100, 200, stamp[0], stamp[0] + 1);
```

---

### Q64. What is `AtomicInteger` and what are its key methods?

**Answer:**

```java
AtomicInteger ai = new AtomicInteger(0);

ai.get();                    // read
ai.set(5);                   // write
ai.getAndIncrement();        // return old, then ++
ai.incrementAndGet();        // ++ then return new
ai.getAndAdd(3);             // return old, then += 3
ai.addAndGet(3);             // += 3 then return new
ai.compareAndSet(5, 10);     // CAS: if == 5, set to 10
ai.updateAndGet(x -> x * 2); // atomic lambda update (Java 8+)
ai.accumulateAndGet(5, Integer::sum); // atomic accumulate
```

**Time Complexity:** All operations are O(1) but may retry in high contention (optimistic loop).

---

### Q65. What is `LongAdder` and when is it better than `AtomicLong`?

**Answer:**

`LongAdder` uses a **striped cell array** — each thread updates its own cell, and the sum is computed by `sum()`. Reduces CAS contention under high concurrency.

```java
LongAdder adder = new LongAdder();
adder.increment();   // thread-safe, no CAS retry contention
adder.add(5);
long total = adder.sum(); // sum of all cells
```

| Aspect | `AtomicLong` | `LongAdder` |
|--------|-------------|-------------|
| Low contention | Fast | Slightly slower |
| High contention | Many CAS retries (slow) | Much faster (striped) |
| Exact value at any point | Yes (`get()`) | Approximate (`sum()` not atomic) |
| Memory | Small | Larger (cell array) |

> **Rule:** Use `LongAdder` for counters/statistics where you only need the final sum. Use `AtomicLong` when you need the exact value after each operation.

---

### Q66. What is `AtomicReference` and when would you use it?

**Answer:**

`AtomicReference<V>` provides atomic operations on object references.

```java
AtomicReference<String> ref = new AtomicReference<>("initial");

// Atomic update
ref.set("updated");
String old = ref.getAndSet("newer"); // returns "updated"

// CAS
ref.compareAndSet("newer", "final"); // true

// Atomic update with lambda
ref.updateAndGet(s -> s.toUpperCase()); // "FINAL"
```

**Use case: Lock-free stack:**
```java
AtomicReference<Node<T>> top = new AtomicReference<>();

void push(T val) {
    Node<T> newNode = new Node<>(val);
    Node<T> oldTop;
    do {
        oldTop = top.get();
        newNode.next = oldTop;
    } while (!top.compareAndSet(oldTop, newNode)); // retry on contention
}
```

---

### Q67. What is `AtomicIntegerFieldUpdater`?

**Answer:**

Provides atomic operations on `volatile int` fields without wrapping in `AtomicInteger` — saves memory when you have many instances.

```java
class Node {
    volatile int value;
    static final AtomicIntegerFieldUpdater<Node> UPDATER =
        AtomicIntegerFieldUpdater.newUpdater(Node.class, "value");
}

Node n = new Node();
UPDATER.compareAndSet(n, 0, 1); // CAS on n.value
UPDATER.incrementAndGet(n);
```

---

### Q68. What is the difference between `AtomicInteger` and `synchronized int`?

**Answer:**

| Aspect | `AtomicInteger` | `synchronized int` |
|--------|----------------|-------------------|
| Lock | Lock-free (CAS) | OS mutex |
| Overhead | Low | Higher (context switch risk) |
| Blocking | No | Yes (waiting threads block) |
| Use case | Single-variable counters | Multi-variable critical sections |
| Composability | Individual operations only | Can guard complex multi-step operations |

```java
// AtomicInteger — no locking
AtomicInteger counter = new AtomicInteger();
counter.incrementAndGet();

// synchronized — locks
private int count = 0;
synchronized void increment() { count++; }
```

---

### Q69. Can you implement a thread-safe lazy singleton using `AtomicReference`?

**Answer:**

```java
public class Singleton {
    private static final AtomicReference<Singleton> INSTANCE =
        new AtomicReference<>(null);

    private Singleton() {}

    public static Singleton getInstance() {
        Singleton existing = INSTANCE.get();
        if (existing != null) return existing;

        Singleton newInstance = new Singleton();
        // CAS: only one thread will succeed; others discard their instance
        if (INSTANCE.compareAndSet(null, newInstance)) {
            return newInstance;
        }
        return INSTANCE.get(); // another thread set it; return theirs
    }
}
```

> **Note:** This may create multiple instances but only one is used. For single-creation guarantee, use `volatile` double-checked locking or the `enum` singleton pattern.

---

### Q70. What is `VarHandle` (Java 9+)?

**Answer:**

`VarHandle` provides low-level, type-safe access to variables with atomic operations — a replacement for `sun.misc.Unsafe` and `AtomicXxxFieldUpdater`.

```java
class Point {
    volatile int x;
    private static final VarHandle X;

    static {
        try {
            X = MethodHandles.lookup().findVarHandle(Point.class, "x", int.class);
        } catch (Exception e) { throw new Error(e); }
    }

    void atomicIncrement() {
        X.getAndAdd(this, 1); // atomic increment without AtomicInteger wrapper
    }
}
```

---

## SECTION 8: Synchronizers (Q71–Q80)

---

### Q71. What is `CountDownLatch` and when would you use it?

**Answer:**

`CountDownLatch` allows one or more threads to wait until a set of operations performed in other threads completes. It's a one-shot gate — cannot be reset.

```java
int workerCount = 3;
CountDownLatch latch = new CountDownLatch(workerCount);

for (int i = 0; i < workerCount; i++) {
    final int id = i;
    new Thread(() -> {
        try {
            System.out.println("Worker " + id + " started");
            Thread.sleep(1000);
            System.out.println("Worker " + id + " done");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } finally {
            latch.countDown(); // decrement count
        }
    }).start();
}

latch.await(); // main thread waits until count reaches 0
System.out.println("All workers done!");
```

**Use cases:** Test setups, service startup barriers, parallel computation aggregation.

---

### Q72. What is `CyclicBarrier` and how is it different from `CountDownLatch`?

**Answer:**

`CyclicBarrier` makes a set of threads wait for each other at a **barrier point**, then all proceed together. Unlike `CountDownLatch`, it is **reusable** (cyclic).

```java
int parties = 3;
CyclicBarrier barrier = new CyclicBarrier(parties, () ->
    System.out.println("All threads at barrier — proceeding!") // optional barrier action
);

for (int i = 0; i < parties; i++) {
    final int id = i;
    new Thread(() -> {
        try {
            System.out.println("Thread " + id + " doing phase 1");
            barrier.await(); // wait for all
            System.out.println("Thread " + id + " doing phase 2");
            barrier.await(); // reusable!
        } catch (Exception e) { Thread.currentThread().interrupt(); }
    }).start();
}
```

| Aspect | `CountDownLatch` | `CyclicBarrier` |
|--------|-----------------|-----------------|
| Reusable | No | Yes |
| Who counts down | Any thread | The waiting parties themselves |
| Purpose | Wait for N events | Wait for N threads to reach a point |

---

### Q73. What is `Semaphore` and how is it used?

**Answer:**

`Semaphore` controls access to a shared resource by maintaining a set of **permits**. `acquire()` gets a permit (blocks if none available); `release()` returns one.

```java
Semaphore sem = new Semaphore(3); // 3 permits → 3 concurrent accesses

for (int i = 0; i < 10; i++) {
    final int id = i;
    new Thread(() -> {
        try {
            sem.acquire();               // blocks if 3 threads already in
            System.out.println("Thread " + id + " using resource");
            Thread.sleep(1000);          // use resource
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } finally {
            sem.release();               // return permit
            System.out.println("Thread " + id + " released");
        }
    }).start();
}
```

**Use cases:** Connection pools, rate limiting, resource throttling.

> **Tip:** `new Semaphore(1)` acts like a mutex, but unlike `synchronized`, it can be released by a different thread.

---

### Q74. What is a `Phaser` (Java 7+)?

**Answer:**

`Phaser` is a flexible synchronizer combining features of `CountDownLatch` and `CyclicBarrier`. Supports **dynamic party registration** and **multiple phases**.

```java
Phaser phaser = new Phaser(1); // "1" registers the main thread

for (int i = 0; i < 3; i++) {
    phaser.register(); // register each new party
    final int id = i;
    new Thread(() -> {
        System.out.println("Worker " + id + " phase 1");
        phaser.arriveAndAwaitAdvance(); // wait for all — phase 1 complete

        System.out.println("Worker " + id + " phase 2");
        phaser.arriveAndDeregister();  // deregister when done
    }).start();
}

phaser.arriveAndDeregister(); // main thread deregisters
```

---

### Q75. What is `Exchanger`?

**Answer:**

`Exchanger` allows exactly **two threads** to exchange objects at a synchronization point.

```java
Exchanger<String> exchanger = new Exchanger<>();

Thread t1 = new Thread(() -> {
    try {
        String sent = "Data from T1";
        String received = exchanger.exchange(sent); // blocks until T2 exchanges
        System.out.println("T1 received: " + received);
    } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
});

Thread t2 = new Thread(() -> {
    try {
        String sent = "Data from T2";
        String received = exchanger.exchange(sent); // blocks until T1 exchanges
        System.out.println("T2 received: " + received);
    } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
});

t1.start(); t2.start();
// Output: T1 received: Data from T2  |  T2 received: Data from T1
```

---

### Q76. When would you choose `CountDownLatch` over `CyclicBarrier`?

**Answer:**

Choose **`CountDownLatch`** when:
- You want to wait for N **events** (not necessarily N threads — one thread may `countDown()` multiple times).
- The gate is one-shot (start services, wait for initialization).
- The waiting thread is different from the counting threads.

Choose **`CyclicBarrier`** when:
- N threads must all reach a point before any proceeds.
- You need to run in **multiple phases** (reusable barrier).
- You need a **barrier action** (code to run when all arrive).

---

### Q77. What is `LockSupport` and how does it differ from `wait/notify`?

**Answer:**

`LockSupport` provides `park()` / `unpark()` as lower-level thread blocking primitives:

```java
Thread t = new Thread(() -> {
    System.out.println("Thread parking");
    LockSupport.park(); // blocks current thread
    System.out.println("Thread unparked");
});

t.start();
Thread.sleep(1000);
LockSupport.unpark(t); // unblocks t
```

| Aspect | `wait/notify` | `LockSupport.park/unpark` |
|--------|--------------|--------------------------|
| Requires synchronized | Yes | No |
| Target specific thread | No (`notify` is random) | Yes (`unpark(thread)`) |
| Permit model | No | Yes (unpark before park — no signal lost) |
| Used by | User code | AQS (AbstractQueuedSynchronizer) internally |

---

### Q78. What is `AbstractQueuedSynchronizer (AQS)`?

**Answer:**

`AQS` is the framework underlying most `java.util.concurrent` synchronizers:
`ReentrantLock`, `CountDownLatch`, `Semaphore`, `CyclicBarrier`, etc.

It maintains:
- An `int state` (represents lock count, permit count, etc.)
- A **FIFO queue** of blocked threads.

Custom synchronizer example (simple mutex):
```java
class Mutex extends AbstractQueuedSynchronizer {
    @Override
    protected boolean tryAcquire(int arg) {
        return compareAndSetState(0, 1); // CAS: 0 (free) → 1 (locked)
    }

    @Override
    protected boolean tryRelease(int arg) {
        setState(0);
        return true;
    }

    public void lock()   { acquire(1); }
    public void unlock() { release(1); }
}
```

---

### Q79. What is the difference between `acquire()` and `acquireInterruptibly()` in AQS?

**Answer:**

| Method | Behavior on interrupt |
|--------|-----------------------|
| `acquire()` | Ignores interrupts; checks `interrupted` flag after acquiring |
| `acquireInterruptibly()` | Throws `InterruptedException` immediately when interrupted |

```java
lock.lockInterruptibly(); // uses acquireInterruptibly — can be interrupted while waiting
```

This is how `ReentrantLock.lockInterruptibly()` works — unlike `synchronized`, which cannot be interrupted while waiting for a lock.

---

### Q80. What is the difference between `Semaphore(1)` and `ReentrantLock`?

**Answer:**

| Aspect | `Semaphore(1)` | `ReentrantLock` |
|--------|---------------|-----------------|
| Reentrancy | No (acquiring twice deadlocks) | Yes (same thread can lock multiple times) |
| Release by different thread | Yes | No (only locker can unlock) |
| Ownership | No ownership concept | Owner-based |
| Use case | Binary permit (signaling between threads) | Mutual exclusion within a thread |

---

## SECTION 9: Deadlock, Livelock & Starvation (Q81–Q90)

---

### Q81. What is a Deadlock? What are the necessary conditions?

**Answer:**

**Deadlock:** Two or more threads are permanently blocked, each waiting for a resource held by the other.

**Coffman's 4 Conditions (ALL must hold):**
1. **Mutual Exclusion** — resources are non-sharable.
2. **Hold and Wait** — thread holds a resource while requesting another.
3. **No Preemption** — resources cannot be forcibly taken.
4. **Circular Wait** — thread A waits for B's resource; B waits for A's resource.

```java
// Classic deadlock
synchronized (lock1) {
    synchronized (lock2) { /* Thread 1 */ }
}

synchronized (lock2) {
    synchronized (lock1) { /* Thread 2 */ } // opposite order
}
```

---

### Q82. How do you prevent a Deadlock?

**Answer:**

**1. Lock ordering** — always acquire locks in the same global order:
```java
// BOTH threads acquire lock1 before lock2
synchronized (lock1) {
    synchronized (lock2) { /* safe */ }
}
```

**2. `tryLock()` with timeout:**
```java
if (lock1.tryLock(timeout, unit) && lock2.tryLock(timeout, unit)) {
    try { /* work */ }
    finally { lock2.unlock(); lock1.unlock(); }
}
```

**3. Avoid nested locks** — minimize the scope of locking.

**4. Use higher-level constructs** — `java.util.concurrent` classes avoid manual locking.

**5. Detect at runtime** — `ThreadMXBean.findDeadlockedThreads()`.

---

### Q83. How do you detect a Deadlock programmatically in Java?

**Answer:**

```java
ThreadMXBean bean = ManagementFactory.getThreadMXBean();
long[] deadlocked = bean.findDeadlockedThreads();

if (deadlocked != null) {
    ThreadInfo[] infos = bean.getThreadInfo(deadlocked);
    for (ThreadInfo info : infos) {
        System.out.println("Deadlocked thread: " + info.getThreadName());
        System.out.println("Waiting on: " + info.getLockName());
        System.out.println("Held by: " + info.getLockOwnerName());
    }
}
```

Also detectable via:
- `jstack <pid>` (prints deadlock info)
- `jconsole` / `jvisualvm` → Threads → Detect Deadlock

---

### Q84. What is a Livelock? How is it different from Deadlock?

**Answer:**

**Livelock:** Threads are **active** (not blocked) but cannot make progress because they keep responding to each other's actions.

```java
// Two people in a hallway trying to let each other pass but always moving to the same side
while (otherPersonComingToward()) {
    stepToSide();              // keeps happening — no progress
}
```

| Aspect | Deadlock | Livelock |
|--------|----------|---------|
| Threads blocked? | Yes | No (actively running) |
| Progress? | No | No |
| Detection | `jstack` shows BLOCKED | Harder — CPU is high but no progress |
| Fix | Lock ordering, tryLock | Add randomness/backoff, coordinator |

---

### Q85. What is Thread Starvation?

**Answer:**

**Starvation:** A thread is perpetually denied access to a resource because higher-priority threads (or unfair lock policies) always get it first.

```java
// High-priority threads always acquire the unfair lock, starving low-priority threads
ReentrantLock unfairLock = new ReentrantLock(false); // unfair
```

**Causes:**
- Unfair locks with high-priority threads always winning.
- Thread using `wait()` is never selected by `notify()`.
- Poorly sized thread pools — some tasks are never dequeued.

**Fixes:**
- Use fair locks: `new ReentrantLock(true)`.
- Use `notifyAll()` instead of `notify()`.
- Use priority-neutral queuing (e.g., `LinkedBlockingQueue`).

---

### Q86. What is the difference between Deadlock and Starvation?

**Answer:**

| Aspect | Deadlock | Starvation |
|--------|----------|-----------|
| Threads | Mutually blocked | One/some threads never get resources |
| Other threads | Also stuck | Others are progressing fine |
| System progress | None | Partial (some threads work) |
| Cause | Circular wait | Unfair scheduling / priority |
| Fix | Lock ordering, tryLock | Fair locks, `notifyAll()` |

---

### Q87. What is `Thread.interrupt()` and how does it work?

**Answer:**

`Thread.interrupt()` sets the **interrupt flag** of the target thread. It does NOT forcibly stop the thread.

```java
Thread t = new Thread(() -> {
    while (!Thread.currentThread().isInterrupted()) {
        // do work
    }
    System.out.println("Thread exiting cleanly");
});

t.start();
t.interrupt(); // sets interrupt flag
```

For blocking operations (`sleep`, `wait`, `join`, `park`), `interrupt()` throws `InterruptedException` and **clears** the flag:

```java
try {
    Thread.sleep(10000);
} catch (InterruptedException e) {
    // Flag is cleared here — restore it!
    Thread.currentThread().interrupt();
}
```

> **Best Practice:** Always call `Thread.currentThread().interrupt()` inside a catch of `InterruptedException` to propagate the interrupt signal.

---

### Q88. What is `ThreadLocal` memory leak in thread pools?

**Answer:**

In thread pools, threads are **reused**. If you set a `ThreadLocal` value and never remove it, the next task on that thread sees the stale value, and the old value is never garbage collected (because the thread is long-lived).

```java
// BAD: ThreadLocal not cleaned
ThreadLocal<UserContext> ctx = new ThreadLocal<>();
executor.submit(() -> {
    ctx.set(new UserContext("Alice"));
    process();
    // Missing: ctx.remove() — leaks UserContext in the thread's map
});

// GOOD: Always remove
executor.submit(() -> {
    ctx.set(new UserContext("Alice"));
    try {
        process();
    } finally {
        ctx.remove(); // cleanup
    }
});
```

---

### Q89. What is the Thread-Safe Singleton pattern? What are the options?

**Answer:**

**Option 1 — Eager initialization (simplest, thread-safe):**
```java
public class Singleton {
    private static final Singleton INSTANCE = new Singleton();
    public static Singleton getInstance() { return INSTANCE; }
}
```

**Option 2 — Enum singleton (best, handles serialization):**
```java
public enum Singleton {
    INSTANCE;
    public void doWork() { /* ... */ }
}
```

**Option 3 — Double-checked locking with `volatile`:**
```java
private static volatile Singleton instance;
public static Singleton getInstance() {
    if (instance == null) {
        synchronized (Singleton.class) {
            if (instance == null) instance = new Singleton();
        }
    }
    return instance;
}
```

**Option 4 — Initialization-on-demand holder (lazy + thread-safe):**
```java
public class Singleton {
    private Singleton() {}
    private static class Holder {
        static final Singleton INSTANCE = new Singleton(); // JVM guarantees safe publication
    }
    public static Singleton getInstance() { return Holder.INSTANCE; }
}
```

---

### Q90. What is a race condition? Give an example.

**Answer:**

A **race condition** occurs when the behavior of a program depends on the relative timing/ordering of threads.

```java
// RACE CONDITION — count may be incorrect
int count = 0;

// Thread 1:
count++; // read(0), add(1), write(1)

// Thread 2 (simultaneously):
count++; // read(0), add(1), write(1)

// Expected: count = 2. Actual: count may be 1!
```

**Fix options:**
1. `synchronized` block
2. `AtomicInteger.incrementAndGet()`
3. `volatile` (only for visibility, not compound ops)

---

## SECTION 10: Advanced & Java 8+ (Q91–Q100)

---

### Q91. What is `ForkJoinPool` and the Fork-Join framework?

**Answer:**

`ForkJoinPool` is designed for **divide-and-conquer** tasks. Tasks split themselves into subtasks (`fork`) and combine results (`join`).

```java
class SumTask extends RecursiveTask<Long> {
    private final int[] arr;
    private final int start, end;
    private static final int THRESHOLD = 1000;

    SumTask(int[] arr, int start, int end) {
        this.arr = arr; this.start = start; this.end = end;
    }

    @Override
    protected Long compute() {
        if (end - start <= THRESHOLD) {
            // Base case: compute directly
            long sum = 0;
            for (int i = start; i < end; i++) sum += arr[i];
            return sum;
        }
        int mid = (start + end) / 2;
        SumTask left  = new SumTask(arr, start, mid);
        SumTask right = new SumTask(arr, mid, end);
        left.fork();                // async
        return right.compute() + left.join(); // join left result
    }
}

ForkJoinPool pool = ForkJoinPool.commonPool();
long result = pool.invoke(new SumTask(arr, 0, arr.length));
```

**Work-stealing:** Idle threads steal tasks from busy threads' queues — maximizes CPU utilization.

---

### Q92. What is the common `ForkJoinPool` and when is it used?

**Answer:**

`ForkJoinPool.commonPool()` is a JVM-wide shared pool used by:
- Parallel streams (`list.parallelStream()`)
- `CompletableFuture.supplyAsync()` (default)
- `Arrays.parallelSort()`

```java
// Default parallelism = Runtime.getRuntime().availableProcessors() - 1
ForkJoinPool.commonPool().getParallelism(); // e.g., 7 on 8-core machine

// Override parallelism for common pool
System.setProperty("java.util.concurrent.ForkJoinPool.common.parallelism", "4");
```

> **Warning:** Blocking tasks on common pool starve parallel streams. Use a dedicated `ForkJoinPool` for blocking work.

---

### Q93. What is `CompletableFuture.allOf()` vs `anyOf()`?

**Answer:**

```java
CompletableFuture<String> cf1 = CompletableFuture.supplyAsync(() -> slowOp("A"));
CompletableFuture<String> cf2 = CompletableFuture.supplyAsync(() -> slowOp("B"));
CompletableFuture<String> cf3 = CompletableFuture.supplyAsync(() -> slowOp("C"));

// allOf — completes when ALL complete
CompletableFuture<Void> all = CompletableFuture.allOf(cf1, cf2, cf3);
all.join(); // wait for all
List<String> results = List.of(cf1.join(), cf2.join(), cf3.join());

// anyOf — completes when ANY ONE completes (fastest)
CompletableFuture<Object> any = CompletableFuture.anyOf(cf1, cf2, cf3);
String fastest = (String) any.join();
```

> **Note:** `allOf` returns `CompletableFuture<Void>` — you need to retrieve individual results separately.

---

### Q94. How do you handle exceptions in `CompletableFuture`?

**Answer:**

```java
CompletableFuture<String> cf = CompletableFuture
    .supplyAsync(() -> {
        if (true) throw new RuntimeException("Something failed");
        return "OK";
    })
    .exceptionally(ex -> {
        System.err.println("Error: " + ex.getMessage());
        return "default"; // recovery value
    })
    .handle((result, ex) -> {
        // handle receives both result AND exception
        if (ex != null) return "handled: " + ex.getMessage();
        return result.toUpperCase();
    })
    .whenComplete((result, ex) -> {
        // runs always; does not transform the result
        System.out.println("Final: " + result);
    });
```

| Method | Handles error | Transforms result | Always runs |
|--------|:---:|:---:|:---:|
| `exceptionally()` | Yes | Yes (recovery) | No |
| `handle()` | Yes | Yes | Yes |
| `whenComplete()` | No (just observe) | No | Yes |

---

### Q95. What are Virtual Threads (Project Loom, Java 21)?

**Answer:**

**Virtual Threads** are lightweight threads managed by the JVM (not OS). Millions of them can run concurrently on a small carrier thread pool.

```java
// Create a virtual thread
Thread vt = Thread.ofVirtual().start(() -> System.out.println("Virtual!"));

// Virtual thread executor (Java 21)
try (ExecutorService exec = Executors.newVirtualThreadPerTaskExecutor()) {
    for (int i = 0; i < 1_000_000; i++) {
        exec.submit(() -> {
            Thread.sleep(Duration.ofSeconds(1)); // blocking is cheap!
            return "done";
        });
    }
} // auto-closes and awaits
```

**Key benefits:**
- Blocking operations (`sleep`, I/O, JDBC) unmount the virtual thread from its carrier — carrier is free.
- No need for reactive/callback programming for scalability.
- Drop-in replacement for platform threads.

**What doesn't change:**
- `synchronized` blocks may pin virtual threads to carriers — prefer `ReentrantLock`.
- Thread-locals still work but consider structured concurrency.

---

### Q96. What is Structured Concurrency (Java 21+)?

**Answer:**

Structured Concurrency ensures that subtasks started in a scope are completed or cancelled when the scope exits, making async code easier to reason about.

```java
try (StructuredTaskScope.ShutdownOnFailure scope =
        new StructuredTaskScope.ShutdownOnFailure()) {

    Subtask<String> user   = scope.fork(() -> fetchUser(userId));
    Subtask<Order>  order  = scope.fork(() -> fetchOrder(orderId));

    scope.join();           // wait for all subtasks
    scope.throwIfFailed();  // propagate any exceptions

    return new Response(user.get(), order.get());
}
// If either task fails, the other is cancelled automatically
```

**Guarantees:**
- Subtask lifetimes are bounded by the enclosing scope.
- Cancellation and error propagation are automatic.
- No zombie threads.

---

### Q97. What is the difference between `parallelStream()` and a manual thread pool?

**Answer:**

```java
// parallelStream — uses ForkJoinPool.commonPool()
list.parallelStream()
    .map(this::process)
    .collect(Collectors.toList());

// Custom ForkJoinPool — isolates from commonPool
ForkJoinPool customPool = new ForkJoinPool(4);
List<Result> results = customPool.submit(() ->
    list.parallelStream()
        .map(this::process)
        .collect(Collectors.toList())
).get();
customPool.shutdown();
```

| Aspect | `parallelStream` | Custom pool |
|--------|:-------:|:-------:|
| Pool | Shared `commonPool` | Isolated pool |
| Risk of starvation | Yes | No |
| Parallelism control | Global property | Per-pool |
| Use case | Light CPU tasks | Heavy / blocking tasks |

---

### Q98. What are common Java concurrency anti-patterns?

**Answer:**

1. **Double-checked locking without `volatile`:** Broken — use `volatile` or enum.
2. **Calling `Thread.stop()`:** Deprecated — leaves objects in inconsistent state.
3. **Ignoring `InterruptedException`:** Don't swallow it — restore interrupt flag.
4. **Unbounded thread creation:** `new Thread(task).start()` in a loop → OOM.
5. **Holding locks during I/O:** Reduces concurrency; other threads starve.
6. **Using `synchronized` on non-final fields:**
   ```java
   synchronized (myObj) { ... } // if myObj is reassigned, lock changes!
   ```
7. **Using `HashMap` in concurrent code:** Use `ConcurrentHashMap`.
8. **Checking `Thread.interrupted()` without acting:** Always act on `true`.
9. **Not calling `executor.shutdown()`:** Thread pool threads keep JVM alive.
10. **Using `notify()` instead of `notifyAll()` in complex conditions:** Risk of missed signals.

---

### Q99. How do you write a thread-safe cache with expiry?

**Answer:**

```java
import java.util.concurrent.*;

public class ExpiringCache<K, V> {
    private final ConcurrentHashMap<K, CacheEntry<V>> map = new ConcurrentHashMap<>();
    private final ScheduledExecutorService cleaner = Executors.newSingleThreadScheduledExecutor();
    private final long ttlMs;

    public ExpiringCache(long ttlMs) {
        this.ttlMs = ttlMs;
        cleaner.scheduleAtFixedRate(this::evictExpired, ttlMs, ttlMs, TimeUnit.MILLISECONDS);
    }

    public void put(K key, V value) {
        map.put(key, new CacheEntry<>(value, System.currentTimeMillis() + ttlMs));
    }

    public V get(K key) {
        CacheEntry<V> entry = map.get(key);
        if (entry == null || entry.isExpired()) {
            map.remove(key);
            return null;
        }
        return entry.value;
    }

    private void evictExpired() {
        long now = System.currentTimeMillis();
        map.entrySet().removeIf(e -> e.getValue().expiryTime <= now);
    }

    public void shutdown() { cleaner.shutdown(); }

    record CacheEntry<V>(V value, long expiryTime) {
        boolean isExpired() { return System.currentTimeMillis() > expiryTime; }
    }
}
```

---

### Q100. What are the best practices for Java concurrency?

**Answer:**

1. **Prefer `java.util.concurrent` over manual `wait/notify/synchronized`.**
2. **Use `ExecutorService` + thread pools** instead of raw `new Thread()`.
3. **Use bounded queues** in `ThreadPoolExecutor` to prevent OOM.
4. **Make shared data immutable** where possible (`final` fields, records).
5. **Minimize lock scope** — hold locks as briefly as possible.
6. **Prefer `ReentrantLock` over `synchronized`** when you need `tryLock`, interruptibility, or multiple conditions.
7. **Always unlock in `finally`** when using explicit locks.
8. **Use `volatile` for simple flags** (single writer, multiple readers).
9. **Use `AtomicXxx`** for counter/reference updates without locking.
10. **Always restore `InterruptedException`** — call `Thread.currentThread().interrupt()`.
11. **Use `ConcurrentHashMap`** instead of `HashMap` or `Hashtable`.
12. **Call `ThreadLocal.remove()`** in thread pools to prevent memory leaks.
13. **Prefer `notifyAll()`** over `notify()` unless you're certain all waiters are equivalent.
14. **Use immutable value objects** passed between threads — no synchronization needed.
15. **Profile before optimizing** — premature optimization of concurrency code leads to bugs.

---

## Summary Table

| Topic | Key Classes |
|-------|------------|
| Thread lifecycle | `Thread`, `Runnable`, `Callable` |
| Synchronization | `synchronized`, `ReentrantLock`, `ReadWriteLock`, `StampedLock` |
| Visibility | `volatile`, JMM, happens-before |
| Communication | `wait/notify`, `Condition`, `BlockingQueue` |
| Concurrent Collections | `ConcurrentHashMap`, `CopyOnWriteArrayList`, `ArrayBlockingQueue` |
| Thread Pools | `ExecutorService`, `ThreadPoolExecutor`, `ScheduledExecutorService` |
| Async | `Future`, `CompletableFuture`, `ForkJoinPool` |
| Atomic | `AtomicInteger`, `AtomicReference`, `LongAdder`, CAS |
| Synchronizers | `CountDownLatch`, `CyclicBarrier`, `Semaphore`, `Phaser` |
| Problems | Deadlock, Livelock, Starvation, Race Condition |
| Modern Java | Virtual Threads, Structured Concurrency, VarHandle |

