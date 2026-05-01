# 100 Java Collections Interview Questions & Answers

> Covers: Collection Hierarchy, List, Set, Map, Queue, Deque, Sorting,
> Concurrent Collections, Utility Methods, Edge Cases & Best Practices.

---

## SECTION 1: Collection Framework Overview (Q1–Q10)

---

### Q1. What is the Java Collections Framework?

**Answer:**
The Java Collections Framework (JCF) is a unified architecture for representing and manipulating groups of objects. It includes:
- **Interfaces** — `Collection`, `List`, `Set`, `Queue`, `Map`, `Deque`
- **Implementations** — `ArrayList`, `HashMap`, `TreeSet`, etc.
- **Algorithms** — `Collections.sort()`, `Collections.binarySearch()`, etc.

```
Iterable
  └── Collection
        ├── List        → ArrayList, LinkedList, Vector
        ├── Set         → HashSet, TreeSet, LinkedHashSet
        └── Queue       → PriorityQueue, ArrayDeque
              └── Deque → ArrayDeque, LinkedList

Map (separate hierarchy)
  ├── HashMap, LinkedHashMap, TreeMap
  └── Hashtable (legacy)
```

---

### Q2. What is the difference between `Collection` and `Collections`?

**Answer:**

| | `Collection` | `Collections` |
|--|---|---|
| Type | Interface | Utility class (all static methods) |
| Purpose | Root interface of the framework | Algorithms for working with collections |
| Example | `List`, `Set`, `Queue` extend it | `Collections.sort()`, `Collections.unmodifiableList()` |

```java
Collection<String> c = new ArrayList<>();  // interface usage
Collections.sort((List<String>) c);         // utility class method
```

---

### Q3. What is the difference between `List`, `Set`, and `Map`?

**Answer:**

| Feature | `List` | `Set` | `Map` |
|---------|--------|-------|-------|
| Duplicates | Allowed | Not allowed | Keys unique; values can duplicate |
| Order | Insertion order (most) | Varies (no order in HashSet) | Varies |
| Null | Yes (multiple) | One null (HashSet) | One null key (HashMap) |
| Index access | Yes (`get(i)`) | No | By key (`get(key)`) |
| Examples | ArrayList, LinkedList | HashSet, TreeSet | HashMap, TreeMap |

---

### Q4. What is the difference between `Iterator` and `ListIterator`?

**Answer:**

| Feature | `Iterator` | `ListIterator` |
|---------|-----------|---------------|
| Direction | Forward only | Both forward and backward |
| Works on | Any `Collection` | `List` only |
| Add element | No | Yes (`add()`) |
| Replace element | No | Yes (`set()`) |
| Index access | No | Yes (`nextIndex()`, `previousIndex()`) |

```java
List<String> list = new ArrayList<>(List.of("A", "B", "C"));
ListIterator<String> lit = list.listIterator(list.size()); // start from end
while (lit.hasPrevious()) {
    System.out.print(lit.previous() + " "); // C B A
}
```

---

### Q5. What is `Iterable` and how does the for-each loop work?

**Answer:**

`Iterable<T>` is the root interface — any class implementing it can be used in a for-each loop. It has one method: `Iterator<T> iterator()`.

```java
// for-each is syntactic sugar for:
for (String s : list) { ... }

// Equivalent to:
Iterator<String> it = list.iterator();
while (it.hasNext()) {
    String s = it.next();
    ...
}
```

> **Custom Iterable:**
```java
class Range implements Iterable<Integer> {
    private int end;
    Range(int end) { this.end = end; }
    public Iterator<Integer> iterator() {
        return new Iterator<>() {
            int i = 0;
            public boolean hasNext() { return i < end; }
            public Integer next() { return i++; }
        };
    }
}
for (int n : new Range(5)) System.out.print(n + " "); // 0 1 2 3 4
```

---

### Q6. What is `ConcurrentModificationException` and when does it occur?

**Answer:**

Thrown when a collection is **structurally modified** while iterating over it (using a fail-fast iterator) by a thread other than the iterator itself.

```java
List<String> list = new ArrayList<>(List.of("A", "B", "C"));

// WRONG — modifying during iteration
for (String s : list) {
    if (s.equals("B")) list.remove(s); // throws ConcurrentModificationException!
}

// CORRECT — use iterator's remove()
Iterator<String> it = list.iterator();
while (it.hasNext()) {
    if (it.next().equals("B")) it.remove(); // safe
}

// CORRECT — Java 8+
list.removeIf(s -> s.equals("B")); // atomic operation
```

---

### Q7. What is the difference between fail-fast and fail-safe iterators?

**Answer:**

| Aspect | Fail-Fast | Fail-Safe |
|--------|-----------|-----------|
| Detects modification? | Yes — throws `ConcurrentModificationException` | No |
| Mechanism | Checks `modCount` field | Iterates over a copy of the collection |
| Memory | No copy | Creates snapshot (more memory) |
| Examples | `ArrayList`, `HashMap`, `HashSet` | `CopyOnWriteArrayList`, `ConcurrentHashMap` |

```java
// Fail-safe — no exception (but sees original snapshot)
CopyOnWriteArrayList<String> list = new CopyOnWriteArrayList<>(List.of("A", "B"));
for (String s : list) {
    list.add("C"); // no exception! iterator sees original [A, B]
}
```

---

### Q8. What is the difference between `size()` and `isEmpty()`?

**Answer:**

```java
List<String> list = new ArrayList<>();
list.size()    // 0 — returns count of elements
list.isEmpty() // true — equivalent to size() == 0, but potentially faster
```

**Best practice:** Always prefer `isEmpty()` over `size() == 0` — it expresses intent clearly and some implementations optimize it (e.g., checking an internal flag instead of counting).

---

### Q9. How do you make a Collection read-only (unmodifiable)?

**Answer:**

```java
// Java pre-9: Collections.unmodifiableXxx()
List<String> mutable = new ArrayList<>(List.of("A", "B", "C"));
List<String> readonly = Collections.unmodifiableList(mutable);
readonly.add("D"); // throws UnsupportedOperationException

// Java 9+: List.of(), Set.of(), Map.of() — truly immutable
List<String> immutable = List.of("A", "B", "C");
immutable.add("D"); // throws UnsupportedOperationException

// Difference:
// Collections.unmodifiableList — view; changes to mutable ARE reflected
// List.of() — truly immutable and compact
mutable.add("D");
System.out.println(readonly); // [A, B, C, D] — reflects mutable's change!
```

---

### Q10. What are the Java 9+ immutable collection factory methods?

**Answer:**

```java
// List — no duplicates allowed, insertion order preserved
List<String> list = List.of("A", "B", "C");

// Set — no duplicates allowed, no order guarantee
Set<String> set = Set.of("X", "Y", "Z");

// Map — no duplicate keys
Map<String, Integer> map = Map.of("a", 1, "b", 2, "c", 3);

// Map with many entries (Map.entry pairs)
Map<String, Integer> bigMap = Map.ofEntries(
    Map.entry("a", 1),
    Map.entry("b", 2)
);
```

**Properties:**
- Null elements/keys/values NOT allowed (throws `NullPointerException`).
- Structurally immutable — `add()`, `put()`, `remove()` throw `UnsupportedOperationException`.
- Iteration order not guaranteed for `Set` and `Map`.

---

## SECTION 2: ArrayList & LinkedList (Q11–Q20)

---

### Q11. How does `ArrayList` work internally?

**Answer:**

`ArrayList` is backed by a **dynamic array** (`Object[]`):
- **Default initial capacity:** 10
- **Growth:** When full, a new array of size `(oldCapacity * 3/2 + 1)` ≈ 1.5× is allocated, and elements are copied.
- **Random access:** O(1) — direct index.
- **Add at end:** Amortized O(1).
- **Add/remove at middle:** O(n) — elements must shift.

```java
ArrayList<Integer> list = new ArrayList<>();  // capacity = 10
// Adding 11th element triggers resize to ~15, copies all 10 elements
ArrayList<Integer> sized = new ArrayList<>(100); // pre-size to avoid resizing
```

**Memory:** Each element is an object reference (8 bytes on 64-bit). The array itself has an object header.

---

### Q12. What is the time complexity of common `ArrayList` operations?

**Answer:**

| Operation | Time Complexity |
|-----------|----------------|
| `get(i)` | O(1) |
| `add(e)` (at end) | Amortized O(1) |
| `add(i, e)` (at index) | O(n) — shifts elements |
| `remove(i)` | O(n) — shifts elements |
| `remove(Object)` | O(n) — search + shift |
| `contains(Object)` | O(n) — linear scan |
| `size()` | O(1) |
| `set(i, e)` | O(1) |
| `iterator.remove()` | O(n) |

---

### Q13. How does `LinkedList` work internally?

**Answer:**

`LinkedList` is a **doubly-linked list** — each node holds the element, a pointer to the previous node, and a pointer to the next node.

```
null ← [prev|A|next] ↔ [prev|B|next] ↔ [prev|C|next] → null
         head                                  tail
```

| Operation | Time Complexity |
|-----------|----------------|
| `get(i)` | O(n) — must traverse from head |
| `add(e)` (at end) | O(1) — tail pointer |
| `add(0, e)` (at head) | O(1) — head pointer |
| `add(i, e)` (at index) | O(n) — traverse to index |
| `remove(0)` / `remove(last)` | O(1) |
| `remove(i)` | O(n) |

**Memory overhead:** Each node requires 3 references (prev, next, data) + object header ≈ 40 bytes per element. Much heavier than `ArrayList`.

---

### Q14. When should you use `ArrayList` vs `LinkedList`?

**Answer:**

**Use `ArrayList` when:**
- Frequent random access (`get(i)`).
- Mostly adding/removing at the end.
- Memory efficiency matters.
- 95%+ of use cases.

**Use `LinkedList` when:**
- Frequent insertions/deletions at the **head** (queue-like operations).
- Used as a `Deque` (double-ended queue).
- You never need random access.

> **In practice:** `ArrayList` almost always outperforms `LinkedList` even for insertions, due to better cache locality (contiguous memory). `ArrayDeque` is preferred over `LinkedList` as a queue.

---

### Q15. How does `ArrayList.removeIf()` work?

**Answer:**

`removeIf(Predicate)` removes all elements matching the predicate in a single pass — more efficient than iterator-based removal.

```java
List<Integer> numbers = new ArrayList<>(Arrays.asList(1, 2, 3, 4, 5, 6));
numbers.removeIf(n -> n % 2 == 0); // removes even numbers
System.out.println(numbers); // [1, 3, 5]
```

**Internally:** Uses a bit set to mark elements for removal, then compacts the array in one pass — O(n) with minimal shifting.

---

### Q16. What is `Vector` and how is it different from `ArrayList`?

**Answer:**

`Vector` is the legacy synchronized version of `ArrayList` (Java 1.0). It's thread-safe but slower.

| Aspect | `ArrayList` | `Vector` |
|--------|------------|---------|
| Thread safety | No | Yes (synchronized) |
| Performance | Faster | Slower |
| Growth | 1.5× | 2× |
| Preferred | Yes | No (legacy) |

> **Use `Collections.synchronizedList(new ArrayList<>())` or `CopyOnWriteArrayList`** instead of `Vector` in modern code.

---

### Q17. What is `Arrays.asList()` and what are its gotchas?

**Answer:**

`Arrays.asList()` returns a **fixed-size** `List` backed by the array — structural modifications throw `UnsupportedOperationException`.

```java
String[] arr = {"A", "B", "C"};
List<String> list = Arrays.asList(arr);

list.set(0, "X");   // OK — changes the element
list.add("D");      // UnsupportedOperationException!
list.remove(0);     // UnsupportedOperationException!

// Gotcha: The list is backed by the array — changes are reflected!
arr[0] = "Z";
System.out.println(list.get(0)); // "Z"

// To get a fully mutable list:
List<String> mutable = new ArrayList<>(Arrays.asList(arr));
```

> **Java 9+:** Use `List.of()` for truly immutable lists, or `new ArrayList<>(List.of(...))` for mutable.

---

### Q18. How do you sort an `ArrayList`?

**Answer:**

```java
List<Integer> nums = new ArrayList<>(Arrays.asList(3, 1, 4, 1, 5, 9));

// Natural order (Comparable)
Collections.sort(nums);                         // [1, 1, 3, 4, 5, 9]
nums.sort(Comparator.naturalOrder());           // same, Java 8+

// Reverse order
nums.sort(Comparator.reverseOrder());           // [9, 5, 4, 3, 1, 1]
Collections.sort(nums, Comparator.reverseOrder());

// Custom sort
List<String> words = new ArrayList<>(Arrays.asList("banana", "apple", "cherry"));
words.sort(Comparator.comparingInt(String::length));  // by length
words.sort(Comparator.comparing(String::toLowerCase)); // case-insensitive
```

`List.sort()` uses **TimSort** — O(n log n), stable.

---

### Q19. How do you convert between `Array` and `List`?

**Answer:**

```java
// Array → List
String[] arr = {"A", "B", "C"};
List<String> list1 = Arrays.asList(arr);            // fixed-size, backed by array
List<String> list2 = new ArrayList<>(Arrays.asList(arr)); // mutable copy
List<String> list3 = List.of(arr);                  // immutable (Java 9+)

// List → Array
List<String> list = List.of("X", "Y", "Z");
String[] arr2 = list.toArray(new String[0]);        // preferred (modern)
String[] arr3 = list.toArray(String[]::new);        // Java 11+ method reference

// Primitives (int[] ↔ List<Integer>)
int[] primitiveArr = {1, 2, 3};
List<Integer> boxed = Arrays.stream(primitiveArr).boxed().collect(Collectors.toList());
int[] back = boxed.stream().mapToInt(Integer::intValue).toArray();
```

---

### Q20. What is the difference between `ArrayList.clear()` and creating a new `ArrayList`?

**Answer:**

```java
ArrayList<String> list = new ArrayList<>(largeData); // 10000 elements

// Option 1: clear() — empties the list but retains the backing array
list.clear();   // O(n) — nulls out all elements; capacity stays at 10000
// Good if you'll reuse the list with similar data size

// Option 2: New instance — garbage collects the old array
list = new ArrayList<>(); // new array with capacity 10
// Good for freeing memory, bad if you'll add data again (resizing needed)

// Option 3: trimToSize() — shrink backing array to current size
list.clear();
list.trimToSize(); // now backing array is size 0
```

---

## SECTION 3: HashMap Deep Dive (Q21–Q30)

---

### Q21. How does `HashMap` work internally?

**Answer:**

`HashMap` is backed by an **array of buckets** (Node arrays). Each bucket can hold a linked list (or tree) of entries.

```
index = hash(key) & (capacity - 1)

Bucket Array (default size 16):
[0] → null
[1] → Node{key="A", value=1, hash=..., next=null}
[2] → Node{key="B", value=2} → Node{key="C", value=3}  (collision)
...
[15] → null
```

**Put operation:**
1. Compute `hash(key)`.
2. Find bucket: `index = hash & (n-1)`.
3. If bucket empty → insert new node.
4. If not empty → traverse chain, replace if key matches, else append.

**Java 8+ optimization:** When a bucket's chain exceeds 8 nodes AND table size ≥ 64, the chain is converted to a **Red-Black Tree** → O(log n) instead of O(n) for collisions.

---

### Q22. What is the role of `hashCode()` and `equals()` in `HashMap`?

**Answer:**

- `hashCode()` determines the **bucket** where the key is stored.
- `equals()` identifies the **exact key** within the bucket.

**Contract:**
- If `a.equals(b)` then `a.hashCode() == b.hashCode()` (required).
- If `a.hashCode() == b.hashCode()`, `a.equals(b)` may be false (collision is OK).
- **Violating this contract causes `HashMap` to lose keys!**

```java
class BadKey {
    int id;
    // equals compares id, but hashCode is default (memory address)
    // Two equal BadKey objects will hash to different buckets → NOT found!
    public boolean equals(Object o) { return ((BadKey)o).id == this.id; }
    // Missing: hashCode override!
}
```

> **Rule:** Always override `hashCode()` when you override `equals()`.

---

### Q23. What is the load factor and rehashing in `HashMap`?

**Answer:**

**Load factor** = number of entries / capacity. When it exceeds the **threshold** (default: `0.75`), the map **rehashes** — doubles capacity and redistributes all entries.

```java
HashMap<String, Integer> map = new HashMap<>();           // capacity=16, threshold=12
HashMap<String, Integer> map2 = new HashMap<>(32, 0.5f); // capacity=32, threshold=16
```

**Rehashing cost:** O(n) — all existing entries must be re-hashed and re-placed.

**Pre-sizing tip:**
```java
// To hold 100 entries without rehashing (0.75 load factor):
int initialCapacity = (int)(100 / 0.75) + 1; // = 134
HashMap<String, Integer> map = new HashMap<>(initialCapacity);
```

---

### Q24. What is treeification in Java 8 `HashMap`?

**Answer:**

When a single bucket accumulates more than **8 entries** (TREEIFY_THRESHOLD) AND the table has at least **64 buckets** (MIN_TREEIFY_CAPACITY), the linked list in that bucket is converted to a **Red-Black Tree**.

```
Before treeification (linked list — O(n) per operation):
bucket[2] → A → B → C → D → E → F → G → H → I  (9 entries, worst case)

After treeification (Red-Black Tree — O(log n)):
bucket[2] → [RB-Tree of 9 entries]
```

**Treeification is reversed (untreeify)** when size drops below 6 (UNTREEIFY_THRESHOLD) after removal.

Keys must be `Comparable` for tree ordering; if not, `System.identityHashCode()` is used as a tiebreaker.

---

### Q25. What is the time complexity of `HashMap` operations?

**Answer:**

| Operation | Average | Worst Case (all in one bucket) |
|-----------|---------|------|
| `get(key)` | O(1) | O(n) pre-Java8 / O(log n) Java8+ |
| `put(key, value)` | O(1) | O(n) / O(log n) |
| `remove(key)` | O(1) | O(n) / O(log n) |
| `containsKey(key)` | O(1) | O(n) / O(log n) |
| `containsValue(value)` | O(n) | O(n) — must scan all entries |

---

### Q26. How does `HashMap` handle null keys and null values?

**Answer:**

`HashMap` allows **one null key** and **any number of null values**.

```java
HashMap<String, String> map = new HashMap<>();
map.put(null, "null key");    // stored in bucket 0 (hash of null = 0)
map.put("key", null);         // allowed
map.put("key2", null);        // also allowed

map.get(null);   // "null key"
map.get("key");  // null
```

> **`ConcurrentHashMap` and `Hashtable` do NOT allow null keys or null values** — they throw `NullPointerException`.

---

### Q27. What is the difference between `HashMap`, `Hashtable`, and `ConcurrentHashMap`?

**Answer:**

| Feature | `HashMap` | `Hashtable` | `ConcurrentHashMap` |
|---------|-----------|-------------|---------------------|
| Thread-safe | No | Yes (synchronized) | Yes (fine-grained) |
| Null keys | One allowed | Not allowed | Not allowed |
| Null values | Allowed | Not allowed | Not allowed |
| Performance | Best single-thread | Worst | Best multi-thread |
| Iteration | Fail-fast | Fail-safe (legacy) | Weakly consistent |
| Legacy | No | Yes | No |

---

### Q28. What are the useful Java 8+ `Map` methods?

**Answer:**

```java
Map<String, Integer> map = new HashMap<>();
map.put("a", 1); map.put("b", 2);

// getOrDefault — avoid null check
int val = map.getOrDefault("c", 0); // 0

// putIfAbsent — only put if key not present
map.putIfAbsent("a", 99); // "a" stays 1

// computeIfAbsent — compute and put if absent
map.computeIfAbsent("c", k -> k.length()); // "c" → 1

// computeIfPresent — update only if present
map.computeIfPresent("a", (k, v) -> v + 10); // "a" → 11

// compute — always compute (null if key absent)
map.compute("b", (k, v) -> v == null ? 1 : v + 1); // "b" → 3

// merge — merge value or put if absent
map.merge("b", 5, Integer::sum); // "b" → 3 + 5 = 8

// forEach
map.forEach((k, v) -> System.out.println(k + "=" + v));

// replaceAll
map.replaceAll((k, v) -> v * 2);
```

---

### Q29. How do you iterate over a `Map`?

**Answer:**

```java
Map<String, Integer> map = Map.of("a", 1, "b", 2, "c", 3);

// 1. entrySet() — most common, access key AND value
for (Map.Entry<String, Integer> entry : map.entrySet()) {
    System.out.println(entry.getKey() + " = " + entry.getValue());
}

// 2. keySet() — only need keys
for (String key : map.keySet()) {
    System.out.println(key + " = " + map.get(key)); // extra lookup!
}

// 3. values() — only need values
for (int value : map.values()) {
    System.out.println(value);
}

// 4. forEach (Java 8+) — cleanest
map.forEach((k, v) -> System.out.println(k + " = " + v));

// 5. Stream
map.entrySet().stream()
   .filter(e -> e.getValue() > 1)
   .forEach(e -> System.out.println(e));
```

---

### Q30. What is the difference between `HashMap.get()` returning `null` vs key not existing?

**Answer:**

`get()` returns `null` in two cases:
1. Key is not in the map.
2. Key is mapped to `null`.

```java
Map<String, Integer> map = new HashMap<>();
map.put("a", null);

map.get("a");   // null — key EXISTS, value is null
map.get("b");   // null — key DOES NOT EXIST

// Distinguish using containsKey:
map.containsKey("a"); // true
map.containsKey("b"); // false

// Or use getOrDefault:
map.getOrDefault("a", -1); // null (value is null, not default)
map.getOrDefault("b", -1); // -1 (key absent)
```

---

## SECTION 4: TreeMap, LinkedHashMap & Other Maps (Q31–Q40)

---

### Q31. What is `TreeMap` and how does it work?

**Answer:**

`TreeMap` is a **Red-Black Tree** based `NavigableMap` — entries are always sorted by key.

```java
TreeMap<String, Integer> map = new TreeMap<>();
map.put("banana", 2); map.put("apple", 1); map.put("cherry", 3);

// Iteration is always in sorted key order
map.forEach((k, v) -> System.out.println(k)); // apple, banana, cherry

// NavigableMap methods
map.firstKey();          // "apple"
map.lastKey();           // "cherry"
map.floorKey("b");       // "banana" (largest key ≤ "b")
map.ceilingKey("b");     // "banana" (smallest key ≥ "b")
map.headMap("b");        // {apple=1} (keys strictly < "b")
map.tailMap("b");        // {banana=2, cherry=3} (keys ≥ "b")
map.subMap("a", "c");    // {apple=1, banana=2}
map.descendingMap();     // reversed view
```

**Time complexity:** O(log n) for get, put, remove (vs HashMap's O(1) average).

---

### Q32. What is `LinkedHashMap` and when do you use it?

**Answer:**

`LinkedHashMap` extends `HashMap` and maintains a **doubly-linked list** of entries to preserve either **insertion order** (default) or **access order**.

```java
// Insertion order (default)
LinkedHashMap<String, Integer> lhm = new LinkedHashMap<>();
lhm.put("banana", 2); lhm.put("apple", 1); lhm.put("cherry", 3);
lhm.forEach((k, v) -> System.out.print(k + " ")); // banana apple cherry

// Access order (LRU behavior!)
LinkedHashMap<String, Integer> lru = new LinkedHashMap<>(16, 0.75f, true);
lru.put("a", 1); lru.put("b", 2); lru.put("c", 3);
lru.get("a"); // access "a" → moves it to end
lru.forEach((k, v) -> System.out.print(k + " ")); // b c a
```

**LRU Cache using `LinkedHashMap`:**
```java
class LRUCache<K, V> extends LinkedHashMap<K, V> {
    private final int capacity;
    LRUCache(int capacity) {
        super(capacity, 0.75f, true); // access-order
        this.capacity = capacity;
    }
    @Override
    protected boolean removeEldestEntry(Map.Entry<K, V> eldest) {
        return size() > capacity;
    }
}
```

---

### Q33. What is `EnumMap` and when should you use it?

**Answer:**

`EnumMap` is a highly efficient `Map` implementation for **enum keys**. It uses an array internally (indexed by enum ordinal) — no hashing needed.

```java
enum Day { MON, TUE, WED, THU, FRI, SAT, SUN }

EnumMap<Day, String> schedule = new EnumMap<>(Day.class);
schedule.put(Day.MON, "Meeting");
schedule.put(Day.FRI, "Review");

System.out.println(schedule.get(Day.MON)); // "Meeting"
// Iteration always in enum declaration order
```

**Advantages:**
- Faster than `HashMap` — array access instead of hashing.
- Less memory — compact array, no hash table overhead.
- Null keys NOT allowed.

---

### Q34. What is `IdentityHashMap`?

**Answer:**

`IdentityHashMap` uses **reference equality** (`==`) instead of `equals()` for key comparison, and `System.identityHashCode()` instead of `hashCode()`.

```java
IdentityHashMap<String, Integer> map = new IdentityHashMap<>();
String s1 = new String("key");
String s2 = new String("key");

map.put(s1, 1);
map.put(s2, 2); // different reference — treated as different key!
System.out.println(map.size()); // 2 (not 1)

// Regular HashMap would see them as equal:
HashMap<String, Integer> hm = new HashMap<>();
hm.put(s1, 1);
hm.put(s2, 2); // same equals() → replaces
System.out.println(hm.size()); // 1
```

**Use case:** Graph algorithms, serialization frameworks where object identity matters.

---

### Q35. What is `WeakHashMap`?

**Answer:**

`WeakHashMap` holds **weak references** to keys. When a key is no longer strongly referenced elsewhere, it's automatically removed from the map by GC.

```java
WeakHashMap<Object, String> map = new WeakHashMap<>();
Object key = new Object();
map.put(key, "value");

key = null;    // remove strong reference
System.gc();   // suggest GC
System.out.println(map.size()); // 0 — entry removed!
```

**Use cases:** Caches, metadata stores where the entry should live as long as the key object lives.

**Warning:** If the value holds a reference to the key (directly or indirectly), the key is prevented from being GC'd.

---

### Q36. How does `TreeMap` compare keys and what if keys are not `Comparable`?

**Answer:**

`TreeMap` uses keys' **natural ordering** (requires `Comparable`) by default, or a **custom `Comparator`** provided at construction.

```java
// Natural ordering (keys must implement Comparable)
TreeMap<Integer, String> map1 = new TreeMap<>();

// Custom Comparator (keys don't need Comparable)
TreeMap<Point, String> map2 = new TreeMap<>((p1, p2) ->
    p1.x != p2.x ? Integer.compare(p1.x, p2.x) : Integer.compare(p1.y, p2.y)
);

// Reverse order
TreeMap<String, Integer> reversed = new TreeMap<>(Comparator.reverseOrder());
reversed.put("a", 1); reversed.put("c", 3); reversed.put("b", 2);
System.out.println(reversed); // {c=3, b=2, a=1}
```

> **Important:** The `Comparator` (or `compareTo`) defines both ordering AND equality for `TreeMap`. If `compareTo` returns 0, the keys are considered equal — `equals()` is NOT used!

---

### Q37. What is the difference between `Map.entry()`, `AbstractMap.SimpleEntry()`, and `Map.Entry`?

**Answer:**

| | Usage |
|-|-------|
| `Map.Entry<K,V>` | Interface — represents a key-value pair from a map |
| `AbstractMap.SimpleEntry<K,V>` | Mutable implementation of `Map.Entry` |
| `AbstractMap.SimpleImmutableEntry<K,V>` | Immutable implementation |
| `Map.entry(k, v)` (Java 9+) | Factory method — creates immutable entry |

```java
// Get entries from a map
for (Map.Entry<String, Integer> e : map.entrySet()) {
    e.setValue(e.getValue() * 2); // mutable — works
}

// Create standalone entries
Map.Entry<String, Integer> e1 = new AbstractMap.SimpleEntry<>("a", 1);
Map.Entry<String, Integer> e2 = Map.entry("b", 2); // Java 9+ immutable
```

---

### Q38. How do you count word frequencies using a `Map`?

**Answer:**

```java
String text = "the quick brown fox jumps over the lazy dog the fox";
Map<String, Integer> freq = new HashMap<>();

// Pre-Java 8
for (String word : text.split(" ")) {
    freq.put(word, freq.getOrDefault(word, 0) + 1);
}

// Java 8 — merge
for (String word : text.split(" ")) {
    freq.merge(word, 1, Integer::sum);
}

// Stream approach
Map<String, Long> freqStream = Arrays.stream(text.split(" "))
    .collect(Collectors.groupingBy(w -> w, Collectors.counting()));

System.out.println(freq); // {the=3, fox=2, quick=1, ...}
```

---

### Q39. What is `NavigableMap` and `SortedMap`?

**Answer:**

```
SortedMap  → extends Map; adds: firstKey(), lastKey(), headMap(), tailMap(), subMap()
NavigableMap → extends SortedMap; adds: floorKey(), ceilingKey(), lowerKey(), higherKey(), descendingMap()
TreeMap    → implements NavigableMap (and SortedMap)
```

```java
NavigableMap<Integer, String> nm = new TreeMap<>();
nm.put(1, "a"); nm.put(3, "c"); nm.put(5, "e"); nm.put(7, "g");

nm.floorKey(4);    // 3 — largest key <= 4
nm.ceilingKey(4);  // 5 — smallest key >= 4
nm.lowerKey(3);    // 1 — largest key < 3
nm.higherKey(3);   // 5 — smallest key > 3
nm.pollFirstEntry(); // removes and returns {1=a}
nm.pollLastEntry();  // removes and returns {7=g}
```

---

### Q40. How do you group a list of objects by a property using a `Map`?

**Answer:**

```java
record Employee(String name, String department, int salary) {}

List<Employee> employees = List.of(
    new Employee("Alice", "Engineering", 90000),
    new Employee("Bob", "Engineering", 85000),
    new Employee("Carol", "Marketing", 70000),
    new Employee("Dave", "Marketing", 75000)
);

// Group by department
Map<String, List<Employee>> byDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::department));

// Count per department
Map<String, Long> countByDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::department, Collectors.counting()));

// Average salary per department
Map<String, Double> avgSalary = employees.stream()
    .collect(Collectors.groupingBy(Employee::department,
             Collectors.averagingInt(Employee::salary)));
```

---

## SECTION 5: Set Implementations (Q41–Q50)

---

### Q41. How does `HashSet` work internally?

**Answer:**

`HashSet` is backed by a `HashMap` — it stores elements as **keys** in the HashMap with a constant dummy value (`PRESENT = new Object()`).

```java
// HashSet internals (simplified)
private transient HashMap<E, Object> map;
private static final Object PRESENT = new Object();

public boolean add(E e) {
    return map.put(e, PRESENT) == null;
}
public boolean contains(Object o) {
    return map.containsKey(o);
}
```

**Time complexity:** O(1) average for add, remove, contains.
**No duplicates:** Elements are keys — HashMap ensures key uniqueness.

---

### Q42. What is `TreeSet` and how is it ordered?

**Answer:**

`TreeSet` is backed by a `TreeMap` — elements are stored as keys in sorted order (natural or custom comparator).

```java
TreeSet<Integer> ts = new TreeSet<>();
ts.add(5); ts.add(1); ts.add(3); ts.add(1); // duplicate ignored
System.out.println(ts); // [1, 3, 5]

// NavigableSet methods
ts.first();     // 1
ts.last();      // 5
ts.floor(4);    // 3 (largest ≤ 4)
ts.ceiling(4);  // 5 (smallest ≥ 4)
ts.headSet(4);  // [1, 3]
ts.tailSet(3);  // [3, 5]
ts.subSet(1, 4); // [1, 3]
ts.pollFirst(); // removes and returns 1
```

---

### Q43. What is `LinkedHashSet`?

**Answer:**

`LinkedHashSet` extends `HashSet` and maintains **insertion order** using a doubly-linked list (backed by `LinkedHashMap`).

```java
Set<String> lhs = new LinkedHashSet<>();
lhs.add("banana"); lhs.add("apple"); lhs.add("cherry"); lhs.add("apple");

System.out.println(lhs); // [banana, apple, cherry] — insertion order, no dup
```

**Use case:** When you need Set semantics (no duplicates) but also need to preserve the order elements were added.

---

### Q44. What is `EnumSet`?

**Answer:**

`EnumSet` is a highly efficient `Set` implementation for **enum values**, backed by a bit vector.

```java
enum Day { MON, TUE, WED, THU, FRI, SAT, SUN }

EnumSet<Day> weekdays = EnumSet.range(Day.MON, Day.FRI);
EnumSet<Day> weekend = EnumSet.of(Day.SAT, Day.SUN);
EnumSet<Day> allDays = EnumSet.allOf(Day.class);
EnumSet<Day> none    = EnumSet.noneOf(Day.class);
EnumSet<Day> complement = EnumSet.complementOf(weekdays); // {SAT, SUN}
```

**Advantages:**
- Extremely fast — all operations are O(1) bit operations.
- Compact memory — one `long` for up to 64 enum values.
- Iteration in declaration order.
- Null elements NOT allowed.

---

### Q45. How do you remove duplicates from a List while preserving order?

**Answer:**

```java
List<Integer> withDups = Arrays.asList(3, 1, 4, 1, 5, 9, 2, 6, 5, 3);

// Method 1: LinkedHashSet (preserves insertion order)
List<Integer> noDups = new ArrayList<>(new LinkedHashSet<>(withDups));
System.out.println(noDups); // [3, 1, 4, 5, 9, 2, 6]

// Method 2: Stream.distinct() (preserves encounter order)
List<Integer> noDups2 = withDups.stream()
    .distinct()
    .collect(Collectors.toList());
```

---

### Q46. What is the difference between `HashSet` and `TreeSet`?

**Answer:**

| Feature | `HashSet` | `TreeSet` |
|---------|-----------|-----------|
| Order | No ordering | Sorted (natural or comparator) |
| Performance | O(1) avg | O(log n) |
| Null element | One null allowed | No null (NullPointerException) |
| Backed by | `HashMap` | `TreeMap` |
| Use when | Fast lookups, order not needed | Sorted iteration, range operations |

---

### Q47. How does `Set.contains()` work and what must you implement?

**Answer:**

`Set.contains(o)` checks if the set contains an element **equal** to `o`. For `HashSet`, this means:
1. Compute `o.hashCode()` → find bucket.
2. For each element in bucket, check `equals()`.

**You MUST correctly implement both `hashCode()` and `equals()` for custom objects:**

```java
class Point {
    int x, y;
    Point(int x, int y) { this.x = x; this.y = y; }

    @Override
    public boolean equals(Object o) {
        if (!(o instanceof Point p)) return false;
        return x == p.x && y == p.y;
    }

    @Override
    public int hashCode() {
        return Objects.hash(x, y); // consistent with equals
    }
}

Set<Point> set = new HashSet<>();
set.add(new Point(1, 2));
System.out.println(set.contains(new Point(1, 2))); // true ✓
```

---

### Q48. What are set operations (union, intersection, difference)?

**Answer:**

```java
Set<Integer> a = new HashSet<>(Set.of(1, 2, 3, 4, 5));
Set<Integer> b = new HashSet<>(Set.of(3, 4, 5, 6, 7));

// Union: a ∪ b
Set<Integer> union = new HashSet<>(a);
union.addAll(b);                    // [1, 2, 3, 4, 5, 6, 7]

// Intersection: a ∩ b
Set<Integer> intersection = new HashSet<>(a);
intersection.retainAll(b);          // [3, 4, 5]

// Difference: a - b
Set<Integer> difference = new HashSet<>(a);
difference.removeAll(b);            // [1, 2]

// Symmetric difference: (a ∪ b) - (a ∩ b)
Set<Integer> symDiff = new HashSet<>(union);
symDiff.removeAll(intersection);    // [1, 2, 6, 7]
```

---

### Q49. What is `CopyOnWriteArraySet`?

**Answer:**

`CopyOnWriteArraySet` is a thread-safe `Set` backed by `CopyOnWriteArrayList`. Every mutation creates a new copy of the underlying array.

```java
CopyOnWriteArraySet<String> set = new CopyOnWriteArraySet<>();
set.add("A"); set.add("B");

// Safe to iterate and modify concurrently
for (String s : set) {
    set.add("C"); // no ConcurrentModificationException
}
```

**Trade-offs:**
- Reads: O(1), lock-free.
- Writes: O(n) — copies entire array.
- Best for: Small sets with rare writes and frequent reads.

---

### Q50. How do you check if two Sets have any common elements?

**Answer:**

```java
Set<Integer> a = Set.of(1, 2, 3);
Set<Integer> b = Set.of(3, 4, 5);

// Method 1: Collections.disjoint() — true if NO common elements
boolean noCommon = Collections.disjoint(a, b); // false (3 is common)

// Method 2: Stream.anyMatch
boolean hasCommon = a.stream().anyMatch(b::contains); // true

// Method 3: retainAll on a copy
Set<Integer> copy = new HashSet<>(a);
copy.retainAll(b);
boolean hasCommon2 = !copy.isEmpty(); // true
```

---

## SECTION 6: Queue & Deque (Q51–Q60)

---

### Q51. What is the `Queue` interface and its key methods?

**Answer:**

`Queue` models a **FIFO (First-In-First-Out)** data structure. Key methods:

| Operation | Throws exception | Returns special value |
|-----------|:---:|:---:|
| Insert | `add(e)` | `offer(e)` → false if full |
| Remove | `remove()` | `poll()` → null if empty |
| Examine | `element()` | `peek()` → null if empty |

```java
Queue<String> queue = new LinkedList<>();
queue.offer("A"); queue.offer("B"); queue.offer("C");

queue.peek();    // "A" — view without removing
queue.poll();    // "A" — remove and return
queue.poll();    // "B"
System.out.println(queue); // [C]
```

---

### Q52. What is `PriorityQueue` and how does it work?

**Answer:**

`PriorityQueue` is a **min-heap** by default — the smallest element (natural order) is always at the head.

```java
PriorityQueue<Integer> pq = new PriorityQueue<>();
pq.offer(5); pq.offer(1); pq.offer(3); pq.offer(2);

while (!pq.isEmpty()) {
    System.out.print(pq.poll() + " "); // 1 2 3 5 — always min first
}

// Max-heap using reverseOrder
PriorityQueue<Integer> maxPQ = new PriorityQueue<>(Comparator.reverseOrder());
maxPQ.offer(5); maxPQ.offer(1); maxPQ.offer(3);
System.out.println(maxPQ.poll()); // 5 — max first
```

**Internals:** Binary heap (array-based). `peek()` and `poll()` are O(log n). `offer()` is O(log n). Building from collection is O(n).

---

### Q53. What is `Deque` and `ArrayDeque`?

**Answer:**

`Deque` (Double-Ended Queue) supports insert/remove at **both ends**. `ArrayDeque` is the preferred implementation — resizable circular array.

```java
Deque<String> deque = new ArrayDeque<>();

// Add
deque.addFirst("B");   // [B]
deque.addLast("C");    // [B, C]
deque.addFirst("A");   // [A, B, C]

// Remove
deque.removeFirst();   // "A" → [B, C]
deque.removeLast();    // "C" → [B]

// Peek
deque.peekFirst();     // "B" (no remove)
deque.peekLast();      // "B" (no remove)

// Use as Stack (LIFO)
Deque<String> stack = new ArrayDeque<>();
stack.push("A"); stack.push("B"); stack.push("C"); // [C, B, A]
stack.pop();     // "C"
```

**`ArrayDeque` vs `LinkedList`:** `ArrayDeque` is faster for most Deque operations (better cache locality, no node allocation).

---

### Q54. Why prefer `ArrayDeque` over `Stack` class?

**Answer:**

`Stack` extends `Vector` — it's synchronized (thread-safe but slow), legacy, and has a confusing inheritance (`peek()` is in both Stack and Deque but with different behavior).

```java
// AVOID
Stack<String> stack = new Stack<>();
stack.push("A");
stack.pop();
stack.peek();

// PREFER — ArrayDeque is faster, not synchronized
Deque<String> stack = new ArrayDeque<>();
stack.push("A");  // addFirst
stack.pop();      // removeFirst
stack.peek();     // peekFirst
```

---

### Q55. What is `BlockingQueue` and what are the blocking operations?

**Answer:**

`BlockingQueue` extends `Queue` with blocking operations for producer-consumer patterns:

| Operation | Throws | Returns special value | Blocks | Times out |
|-----------|:---:|:---:|:---:|:---:|
| Insert | `add(e)` | `offer(e)` | `put(e)` | `offer(e, time, unit)` |
| Remove | `remove()` | `poll()` | `take()` | `poll(time, unit)` |

```java
BlockingQueue<Integer> bq = new ArrayBlockingQueue<>(5);

// Producer thread — blocks if queue is full
new Thread(() -> {
    for (int i = 0; i < 10; i++) {
        try { bq.put(i); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }
}).start();

// Consumer thread — blocks if queue is empty
new Thread(() -> {
    for (int i = 0; i < 10; i++) {
        try { System.out.println(bq.take()); }
        catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }
}).start();
```

---

### Q56. What is the difference between `LinkedList` as a Queue vs `ArrayDeque`?

**Answer:**

| Aspect | `LinkedList` as Queue | `ArrayDeque` |
|--------|----------------------|--------------|
| Memory per element | High (node object + 2 pointers) | Low (array slot) |
| Cache performance | Poor (node scattered in memory) | Better (contiguous array) |
| Null elements | Allowed | Not allowed |
| Speed | Slower | Faster |
| Preferred | No | Yes |

---

### Q57. How do you implement a simple Queue using two Stacks?

**Answer:**

```java
class MyQueue<T> {
    private Deque<T> inbox  = new ArrayDeque<>(); // for enqueue
    private Deque<T> outbox = new ArrayDeque<>(); // for dequeue

    void enqueue(T item) {
        inbox.push(item);
    }

    T dequeue() {
        if (outbox.isEmpty()) {
            while (!inbox.isEmpty()) {
                outbox.push(inbox.pop()); // reverse inbox into outbox
            }
        }
        return outbox.pop();
    }

    T peek() {
        if (outbox.isEmpty()) {
            while (!inbox.isEmpty()) outbox.push(inbox.pop());
        }
        return outbox.peek();
    }
}
// Amortized O(1) per operation
```

---

### Q58. What is `TransferQueue` and `LinkedTransferQueue`?

**Answer:**

`TransferQueue` extends `BlockingQueue` with `transfer()` — the producer **blocks** until a consumer actually takes the element (not just puts it in the queue).

```java
TransferQueue<String> tq = new LinkedTransferQueue<>();

// Producer: blocks until consumer calls take()
new Thread(() -> {
    try { tq.transfer("Direct handoff"); }
    catch (InterruptedException e) { Thread.currentThread().interrupt(); }
}).start();

// Consumer: receives the element
new Thread(() -> {
    try { System.out.println(tq.take()); }
    catch (InterruptedException e) { Thread.currentThread().interrupt(); }
}).start();
```

---

### Q59. What is `ConcurrentLinkedQueue`?

**Answer:**

`ConcurrentLinkedQueue` is an **unbounded**, **non-blocking**, **thread-safe** queue using CAS (lock-free Michael-Scott algorithm).

```java
ConcurrentLinkedQueue<String> q = new ConcurrentLinkedQueue<>();
q.offer("A"); q.offer("B");
String head = q.poll(); // "A" — returns null if empty (does NOT block)
```

**vs `LinkedBlockingQueue`:**
- `ConcurrentLinkedQueue` — lock-free, no blocking, no capacity limit.
- `LinkedBlockingQueue` — blocking (`put/take`), optionally bounded.

---

### Q60. How do you use `PriorityQueue` to find the K largest elements?

**Answer:**

Use a **min-heap of size K** — maintain only the K largest elements seen so far.

```java
public static List<Integer> topK(int[] nums, int k) {
    PriorityQueue<Integer> minHeap = new PriorityQueue<>(k); // min-heap

    for (int num : nums) {
        minHeap.offer(num);
        if (minHeap.size() > k) {
            minHeap.poll(); // remove the smallest — keeps K largest
        }
    }

    return new ArrayList<>(minHeap); // contains K largest
}

// Input: [3, 1, 5, 12, 2, 11, 7], k=3
// Result: [5, 11, 12] (in heap order)
```

**Time:** O(n log k). **Space:** O(k).

---

## SECTION 7: Sorting — Comparable & Comparator (Q61–Q70)

---

### Q61. What is `Comparable` and `Comparator`?

**Answer:**

| | `Comparable<T>` | `Comparator<T>` |
|-|----------------|----------------|
| Package | `java.lang` | `java.util` |
| Method | `compareTo(T o)` | `compare(T o1, T o2)` |
| Location | Implemented **inside** the class | Implemented **outside** the class |
| Number | Only one natural ordering | Multiple comparators possible |
| Use for | Natural order (String, Integer) | Custom/multiple orderings |

```java
// Comparable — class defines its own natural ordering
class Student implements Comparable<Student> {
    String name; int grade;
    public int compareTo(Student o) { return Integer.compare(this.grade, o.grade); }
}

// Comparator — external ordering
Comparator<Student> byName = Comparator.comparing(s -> s.name);
```

---

### Q62. What does the `compareTo()` return value mean?

**Answer:**

```
compareTo(other) returns:
  negative → this < other
  zero     → this == other (equal)
  positive → this > other
```

```java
// Integer.compareTo example
Integer a = 5, b = 10;
a.compareTo(b); // -1 or negative (5 < 10)
b.compareTo(a); // +1 or positive (10 > 5)
a.compareTo(5); // 0 (equal)

// Correct implementation for int fields:
int compareTo(MyClass o) { return Integer.compare(this.id, o.id); }
// WRONG (overflow risk for large negative numbers):
int compareTo(MyClass o) { return this.id - o.id; }
```

---

### Q63. How do you create a `Comparator` in Java 8+?

**Answer:**

```java
List<Employee> employees = new ArrayList<>(List.of(...));

// By salary (ascending)
employees.sort(Comparator.comparingInt(Employee::salary));

// By name (descending)
employees.sort(Comparator.comparing(Employee::name).reversed());

// Multi-level: by department, then by salary descending
employees.sort(
    Comparator.comparing(Employee::department)
              .thenComparing(Comparator.comparingInt(Employee::salary).reversed())
);

// Null-safe comparator
Comparator<String> nullSafe = Comparator.nullsFirst(Comparator.naturalOrder());

// Chain with thenComparing
Comparator<Employee> comp = Comparator
    .comparing(Employee::department)
    .thenComparingInt(Employee::salary)
    .thenComparing(Employee::name);
```

---

### Q64. How does `Arrays.sort()` work and what algorithm does it use?

**Answer:**

| Data Type | Algorithm | Stable? |
|-----------|-----------|---------|
| Primitives (`int[]`, etc.) | **Dual-Pivot Quicksort** | No |
| Objects (`String[]`, etc.) | **TimSort** | Yes |

```java
int[] primitives = {5, 2, 8, 1, 9};
Arrays.sort(primitives);               // Dual-Pivot Quicksort — in-place

String[] objects = {"banana", "apple"};
Arrays.sort(objects);                  // TimSort — stable

// Partial sort
Arrays.sort(primitives, 1, 4);        // sorts elements at index [1, 4)

// Custom comparator (objects only)
Arrays.sort(objects, Comparator.comparingInt(String::length));
```

**TimSort:** Hybrid of merge sort and insertion sort. O(n log n) worst, O(n) best (already sorted). Very efficient on real-world data.

---

### Q65. What is the difference between `Collections.sort()` and `List.sort()`?

**Answer:**

```java
List<Integer> list = new ArrayList<>(List.of(3, 1, 2));

// Collections.sort — delegates to list.sort() since Java 8
Collections.sort(list);          // in-place, stable
Collections.sort(list, Comparator.reverseOrder());

// List.sort — Java 8+, same behavior
list.sort(null);                 // null = natural order
list.sort(Comparator.reverseOrder());
```

Both use **TimSort** under the hood. `List.sort()` is the preferred modern form.

---

### Q66. How do you sort a `Map` by value?

**Answer:**

```java
Map<String, Integer> scores = Map.of("Alice", 85, "Bob", 92, "Carol", 78);

// Sort by value ascending
List<Map.Entry<String, Integer>> sorted = new ArrayList<>(scores.entrySet());
sorted.sort(Map.Entry.comparingByValue());
sorted.forEach(e -> System.out.println(e.getKey() + "=" + e.getValue()));
// Carol=78, Alice=85, Bob=92

// Stream approach — collect to LinkedHashMap to preserve order
Map<String, Integer> sortedMap = scores.entrySet().stream()
    .sorted(Map.Entry.comparingByValue(Comparator.reverseOrder()))
    .collect(Collectors.toMap(
        Map.Entry::getKey,
        Map.Entry::getValue,
        (e1, e2) -> e1,
        LinkedHashMap::new
    ));
```

---

### Q67. What is a natural ordering and what are its requirements?

**Answer:**

**Natural ordering** is the ordering defined by a class's `compareTo()` method. For it to be correct, it must be:

1. **Antisymmetric:** `a.compareTo(b) > 0` ↔ `b.compareTo(a) < 0`
2. **Transitive:** `a > b && b > c` → `a > c`
3. **Consistent with equals (strongly recommended):** `a.compareTo(b) == 0` ↔ `a.equals(b)`

```java
// Integer, String, Date all have correct natural orderings
Collections.sort(listOfIntegers);  // uses Integer.compareTo()
Collections.sort(listOfStrings);   // uses String.compareTo() (lexicographic)
```

> **Warning:** `BigDecimal` natural ordering is NOT consistent with equals:
```java
new BigDecimal("1.0").equals(new BigDecimal("1.00"));     // false
new BigDecimal("1.0").compareTo(new BigDecimal("1.00"));  // 0 (equal!)
```

---

### Q68. How do you sort a list of strings by multiple criteria?

**Answer:**

```java
List<String> words = Arrays.asList("banana", "apple", "fig", "cherry", "date");

// Sort by length, then alphabetically for equal lengths
words.sort(
    Comparator.comparingInt(String::length)
              .thenComparing(Comparator.naturalOrder())
);

System.out.println(words);
// [fig, date, apple, banana, cherry]
```

---

### Q69. What is the `Comparator.comparing()` method and how does type inference work?

**Answer:**

```java
// Comparator.comparing takes a key extractor function
Comparator<Person> byName = Comparator.comparing(Person::getName);
// equivalent to: (p1, p2) -> p1.getName().compareTo(p2.getName())

// With explicit type for complex cases
Comparator<Map.Entry<String, Integer>> byValue =
    Comparator.comparing(Map.Entry<String, Integer>::getValue);

// Chain
Comparator<Person> comp = Comparator
    .comparing(Person::getLastName)           // String comparison
    .thenComparing(Person::getFirstName)      // then first name
    .thenComparingInt(Person::getAge);        // then age (primitive int)
```

---

### Q70. What happens if `compareTo()` is inconsistent with `equals()`?

**Answer:**

If `compareTo()` is inconsistent with `equals()`, sorted collections (`TreeSet`, `TreeMap`) will behave differently from hash-based ones (`HashSet`, `HashMap`).

```java
BigDecimal a = new BigDecimal("1.0");
BigDecimal b = new BigDecimal("1.00");

// equals says they're different, compareTo says they're the same
a.equals(b);     // false
a.compareTo(b);  // 0

TreeSet<BigDecimal> ts = new TreeSet<>();
ts.add(a); ts.add(b); // TreeSet uses compareTo → only ONE stored!
System.out.println(ts.size()); // 1 (not 2!)

HashSet<BigDecimal> hs = new HashSet<>();
hs.add(a); hs.add(b); // HashSet uses equals+hashCode → TWO stored
System.out.println(hs.size()); // 2
```

---

## SECTION 8: Collections Utility Class (Q71–Q80)

---

### Q71. What are the most useful `Collections` utility methods?

**Answer:**

```java
List<Integer> list = new ArrayList<>(Arrays.asList(3, 1, 4, 1, 5, 9, 2, 6));

Collections.sort(list);                           // [1, 1, 2, 3, 4, 5, 6, 9]
Collections.sort(list, Comparator.reverseOrder()); // [9, 6, 5, 4, 3, 2, 1, 1]
Collections.reverse(list);                        // reverse in place
Collections.shuffle(list);                        // random shuffle
Collections.shuffle(list, new Random(42));         // with seed (reproducible)

Collections.min(list);                            // minimum element
Collections.max(list);                            // maximum element
Collections.frequency(list, 1);                   // count of element (2)
Collections.nCopies(3, "hello");                  // [hello, hello, hello] (immutable)

Collections.swap(list, 0, list.size() - 1);       // swap first and last
Collections.fill(list, 0);                        // fill all with 0
Collections.rotate(list, 2);                      // rotate by 2 positions
```

---

### Q72. What is `Collections.binarySearch()` and when can you use it?

**Answer:**

`binarySearch()` requires the list to be **sorted** first. Returns the index if found, or `-(insertion point) - 1` if not found.

```java
List<Integer> sorted = new ArrayList<>(Arrays.asList(1, 3, 5, 7, 9, 11));

int idx = Collections.binarySearch(sorted, 7);   // 3 (found at index 3)
int missing = Collections.binarySearch(sorted, 6); // -4 (not found; insertion point = 3)
// insertion point = -(result + 1) = -(-4 + 1) = 3

// With custom comparator
List<String> words = Arrays.asList("apple", "banana", "cherry");
Collections.sort(words, Comparator.comparingInt(String::length));
int i = Collections.binarySearch(words, "date", Comparator.comparingInt(String::length));
```

**Time:** O(log n). **Requires:** List sorted in the same order as the comparator used.

---

### Q73. What are `Collections.unmodifiableXxx()` and `Collections.synchronizedXxx()`?

**Answer:**

```java
// Unmodifiable wrappers — mutations throw UnsupportedOperationException
List<String> original = new ArrayList<>(List.of("A", "B"));
List<String> unmod    = Collections.unmodifiableList(original);
Set<String>  unmodSet = Collections.unmodifiableSet(new HashSet<>(List.of("X")));
Map<String,Integer> unmodMap = Collections.unmodifiableMap(new HashMap<>());

// Synchronized wrappers — every method is synchronized
List<String> syncList = Collections.synchronizedList(new ArrayList<>());
Map<String, Integer> syncMap = Collections.synchronizedMap(new HashMap<>());

// IMPORTANT: Iteration must be manually synchronized!
synchronized (syncList) {
    for (String s : syncList) { ... }
}
```

---

### Q74. What is `Collections.disjoint()` and `Collections.frequency()`?

**Answer:**

```java
List<Integer> a = List.of(1, 2, 3);
List<Integer> b = List.of(4, 5, 6);
List<Integer> c = List.of(3, 4, 5);

Collections.disjoint(a, b); // true  — no common elements
Collections.disjoint(a, c); // false — 3 is common

List<String> words = Arrays.asList("apple", "banana", "apple", "cherry", "apple");
Collections.frequency(words, "apple"); // 3
```

---

### Q75. What is `Collections.singletonList()` and when should you use it?

**Answer:**

`Collections.singletonList(e)` creates an **immutable list with exactly one element**, more memory-efficient than `new ArrayList<>()`.

```java
List<String> single = Collections.singletonList("only");
single.size();    // 1
single.get(0);    // "only"
single.add("x");  // UnsupportedOperationException

// Also: singletonSet, singletonMap
Set<Integer> oneSet = Collections.singleton(42);
Map<String, Integer> oneMap = Collections.singletonMap("key", 1);
```

---

### Q76. How do you count occurrences in a collection using streams?

**Answer:**

```java
List<String> list = Arrays.asList("apple", "banana", "apple", "cherry", "banana", "apple");

// Count by value
Map<String, Long> counts = list.stream()
    .collect(Collectors.groupingBy(s -> s, Collectors.counting()));
// {apple=3, banana=2, cherry=1}

// Most frequent element
String mostFreq = counts.entrySet().stream()
    .max(Map.Entry.comparingByValue())
    .map(Map.Entry::getKey)
    .orElse(null); // "apple"
```

---

### Q77. What is `Collections.checkedCollection()` and why is it useful?

**Answer:**

`Collections.checkedXxx()` wraps a collection with runtime type checking — throws `ClassCastException` immediately when a wrong-type element is inserted (rather than at retrieval time, which is the normal raw-type behavior).

```java
List<String> safe = Collections.checkedList(new ArrayList<>(), String.class);

safe.add("hello"); // OK

// Without checked: raw type allows Integer insertion, fails later
List rawList = safe;
rawList.add(123);  // ClassCastException thrown immediately (not at retrieval)

// Useful for catching type safety violations from legacy/unchecked code
```

---

### Q78. How do you create an immutable empty collection?

**Answer:**

```java
// Pre-Java 9
List<String> emptyList = Collections.emptyList();   // singleton, shared instance
Set<String>  emptySet  = Collections.emptySet();
Map<String, Integer> emptyMap = Collections.emptyMap();

// Java 9+ — same behavior
List<String> emptyList2 = List.of();
Set<String>  emptySet2  = Set.of();
Map<String, Integer> emptyMap2 = Map.of();

// All: immutable, size=0, mutations throw UnsupportedOperationException
```

---

### Q79. How do you find the min/max of a custom object list?

**Answer:**

```java
record Product(String name, double price) {}
List<Product> products = List.of(
    new Product("A", 9.99),
    new Product("B", 4.99),
    new Product("C", 14.99)
);

// Collections.min/max — requires Comparable or Comparator
Product cheapest = Collections.min(products, Comparator.comparingDouble(Product::price));
Product priciest = Collections.max(products, Comparator.comparingDouble(Product::price));

// Stream approach
Optional<Product> minOpt = products.stream()
    .min(Comparator.comparingDouble(Product::price));
minOpt.ifPresent(p -> System.out.println(p.name())); // "B"
```

---

### Q80. What is `Collections.addAll()` vs `List.addAll()`?

**Answer:**

```java
List<String> list = new ArrayList<>();

// Collections.addAll — adds varargs elements (faster, more convenient)
Collections.addAll(list, "A", "B", "C");

// Also can copy from array
String[] arr = {"D", "E"};
Collections.addAll(list, arr);

// List.addAll — adds from another Collection
List<String> other = List.of("X", "Y");
list.addAll(other);

// Collections.addAll is faster than list.addAll(Arrays.asList(...))
// because it avoids creating an intermediate List wrapper
```

---

## SECTION 9: Concurrent Collections (Q81–Q90)

---

### Q81. What is the difference between `Vector`, `synchronizedList`, and `CopyOnWriteArrayList`?

**Answer:**

| Aspect | `Vector` | `synchronizedList` | `CopyOnWriteArrayList` |
|--------|----------|-------------------|----------------------|
| Thread-safe | Yes (synchronized) | Yes (synchronized) | Yes (copy-on-write) |
| Read lock | Yes | Yes | No (lock-free) |
| Write cost | O(1) amortized | O(1) amortized | O(n) — copies array |
| Iterator | Fail-fast | Fail-fast (lock manually) | Fail-safe (snapshot) |
| Best for | Legacy | Frequent writes | Frequent reads, rare writes |

---

### Q82. How does `ConcurrentHashMap` differ from `synchronizedMap`?

**Answer:**

| Aspect | `ConcurrentHashMap` | `Collections.synchronizedMap` |
|--------|--------------------|-----------------------------|
| Locking | Fine-grained (node/CAS) | Single lock for entire map |
| Concurrent reads | Lock-free | Blocked (locked) |
| Concurrent writes | High throughput | Serialized |
| Null keys/values | Not allowed | Allowed |
| Iteration | Weakly consistent | Must externally synchronize |

```java
// ConcurrentHashMap atomic operations
ConcurrentHashMap<String, Integer> map = new ConcurrentHashMap<>();
map.putIfAbsent("a", 1);
map.computeIfAbsent("b", k -> k.length());
map.merge("a", 1, Integer::sum); // atomic increment
```

---

### Q83. What is `ConcurrentSkipListMap` and when do you use it?

**Answer:**

`ConcurrentSkipListMap` is a **sorted, concurrent map** — a thread-safe alternative to `TreeMap`. Based on a skip list (a probabilistic data structure).

```java
ConcurrentSkipListMap<Integer, String> map = new ConcurrentSkipListMap<>();
map.put(3, "c"); map.put(1, "a"); map.put(2, "b");
System.out.println(map); // {1=a, 2=b, 3=c} — always sorted

map.firstKey();   // 1
map.floorKey(2);  // 2
map.headMap(2);   // {1=a}
```

**Use when:** You need a sorted map accessible from multiple threads. `TreeMap` is not thread-safe.

---

### Q84. What is `LinkedBlockingDeque`?

**Answer:**

`LinkedBlockingDeque` is an optionally bounded, thread-safe, blocking double-ended queue.

```java
LinkedBlockingDeque<String> deque = new LinkedBlockingDeque<>(10); // capacity 10

deque.putFirst("A"); // blocks if full
deque.putLast("B");

String first = deque.takeFirst(); // blocks if empty
String last  = deque.takeLast();

// Non-blocking variants
deque.offerFirst("X"); // returns false if full
deque.pollLast();      // returns null if empty
```

**Use case:** Work-stealing algorithms, task scheduling (Netty uses it internally).

---

### Q85. What is `ConcurrentLinkedDeque`?

**Answer:**

`ConcurrentLinkedDeque` is an **unbounded, non-blocking, thread-safe** deque using a lock-free algorithm.

```java
ConcurrentLinkedDeque<String> deque = new ConcurrentLinkedDeque<>();
deque.offerFirst("A");
deque.offerLast("B");
deque.peekFirst(); // "A" — does not remove
deque.pollFirst(); // "A" — removes
```

vs `LinkedBlockingDeque`:
- `ConcurrentLinkedDeque` — non-blocking, unbounded.
- `LinkedBlockingDeque` — blocking, optionally bounded.

---

### Q86. How do you safely update a value in `ConcurrentHashMap`?

**Answer:**

```java
ConcurrentHashMap<String, AtomicInteger> wordCount = new ConcurrentHashMap<>();

// Correct atomic update
String word = "hello";
wordCount.computeIfAbsent(word, k -> new AtomicInteger(0)).incrementAndGet();

// Simpler with merge (Java 8+)
ConcurrentHashMap<String, Integer> simpleCount = new ConcurrentHashMap<>();
simpleCount.merge(word, 1, Integer::sum); // atomic add

// WRONG — race condition! (get then put is not atomic)
simpleCount.put(word, simpleCount.getOrDefault(word, 0) + 1); // BUG!
```

---

### Q87. What is `Collections.newSetFromMap()`?

**Answer:**

Creates a `Set` backed by any `Map` — useful for getting a concurrent `Set` backed by `ConcurrentHashMap`.

```java
// Create a ConcurrentHashSet (doesn't exist in JDK)
Set<String> concurrentSet = Collections.newSetFromMap(new ConcurrentHashMap<>());
concurrentSet.add("A");
concurrentSet.add("B");

// Java 8+ alternative
Set<String> concurrentSet2 = ConcurrentHashMap.newKeySet();
```

---

### Q88. What is the "weakly consistent" iterator of `ConcurrentHashMap`?

**Answer:**

**Weakly consistent iterator:**
- Never throws `ConcurrentModificationException`.
- May reflect some (but not necessarily all) modifications made after the iterator was created.
- Guaranteed to traverse each element at most once.

```java
ConcurrentHashMap<String, Integer> map = new ConcurrentHashMap<>();
map.put("a", 1); map.put("b", 2); map.put("c", 3);

new Thread(() -> map.put("d", 4)).start(); // concurrent modification

for (Map.Entry<String, Integer> e : map.entrySet()) {
    // May or may not see "d" — no exception thrown
    System.out.println(e);
}
```

---

### Q89. How do you use `CopyOnWriteArrayList` correctly?

**Answer:**

```java
CopyOnWriteArrayList<String> list = new CopyOnWriteArrayList<>();
list.add("A"); list.add("B"); list.add("C");

// Safe to iterate and modify concurrently
for (String s : list) {
    if (s.equals("B")) {
        list.remove(s); // creates a new copy — iterator sees old snapshot
    }
}
System.out.println(list); // [A, C]

// Good use cases:
// - Small, frequently iterated lists (event listeners, observers)
// - Read-heavy: observers, plugin registries
// - Iterations >> modifications

// Avoid for:
// - Large collections (O(n) copy per write)
// - High write throughput
```

---

### Q90. What are the best practices when using collections in multi-threaded environments?

**Answer:**

1. **Prefer concurrent collections** over synchronized wrappers: `ConcurrentHashMap` > `synchronizedMap`.
2. **Use `CopyOnWriteArrayList`** only for read-heavy, write-rare scenarios.
3. **Never iterate non-concurrent collections without synchronization** — use `synchronized(list)` block.
4. **Use atomic operations** (`putIfAbsent`, `computeIfAbsent`, `merge`) instead of manual get+put.
5. **Use `ConcurrentHashMap.newKeySet()`** for concurrent sets.
6. **Avoid `Vector` and `Hashtable`** — they're legacy and poorly designed.
7. **Don't expose mutable collections** in multi-threaded contexts — return unmodifiable views.

---

## SECTION 10: Edge Cases & Best Practices (Q91–Q100)

---

### Q91. What happens when you modify a collection while iterating with an enhanced for-loop?

**Answer:**

```java
List<String> list = new ArrayList<>(Arrays.asList("A", "B", "C"));

// WRONG — ConcurrentModificationException
for (String s : list) {
    if (s.equals("B")) list.remove(s); // throws!
}

// CORRECT options:
// 1. Iterator.remove()
Iterator<String> it = list.iterator();
while (it.hasNext()) {
    if (it.next().equals("B")) it.remove();
}

// 2. removeIf (Java 8+) — cleanest
list.removeIf(s -> s.equals("B"));

// 3. Collect to remove later
List<String> toRemove = new ArrayList<>();
for (String s : list) { if (s.equals("B")) toRemove.add(s); }
list.removeAll(toRemove);
```

---

### Q92. What are the differences between `remove(int index)` and `remove(Object o)` in a `List<Integer>`?

**Answer:**

This is a classic Java gotcha:

```java
List<Integer> list = new ArrayList<>(Arrays.asList(10, 20, 30, 40));

list.remove(2);          // removes element at INDEX 2 → [10, 20, 40]
list.remove((Integer) 20); // removes element 20 (Object) → [10, 30, 40]

// Autoboxing matters:
// remove(2)         → calls remove(int index) — removes by index
// remove(Integer.valueOf(2)) → calls remove(Object) — removes element with value 2

Integer toRemove = 20;
list.remove(toRemove); // calls remove(Object) — removes 20 ✓
```

---

### Q93. What is the behavior of `HashMap` when `hashCode()` always returns the same value?

**Answer:**

All keys hash to the same bucket — the HashMap degrades to a **linked list** (or a red-black tree in Java 8+).

```java
class BadHash {
    int value;
    BadHash(int v) { this.value = v; }
    public int hashCode() { return 42; } // ALWAYS same
    public boolean equals(Object o) { return ((BadHash)o).value == this.value; }
}

HashMap<BadHash, String> map = new HashMap<>();
// Adding n entries: O(1) insert degraded to O(n) for each lookup!
// Java 8+: after 8 entries in same bucket, converts to tree → O(log n)
```

---

### Q94. How does `PriorityQueue` NOT guarantee sorted iteration?

**Answer:**

`PriorityQueue` is a **heap**, NOT a sorted list. The **only guarantee** is that `peek()` and `poll()` return the minimum (or priority-ordered) element. Iteration order is arbitrary.

```java
PriorityQueue<Integer> pq = new PriorityQueue<>(Arrays.asList(5, 1, 3, 2, 4));

// Iteration order is NOT sorted
for (int n : pq) System.out.print(n + " "); // e.g., 1 2 3 5 4 (heap order)

// poll() order IS sorted
while (!pq.isEmpty()) System.out.print(pq.poll() + " "); // 1 2 3 4 5
```

---

### Q95. What is the difference between `HashSet.add()` returning `false` vs throwing an exception?

**Answer:**

`HashSet.add(e)` returns `false` if the element already exists (no exception). This is useful for deduplication checks:

```java
Set<String> seen = new HashSet<>();
List<String> data = Arrays.asList("a", "b", "a", "c", "b");

for (String s : data) {
    if (!seen.add(s)) {
        System.out.println("Duplicate: " + s); // a, b
    }
}
```

---

### Q96. What is the performance of `contains()` in different collections?

**Answer:**

| Collection | `contains()` Complexity |
|-----------|------------------------|
| `ArrayList` | O(n) — linear scan |
| `LinkedList` | O(n) — linear scan |
| `HashSet` | O(1) average |
| `TreeSet` | O(log n) |
| `ArrayDeque` | O(n) |
| `HashMap.containsKey()` | O(1) average |
| `HashMap.containsValue()` | O(n) — scans all values |
| `TreeMap.containsKey()` | O(log n) |

---

### Q97. What is the difference between `List.copyOf()`, `List.of()`, and `new ArrayList<>()`?

**Answer:**

```java
List<String> mutable = new ArrayList<>(Arrays.asList("A", "B", "C"));

// List.of() — truly immutable, no nulls, O(1) copy
List<String> immutable1 = List.of("A", "B", "C");

// List.copyOf() — truly immutable, no nulls, copies elements from existing collection
List<String> immutable2 = List.copyOf(mutable);  // Java 10+

// new ArrayList<>() — mutable copy
List<String> mutable2 = new ArrayList<>(mutable);

mutable.add("D");
System.out.println(immutable2); // [A, B, C] — not affected (independent copy)
System.out.println(mutable2);   // [A, B, C] — not affected
```

---

### Q98. How do you flatten a `List<List<T>>` into a `List<T>`?

**Answer:**

```java
List<List<Integer>> nested = List.of(
    List.of(1, 2, 3),
    List.of(4, 5),
    List.of(6, 7, 8, 9)
);

// flatMap — flatten nested lists
List<Integer> flat = nested.stream()
    .flatMap(Collection::stream)
    .collect(Collectors.toList());
// [1, 2, 3, 4, 5, 6, 7, 8, 9]

// Pre-Java 8
List<Integer> flat2 = new ArrayList<>();
for (List<Integer> inner : nested) {
    flat2.addAll(inner);
}
```

---

### Q99. How do you take the top-N elements from a collection?

**Answer:**

```java
List<Integer> numbers = Arrays.asList(5, 2, 8, 1, 9, 3, 7, 4, 6);

// Top 3 largest
List<Integer> top3 = numbers.stream()
    .sorted(Comparator.reverseOrder())
    .limit(3)
    .collect(Collectors.toList()); // [9, 8, 7]

// Top 3 smallest
List<Integer> bottom3 = numbers.stream()
    .sorted()
    .limit(3)
    .collect(Collectors.toList()); // [1, 2, 3]

// Efficient approach using PriorityQueue (O(n log k))
PriorityQueue<Integer> minHeap = new PriorityQueue<>(3);
for (int n : numbers) {
    minHeap.offer(n);
    if (minHeap.size() > 3) minHeap.poll();
}
System.out.println(new ArrayList<>(minHeap)); // 3 largest: [7, 9, 8] (heap order)
```

---

### Q100. What are the best practices for working with Java Collections?

**Answer:**

1. **Use interface types** for declarations: `List`, `Set`, `Map` not `ArrayList`, `HashMap`.
2. **Pre-size collections** when count is known: `new ArrayList<>(expectedSize)`.
3. **Use `isEmpty()` instead of `size() == 0`**.
4. **Prefer `List.of()` and `Set.of()`** for small immutable collections.
5. **Use `Map.getOrDefault()`, `computeIfAbsent()`, `merge()`** instead of manual null checks.
6. **Always override `hashCode()` with `equals()`** in custom objects.
7. **Use `EnumSet` and `EnumMap`** for enum-keyed collections.
8. **Use `ArrayDeque` instead of `Stack` or `LinkedList`** as queue/stack.
9. **Use `LinkedHashMap`** when insertion order matters in a map.
10. **Avoid `Hashtable` and `Vector`** — use `ConcurrentHashMap` and `CopyOnWriteArrayList`.
11. **Use `Collections.unmodifiableList()`** to return safe views from APIs.
12. **Use `removeIf()`** instead of iterator-based removal.
13. **Use `TreeMap`/`TreeSet`** when you need sorted order.
14. **Be careful with mutable keys in `HashMap`** — changing a key's hash after insertion breaks the map.
15. **Use streams + Collectors** for grouping, counting, partitioning rather than manual loops.

---

## Summary Table

| Topic | Key Classes |
|-------|------------|
| Lists | `ArrayList`, `LinkedList`, `Arrays.asList()`, `List.of()` |
| Maps | `HashMap`, `LinkedHashMap`, `TreeMap`, `EnumMap`, `WeakHashMap` |
| Sets | `HashSet`, `LinkedHashSet`, `TreeSet`, `EnumSet` |
| Queues/Deques | `PriorityQueue`, `ArrayDeque`, `LinkedList` |
| Concurrent | `ConcurrentHashMap`, `CopyOnWriteArrayList`, `BlockingQueue` |
| Sorting | `Comparable`, `Comparator`, `Collections.sort()`, `List.sort()` |
| Utilities | `Collections`, `Arrays`, `List.of()`, `Map.of()` |


