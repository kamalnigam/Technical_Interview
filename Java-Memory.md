# 100 Java Memory Model & Garbage Collection Interview Questions & Answers

> Covers: JVM Architecture, Heap/Stack, Java Memory Model (JMM), GC Algorithms,
> Garbage Collectors (Serial, Parallel, CMS, G1, ZGC, Shenandoah),
> JVM Tuning, Memory Leaks, Diagnostics, References, and Advanced Topics.

---

## SECTION 1: JVM Architecture & Memory Areas (Q1-Q10)

---

### Q1. What are the main components of the JVM?

**Answer:**

```
+--------------------------------------------------+
|                     JVM                          |
|  +----------------+  +-----------------------+  |
|  | Class Loader   |  |  Execution Engine     |  |
|  | Subsystem      |  | (Interpreter + JIT +  |  |
|  +----------------+  |  GC)                  |  |
|                      +-----------------------+  |
|  +------------------------------------------+  |
|  |          Runtime Data Areas               |  |
|  | [Method Area][Heap][Stack][PC][NMS]       |  |
|  +------------------------------------------+  |
|  +------------------------------------------+  |
|  |     Native Method Interface (JNI)         |  |
|  +------------------------------------------+  |
+--------------------------------------------------+
```

| Component | Role |
|-----------|------|
| **Class Loader** | Loads `.class` files; Bootstrap → Extension → Application |
| **Runtime Data Areas** | Memory regions used during execution |
| **Execution Engine** | Interprets bytecode or JIT-compiles it to native code |
| **GC** | Reclaims unused heap memory automatically |
| **JNI** | Interface to native (C/C++) libraries |

---

### Q2. What are the JVM Runtime Data Areas?

**Answer:**

| Area | Per-thread or Shared | Stores |
|------|---------------------|--------|
| **PC Register** | Per-thread | Address of current bytecode instruction |
| **JVM Stack** | Per-thread | Stack frames (local vars, operand stack, references) |
| **Native Method Stack** | Per-thread | Native method invocations |
| **Heap** | Shared (all threads) | All objects and arrays |
| **Method Area** | Shared (all threads) | Class metadata, static fields, constant pool |

> **Memory errors:**
> - `StackOverflowError` — JVM Stack exhausted (deep recursion)
> - `OutOfMemoryError: Java heap space` — Heap full
> - `OutOfMemoryError: Metaspace` — Method area (Metaspace) full

---

### Q3. What is the JVM Stack and what does it contain?

**Answer:**

Each thread has its own **JVM Stack**. Each method invocation creates a new **Stack Frame** containing:

```
Thread Stack
+-----------------------+
| Frame: methodC()      |  ← current frame (top)
|  local vars           |
|  operand stack        |
|  frame data / ref     |
+-----------------------+
| Frame: methodB()      |
+-----------------------+
| Frame: methodA()      |
+-----------------------+
| Frame: main()         |  ← bottom
+-----------------------+
```

- **Local Variable Array** — `this`, method parameters, local variables
- **Operand Stack** — working area for computations
- **Frame Data** — reference to constant pool, return address

> Stack frame is created on method entry and destroyed on exit.

---

### Q4. What is the Heap? How is it structured?

**Answer:**

The **Heap** is the runtime data area shared by all threads where objects are allocated.

```
Heap
+-----------------------------------------------------+
| Young Generation                  | Old Generation  |
| +----------+--------+-----------+ |                 |
| |  Eden    | S0     | S1        | |   (Tenured)     |
| |  Space   | (From) | (To)      | |                 |
| +----------+--------+-----------+ |                 |
+-----------------------------------------------------+
```

- **Young Generation** — newly created objects; GC here is called **Minor GC** (fast)
  - **Eden** — new objects allocated here first
  - **Survivor 0 (S0) / Survivor 1 (S1)** — objects that survived previous Minor GCs
- **Old Generation (Tenured)** — long-lived objects promoted from Young Gen; GC here is **Major/Full GC** (slower)

---

### Q5. What is the Method Area (Metaspace)?

**Answer:**

The **Method Area** stores per-class data:
- Class metadata (name, superclass, interface list)
- Static fields
- Runtime Constant Pool (string literals, symbolic references)
- Method bytecodes and constructors

**PermGen (Java 7 and before):** Fixed-size area on the heap → caused `OutOfMemoryError: PermGen space`.

**Metaspace (Java 8+):** Moved off-heap (native memory) → grows dynamically.

```bash
# Limit Metaspace size
-XX:MaxMetaspaceSize=256m

# Set initial size
-XX:MetaspaceSize=128m
```

> Without `-XX:MaxMetaspaceSize`, Metaspace grows unbounded (until OS limit).

---

### Q6. What is the difference between Stack and Heap memory?

**Answer:**

| Aspect | Stack | Heap |
|--------|-------|------|
| Storage | Primitive values, local vars, references | Objects, arrays |
| Thread | Per-thread (private) | Shared across all threads |
| Allocation | Automatic (LIFO on method calls) | Dynamic (by `new`) |
| Deallocation | Automatic (on method return) | By GC |
| Speed | Faster | Slower |
| Size | Small (default 512KB–1MB) | Large (configured via `-Xmx`) |
| Error | `StackOverflowError` | `OutOfMemoryError` |

```java
void method() {
    int x = 5;           // x lives on Stack
    String s = new String("hi"); // reference 's' on Stack; object on Heap
}
// When method returns, x and 's' are popped; object may be GC'd
```

---

### Q7. What is the PC (Program Counter) Register?

**Answer:**

Each JVM thread has its own **PC Register** — a small memory area that holds the address of the **currently executing bytecode instruction**.

- For a Java method: PC holds the JVM instruction address.
- For a native method: PC is **undefined** (native code runs outside JVM).

The PC is used by the execution engine to know which instruction to execute next. It increments after each instruction (or jumps on branch/goto instructions).

> **Space:** Each PC Register is typically one machine word (4 or 8 bytes). It never causes `OutOfMemoryError`.

---

### Q8. What is the Native Method Stack?

**Answer:**

The **Native Method Stack** supports execution of **native methods** (written in C/C++ called via JNI). It is equivalent to the JVM Stack but for native code.

- Created per thread.
- May or may not be implemented separately from the JVM Stack (depends on JVM implementation).
- Can throw `StackOverflowError` / `OutOfMemoryError` just like JVM Stack.

```java
// Native method declaration
public class NativeExample {
    static { System.loadLibrary("mylib"); }
    public native void nativeMethod(); // executed on Native Method Stack
}
```

---

### Q9. What is a Class Loader? How does the class loading hierarchy work?

**Answer:**

Class Loaders load `.class` files into the JVM. They follow a **delegation model**:

```
Bootstrap ClassLoader  (loads rt.jar / JDK core classes)
         |
Extension ClassLoader  (loads lib/ext/*.jar)
         |
Application ClassLoader (loads classes from classpath)
         |
Custom ClassLoader (optional)
```

**Delegation principle:** Before loading a class, the class loader delegates to its parent. Only loads it if the parent cannot.

**Class loader events:**
1. **Loading** — read `.class` file
2. **Linking** — verify, prepare (allocate static fields), resolve (symbolic references)
3. **Initialization** — run static initializers

> `ClassCastException` can occur if the same class is loaded by two different class loaders — JVM treats them as different types!

---

### Q10. What is String Pool (String Intern Pool)?

**Answer:**

The **String Pool** (String Intern Pool) is a special cache in the **Heap** (moved from PermGen to Heap in Java 7) that stores unique string literals.

```java
String s1 = "hello";           // goes into String Pool
String s2 = "hello";           // reuses same pool entry
String s3 = new String("hello"); // creates new Heap object (NOT in pool)

System.out.println(s1 == s2);  // true  (same pool reference)
System.out.println(s1 == s3);  // false (different objects)
System.out.println(s1.equals(s3)); // true (same content)

// Manual interning
String s4 = s3.intern();       // returns pool reference
System.out.println(s1 == s4);  // true
```

> **Java 7+:** String Pool is in the Heap, not PermGen — can be GC'd when no references exist.

---

## SECTION 2: Heap Memory Deep Dive (Q11-Q20)

---

### Q11. What is the Generational Hypothesis and why is GC generational?

**Answer:**

The **Generational Hypothesis** (empirically observed):
1. **Most objects die young** — a large proportion of objects become unreachable very quickly (e.g., temporary variables, loop objects).
2. **Old objects rarely reference young objects** — inter-generational references are rare.

**Why generational GC helps:**
- Collect the Young Generation frequently (Minor GC) — cheap because it's small and most objects are garbage.
- Collect the Old Generation rarely (Major/Full GC) — expensive but infrequent.
- This dramatically reduces pause times compared to a single-generation GC.

---

### Q12. How does object allocation work in the Young Generation?

**Answer:**

```
Minor GC cycle:
1. New objects allocated in Eden
2. When Eden fills → Minor GC triggered
3. Live objects in Eden + S0 → copied to S1
4. S0 and S1 swap roles (From/To)
5. Age counter incremented for survivors
6. Objects reaching max age (default 15) → promoted to Old Gen
```

**TLAB (Thread-Local Allocation Buffer):**
- Each thread has a private buffer in Eden to avoid synchronization on every `new`.
- Allocation is just a **pointer bump** — O(1) and extremely fast.

```bash
-XX:+UseTLAB           # enabled by default
-XX:TLABSize=512k      # set TLAB size
```

---

### Q13. What is Object Aging and Promotion?

**Answer:**

Each object has an **age counter** (stored in the object header — 4 bits):
- Starts at 0 in Eden.
- Incremented by 1 after each Minor GC it survives.
- When age reaches the **tenuring threshold** (default 15), the object is **promoted** to Old Generation.

```bash
# View/set tenuring threshold
-XX:MaxTenuringThreshold=15

# Adaptive: JVM adjusts threshold dynamically
-XX:+UseAdaptiveSizePolicy  # default on
```

**Early promotion:** If a Survivor space is too full, objects may be promoted early regardless of age.

---

### Q14. What is the difference between Minor GC, Major GC, and Full GC?

**Answer:**

| GC Type | Collects | Trigger | Stop-the-world? |
|---------|---------|---------|----------------|
| **Minor GC** | Young Generation only | Eden space full | Yes (short) |
| **Major GC** | Old Generation only | Old Gen low on space | Yes (long) |
| **Full GC** | Entire heap (Young + Old + Metaspace) | Explicit `System.gc()`, promotion failure, CMS failure | Yes (longest) |

> **Key:** Minor GC is fast because Young Gen is small and most objects are garbage (just copy the survivors). Major/Full GC is slow because Old Gen is large and requires tracing many live objects.

---

### Q15. What is Object Header and how much memory does a Java object use?

**Answer:**

Every Java object has a **header** (before its fields):

| Part | HotSpot 64-bit |
|------|---------------|
| **Mark Word** | 8 bytes — GC age, lock state, hash code, GC marks |
| **Class Pointer** | 4 bytes (with compressed oops) or 8 bytes |
| **Array Length** | 4 bytes (arrays only) |

**Minimum object size:** 16 bytes (header + padding alignment to 8 bytes).

```java
// Example memory layout
new Object()           // 16 bytes (8 mark + 4 class + 4 padding)
new int[0]             // 16 bytes (8 mark + 4 class + 4 length)
new int[10]            // 32 bytes (16 header + 40 data)
```

**Compressed OOPs** (`-XX:+UseCompressedOops`, default on 64-bit if heap < 32GB):
- Compresses 8-byte references to 4 bytes — saves significant memory.

---

### Q16. What is Compressed OOPs (Ordinary Object Pointers)?

**Answer:**

On 64-bit JVMs, object references would normally be 8 bytes. **Compressed OOPs** encode heap addresses in 32 bits by exploiting object alignment (8-byte aligned → shift by 3 bits = 35-bit address space = 32GB).

```bash
-XX:+UseCompressedOops   # default ON for heap < 32GB
-XX:-UseCompressedOops   # disable (forced on heap > 32GB)
```

**Effect:** Cuts memory usage by 30–50% for object-heavy workloads (fewer bits per reference).

**Class Pointer Compression:**
```bash
-XX:+UseCompressedClassPointers  # default ON with UseCompressedOops
```

> If you set `-Xmx` > 32GB, compressed OOPs disable automatically — you may use more memory than expected!

---

### Q17. What is TLAB (Thread-Local Allocation Buffer) and why is it important?

**Answer:**

Without TLAB, every `new` allocation would require synchronization on the Eden pointer — a bottleneck in multi-threaded apps.

**TLAB:** Each thread pre-allocates a private chunk of Eden. Allocations are a simple **pointer bump** with no synchronization:

```
Thread-1 TLAB: [         used         |     free     ]
                                        ^ bump pointer
```

- When TLAB is full → thread gets a new TLAB (requires brief sync).
- Large objects that don't fit in TLAB → allocated directly in Eden (with sync).

**Performance:** `new Object()` is typically ~1ns — comparable to `malloc()` in C.

```bash
-XX:TLABSize=256k          # fixed size
-XX:+ResizeTLAB            # adaptive sizing (default)
-XX:+PrintTLAB             # log TLAB statistics
```

---

### Q18. What causes an `OutOfMemoryError: Java heap space`?

**Answer:**

Thrown when the JVM **cannot allocate a new object** because there's not enough contiguous free heap space, even after GC.

**Common causes:**
1. **Memory leak** — objects held by live references (e.g., static collections, cache without eviction).
2. **Heap too small** — increase `-Xmx`.
3. **Too many large objects** — large arrays, file buffers loaded entirely into memory.
4. **Thread explosion** — thousands of threads each with stack + thread-local objects.
5. **String interning** — large numbers of strings `.intern()`'d.

**Diagnosis:**
```bash
# Add to JVM flags
-XX:+HeapDumpOnOutOfMemoryError
-XX:HeapDumpPath=/tmp/heapdump.hprof

# Then analyze with Eclipse MAT or jhat
```

---

### Q19. What is the difference between `System.gc()` and GC running automatically?

**Answer:**

`System.gc()` (and `Runtime.getRuntime().gc()`) is a **suggestion** to the JVM to run GC. The JVM may ignore it.

```java
System.gc(); // hint — JVM may or may not actually GC
```

| Aspect | Automatic GC | `System.gc()` |
|--------|:---:|:---:|
| Triggered by | Memory pressure | Programmer request |
| Guaranteed to run | No (but JVM must eventually collect) | No |
| Causes Full GC | Often just Minor GC | Usually triggers Full GC |
| Production use | Essential | Almost always a bad idea |

**Why `System.gc()` is bad:**
- Typically triggers a **Full GC** — long stop-the-world pause.
- Use `-XX:+DisableExplicitGC` to ignore it (useful when libraries call it).

---

### Q20. What is the difference between `-Xms`, `-Xmx`, `-Xmn`, and `-Xss`?

**Answer:**

| Flag | Meaning |
|------|---------|
| `-Xms512m` | **Initial heap size** — JVM starts with this much heap |
| `-Xmx4g` | **Maximum heap size** — JVM will never exceed this |
| `-Xmn256m` | **Young Generation size** — sets Eden + Survivor spaces |
| `-Xss512k` | **Thread stack size** — each thread's stack |

```bash
# Example production settings
java -Xms2g -Xmx2g -Xmn512m -Xss256k -jar app.jar
```

> **Best Practice:** Set `-Xms == -Xmx` in production to avoid heap resizing overhead (which triggers GC). The JVM won't dynamically grow/shrink — predictable memory.

---

## SECTION 3: Java Memory Model / JMM (Q21-Q30)

---

### Q21. What is the Java Memory Model (JMM)?

**Answer:**

The **JMM** is a specification (part of the Java Language Specification) that defines:
1. **How threads interact through memory** (visibility rules).
2. **What optimizations** (reordering) compilers, JVMs, and CPUs are allowed to make.
3. **Guarantees** programmers can rely on for multi-threaded correctness.

**The Problem:** Modern hardware has CPU caches, and compilers/CPUs reorder instructions for performance. Without rules, one thread's writes might never be visible to another thread.

**The Solution:** JMM defines **happens-before** relationships — if A happens-before B, then writes of A are guaranteed visible to B.

---

### Q22. What is the happens-before relationship in JMM?

**Answer:**

A **happens-before (HB)** relationship between two actions means: all memory writes of the first action are guaranteed to be visible to the second action.

**Rules that establish happens-before:**

| Rule | HB Relationship |
|------|----------------|
| **Program order** | Within a thread, each action HB the next |
| **Monitor unlock** | Unlock of monitor HB subsequent lock of same monitor |
| **Volatile write** | Write to `volatile` var HB subsequent read of same var |
| **Thread start** | `Thread.start()` call HB any action in started thread |
| **Thread join** | All actions in thread HB `Thread.join()` returns |
| **Transitivity** | If A HB B and B HB C, then A HB C |
| **Object init** | Static initializers HB first use of class |

---

### Q23. What is safe publication of objects?

**Answer:**

An object is **safely published** when it's made visible to other threads in a way that guarantees they see its fully initialized state.

**Unsafe publication:**
```java
// UNSAFE — another thread may see obj with uninitialized fields!
public Object obj;
obj = new Object(); // not volatile, not synchronized
```

**Safe publication mechanisms:**
1. Initialize in a **`static` field initializer** (class init is guaranteed by JVM).
2. Store in a **`volatile` field** — volatile write HB subsequent reads.
3. Store in a **final field** — JMM guarantees final fields are visible after constructor returns.
4. Store via **`synchronized`** block before sharing.
5. Use **`AtomicReference`** or other concurrent utilities.

```java
// Safe — final guarantees visibility
class SafePoint {
    final int x, y;
    SafePoint(int x, int y) { this.x = x; this.y = y; }
}
```

---

### Q24. What does the `final` keyword guarantee in the JMM?

**Answer:**

The JMM provides a special **final field guarantee**: if an object's constructor completes normally (no escape of `this`), then all threads that see the object reference will also see the correctly initialized values of all `final` fields — **without any synchronization**.

```java
class ImmutablePoint {
    final int x;
    final int y;
    ImmutablePoint(int x, int y) {
        this.x = x;   // JMM guarantees: any thread seeing this object
        this.y = y;   // will see x and y fully initialized
    }
}
```

> **Warning: `this` escape** — if you pass `this` to another thread inside the constructor, the final field guarantee is broken:
```java
ImmutablePoint(int x, int y) {
    cache.put(this);  // UNSAFE: y not yet initialized!
    this.x = x;
    this.y = y;
}
```

---

### Q25. What is the difference between memory visibility and atomicity in JMM?

**Answer:**

| Concept | Definition | Guaranteed by |
|---------|-----------|--------------|
| **Visibility** | A write by Thread A is seen by Thread B | `volatile`, `synchronized`, `AtomicXxx` |
| **Atomicity** | An operation is indivisible — no partial state visible | `synchronized`, `AtomicXxx` |

```java
volatile long counter = 0;

counter++;  
// NOT atomic! Even with volatile.
// Step 1: READ counter (atomic on 64-bit, but now...)
// Step 2: INCREMENT
// Step 3: WRITE back
// — another thread can interleave between steps

// Fix: use AtomicLong or synchronized
```

> **Note on `long`/`double`:** In the JMM, writes to non-volatile `long` and `double` (64-bit) are NOT guaranteed to be atomic on 32-bit JVMs. Use `volatile long` or `AtomicLong`.

---

### Q26. What is the JMM's view of `volatile` reads and writes?

**Answer:**

The JMM defines the following for `volatile`:
- **Write** → flushes the value to main memory + acts as a **store barrier** (all preceding writes are also flushed).
- **Read** → loads the value from main memory + acts as a **load barrier** (all subsequent reads see fresh values).

```
Before volatile write → all prior writes are committed to main memory
After volatile read   → all subsequent reads see latest values
```

**Formally:**
- A volatile write **W** to variable `v` happens-before any subsequent volatile read **R** of the same variable `v`.
- This makes all actions before W visible to all actions after R.

---

### Q27. What is instruction reordering? Can it happen across memory barriers?

**Answer:**

**Instruction reordering** — compilers and CPUs rearrange instructions to improve performance, as long as single-threaded behavior is preserved.

**Types:**
1. **Compiler reordering** — JIT rearranges bytecode.
2. **CPU reordering** — out-of-order execution, store buffers.

```java
// Compiler/CPU may reorder these (single-threaded, identical result):
a = 1;     // may execute after b = 2
b = 2;
```

**Memory barriers prevent reordering:**
- `volatile` write: no store can be moved AFTER the volatile write.
- `volatile` read: no load can be moved BEFORE the volatile read.
- `synchronized` block: full barrier on entry (acquire) and exit (release).

```
[loads] → [volatile READ] → [loads/stores]    // reads after barrier see fresh values
[loads/stores] → [volatile WRITE] → [stores]  // writes before barrier are committed
```

---

### Q28. What is the difference between sequential consistency and the JMM?

**Answer:**

**Sequential Consistency** — the most intuitive memory model: all operations appear to execute in a single global order that is consistent with each thread's program order.

**JMM is weaker than sequential consistency** — it allows reordering between threads unless happens-before relationships are established.

| Model | Constraint | Performance |
|-------|-----------|-------------|
| Sequential Consistency | All operations globally ordered | Slowest (max synchronization) |
| JMM | Only HB-related writes guaranteed visible | Faster (allows optimizations) |

JMM gives programmers the tools (`volatile`, `synchronized`) to establish the HB relationships they need, while allowing the JVM to optimize the rest.

---

### Q29. What is a data race in JMM terms?

**Answer:**

A **data race** occurs when:
1. Two threads access the same variable concurrently.
2. At least one access is a **write**.
3. The accesses are **not ordered** by a happens-before relationship.

Programs with data races have **undefined behavior in the JMM** — the JVM may exhibit any result, including:
- Returning stale values.
- Seeing partially constructed objects.
- Different behavior on different runs or JVM implementations.

```java
// DATA RACE — no HB between Thread 1's write and Thread 2's read
int x = 0;
Thread 1: x = 42;
Thread 2: print(x); // may see 0, 42, or garbage value
```

**Fix:** Establish HB via `volatile x`, `synchronized`, or `AtomicInteger`.

---

### Q30. What is the JMM's treatment of `synchronized`?

**Answer:**

`synchronized` establishes **two happens-before relationships**:

1. **Monitor unlock HB monitor lock:** All writes before `unlock()` are visible to anyone who subsequently `lock()`s the same monitor.
2. **Mutual exclusion:** Only one thread inside a `synchronized` block at a time.

```java
int value = 0;

synchronized void write(int v) {
    value = v;
}   // UNLOCK: all writes above are committed

synchronized int read() {
    return value; // LOCK: sees all writes before the unlock
}
```

This means: if Thread A calls `write(42)` and Thread B subsequently calls `read()`, Thread B is **guaranteed to see 42**.

---

## SECTION 4: Garbage Collection Fundamentals (Q31-Q40)

---

### Q31. What is Garbage Collection and why is it needed?

**Answer:**

**Garbage Collection (GC)** automatically reclaims heap memory occupied by objects that are **no longer reachable** by any live thread.

**Why needed:**
- Manual memory management (C/C++) is error-prone: dangling pointers, double-frees, memory leaks.
- Java provides safety and programmer productivity at the cost of GC overhead.

**GC Process (high level):**
1. **Mark** — identify all live (reachable) objects starting from GC roots.
2. **Sweep/Compact/Copy** — reclaim memory from dead objects.

---

### Q32. What are GC Roots?

**Answer:**

**GC Roots** are the starting points for reachability analysis. Any object reachable from a GC root (directly or transitively) is **live** and will not be collected.

**GC Root types:**
1. **JVM Stack variables** — local variables and parameters in active methods.
2. **Static fields** — class-level variables.
3. **JNI References** — references held by native code.
4. **Active threads** — the thread objects themselves.
5. **System classes** — classes loaded by Bootstrap ClassLoader.
6. **Monitor locks** — objects held by synchronized blocks.

```java
public class Main {
    static Object root = new Object(); // GC root (static)

    public static void main(String[] args) {
        Object local = new Object(); // GC root (stack)
        // Both 'root' and 'local' are GC roots — their objects will not be collected
    }
}
```

---

### Q33. What is the difference between reachable, finalizable, and unreachable objects?

**Answer:**

```
Strongly reachable → Softly reachable → Weakly reachable → Phantomly reachable → Unreachable
```

| State | Definition | GC behavior |
|-------|-----------|-------------|
| **Strongly reachable** | Reachable via strong references from GC root | Not collected |
| **Softly reachable** | Only via `SoftReference` | Collected when JVM needs memory |
| **Weakly reachable** | Only via `WeakReference` | Collected at next GC |
| **Phantomly reachable** | Only via `PhantomReference`; finalization done | Collected after enqueue |
| **Finalizable** | Not reachable but has `finalize()` pending | Queued for finalization then collected |
| **Unreachable** | No path from any GC root | Collected immediately |

---

### Q34. What is Stop-the-World (STW) pause?

**Answer:**

A **Stop-the-World** pause is when the JVM pauses **all application threads** to perform a GC operation safely. During STW:
- No Java code runs.
- GC threads do their work.
- Application is completely unresponsive.

**Why STW is needed:**
- Moving objects (compaction/copying) would be unsafe if application threads are still accessing them.
- Tracing the object graph requires a stable snapshot.

```
Timeline:
[App] [App] [App] ---- STW PAUSE ---- [App] [App] [App]
                   |--GC Work--|
```

**Goal of modern GCs:** Minimize or eliminate STW pauses using concurrent/parallel GC phases.

---

### Q35. What is a Safepoint?

**Answer:**

A **Safepoint** is a point in the execution of a thread where the JVM can safely inspect or modify the thread's state (e.g., for GC).

At a safepoint:
- All thread references are in known locations (stack frames are inspected).
- The GC can safely enumerate and trace live objects.

**Safepoint examples:** Method returns, backward branches in loops, JNI calls.

**STW mechanism:**
1. JVM requests "stop at next safepoint."
2. All threads reach their next safepoint and pause.
3. GC runs.
4. All threads resume.

```bash
-XX:+PrintSafepointStatistics      # log safepoint info
-XX:+SafepointTimeout              # timeout if threads take too long to reach safepoint
```

> **Long-to-safepoint problem:** A thread in a tight counted loop or native code may take a long time to reach a safepoint, delaying GC.

---

### Q36. What is the Mark-and-Sweep algorithm?

**Answer:**

**Mark-and-Sweep** is the foundational GC algorithm:

**Phase 1 — Mark:**
- Start from GC roots.
- Traverse all reachable objects, marking each as "live."

**Phase 2 — Sweep:**
- Scan the entire heap.
- Any unmarked object → garbage → memory reclaimed.

```
Before:  [A*] [B ] [C*] [D ] [E*]   (* = live)
Mark:    [A✓] [B ] [C✓] [D ] [E✓]
Sweep:   [A ] [--] [C ] [--] [E ]   (B and D freed)
```

**Problems:**
- **Fragmentation:** Free memory is scattered in small holes → may not fit large objects.
- **Stop-the-world:** Both phases typically pause all threads.

---

### Q37. What is the Mark-Compact algorithm?

**Answer:**

**Mark-Compact** adds a compaction phase after marking to eliminate fragmentation:

**Phase 1 — Mark:** Identify live objects (same as Mark-Sweep).
**Phase 2 — Compact:** Slide all live objects to one end of the heap:

```
Before:  [A*] [  ] [C*] [  ] [E*]
Compact: [A*][C*][E*][         ]
                      ^--- all free space is contiguous
```

**Advantages:**
- No fragmentation — all free space is contiguous.
- Fast allocation (simple pointer bump).

**Disadvantages:**
- Slower than Sweep — requires updating all references to moved objects.
- Longer STW pauses.

---

### Q38. What is the Copying (Cheney) algorithm?

**Answer:**

**Copying GC** divides the heap into two equal halves (**From-space** and **To-space**):

1. Allocate from **From-space** (pointer bump).
2. When From-space is full → GC:
   - Copy all live objects to **To-space** (compacted).
   - Swap roles (To-space becomes new From-space).
3. Old From-space is now entirely free.

```
From: [A*] [B ] [C*] [D ] [E*]   (* = live)
To:   [empty                  ]

After:
From: [                       ]   (entirely free)
To:   [A*] [C*] [E*]             (live objects, compacted)
```

**Advantages:** Fast allocation (pointer bump), no fragmentation, no sweep needed.
**Disadvantages:** Only 50% of heap usable at a time, poor for large heaps.

> Used in **Young Generation** (Eden + Survivor spaces — essentially a copying collector).

---

### Q39. What is the Card Table and Remembered Set?

**Answer:**

**Problem:** When GC collects only the Young Generation, it must know if any Old Gen object references a Young Gen object (cross-generational pointer). Without this, live young objects reachable only from old gen would be incorrectly collected.

**Card Table:**
- The heap is divided into **cards** (typically 512 bytes each).
- A **card table** (byte array) tracks which cards contain "dirty" writes (a reference to Young Gen was stored).

```
Old Gen: [card0][card1][card2][card3]...
CardTbl: [  0 ][  1 ][  0 ][  1 ]...  (1 = dirty, contains cross-gen ref)
```

**Remembered Set (G1/ZGC):**
- More precise than card table — tracks per-region cross-region references.
- Used by G1 to find all references into a collection set.

---

### Q40. What is a Reference Queue and how is it used in GC?

**Answer:**

A `ReferenceQueue` is used with soft/weak/phantom references. When the GC determines an object's reference is enqueued (about to be / has been collected), it places the reference object into the queue.

```java
ReferenceQueue<Object> queue = new ReferenceQueue<>();
WeakReference<Object> ref = new WeakReference<>(new Object(), queue);

// Force GC (demo)
System.gc();

// Poll the queue to find collected references
Reference<?> enqueued = queue.poll();
if (enqueued != null) {
    System.out.println("Object was GC'd, cleanup can happen here");
}
```

**Use cases:**
- Implementing weak-key caches (like `WeakHashMap`).
- Resource cleanup (more reliable than `finalize()`).
- `Cleaner` API (Java 9+) uses phantom references + a reference queue.

---

## SECTION 5: GC Algorithms (Q41-Q50)

---

### Q41. What are the main GC algorithm strategies and their trade-offs?

**Answer:**

| Algorithm | Approach | Fragmentation | Pause | Throughput |
|-----------|---------|:---:|:---:|:---:|
| Mark-Sweep | Mark live, sweep dead | Yes | Long | High |
| Mark-Compact | Mark live, slide to one end | No | Longest | Medium |
| Copying | Copy live to new space | No | Medium | High |
| Generational | Apply different algos per generation | Minimal | Short (usually) | Very High |
| Incremental | Small GC steps interleaved with app | Minimal | Very short | Medium |
| Concurrent | GC runs with app threads | No | Near-zero | Lower (GC competes) |

---

### Q42. What is a Concurrent vs Parallel GC?

**Answer:**

| Term | Meaning |
|------|---------|
| **Parallel GC** | Uses multiple GC threads (but still STW) — faster GC work |
| **Concurrent GC** | GC threads run **simultaneously** with application threads — reduces pause time |

```
Parallel GC (still STW):
App: ---- PAUSE ---- (GC uses 4 threads in parallel) ---- run ----

Concurrent GC (concurrent marking):
App: ---- run ---- | concurrent GC | ---- short STW ---- run ----
                   |  app + GC run together  |
```

Most modern GCs are **both**: concurrent marking phases + parallel GC threads for STW phases.

---

### Q43. What is a Promotion Failure in generational GC?

**Answer:**

**Promotion Failure** occurs when a Minor GC tries to promote objects from Young Gen to Old Gen, but **Old Gen doesn't have enough space**.

**Consequence:** The JVM falls back to a **Full GC** — collecting the entire heap. This is the most expensive GC event.

**Causes:**
- Old Gen too small for workload.
- Sudden spike in object allocation.
- Memory leak in Old Gen.

**Detection:**
```bash
-XX:+PrintGCDetails
# Look for: "[Full GC ... (Promotion failed)]"
```

**Fix:**
- Increase Old Gen size (increase `-Xmx` or reduce `-Xmn`).
- Fix memory leaks.
- Tune tenuring threshold.

---

### Q44. What is Concurrent Mode Failure (CMS-specific)?

**Answer:**

**Concurrent Mode Failure** is a CMS (Concurrent Mark-Sweep) GC failure. CMS collects the Old Gen concurrently (while the app runs). If the Old Gen fills up **while CMS is in progress** (before it finishes), CMS fails.

**Consequence:** CMS falls back to the single-threaded mark-compact algorithm (Serial Old GC) — a very long STW pause.

**Causes:**
- CMS too slow (started too late or not enough GC threads).
- Promotion rate too high.

**Fixes:**
```bash
-XX:CMSInitiatingOccupancyFraction=70  # start CMS earlier (at 70% Old Gen full)
-XX:+UseCMSInitiatingOccupancyOnly     # always use the above fraction (not adaptive)
```

---

### Q45. What is Floating Garbage in concurrent GC?

**Answer:**

**Floating Garbage** — objects that were live when the GC began its concurrent marking phase but became unreachable before the phase completed. The concurrent GC cannot reclaim them in the current cycle — they become "floating garbage" collected in the next cycle.

```
Timeline:
t=0: GC starts marking.  Object A is live (referenced by B).
t=1: App thread sets B.ref = null (A becomes unreachable).
t=2: GC finishes — A was already marked LIVE (not reclaimed this cycle).
t=3: Next GC cycle — A is reclaimed.
```

All concurrent collectors (CMS, G1, ZGC) have floating garbage. It's an accepted trade-off for reduced pause times.

---

### Q46. What is an Incremental GC and why was it introduced?

**Answer:**

An **Incremental GC** breaks up GC work into small increments interleaved with application execution — reducing individual pause duration at the cost of overall GC throughput.

```
Traditional:  [App]---[LONG PAUSE]---[App]
Incremental:  [App][short pause][App][short pause][App][short pause][App]
```

The JVM's original **CMS (Concurrent Mark-Sweep)** and **G1** are examples of concurrent/incremental approaches. This was motivated by real-time and interactive applications that cannot tolerate long pauses.

Modern GCs (ZGC, Shenandoah) go further by doing most work concurrently.

---

### Q47. What is Write Barrier in the context of GC?

**Answer:**

A **Write Barrier** is a small piece of code inserted by the JVM every time a reference field is written. It keeps GC data structures (card table, remembered set, etc.) accurate during concurrent GC.

```
// What your code does:
obj.field = ref;

// What JVM actually executes (simplified):
obj.field = ref;
writeBarrier(obj, ref);  // update card table or SATB queue
```

**Types:**
- **Pre-write barrier (SATB — Snapshot At The Beginning):** Used by G1. Records the old value before overwriting — enables concurrent marking.
- **Post-write barrier:** Updates the card table/remembered set with the new reference.
- **Load barrier:** Used by ZGC. Checks reference color on every object load.

---

### Q48. What is SATB (Snapshot-at-the-Beginning) in G1?

**Answer:**

**SATB** is G1's concurrent marking algorithm. It takes a **logical snapshot** of the object graph at the beginning of the marking phase and marks all objects live at that point.

**The Tri-color invariant:**
- **White** — not yet visited (candidate for collection).
- **Gray** — visited but not all children scanned.
- **Black** — fully visited (definitely live).

**SATB guarantee:** If an object was live at the start of marking, it's marked live (even if it becomes unreachable mid-mark). This causes floating garbage but prevents incorrect collection.

**Pre-write barrier:** Before `obj.field = ref`, the old value is logged in a SATB buffer so the original reference graph is preserved.

---

### Q49. What is Tri-color Marking?

**Answer:**

**Tri-color marking** is the algorithm used by concurrent GCs:

1. **Initial state:** All objects are **White** (unknown).
2. Mark GC roots **Gray** (reachable but children not scanned).
3. For each **Gray** object:
   - Mark all its references **Gray**.
   - Mark the object itself **Black** (all children processed).
4. When no **Gray** objects remain, **White** objects = garbage.

```
Start:  Root → [A=Gray] → [B=White] → [C=White]
Step 1: [A=Black] → [B=Gray] → [C=White]
Step 2: [A=Black] → [B=Black] → [C=Gray]
Step 3: [A=Black] → [B=Black] → [C=Black]
Result: No white objects → nothing is garbage (in this path)
```

**Invariant:** A black object must never point to a white object (write barrier enforces this).

---

### Q50. What is Region-based Heap Layout (used in G1)?

**Answer:**

G1 abandons the traditional Young/Old contiguous layout. Instead, the heap is divided into equal-sized **regions** (1–32 MB each):

```
+---+---+---+---+---+---+---+---+
| E | S | O | E | H | O | S | E |   E=Eden, S=Survivor, O=Old, H=Humongous
+---+---+---+---+---+---+---+---+
```

- **Eden, Survivor, Old regions** — logically the same roles, physically scattered.
- **Humongous regions** — for objects > 50% of region size; span multiple contiguous regions.
- G1 tracks **liveness** (live bytes percentage) per region.
- **Collection Set (CSet):** G1 picks the regions with the most garbage to collect first — **Garbage First**.

**Benefit:** Can collect only a subset of the heap in each GC cycle → predictable pause times.

---

## SECTION 6: Garbage Collectors (Q51-Q60)

---

### Q51. What is the Serial GC?

**Answer:**

The **Serial GC** uses a **single thread** for both Minor and Full GC. Suitable for single-core machines or very small heaps.

```bash
-XX:+UseSerialGC
```

**Behavior:**
- Minor GC: Serial copying collector (Young Gen).
- Full GC: Serial mark-compact (Old Gen).
- 100% STW — all GC work done in one thread.

**Use case:** Client JVMs, tiny apps, microcontainer environments with < 100MB heap.

**Not suitable for:** Multi-core servers, large heaps, latency-sensitive applications.

---

### Q52. What is the Parallel GC (Throughput Collector)?

**Answer:**

The **Parallel GC** uses **multiple GC threads** in parallel to reduce STW pause time. Still fully STW — just does the work faster.

```bash
-XX:+UseParallelGC         # parallel young + parallel old (Java 8 default)
-XX:ParallelGCThreads=8    # number of GC threads (default = CPU cores)
```

**Goal:** Maximize throughput (minimize total GC time percentage).
**Trade-off:** Pauses may be long but infrequent.

**When to use:**
- Batch processing, offline analytics, scientific computing.
- High throughput more important than low latency.

**Not suitable for:** Interactive apps, services with latency SLAs.

---

### Q53. What is CMS (Concurrent Mark-Sweep) GC?

**Answer:**

**CMS** does most of its work concurrently with the application to reduce pause times.

```bash
-XX:+UseConcMarkSweepGC    # deprecated in Java 9, removed in Java 14
```

**Phases:**
1. **Initial Mark (STW):** Mark objects directly from GC roots.
2. **Concurrent Mark:** Trace the object graph concurrently.
3. **Concurrent Preclean:** Process dirty card table entries concurrently.
4. **Remark (STW):** Fix up any references changed during concurrent mark.
5. **Concurrent Sweep:** Sweep dead objects concurrently.
6. **Concurrent Reset:** Reset GC data structures.

**Problems with CMS:**
- Does NOT compact — causes fragmentation over time.
- Concurrent Mode Failure (if Old Gen fills during concurrent marking).
- Higher CPU usage (GC competes with app).
- Deprecated in Java 9, removed in Java 14.

---

### Q54. What is G1 (Garbage-First) GC?

**Answer:**

**G1 GC** is the default GC from Java 9+. It targets both high throughput and low latency with predictable pause times.

```bash
-XX:+UseG1GC                           # default in Java 9+
-XX:MaxGCPauseMillis=200               # pause target (soft goal, default 200ms)
-XX:G1HeapRegionSize=16m              # region size (1-32MB)
```

**Key features:**
- Region-based heap (no fixed Young/Old layout).
- Concurrent marking + mixed collections.
- Compacts heap (no fragmentation).
- Pause target via `-XX:MaxGCPauseMillis`.

**GC cycle:**
1. **Young-only phase:** Minor GCs with STW (evacuate Eden/Survivor).
2. **Concurrent marking cycle:** Mark live objects (triggered when heap occupancy threshold hit).
3. **Mixed GC phase:** Collect both Young regions AND Old regions with most garbage.

---

### Q55. What is ZGC (Z Garbage Collector)?

**Answer:**

**ZGC** (Java 11+ experimental, Java 15+ production) is designed for **sub-millisecond pause times** regardless of heap size (tested up to 16TB).

```bash
-XX:+UseZGC                            # Java 15+ (production)
-XX:SoftMaxHeapSize=32g               # soft heap limit
```

**Key innovations:**
- **Load barriers** — ZGC inserts a barrier on every object reference load, not just writes.
- **Colored pointers** — ZGC encodes GC state in the upper bits of 64-bit pointers.
- Almost all GC work is **concurrent** (no STW marking, no STW compaction).
- Only **3 very short STW pauses** (typically < 1ms): initial mark, remap start, remap end.

**Trade-off:**
- Higher CPU overhead (load barriers, concurrent threads).
- Requires 64-bit JVM (colored pointers use high bits).
- Does not use compressed OOPs with heap > 32GB.

---

### Q56. What is Shenandoah GC?

**Answer:**

**Shenandoah** (Red Hat; available in OpenJDK) also targets sub-millisecond pauses, similar to ZGC.

```bash
-XX:+UseShenandoahGC
```

**Key difference from ZGC:**
- Uses **Brooks pointers** (forwarding pointer in object header) for concurrent compaction, rather than colored pointers.
- Both GCs do concurrent compaction — objects can move while app runs.

**Phases:**
1. Initial Mark (short STW)
2. Concurrent Mark
3. Final Mark (short STW)
4. Concurrent Evacuation (objects moved while app runs)
5. Update References (short STW)
6. Concurrent Cleanup

**Trade-offs:** Similar to ZGC — higher throughput overhead, excellent latency.

---

### Q57. What is Epsilon GC?

**Answer:**

**Epsilon GC** (Java 11+) is a **no-op GC** — it allocates memory but **never collects** it. When the heap is exhausted, the JVM terminates with `OutOfMemoryError`.

```bash
-XX:+UseEpsilonGC
```

**Use cases:**
1. **Performance testing:** Measure raw allocation cost without GC interference.
2. **Short-lived jobs:** Script-like programs that finish before heap is full.
3. **Latency testing:** Remove GC from the equation to isolate other latency sources.

> **Not for production use** unless you can guarantee heap won't be exhausted.

---

### Q58. How do you choose the right GC?

**Answer:**

| Workload | Recommended GC | JVM Flag |
|----------|---------------|----------|
| High throughput batch jobs | Parallel GC | `-XX:+UseParallelGC` |
| General-purpose server (default) | G1 GC | `-XX:+UseG1GC` (default Java 9+) |
| Low-latency (<10ms pauses) | G1 with tuning | `-XX:MaxGCPauseMillis=10` |
| Ultra-low latency (<1ms) | ZGC or Shenandoah | `-XX:+UseZGC` |
| Very large heaps (> 32GB) | ZGC | `-XX:+UseZGC` |
| Single-core / tiny heaps | Serial GC | `-XX:+UseSerialGC` |
| GC analysis / benchmarking | Epsilon GC | `-XX:+UseEpsilonGC` |

---

### Q59. What GC is the default in different Java versions?

**Answer:**

| Java Version | Default GC |
|-------------|-----------|
| Java 7 and earlier | Parallel GC (throughput) |
| Java 8 | Parallel GC |
| Java 9 – Java 21 | **G1 GC** |
| Java 21+ | G1 GC (ZGC is available and production-ready) |

```bash
# Verify active GC
java -XX:+PrintCommandLineFlags -version 2>&1 | grep -i gc
# or
java -Xlog:gc -version
```

---

### Q60. What is the difference between G1, ZGC, and Shenandoah?

**Answer:**

| Aspect | G1 | ZGC | Shenandoah |
|--------|:--:|:---:|:----------:|
| Default since | Java 9 | Java 15 (prod) | Not default |
| Max pause | 200ms (tunable) | < 1ms | < 1ms |
| Concurrent marking | Yes | Yes | Yes |
| Concurrent compaction | No (STW evacuation) | Yes | Yes |
| Mechanism | SATB, card table | Colored pointers, load barriers | Brooks pointers |
| Best for | Balanced throughput/latency | Ultra-low latency, huge heaps | Ultra-low latency |
| Min Java | 7 | 11 | 12 |

---

## SECTION 7: G1 & ZGC Deep Dive (Q61-Q70)

---

### Q61. How does G1 GC achieve predictable pause times?

**Answer:**

G1 uses **pause prediction** to meet the `-XX:MaxGCPauseMillis` target:

1. **Tracks GC statistics** per region (evacuation time, live data size).
2. **Builds a pause model** predicting how long it will take to collect each region.
3. **Selects a Collection Set (CSet)** — only collects regions that can be evacuated within the pause target.

```
Pause target: 200ms
G1 estimates:
  Region-1: 50ms, 80% garbage
  Region-2: 30ms, 70% garbage
  Region-3: 150ms, 60% garbage
CSet: Region-1 + Region-2 = 80ms (fits in 200ms target)
```

> **Important:** The pause target is a **soft goal**, not a hard guarantee. High allocation rates or large objects may cause overruns.

---

### Q62. What are Humongous Objects in G1?

**Answer:**

In G1, an object larger than **50% of the region size** is called a **Humongous Object**. It's allocated directly in the Old Generation in one or more contiguous **Humongous Regions**.

```bash
# Region size = 16MB → objects > 8MB = humongous
-XX:G1HeapRegionSize=16m
```

**Problems with Humongous Objects:**
- Allocated directly in Old Gen → not collected in Minor GC.
- Can cause premature Old Gen fullness → Full GC.
- Contiguous region requirement can cause fragmentation.
- Young Gen doesn't see them → skews generational behavior.

**Fix:**
- Increase region size to accommodate large objects.
- Avoid allocating large temporary arrays.

---

### Q63. What is a Mixed GC in G1?

**Answer:**

A **Mixed GC** in G1 collects both the **Young Generation** and selected **Old Generation regions** in the same GC pause.

**When triggered:** After a Concurrent Marking Cycle identifies Old Gen regions with significant garbage.

```
Concurrent marking identifies:
  Old Region A: 85% garbage
  Old Region B: 72% garbage
  Old Region C: 10% garbage

Mixed GC: Collects Young + Region A + Region B (highest garbage first)
```

**Goal:** Incrementally reclaim Old Gen space without a Full GC.

**Tuning:**
```bash
-XX:G1MixedGCCountTarget=8       # number of mixed GCs per cycle (default 8)
-XX:G1OldCSetRegionThresholdPercent=10  # max old regions per mixed GC
```

---

### Q64. What triggers a G1 Concurrent Marking Cycle?

**Answer:**

G1 starts a Concurrent Marking Cycle when the **heap occupancy** exceeds the **IHOP (Initial Heap Occupancy Percent)** threshold.

```bash
-XX:InitiatingHeapOccupancyPercent=45  # default 45%
# Start concurrent marking when heap is 45% full
```

**Adaptive IHOP (Java 9+):** G1 automatically adjusts IHOP based on recent allocation rate and marking time to ensure marking completes before Old Gen fills:

```bash
-XX:+G1UseAdaptiveIHOP  # default ON
```

**Concurrent Marking Cycle phases:**
1. Initial Mark (piggybacks on Minor GC — short STW)
2. Root Region Scanning (concurrent)
3. Concurrent Mark (concurrent)
4. Remark (STW — finalizes marking)
5. Cleanup (partially STW)

---

### Q65. What are Colored Pointers in ZGC?

**Answer:**

ZGC uses **colored pointers** — the upper bits of 64-bit object references encode GC metadata:

```
64-bit pointer:
[18 bits unused][4 bits GC metadata][42 bits actual address]

GC metadata bits:
- Marked0: object marked during marking phase 0
- Marked1: object marked during marking phase 1
- Remapped: object has been relocated, pointer updated
- Finalizable: only reachable via finalizer
```

**How it helps:**
- GC state is embedded in every pointer — no separate mark bitmap needed.
- Load barrier checks the color on every reference load → can detect stale references to relocated objects.

> Requires hardware support (virtual memory mapping tricks to hide the color bits from the application).

---

### Q66. What is the Load Barrier in ZGC?

**Answer:**

A **Load Barrier** is code inserted by ZGC on every object reference load (read of a reference field). It checks the pointer's color and heals the reference if needed.

```java
// What your code does:
Object obj = container.field;

// What ZGC executes (simplified):
Object obj = container.field;
if (bad_color(obj)) {
    obj = slow_path(obj); // find relocated object, update reference
}
```

**Slow path:** Looks up the forwarding table, returns the new address of the moved object, and updates `container.field` (heals the reference).

**vs Write Barrier (G1/CMS):** Write barriers only fire on writes; ZGC's load barrier fires on every reference read — more overhead but enables fully concurrent relocation.

---

### Q67. How does ZGC perform concurrent compaction?

**Answer:**

Traditional GCs (even G1) must pause all threads to move objects (otherwise app threads read stale references). ZGC solves this using **colored pointers + load barriers**:

1. **Concurrent Relocation:** GC copies live objects to new locations while app runs.
2. **Forwarding Table:** Maps old address → new address.
3. **Load Barrier:** When app reads a reference to an old location, the barrier detects the bad color, looks up the forwarding table, and returns/heals to the new address.

```
Step 1: Object A at addr 0x100. GC copies it to 0x200, records 0x100→0x200.
Step 2: App reads old ref (0x100). Load barrier fires.
Step 3: Barrier looks up: 0x100→0x200. Returns 0x200. Updates the field in memory.
Step 4: Subsequent reads of same field go directly to 0x200 (healed).
```

---

### Q68. What are the STW pauses in ZGC?

**Answer:**

ZGC has only **3 very short STW pauses** (typically < 1ms, O(GC roots) time — not O(heap size)):

| Pause | Purpose | Duration |
|-------|---------|---------|
| **Pause Mark Start** | Mark GC roots (threads stacks, JNI) | < 1ms |
| **Pause Mark End** | Flush SATB buffers, weak ref processing | < 1ms |
| **Pause Relocate Start** | Identify relocation set | < 1ms |

All other phases (concurrent marking, concurrent relocation, reference processing) happen concurrently. This is why ZGC's pause time doesn't grow with heap size.

---

### Q69. What is G1's Remark phase and why is it STW?

**Answer:**

The **Remark (Final Mark)** phase in G1 is a short STW pause at the end of concurrent marking. It:

1. Processes the **SATB (Snapshot-At-The-Beginning) buffers** — records of references that were overwritten during concurrent marking.
2. Finalizes the marking of all live objects.
3. Processes references (weak, soft, phantom).
4. Reclaims empty regions immediately.

**Why STW?** Concurrent marking may have missed some object updates due to app threads modifying references. The remark STW ensures the snapshot is complete and consistent before cleanup.

```bash
# Monitor remark pause:
-Xlog:gc*             # Java 9+ unified GC logging
# Look for: [GC pause (G1 Evacuation Pause)... (remark)]
```

---

### Q70. What is ZGC's Generational mode (Java 21)?

**Answer:**

Java 21 introduced **Generational ZGC** — adding Young/Old generational support to ZGC.

```bash
-XX:+UseZGC -XX:+ZGenerational   # Java 21+
```

**Why:** Most objects die young — collecting young objects frequently (cheap) avoids collecting the full heap. ZGC without generations must collect the entire heap each cycle (expensive for high allocation rates).

**Generational ZGC benefits:**
- Better throughput for allocation-heavy workloads.
- Still sub-millisecond pause times.
- Better CPU efficiency (doesn't scan entire heap for short-lived objects).

---

## SECTION 8: JVM Tuning & GC Flags (Q71-Q80)

---

### Q71. What are the most important GC tuning flags?

**Answer:**

**Heap sizing:**
```bash
-Xms4g                           # initial heap (set = Xmx for production)
-Xmx4g                           # max heap
-Xmn1g                           # young gen size (or use -XX:NewRatio)
-XX:NewRatio=2                   # old:young = 2:1 (young = 1/3 heap)
```

**G1 tuning:**
```bash
-XX:+UseG1GC
-XX:MaxGCPauseMillis=200         # pause target
-XX:G1HeapRegionSize=16m        # region size (1-32MB, power of 2)
-XX:InitiatingHeapOccupancyPercent=45
-XX:G1ReservePercent=10          # headroom to reduce promotion failure
```

**ZGC tuning:**
```bash
-XX:+UseZGC
-XX:SoftMaxHeapSize=3g           # soft heap limit (GC more aggressively below this)
-XX:ConcGCThreads=4              # concurrent GC threads
```

**GC threads:**
```bash
-XX:ParallelGCThreads=8          # STW GC threads (default = CPU cores)
-XX:ConcGCThreads=4              # concurrent GC threads (default = ParallelGCThreads/4)
```

---

### Q72. How do you enable and read GC logs in Java 9+?

**Answer:**

```bash
# Java 9+ unified logging
-Xlog:gc                         # basic GC info
-Xlog:gc*                        # all GC details
-Xlog:gc*:file=gc.log:time,uptime,level,tags  # write to file with timestamps

# Sample output
[2.345s][info][gc] GC(15) Pause Young (Normal) (G1 Evacuation Pause) 512M->256M(2048M) 12.345ms
#        ^          ^      ^                                           ^before  ^after ^total ^pause
```

**Old style (Java 8 and before):**
```bash
-verbose:gc
-XX:+PrintGCDetails
-XX:+PrintGCDateStamps
-Xloggc:/var/log/gc.log
-XX:+UseGCLogFileRotation
-XX:NumberOfGCLogFiles=10
-XX:GCLogFileSize=100M
```

---

### Q73. What is GC ergonomics and adaptive sizing?

**Answer:**

**GC Ergonomics** — the JVM automatically tunes GC parameters based on runtime behavior to meet goals.

**Goals (Parallel GC):**
1. **Throughput goal:** At least X% of time spent on app (not GC).
2. **Footprint goal:** Keep heap as small as possible.
3. **Max pause goal:** Keep GC pauses below X ms.

```bash
-XX:GCTimeRatio=9         # 90% app time, 10% GC (throughput goal)
-XX:MaxGCPauseMillis=200  # pause goal
```

**Adaptive Sizing:** The JVM grows/shrinks Eden, Survivor, Old Gen based on measured pause times and throughput. Enabled by default:
```bash
-XX:+UseAdaptiveSizePolicy  # default ON for Parallel and G1
```

> **Production tip:** For predictable behavior, set `-Xms == -Xmx` and disable adaptive sizing.

---

### Q74. What is `-XX:+HeapDumpOnOutOfMemoryError` and how is it used?

**Answer:**

This flag causes the JVM to write a **heap dump** when an `OutOfMemoryError` is thrown.

```bash
-XX:+HeapDumpOnOutOfMemoryError
-XX:HeapDumpPath=/tmp/heapdump.hprof   # or directory path

# Also useful:
-XX:OnOutOfMemoryError="kill -9 %p"   # kill the JVM on OOM (for container restart)
```

**Heap dump analysis:**
1. **Eclipse Memory Analyzer (MAT)** — most popular, finds leak suspects automatically.
2. **jhat** — basic browser-based tool (deprecated).
3. **jvisualvm** — GUI tool bundled with JDK.
4. **YourKit / JProfiler** — commercial profilers.

```bash
# Generate heap dump from running JVM (without OOM)
jmap -dump:format=b,file=heap.hprof <pid>

# Force full GC before dump (cleaner snapshot)
jmap -dump:live,format=b,file=heap.hprof <pid>
```

---

### Q75. What is the difference between `-Xmx` and `-XX:MaxRAMPercentage`?

**Answer:**

| Flag | Type | Value |
|------|------|-------|
| `-Xmx4g` | Absolute | Max heap = 4 GB regardless of available RAM |
| `-XX:MaxRAMPercentage=75.0` | Relative | Max heap = 75% of available container/machine RAM |

`-XX:MaxRAMPercentage` (Java 10+) is container-aware — useful for Kubernetes/Docker:

```bash
# Container with 8GB RAM:
-XX:MaxRAMPercentage=75.0
# JVM sets -Xmx = 6GB automatically
```

**Related flags:**
```bash
-XX:InitialRAMPercentage=50.0   # initial heap = 50% of RAM
-XX:MinRAMPercentage=25.0       # min heap (for small containers)
```

---

### Q76. What JVM flags are useful for diagnosing GC performance?

**Answer:**

```bash
# GC pause times
-Xlog:gc*:file=gc.log:time,uptime

# Heap summary after each GC
-XX:+PrintHeapAtGC           # (Java 8)

# GC CPU time
-XX:+PrintGCApplicationStoppedTime   # total STW time

# Survivor space stats
-XX:+PrintTenuringDistribution       # age distribution of survivors

# JIT + GC (comprehensive)
-XX:+PrintCompilation
-XX:+PrintGCDetails
-XX:+PrintGCDateStamps

# Safepoints
-XX:+PrintSafepointStatistics
-XX:PrintSafepointStatisticsCount=1
```

**Tools:**
- `jstat -gcutil <pid> 1000` — GC stats every 1 second
- `jstat -gccause <pid>` — what caused the last GC
- GCViewer, GCEasy — analyze GC log files

---

### Q77. How do you size the thread stack (`-Xss`)?

**Answer:**

Each thread has its own stack. `-Xss` sets the stack size per thread.

```bash
-Xss256k   # 256KB per thread (default varies: 512KB-1MB on 64-bit JVMs)
```

**Too small:** `StackOverflowError` on deep recursion.
**Too large:** Less memory available for other threads; can exhaust native memory with many threads.

**Calculation:**
```
Max threads = (native memory available) / (-Xss size)
# With 2GB native + Xss=256k: max ~8000 threads
```

**Common causes of `StackOverflowError`:**
- Infinite/very deep recursion.
- Large stack frames (many local variables, especially large arrays).

```bash
# Increase stack for deep recursion
java -Xss2m -jar app.jar
```

---

### Q78. What is GC log rotation and why is it important in production?

**Answer:**

GC logs can grow very large over time. In production, enable log rotation:

**Java 8:**
```bash
-XX:+UseGCLogFileRotation
-XX:NumberOfGCLogFiles=10      # keep 10 files
-XX:GCLogFileSize=50M          # each file max 50MB
-Xloggc:/var/log/app/gc.log    # base filename
```

**Java 9+ (unified logging, rotation built-in):**
```bash
-Xlog:gc*:file=/var/log/app/gc.log:time,uptime:filecount=10,filesize=50m
```

**Why important:**
- Prevents GC log from filling disk.
- Allows post-mortem analysis of recent GC behavior.
- Essential for SLA monitoring and tuning.

---

### Q79. How do you monitor GC in a running JVM?

**Answer:**

**Command-line tools:**
```bash
# Real-time GC statistics (every 1 second)
jstat -gcutil <pid> 1000
# S0  S1  E     O     M     CCS  YGC  YGCT  FGC  FGCT  GCT
# 0.0 80.0 45.2  23.1  95.3  90.1  5    0.123  0   0.000  0.123

# GC cause
jstat -gccause <pid>

# GC capacity
jstat -gccapacity <pid>
```

**JMX / MBeans:**
```java
ManagementFactory.getGarbageCollectorMXBeans()
    .forEach(gc -> {
        System.out.println(gc.getName() + ": " + gc.getCollectionCount() + " collections, "
            + gc.getCollectionTime() + "ms");
    });
```

**GUI tools:**
- `jconsole` — bundled JDK tool, GC overview
- `jvisualvm` — richer tool, heap dumps, CPU profiling
- Prometheus + JMX Exporter → Grafana dashboards

---

### Q80. What is Metaspace tuning and when do you need it?

**Answer:**

Metaspace holds class metadata. It grows dynamically (unlike PermGen). Tune when:
- Deploying many dynamic classes (OSGi, JRebel, Groovy).
- Application has class loader leaks (classes not unloaded).

```bash
-XX:MetaspaceSize=128m          # initial size (trigger first GC at this size)
-XX:MaxMetaspaceSize=256m       # hard limit (default: unlimited — danger!)
-XX:MinMetaspaceFreeRatio=40    # grow if free < 40%
-XX:MaxMetaspaceFreeRatio=70    # shrink if free > 70%
```

**`OutOfMemoryError: Metaspace`** causes:
1. Class loader leak — ClassLoaders not GC'd because app holds references.
2. Code generation (CGLIB proxies, reflection) — generates many classes.
3. Too small `MaxMetaspaceSize`.

**Diagnosis:**
```bash
jmap -clstats <pid>    # class loader statistics
```

---

## SECTION 9: Memory Leaks & Diagnostics (Q81-Q90)

---

### Q81. What is a memory leak in Java?

**Answer:**

In Java, a **memory leak** occurs when objects are no longer needed by the application but are still reachable from GC roots — preventing GC from collecting them.

```java
// Classic leak: static collection grows unbounded
public class LeakExample {
    private static final List<Object> cache = new ArrayList<>();

    public void process(Object obj) {
        cache.add(obj);      // added but never removed
        // cache grows forever, holding all added objects in memory
    }
}
```

**Common Java memory leak patterns:**
1. **Static collections** — never cleared.
2. **Event listeners** not deregistered.
3. **Inner class holding outer class reference** — inner class prevents outer from GC.
4. **ThreadLocal not cleaned** in thread pool threads.
5. **Caches without eviction** — unbounded caches.
6. **ClassLoader leaks** — in app servers during redeploy.
7. **String interning** — large numbers of `intern()`'d strings.

---

### Q82. What are the different types of `OutOfMemoryError`?

**Answer:**

| Error Message | Cause | Fix |
|--------------|-------|-----|
| `Java heap space` | Heap exhausted | Increase `-Xmx`, fix leak |
| `GC overhead limit exceeded` | > 98% time in GC, < 2% freed | Increase heap, fix leak |
| `Metaspace` | Metaspace full | Set `-XX:MaxMetaspaceSize`, fix class loader leak |
| `unable to create native thread` | OS thread limit reached | Reduce thread count, reduce `-Xss` |
| `request size bytes for reason. Out of swap space?` | Native memory exhausted | Reduce heap, reduce direct buffers |
| `Direct buffer memory` | Direct ByteBuffer limit | Set `-XX:MaxDirectMemorySize` |
| `Requested array size exceeds VM limit` | Array > ~2GB | Fix logic (smaller arrays) |

---

### Q83. How do you detect and analyze a memory leak?

**Answer:**

**Step 1 — Identify symptoms:**
- Heap grows continuously (never drops after GC).
- GC frequency increases over time.
- `OutOfMemoryError` after running for a while.

**Step 2 — Monitor heap:**
```bash
jstat -gcutil <pid> 5000  # every 5 seconds
# Old Gen (O) keeps climbing → leak in Old Gen
```

**Step 3 — Take heap dumps:**
```bash
jmap -dump:live,format=b,file=heap.hprof <pid>
```

**Step 4 — Analyze with Eclipse MAT:**
- Open heap dump in MAT.
- Run "Leak Suspects" report.
- Check "Dominator Tree" — objects with highest retained heap.
- Check "Shortest Path to GC Roots" — what's keeping objects alive.

**Step 5 — Fix the leak** (remove static reference, use WeakReference, call `remove()` on ThreadLocal, etc.)

---

### Q84. What is `jstack` and how is it used?

**Answer:**

`jstack` prints a **Java thread dump** — a snapshot of all thread states and stack traces.

```bash
jstack <pid>             # print thread dump to stdout
jstack -l <pid>          # long listing (includes lock info)
jstack <pid> > threads.txt && less threads.txt
```

**When to use:**
- **Deadlock detection:** `jstack` reports "Found one Java-level deadlock".
- **High CPU:** Find which thread is consuming CPU (cross-reference with `top -H -p <pid>`).
- **Hung application:** Find threads stuck in `BLOCKED` or `WAITING`.

**Output example:**
```
"worker-1" #25 prio=5 os_prio=0 tid=0x... nid=0x... waiting for monitor entry
   java.lang.Thread.State: BLOCKED (on object monitor)
    at com.example.Worker.doWork(Worker.java:42)
    - waiting to lock <0x0000000712345678> (a java.lang.Object)
    - locked <0x000000071234abcd> (a java.lang.Object)
```

---

### Q85. What is `jmap` and what can it show?

**Answer:**

`jmap` is a JVM diagnostic tool for heap analysis:

```bash
# Heap summary
jmap -heap <pid>
# Shows: GC in use, heap config, Eden/Survivor/OldGen sizes and usage

# Histogram of objects by class (no heap dump needed)
jmap -histo <pid> | head -30
# Shows: Class name, instance count, total bytes

# Heap dump
jmap -dump:format=b,file=heap.hprof <pid>     # all objects
jmap -dump:live,format=b,file=heap.hprof <pid> # live objects only (forces GC first)

# Class loader statistics
jmap -clstats <pid>
```

> **Note:** On Java 9+, `jmap` is partially replaced by `jhsdb`:
```bash
jhsdb jmap --heap --pid <pid>
jhsdb jmap --histo --pid <pid>
```

---

### Q86. What is `jstat` and how do you use it for GC monitoring?

**Answer:**

`jstat` provides **live GC statistics** from a running JVM:

```bash
# GC utilization (most useful)
jstat -gcutil <pid> 1000 10   # every 1 second, 10 times
# S0   S1    E     O     M     YGC  YGCT  FGC  FGCT   GCT
# 0.0  75.3  62.1  23.4  95.2  42   1.234  2   0.234  1.468

# Fields:
# S0/S1: Survivor 0/1 utilization (%)
# E: Eden utilization (%)
# O: Old gen utilization (%)
# M: Metaspace utilization (%)
# YGC: Young GC count
# YGCT: Young GC time (seconds)
# FGC: Full GC count
# FGCT: Full GC time (seconds)
# GCT: Total GC time (seconds)

# GC cause
jstat -gccause <pid>

# GC capacity (actual sizes)
jstat -gccapacity <pid>

# Class loading
jstat -class <pid>
```

---

### Q87. What is Eclipse MAT and how do you find memory leaks with it?

**Answer:**

**Eclipse Memory Analyzer Tool (MAT)** is the industry-standard heap dump analyzer.

**Key views:**
1. **Leak Suspects Report** — automatically identifies likely memory leak sources.
2. **Dominator Tree** — shows which objects "own" the most retained heap.
3. **Histogram** — count and size by class.
4. **Path to GC Roots** — shows why an object is not collected.

**Typical workflow:**
```
1. Get heap dump: jmap -dump:live,format=b,file=heap.hprof <pid>
2. Open in MAT (File → Open Heap Dump)
3. Run "Leak Suspects": File → Run Expert System
4. Look for "Problem Suspect 1" — object accumulation
5. Click "Details" → "Accumulated Objects in Dominator Tree"
6. Right-click suspect → "Path to GC Roots" → "exclude weak references"
7. The path shows what is holding the objects (the leak source)
```

**OQL (Object Query Language) in MAT:**
```sql
SELECT * FROM java.util.HashMap WHERE size > 10000
```

---

### Q88. What is native memory and how do you track native memory leaks?

**Answer:**

**Native Memory** is memory outside the Java heap managed by the OS (not by GC):
- JVM code itself (JIT compiled code, GC metadata)
- Off-heap buffers (`DirectByteBuffer`)
- Thread stacks
- Metaspace

**Native Memory Tracking (NMT):**
```bash
# Enable NMT (overhead: ~5-10%)
-XX:NativeMemoryTracking=summary   # or 'detail'

# Print summary from running JVM
jcmd <pid> VM.native_memory summary

# Print diff since baseline
jcmd <pid> VM.native_memory baseline
# ... time passes ...
jcmd <pid> VM.native_memory summary.diff
```

**Output:**
```
Total: reserved=5642MB, committed=512MB
- Java Heap: reserved=4096MB, committed=256MB
- Class: reserved=1024MB, committed=32MB
- Thread: reserved=256MB, committed=32MB
- Code: reserved=128MB, committed=64MB
- GC: reserved=96MB, committed=24MB
```

---

### Q89. What are common JVM memory profiling tools?

**Answer:**

| Tool | Type | Key Features |
|------|------|-------------|
| **jvisualvm** | GUI (JDK bundled) | Heap monitoring, thread dump, heap dump, CPU sampling |
| **jconsole** | GUI (JDK bundled) | MBeans, basic GC monitoring |
| **Eclipse MAT** | Heap dump analyzer | Leak detection, dominator tree, OQL |
| **YourKit** | Commercial profiler | CPU/memory profiling, allocation recording |
| **JProfiler** | Commercial profiler | Similar to YourKit |
| **Async Profiler** | Open source | CPU + allocation + lock profiling (low overhead) |
| **JFR (Java Flight Recorder)** | Built-in (JDK) | Continuous low-overhead profiling |
| **JMC (Java Mission Control)** | GUI | Analyze JFR recordings |

```bash
# JFR profiling (Java 11+, production-safe)
jcmd <pid> JFR.start duration=60s filename=recording.jfr
# Analyze with JMC (Java Mission Control)
```

---

### Q90. What is Java Flight Recorder (JFR)?

**Answer:**

**JFR** (Java Flight Recorder) is a low-overhead profiling and event collection framework built into the JVM (open-sourced in Java 11).

```bash
# Start JFR recording
java -XX:StartFlightRecording=duration=120s,filename=app.jfr -jar app.jar

# Or start/stop on running JVM
jcmd <pid> JFR.start duration=120s filename=app.jfr
jcmd <pid> JFR.stop name=1

# Check status
jcmd <pid> JFR.check
```

**What JFR records:**
- GC events (pause duration, cause, collection details)
- Memory allocation hotspots (which code allocates most)
- Thread contention (lock waits)
- CPU and I/O
- JIT compilation events
- Exception counts

**Analyze with Java Mission Control (JMC):** Open `app.jfr` in JMC for rich graphical analysis.

> **Overhead:** < 1% in most applications — safe for production use.

---

## SECTION 10: References & Advanced Topics (Q91-Q100)

---

### Q91. What are the four types of references in Java?

**Answer:**

| Reference Type | Class | GC Behavior | Use Case |
|---------------|-------|-------------|----------|
| **Strong** | Default (`Object ref = new Object()`) | Never collected while reachable | All normal references |
| **Soft** | `SoftReference<T>` | Collected when JVM needs memory (before OOM) | Memory-sensitive caches |
| **Weak** | `WeakReference<T>` | Collected at next GC | Canonicalizing mappings, `WeakHashMap` |
| **Phantom** | `PhantomReference<T>` | Collected after finalization, enqueued in `ReferenceQueue` | Post-mortem cleanup |

```java
Object obj = new Object();
SoftReference<Object>   soft    = new SoftReference<>(obj);
WeakReference<Object>   weak    = new WeakReference<>(obj);
PhantomReference<Object> phantom = new PhantomReference<>(obj, refQueue);

obj = null; // remove strong reference

// GC may now collect the object:
// - soft: only if memory needed
// - weak: at next GC
// - phantom: after finalization
```

---

### Q92. What is `WeakHashMap` and when do you use it?

**Answer:**

`WeakHashMap` is a `Map` where **keys are weakly referenced**. When a key is no longer strongly referenced elsewhere, the entry is automatically removed.

```java
WeakHashMap<Object, String> map = new WeakHashMap<>();
Object key = new Object();
map.put(key, "value");

System.out.println(map.size()); // 1
key = null;                      // remove strong reference to key
System.gc();
System.out.println(map.size()); // 0 — entry automatically removed!
```

**Use cases:**
- Caches where keys are the objects themselves (e.g., metadata associated with live objects).
- Listener registries where listeners should auto-deregister when GC'd.

> **Note:** `WeakHashMap` values are strongly referenced — if the value references the key (directly or indirectly), the key will never be GC'd (memory leak!).

---

### Q93. What is `SoftReference` and how does it differ from `WeakReference`?

**Answer:**

```java
SoftReference<byte[]> cache = new SoftReference<>(new byte[1024 * 1024]); // 1MB

// Soft: kept as long as there's enough memory
byte[] data = cache.get(); // may return null if GC collected it
if (data == null) {
    data = loadData();
    cache = new SoftReference<>(data);
}
```

| Aspect | `SoftReference` | `WeakReference` |
|--------|----------------|-----------------|
| GC timing | Only when low memory (last resort before OOM) | At every GC |
| Guarantee | JVM guarantees collection before OOM | No guarantee on timing |
| Use case | Memory-sensitive cache | Short-lived associations |
| Heap pressure | Reduces available heap | No heap pressure impact |

> **Warning:** Excessive use of `SoftReference` for caches can interfere with GC, causing long GC pauses as the JVM scrambles to clear soft references under pressure. Consider `Caffeine` or `Guava Cache` with explicit eviction instead.

---

### Q94. What is `PhantomReference` and when is it useful?

**Answer:**

`PhantomReference` is the weakest reference. Its `get()` method **always returns null** — you can never access the referent through it. It's only useful for receiving notification after the object has been finalized.

```java
ReferenceQueue<Object> queue = new ReferenceQueue<>();
Object obj = new Object();
PhantomReference<Object> phantom = new PhantomReference<>(obj, queue);

obj = null;
System.gc();

// Poll the queue to detect that obj has been GC'd
Reference<?> ref = queue.poll();
if (ref != null) {
    System.out.println("Object GC'd — run cleanup now");
    // release native resources, close file handles, etc.
}
```

**Use cases:**
- Safe replacement for `finalize()` — run cleanup after GC, not during.
- Native resource deallocation (off-heap memory, file handles).

**Java 9+ `Cleaner` API (preferred over PhantomReference):**
```java
Cleaner cleaner = Cleaner.create();
Object resource = new Object();
cleaner.register(resource, () -> System.out.println("Cleanup!"));
```

---

### Q95. What is `finalize()` and why should you avoid it?

**Answer:**

`finalize()` is a method in `Object` called by the GC when an object is about to be collected. Intended for resource cleanup.

```java
@Override
protected void finalize() throws Throwable {
    try {
        closeResource(); // run cleanup
    } finally {
        super.finalize();
    }
}
```

**Why `finalize()` is bad:**
1. **Unpredictable timing** — no guarantee when (or if) it runs.
2. **Performance impact** — objects with `finalize()` require two GC cycles to collect.
3. **Resurrection risk** — `finalize()` can make objects reachable again.
4. **Deprecated in Java 9, removed in Java 18.**

**Better alternatives:**
- `try-with-resources` + `AutoCloseable` — deterministic cleanup.
- `Cleaner` API (Java 9+) — based on phantom references, runs in a daemon thread.
- `PhantomReference` + `ReferenceQueue`.

---

### Q96. What is Off-Heap Memory and `DirectByteBuffer`?

**Answer:**

**Off-heap memory** is memory allocated outside the Java heap (in native/OS memory), not managed by GC.

```java
// Direct ByteBuffer — allocated off-heap
ByteBuffer direct = ByteBuffer.allocateDirect(1024 * 1024); // 1MB off-heap
direct.put(data);

// Heap ByteBuffer — allocated on Java heap
ByteBuffer heap = ByteBuffer.allocate(1024 * 1024); // 1MB on heap
```

**Advantages of off-heap:**
- Zero-copy I/O — OS can DMA directly from/to direct buffers (no copy to heap).
- No GC pressure — not subject to GC pauses.
- Large data structures without heap overhead.

**Disadvantages:**
- Must be managed carefully (potential native memory leaks).
- Allocation is slower than heap.
- Limited by: `-XX:MaxDirectMemorySize` (default = `-Xmx`).

**`DirectByteBuffer` cleanup:** Released by GC via `Cleaner`/`PhantomReference` — but only when GC runs, which may be infrequent if heap is not under pressure.

---

### Q97. What is `sun.misc.Unsafe` and when is it used?

**Answer:**

`Unsafe` provides low-level, unsafe operations that bypass normal JVM safety guarantees:

```java
Unsafe unsafe = Unsafe.getUnsafe(); // normally requires JVM flag or reflection

// Off-heap allocation
long address = unsafe.allocateMemory(1024);
unsafe.putLong(address, 42L);
long val = unsafe.getLong(address);
unsafe.freeMemory(address); // MUST manually free!

// CAS operations
unsafe.compareAndSwapInt(obj, offset, expected, newVal);

// Object field access by offset
long offset = unsafe.objectFieldOffset(MyClass.class.getDeclaredField("x"));
unsafe.getInt(obj, offset);
```

**Uses in JDK/libraries:**
- `AtomicInteger`, `AtomicReference` — CAS operations.
- `LongAdder` — striped cell array.
- `DirectByteBuffer` — off-heap allocation.
- Serialization libraries (Kryo, etc.) — bypass constructor.

> **`Unsafe` is deprecated/restricted** in Java 9+ (module system). Use `VarHandle` instead.

---

### Q98. What is memory-mapped file I/O (`MappedByteBuffer`)?

**Answer:**

`MappedByteBuffer` maps a file directly into the process's virtual address space — the OS handles I/O as you access the buffer.

```java
try (FileChannel fc = FileChannel.open(Paths.get("data.bin"), StandardOpenOption.READ)) {
    MappedByteBuffer mbb = fc.map(FileChannel.MapMode.READ_ONLY, 0, fc.size());

    // Access file contents as if they were in memory
    byte b = mbb.get(1000); // OS pages in the data as needed
}
```

**Advantages:**
- Very fast random access — OS page cache manages caching.
- No explicit read/write syscalls — just memory accesses.
- Large files can be mapped without loading entirely into heap.

**Disadvantages:**
- `MappedByteBuffer` cannot be explicitly unmapped in Java — relies on GC + `Cleaner`.
- File changes may not be immediately visible.

**Use cases:** High-performance databases, log file processing, large binary formats (Kafka, Chronicle Map).

---

### Q99. What is the Compressed Class Space?

**Answer:**

When **Compressed OOPs** is enabled, class metadata (class pointers) is also compressed. The JVM reserves a dedicated contiguous **Compressed Class Space** in native memory for class metadata:

```bash
-XX:CompressedClassSpaceSize=1g   # default 1GB
```

```
Native memory layout with compressed OOPs:
[Compressed Class Space: 1GB] [Rest of native memory: Metaspace, stacks, code cache...]
```

**`OutOfMemoryError: Compressed class space`** — if more than `CompressedClassSpaceSize` of class metadata is loaded.

**Fix:**
```bash
-XX:CompressedClassSpaceSize=2g   # increase the space
```

> Compressed class space is part of Metaspace but distinguished because it must be a single contiguous region (for the compression to work).

---

### Q100. What are the best practices for Java memory management?

**Answer:**

**Object allocation:**
1. **Prefer object reuse** — use object pools for expensive objects (JDBC connections, threads).
2. **Avoid creating unnecessary objects** — use `StringBuilder` over `String` concatenation in loops.
3. **Use primitive types** over boxed types (`int` vs `Integer`) to reduce object overhead.
4. **Avoid finalizers** — use `try-with-resources` and `Cleaner` instead.

**Collections:**
5. **Initialize collections with capacity** — `new ArrayList<>(initialCapacity)` avoids resizing.
6. **Use `Collections.emptyList()`** instead of `new ArrayList<>()` when you need an empty collection.
7. **Use appropriate collection types** — `ArrayDeque` > `LinkedList` for most uses.

**References:**
8. **Use `WeakReference`/`SoftReference`** for caches to allow GC to reclaim memory.
9. **Always call `ThreadLocal.remove()`** in thread pools.
10. **Deregister event listeners** to prevent listener leaks.

**JVM settings:**
11. **Set `-Xms == -Xmx`** in production — avoid heap resizing overhead.
12. **Always set `-XX:MaxMetaspaceSize`** — prevent unbounded Metaspace growth.
13. **Enable GC logging** from day 1 — `-Xlog:gc*:file=gc.log:time,uptime`.
14. **Enable JFR** for continuous low-overhead profiling.
15. **Choose the right GC** — G1 for most, ZGC for low-latency, Parallel for throughput.

---

## Summary Table

| Topic | Key Concepts |
|-------|-------------|
| JVM Architecture | Class loader, Stack, Heap, Method Area, Metaspace, PC Register |
| Heap Layout | Young Gen (Eden + Survivor), Old Gen, TLAB, Object Header |
| Java Memory Model | Happens-before, visibility, atomicity, volatile, final, safe publication |
| GC Fundamentals | GC roots, reachability, STW, safepoints, generational hypothesis |
| GC Algorithms | Mark-Sweep, Mark-Compact, Copying, Card Table, Write Barrier |
| Garbage Collectors | Serial, Parallel, CMS, G1, ZGC, Shenandoah, Epsilon |
| G1 Deep Dive | Regions, Humongous, Mixed GC, SATB, IHOP |
| ZGC Deep Dive | Colored pointers, Load barrier, Concurrent relocation |
| JVM Tuning | `-Xmx`, `-Xms`, `-XX:+UseG1GC`, GC logging, pause targets |
| Diagnostics | `jmap`, `jstat`, `jstack`, JFR, Eclipse MAT, heap dumps |
| References | Strong, Soft, Weak, Phantom, WeakHashMap, Cleaner |
| Advanced | Off-heap, DirectByteBuffer, Unsafe, MappedByteBuffer, VarHandle |

