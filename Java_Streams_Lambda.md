# 100 Java Streams & Lambda Interview Questions & Answers

> Covers: Lambda Expressions, Functional Interfaces, Stream API, Collectors,
> Optional, Method References, Parallel Streams, and Functional Programming.

---

## SECTION 1: Lambda Expressions (Q1–Q20)

### Q1. What is a Lambda expression?
**Answer:**
A lambda is a concise anonymous function — a block of code that can be passed around and executed.
```java
// Old way: anonymous inner class
Runnable r = new Runnable() {
    @Override
    public void run() { System.out.println("Hello"); }
};

// Lambda equivalent
Runnable r = () -> System.out.println("Hello");

// Syntax: (parameters) -> body
// No params:     ()         -> expression
// One param:     x          -> expression  (parens optional)
// Multi params:  (x, y)     -> expression
// Multi-line:    (x, y)     -> { statement1; statement2; return result; }

// Examples:
Comparator<String> c = (a, b) -> a.compareTo(b);
Predicate<Integer> isEven = n -> n % 2 == 0;
Function<String, Integer> len = s -> s.length();
BinaryOperator<Integer> add = (x, y) -> x + y;
```

### Q2. What are Functional Interfaces?
**Answer:**
An interface with exactly one abstract method. Lambdas implement functional interfaces.
```java
@FunctionalInterface  // optional annotation, prevents accidental methods
interface Transformer<T, R> {
    R transform(T input);  // single abstract method
    // Can have default methods, static methods (still functional)
    default Transformer<T, R> andLog() {
        return input -> { R result = transform(input); System.out.println(result); return result; }
    }
}

// Java built-in functional interfaces (java.util.function)
Predicate<T>          // T → boolean                  test(T t)
Function<T,R>         // T → R                         apply(T t)
Consumer<T>           // T → void                      accept(T t)
Supplier<T>           // ()→ T                         get()
BiFunction<T,U,R>     // T,U → R                       apply(T t, U u)
BiPredicate<T,U>      // T,U → boolean                 test(T t, U u)
BiConsumer<T,U>       // T,U → void                    accept(T t, U u)
UnaryOperator<T>      // T → T                         apply(T t)
BinaryOperator<T>     // T,T → T                       apply(T t1, T t2)
Runnable              // ()→ void                      run()
Callable<T>           // ()→ T (throws)                call()
```

### Q3. What is a Method Reference?
**Answer:**
```java
// Method reference: shorthand for lambda calling existing method
// Syntax: Class::method  or  object::method

// 1. Static method: Class::staticMethod
Function<String, Integer> parse = Integer::parseInt;
// Equivalent: s -> Integer.parseInt(s)

// 2. Instance method of specific object: obj::instanceMethod
String prefix = "Hello, ";
Function<String, String> greet = prefix::concat;
// Equivalent: s -> prefix.concat(s)

// 3. Instance method of arbitrary object: Class::instanceMethod
Function<String, String> upper = String::toUpperCase;
// Equivalent: s -> s.toUpperCase()

// 4. Constructor: Class::new
Supplier<ArrayList<String>> factory = ArrayList::new;
// Equivalent: () -> new ArrayList<>()

// Examples in streams
List<String> names = List.of("Alice", "Bob", "Charlie");
names.stream()
    .map(String::toUpperCase)        // instance method
    .forEach(System.out::println);   // instance method of specific object
```

### Q4. What is variable capture in lambdas?
**Answer:**
```java
// Lambdas can capture variables from enclosing scope
// Captured variables must be effectively final (not reassigned)

String message = "Hello";  // effectively final
Runnable r = () -> System.out.println(message); // OK — captures message

// ERROR: variable must be effectively final
String s = "Hi";
s = "Bye";  // reassigned!
Runnable r2 = () -> System.out.println(s); // COMPILE ERROR

// Workaround for mutable counter — use array or AtomicInteger
int[] counter = {0};
list.forEach(item -> counter[0]++); // works but not thread-safe
AtomicInteger count = new AtomicInteger(0);
list.forEach(item -> count.incrementAndGet()); // thread-safe

// Instance fields: can be used even if not final (captured via 'this')
class Processor {
    private String prefix = ">> ";
    void process(List<String> items) {
        items.forEach(item -> System.out.println(prefix + item)); // OK
    }
}
```

### Q5. What are the built-in functional interfaces in Java?
**Answer:**
```java
// Predicate: test condition
Predicate<String> isLong = s -> s.length() > 5;
isLong.test("Hello");      // false
isLong.test("Hello World"); // true
isLong.negate();           // opposite
isLong.and(other);         // AND
isLong.or(other);          // OR
Predicate.not(isLong);     // Java 11: negate

// Function: transform
Function<String, Integer> length = String::length;
length.apply("Hello"); // 5
length.andThen(n -> n * 2); // compose: length then multiply
length.compose(String::trim); // compose: trim then length

// Consumer: consume without return
Consumer<String> print = System.out::println;
print.accept("Hello");
print.andThen(s -> log(s)); // chain consumers

// Supplier: provide without input
Supplier<String> supplier = () -> "Hello";
supplier.get();

// BiFunction: two inputs, one output
BiFunction<String, Integer, String> repeat = (s, n) -> s.repeat(n);
repeat.apply("ab", 3); // "ababab"
```

### Q6. What is `Predicate` composition?
**Answer:**
```java
Predicate<Integer> isPositive = n -> n > 0;
Predicate<Integer> isEven = n -> n % 2 == 0;

// AND: both must be true
Predicate<Integer> positiveAndEven = isPositive.and(isEven);
positiveAndEven.test(4);  // true
positiveAndEven.test(-4); // false

// OR: at least one must be true
Predicate<Integer> positiveOrEven = isPositive.or(isEven);
positiveOrEven.test(3);  // true (positive)
positiveOrEven.test(-2); // true (even)

// NEGATE: flip the result
Predicate<Integer> isNegativeOrOdd = positiveAndEven.negate();
isNegativeOrOdd.test(3); // true (not positive-and-even)

// Predicate.not() (Java 11)
List<String> notEmpty = list.stream()
    .filter(Predicate.not(String::isEmpty))
    .collect(Collectors.toList());
```

### Q7. What are primitive functional interfaces?
**Answer:**
```java
// Avoid boxing/unboxing with specialized primitive versions:

// IntPredicate, LongPredicate, DoublePredicate
IntPredicate isPositive = n -> n > 0;
isPositive.test(5); // no boxing!

// IntFunction<R>, LongFunction<R>, DoubleFunction<R>
IntFunction<String> intToStr = Integer::toString;

// ToIntFunction<T>, ToLongFunction<T>, ToDoubleFunction<T>
ToIntFunction<String> strlen = String::length;

// IntUnaryOperator, LongUnaryOperator, DoubleUnaryOperator
IntUnaryOperator triple = n -> n * 3;

// IntBinaryOperator, LongBinaryOperator, DoubleBinaryOperator
IntBinaryOperator add = (a, b) -> a + b;

// IntSupplier, LongSupplier, DoubleSupplier
IntSupplier random = () -> (int)(Math.random() * 100);

// IntConsumer, LongConsumer, DoubleConsumer
IntConsumer print = System.out::println;

// ObjIntConsumer, ObjLongConsumer, ObjDoubleConsumer
ObjIntConsumer<String> repeat = (s, n) -> System.out.println(s.repeat(n));
```

### Q8-Q20: Lambda Quick Reference

**Q8: Lambda vs anonymous class?**
```
Lambda: no new class file, 'this' refers to enclosing instance, lighter
Anonymous: creates class file, 'this' is anonymous class instance, heavier
Lambda: functional interface only; anonymous: can implement any interface/class
```

**Q9: Effectively final?**
```java
// Variables used in lambda must be effectively final (Java 8+)
int x = 10;   // effectively final — never reassigned
// x = 20;   // would make it not effectively final
Runnable r = () -> System.out.println(x); // OK
```

**Q10: Default methods in functional interfaces?**
```java
@FunctionalInterface
interface Validator<T> {
    boolean validate(T value);                         // abstract
    default Validator<T> and(Validator<T> other) {    // default
        return v -> this.validate(v) && other.validate(v);
    }
    static <T> Validator<T> notNull() {               // static
        return Objects::nonNull;
    }
}
```

**Q11: Function.identity()?**
```java
Function.identity()    // returns its input unchanged: x -> x
// Useful in streams
Map<String, String> map = list.stream()
    .collect(Collectors.toMap(Function.identity(), String::toUpperCase));
```

**Q12: Chaining Consumers?**
```java
Consumer<String> log = s -> System.out.println("LOG: " + s);
Consumer<String> save = s -> database.save(s);
Consumer<String> logAndSave = log.andThen(save);
logAndSave.accept("event"); // logs then saves
```

**Q13: Lambda serialization?**
```java
// Lambdas can be serialized if:
// 1. Target functional interface is Serializable
// 2. All captured variables are Serializable
Serializable s = (Serializable & Runnable) () -> System.out.println("Hi");
```

**Q14: Closure in Java?**
```java
// Closure: lambda that captures state from enclosing scope
public Runnable createCounter(int start) {
    int[] count = {start}; // effectively final array (mutable content)
    return () -> System.out.println("Count: " + count[0]++);
}
// Each call creates a new closure with its own 'count'
```

**Q15-Q20: More Lambda Tips**
- **Q15:** Lambda target type determines which functional interface is used
- **Q16:** Multiple method reference types: static, instance-bound, instance-unbound, constructor
- **Q17:** `Comparator.comparing()` builds comparators from key extractors
- **Q18:** `Comparator.thenComparing()` for multi-field sort
- **Q19:** BiConsumer example: `map.forEach((k, v) -> System.out.println(k + "=" + v))`
- **Q20:** ObjIntConsumer example: `IntStream.range(0, list.size()).forEach((i) -> process(list.get(i), i))`

---

## SECTION 2: Stream API Fundamentals (Q21–Q50)

### Q21. What is the Stream API?
**Answer:**
Streams process sequences of elements with functional-style operations.
```java
// Stream pipeline: source → intermediate ops → terminal op
List<Integer> numbers = List.of(1, 2, 3, 4, 5, 6, 7, 8, 9, 10);

int sumOfEvenSquares = numbers.stream()         // source
    .filter(n -> n % 2 == 0)                    // intermediate
    .map(n -> n * n)                            // intermediate
    .reduce(0, Integer::sum);                   // terminal

// Key properties:
// - Lazy: intermediate ops not executed until terminal op
// - Not reusable: once consumed, cannot be reused
// - Doesn't modify source: creates new stream
// - Can be parallel: .parallelStream() or .parallel()
```

### Q22. How to create Streams?
**Answer:**
```java
// From Collection
Stream<String> s1 = list.stream();
Stream<String> s2 = list.parallelStream();

// From values
Stream<String> s3 = Stream.of("a", "b", "c");
Stream<String> empty = Stream.empty();

// From array
Stream<String> s4 = Arrays.stream(new String[]{"a", "b"});
IntStream ints = Arrays.stream(new int[]{1, 2, 3});

// Range (IntStream)
IntStream range = IntStream.range(0, 10);     // 0 to 9
IntStream rangeInclusive = IntStream.rangeClosed(1, 10); // 1 to 10

// Infinite streams (lazy!)
Stream<Integer> infinite = Stream.iterate(0, n -> n + 2); // 0,2,4,6,...
Stream<Double> random = Stream.generate(Math::random);     // random doubles

// Stream.iterate with predicate (Java 9)
Stream<Integer> upTo100 = Stream.iterate(0, n -> n < 100, n -> n + 2);

// Files
Stream<String> lines = Files.lines(Path.of("file.txt"));

// String chars
IntStream chars = "Hello".chars(); // stream of char codes
```

### Q23. What are the intermediate operations?
**Answer:**
```java
Stream<T> stream = Stream.of(1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
    .map(s)          // ...

// filter: keep elements matching predicate
.filter(n -> n % 2 == 0)            // [2,4,6,8,10]

// map: transform each element
.map(n -> n * 2)                    // [4,8,12,16,20]

// flatMap: transform to stream, flatten
.flatMap(n -> Stream.of(n, n*10))   // [4,40,8,80,...] (flatten)

// distinct: remove duplicates
.distinct()                          // unique elements

// sorted: sort elements
.sorted()                            // natural order
.sorted(Comparator.reverseOrder())   // custom order

// limit: take first N
.limit(5)                            // first 5 elements

// skip: skip first N
.skip(2)                             // skip first 2

// peek: side effect without consuming
.peek(n -> System.out.println("Processing: " + n)) // for debugging

// mapToInt/Long/Double: convert to primitive stream
.mapToInt(Integer::intValue)         // IntStream (no boxing)
```

### Q24. What are the terminal operations?
**Answer:**
```java
Stream<Integer> s = Stream.of(1, 2, 3, 4, 5);

// forEach: consume each element
s.forEach(System.out::println);

// collect: collect into collection
List<Integer> list = s.collect(Collectors.toList());
Set<Integer> set = s.collect(Collectors.toSet());
Map<String, Integer> map = s.collect(Collectors.toMap(Object::toString, n -> n));

// reduce: fold into single value
Optional<Integer> sum = s.reduce((a, b) -> a + b);
int sum = s.reduce(0, Integer::sum);  // with identity

// count: number of elements
long count = s.count();

// findFirst / findAny
Optional<Integer> first = s.filter(n -> n > 3).findFirst(); // 4
Optional<Integer> any = s.parallel().findAny(); // any element

// anyMatch / allMatch / noneMatch
boolean hasEven = s.anyMatch(n -> n % 2 == 0);   // true
boolean allPos = s.allMatch(n -> n > 0);           // true
boolean noneNeg = s.noneMatch(n -> n < 0);         // true

// min / max
Optional<Integer> max = s.max(Comparator.naturalOrder());

// toArray
Object[] arr = s.toArray();
Integer[] typedArr = s.toArray(Integer[]::new);
```

### Q25. What is `collect()` and `Collectors`?
**Answer:**
```java
List<Employee> employees = getEmployees();

// toList, toSet, toUnmodifiableList (Java 10+)
List<String> names = employees.stream().map(Employee::getName).collect(Collectors.toList());
List<String> names2 = employees.stream().map(Employee::getName).toList(); // Java 16+

// toMap
Map<Long, Employee> byId = employees.stream()
    .collect(Collectors.toMap(Employee::getId, Function.identity()));
// With merge function (handle duplicate keys)
Map<String, Employee> byName = employees.stream()
    .collect(Collectors.toMap(Employee::getName, e -> e, (e1, e2) -> e1));

// groupingBy
Map<String, List<Employee>> byDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment));

// groupingBy with downstream collector
Map<String, Long> countByDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment, Collectors.counting()));

Map<String, Double> avgSalaryByDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment,
        Collectors.averagingDouble(Employee::getSalary)));

// partitioningBy (splits into true/false)
Map<Boolean, List<Employee>> seniorJunior = employees.stream()
    .collect(Collectors.partitioningBy(e -> e.getYears() > 5));

// joining
String csv = employees.stream()
    .map(Employee::getName)
    .collect(Collectors.joining(", ", "[", "]")); // "[Alice, Bob, Charlie]"

// summarizingInt/Long/Double
IntSummaryStatistics stats = employees.stream()
    .collect(Collectors.summarizingInt(Employee::getAge));
stats.getMin(); stats.getMax(); stats.getAverage(); stats.getSum(); stats.getCount();
```

### Q26. What is `reduce()`?
**Answer:**
```java
// reduce: combine all elements into single result
List<Integer> nums = List.of(1, 2, 3, 4, 5);

// With identity (no Optional — identity returned if empty)
int sum = nums.stream().reduce(0, (a, b) -> a + b); // 15
int product = nums.stream().reduce(1, (a, b) -> a * b); // 120

// Without identity (returns Optional)
Optional<Integer> max = nums.stream().reduce((a, b) -> a > b ? a : b); // Optional[5]

// Three-arg reduce for parallel streams
int parallelSum = nums.parallelStream().reduce(
    0,              // identity
    Integer::sum,   // accumulator
    Integer::sum    // combiner (merges partial results from threads)
);

// reduce vs collect:
// reduce: for immutable aggregation (sum, max, concatenation)
// collect: for mutable aggregation (building collections, strings)
// AVOID: reduce to build a list (creates intermediate lists — use collect!)
```

### Q27. What is `flatMap()`?
**Answer:**
```java
// flatMap: transform each element to a stream, then flatten all streams

// Example: list of lists → flat list
List<List<Integer>> nested = List.of(
    List.of(1, 2, 3),
    List.of(4, 5),
    List.of(6, 7, 8, 9)
);
List<Integer> flat = nested.stream()
    .flatMap(List::stream)
    .collect(toList()); // [1,2,3,4,5,6,7,8,9]

// Example: split sentences into words
List<String> sentences = List.of("Hello World", "Java Streams");
List<String> words = sentences.stream()
    .flatMap(s -> Arrays.stream(s.split(" ")))
    .collect(toList()); // [Hello, World, Java, Streams]

// Example: get all orders from all users
List<Order> allOrders = users.stream()
    .flatMap(user -> user.getOrders().stream())
    .collect(toList());

// flatMap vs map:
// map: one element → one element (1:1)
// flatMap: one element → stream of elements (1:N), then flatten to 1:1
```

### Q28. What is `Optional`?
**Answer:**
```java
// Optional: container for potentially absent value (avoid nulls)

// Creating
Optional<String> opt = Optional.of("hello");    // never null
Optional<String> maybe = Optional.ofNullable(getString()); // may be null
Optional<String> empty = Optional.empty();

// Checking
opt.isPresent(); // true
opt.isEmpty();   // Java 11: false

// Getting value
opt.get();                        // throws NoSuchElementException if empty
opt.orElse("default");            // return default if empty
opt.orElseGet(() -> loadDefault()); // supplier — lazy
opt.orElseThrow(RuntimeException::new); // throw if empty

// Transforming
opt.map(String::toUpperCase);     // transform if present
opt.flatMap(s -> parse(s));       // flatMap — function returns Optional
opt.filter(s -> s.length() > 3);  // filter — return empty if doesn't match

// Action if present
opt.ifPresent(System.out::println);  // consume if present
opt.ifPresentOrElse(System.out::println, () -> System.out.println("empty")); // Java 9

// Chaining (Java 9)
opt.or(() -> Optional.of("fallback")); // alternative Optional if empty

// Stream (Java 9): 0 or 1 element stream
Stream<String> stream = opt.stream();
```

### Q29. What are `map()` vs `flatMap()` in Optional?
**Answer:**
```java
// map: transform value inside Optional
Optional<String> name = Optional.of("  Alice  ");
Optional<String> trimmed = name.map(String::trim); // Optional["Alice"]

// flatMap: when mapping function returns Optional (avoids Optional<Optional>)
Optional<User> user = findUser(id);
Optional<Address> address = user.flatMap(u -> u.getAddress()); // Optional<Address>
// vs
Optional<Optional<Address>> nested = user.map(u -> u.getAddress()); // WRONG — nested!

// Chaining
Optional<String> city = findUser(id)
    .flatMap(User::getAddress)
    .flatMap(Address::getCity)
    .map(String::toUpperCase);

// OLD way without Optional (null checks)
User user = findUser(id);
String city = null;
if (user != null && user.getAddress() != null && user.getAddress().getCity() != null) {
    city = user.getAddress().getCity().toUpperCase();
}
```

### Q30. What are `IntStream`, `LongStream`, `DoubleStream`?
**Answer:**
```java
// Primitive specializations — avoid boxing/unboxing overhead

IntStream ints = IntStream.range(1, 6);   // 1,2,3,4,5

// Aggregate operations (no boxing needed)
ints.sum();       // 15
ints.average();   // OptionalDouble[3.0]
ints.min();       // OptionalInt[1]
ints.max();       // OptionalInt[5]
ints.summaryStatistics(); // IntSummaryStatistics

// Convert to object stream
Stream<Integer> boxed = ints.boxed();
Stream<String> mapped = ints.mapToObj(i -> "item" + i);

// Convert object stream to primitive
IntStream fromList = list.stream().mapToInt(Integer::intValue);
LongStream longs = list.stream().mapToLong(Long::parseLong);

// IntStream.range for indexed operations
IntStream.range(0, list.size())
    .forEach(i -> System.out.println(i + ": " + list.get(i)));
```

---

## SECTION 3: Advanced Streams (Q31–Q60)

### Q31. What is `Collectors.groupingBy()`?
**Answer:**
```java
List<Employee> employees = getEmployees();

// Simple grouping
Map<String, List<Employee>> byDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment));

// Count per group
Map<String, Long> countByDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment, Collectors.counting()));

// Max salary per dept
Map<String, Optional<Employee>> topPaidByDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment,
        Collectors.maxBy(Comparator.comparingDouble(Employee::getSalary))));

// Collect to set instead of list
Map<String, Set<String>> namesByDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment,
        Collectors.mapping(Employee::getName, Collectors.toSet())));

// Multi-level grouping
Map<String, Map<String, List<Employee>>> byDeptAndCity = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment,
        Collectors.groupingBy(Employee::getCity)));
```

### Q32. What is `Collectors.toMap()` and pitfalls?
**Answer:**
```java
// Basic toMap
Map<Long, String> idToName = employees.stream()
    .collect(Collectors.toMap(Employee::getId, Employee::getName));

// PITFALL 1: duplicate keys → IllegalStateException
// Fix: provide merge function
Map<String, Employee> byDept = employees.stream()
    .collect(Collectors.toMap(Employee::getDept, e -> e,
        (e1, e2) -> e1)); // keep first on conflict

// PITFALL 2: null values → NullPointerException
// Fix: filter nulls or use alternative
Map<String, String> map = list.stream()
    .filter(e -> e.getValue() != null)
    .collect(Collectors.toMap(Entry::getKey, Entry::getValue));

// Specify map type
Map<String, Integer> linkedMap = employees.stream()
    .collect(Collectors.toMap(Employee::getName, Employee::getAge,
        (e1, e2) -> e1, LinkedHashMap::new)); // preserve insertion order
```

### Q33. What is a custom Collector?
**Answer:**
```java
// Collector<T, A, R>: T=input, A=accumulator, R=result
Collector<Integer, List<Integer>, List<Integer>> evensCollector = Collector.of(
    ArrayList::new,                        // supplier: create accumulator
    (list, n) -> { if (n % 2 == 0) list.add(n); }, // accumulator
    (list1, list2) -> { list1.addAll(list2); return list1; }, // combiner (parallel)
    Collector.Characteristics.IDENTITY_FINISH // finisher is identity
);

List<Integer> evens = Stream.of(1,2,3,4,5,6).collect(evensCollector);
// [2, 4, 6]

// Simpler: use collectingAndThen to wrap existing collector
List<Integer> unmodifiable = Stream.of(1,2,3)
    .collect(Collectors.collectingAndThen(
        Collectors.toList(),
        Collections::unmodifiableList));
```

### Q34. What is parallel stream?
**Answer:**
```java
// Parallel stream: splits data, processes in parallel, merges results
// Uses ForkJoinPool.commonPool() by default

List<Integer> numbers = IntStream.rangeClosed(1, 1_000_000)
    .boxed().collect(Collectors.toList());

// Sequential
long sum = numbers.stream().mapToLong(Integer::longValue).sum();

// Parallel — faster for CPU-bound large data
long parallelSum = numbers.parallelStream().mapToLong(Integer::longValue).sum();

// Convert existing stream
numbers.stream().parallel().mapToLong(Integer::longValue).sum();

// RULES for parallel streams:
// ✓ Stateless operations (don't depend on element order/state)
// ✓ Non-interfering (don't modify source)
// ✓ Large data (small data: overhead > benefit)
// ✓ CPU-bound (not I/O bound)
// ✗ Avoid shared mutable state (race conditions)
// ✗ Avoid blocking operations (starves ForkJoinPool)
```

### Q35. What are stateful vs stateless stream operations?
**Answer:**
```java
// Stateless: each element processed independently
.filter()       // doesn't need to know other elements
.map()          // doesn't need to know other elements
.flatMap()      // doesn't need to know other elements

// Stateful: need to see other elements to produce result
.distinct()     // needs to track seen elements
.sorted()       // needs to see all elements before outputting
.limit()        // tracks count
.skip()         // tracks count

// Stateful ops in parallel streams have extra overhead
// sorted() in parallel: must collect all elements, then sort
// distinct() in parallel: must synchronize across threads
Stream.of(3,1,4,1,5,9,2,6).parallel().sorted().distinct().toList();
```

### Q36. What are `Spliterator` and characteristics?
**Answer:**
```java
// Spliterator: splits a source for parallel processing
List<String> list = List.of("a", "b", "c", "d");
Spliterator<String> spliterator = list.spliterator();

System.out.println(spliterator.estimateSize()); // 4
System.out.println(spliterator.characteristics()); // bitmask

// Characteristics:
// ORDERED: elements have defined encounter order (ArrayList)
// DISTINCT: no duplicates (Set)
// SORTED: elements in sorted order (TreeSet)
// SIZED: size known upfront (ArrayList)
// NONNULL: no null elements
// IMMUTABLE: source cannot be modified
// CONCURRENT: modification safe during traversal
// SUBSIZED: splits are also SIZED

// Custom Spliterator for infinite sequences
Spliterator<Integer> infiniteEven = new Spliterator<>() {
    int next = 0;
    public boolean tryAdvance(Consumer<? super Integer> action) {
        action.accept(next); next += 2; return true;
    }
    public Spliterator<Integer> trySplit() { /* split for parallel */ return null; }
    public long estimateSize() { return Long.MAX_VALUE; }
    public int characteristics() { return ORDERED | NONNULL; }
};
```

### Q37. What is stream short-circuiting?
**Answer:**
```java
// Short-circuit: stops processing once result can be determined
// This enables processing of infinite streams!

// findFirst: returns first match (stops immediately)
Optional<Integer> first = IntStream.iterate(0, n -> n + 1)
    .filter(n -> n * n > 1000)
    .findFirst(); // Optional[32] — stops at 32

// anyMatch: stops at first true
boolean hasLarge = IntStream.range(1, 1_000_000)
    .anyMatch(n -> n > 500); // stops at 501

// limit: takes first N elements
List<Integer> first10 = IntStream.iterate(0, n -> n + 1)
    .limit(10)    // stops after 10
    .boxed().collect(toList());

// Short-circuit intermediates + terminal:
// allMatch, noneMatch, findFirst, findAny, limit, skip
```

### Q38-Q60: Streams Quick Reference

**Q38: Stream.of() vs Arrays.stream()?**
```java
// Stream.of(arr) wraps array as single element: Stream<int[]>
// Arrays.stream(arr) properly handles arrays: IntStream
int[] arr = {1, 2, 3};
Stream<int[]> wrong = Stream.of(arr);   // Stream with ONE element (the array)
IntStream right = Arrays.stream(arr);   // IntStream with THREE elements
```

**Q39: Collecting to specific list type?**
```java
// Java 16+: .toList() → unmodifiable list
// Java 8+: .collect(Collectors.toUnmodifiableList()) → unmodifiable
// Mutable: .collect(Collectors.toCollection(ArrayList::new))
stream.collect(Collectors.toCollection(LinkedList::new)); // LinkedList
```

**Q40: Stream.iterate vs Stream.generate?**
```java
// iterate: successive values based on previous
Stream.iterate(1, n -> n * 2)        // 1,2,4,8,16,...
Stream.iterate(0, n < 100, n -> n+1) // Java 9: with hasNext predicate

// generate: each element independently
Stream.generate(Math::random)         // random doubles
Stream.generate(() -> "hello")        // infinite stream of "hello"
```

**Q41: Collectors.teeing (Java 12+)?**
```java
// Process stream with two collectors simultaneously, merge results
Map.Entry<Long, Double> countAndAvg = employees.stream()
    .collect(Collectors.teeing(
        Collectors.counting(),
        Collectors.averagingDouble(Employee::getSalary),
        Map::entry // merge function
    ));
```

**Q42: Stream order guarantees?**
```java
// Ordered sources: List, arrays → ordered stream
// Unordered sources: HashSet → unordered stream
// Ordered ops: sorted(), limit(), findFirst() respect order
// Unordered ops: findAny(), anyMatch() don't need order
list.stream().unordered().distinct() // hint: ignore order for optimization
```

**Q43: Peek() use case?**
```java
// peek: debug intermediate state (doesn't consume)
Stream.of(1,2,3,4,5)
    .peek(n -> System.out.println("Before filter: " + n))
    .filter(n -> n % 2 == 0)
    .peek(n -> System.out.println("After filter: " + n))
    .sum();
// Note: peek may not execute if terminal op doesn't consume all elements
```

**Q44: Numeric stream conversions?**
```java
IntStream.of(1,2,3).boxed();            // IntStream → Stream<Integer>
IntStream.of(1,2,3).asLongStream();     // IntStream → LongStream
IntStream.of(1,2,3).asDoubleStream();   // IntStream → DoubleStream
Stream<Integer>.mapToInt(Integer::intValue); // Stream<Integer> → IntStream
```

**Q45: Collectors.counting() vs Stream.count()?**
```java
// Use Stream.count() for simple counting
long count = stream.count();
// Use Collectors.counting() as downstream collector in groupingBy
Map<String, Long> countPerGroup = stream.collect(
    Collectors.groupingBy(e -> e.getDept(), Collectors.counting()));
```

**Q46: Finding duplicates with streams?**
```java
// Find duplicate elements
Set<Integer> seen = new HashSet<>();
List<Integer> duplicates = list.stream()
    .filter(n -> !seen.add(n)) // add returns false if already exists
    .distinct()
    .collect(toList());
```

**Q47: FlatMapToInt / FlatMapToLong / FlatMapToDouble?**
```java
// flatMap → Stream; flatMapToInt → IntStream (no boxing)
OptionalDouble avg = users.stream()
    .flatMapToInt(user -> user.getScores().stream().mapToInt(Integer::intValue))
    .average();
```

**Q48: Stream vs Iterator?**
```
Iterator: pull-based, external iteration, cannot parallelize easily
Stream: push-based, internal iteration, parallelizable, functional ops
Stream is declarative (what), Iterator is imperative (how)
```

**Q49: takeWhile / dropWhile (Java 9)?**
```java
// takeWhile: take while predicate true (stops at first false)
Stream.of(1,2,3,4,1,5).takeWhile(n -> n < 4).toList(); // [1,2,3]

// dropWhile: skip while predicate true, take rest
Stream.of(1,2,3,4,1,5).dropWhile(n -> n < 4).toList(); // [4,1,5]
```

**Q50: Stream performance tips?**
```
1. Use primitive streams (IntStream) to avoid boxing
2. Use lazy evaluation — filter early, map late
3. Avoid stateful lambdas in parallel streams
4. Use sorted() before distinct() for better performance
5. Parallel streams: only worth it for large data (>10k elements, CPU-bound)
6. Short-circuit operations when possible
7. Stream.toList() (Java 16) faster than collect(Collectors.toList())
```

---

## SECTION 4: Functional Programming (Q51–Q80)

### Q51. What is pure function?
**Answer:**
```java
// Pure function: same inputs → same output, no side effects
// Good for streams, parallel processing, testing

// PURE: no side effects, deterministic
int add(int a, int b) { return a + b; }
String trim(String s) { return s.trim(); }

// IMPURE: side effects
int incrementCounter(int n) {
    count++;          // side effect: modifies external state
    return n + count;
}
void print(String s) { System.out.println(s); } // side effect: I/O
```

### Q52. What is function composition?
**Answer:**
```java
Function<Integer, Integer> doubleIt = n -> n * 2;
Function<Integer, Integer> addTen = n -> n + 10;

// andThen: apply first, then second
Function<Integer, Integer> doubleThenAdd = doubleIt.andThen(addTen);
doubleThenAdd.apply(5); // (5*2)+10 = 20

// compose: apply second first, then first
Function<Integer, Integer> addThenDouble = doubleIt.compose(addTen);
addThenDouble.apply(5); // (5+10)*2 = 30

// Chain multiple functions
Function<String, String> pipeline = 
    ((Function<String, String>)String::trim)
    .andThen(String::toLowerCase)
    .andThen(s -> s.replace(" ", "_"));
pipeline.apply("  Hello World  "); // "hello_world"
```

### Q53. What is currying in Java?
**Answer:**
```java
// Currying: transform f(a,b) into f(a)(b)
// Java: multi-arg function → chain of single-arg functions

// Curried add
Function<Integer, Function<Integer, Integer>> curriedAdd =
    a -> b -> a + b;
Function<Integer, Integer> add5 = curriedAdd.apply(5); // partial application
add5.apply(3); // 8
add5.apply(10); // 15

// Curried BiFunction helper
static <A, B, R> Function<A, Function<B, R>> curry(BiFunction<A, B, R> f) {
    return a -> b -> f.apply(a, b);
}
Function<String, Function<String, String>> concat = curry(String::concat);
Function<String, String> greet = concat.apply("Hello, ");
greet.apply("Alice"); // "Hello, Alice"
```

### Q54. What is memoization?
**Answer:**
```java
// Memoization: cache results of expensive function calls
Map<Integer, Long> cache = new ConcurrentHashMap<>();

Function<Integer, Long> memoFib = null;
// Self-referential memoized fibonacci
memoFib = n -> cache.computeIfAbsent(n, k -> {
    if (k <= 1) return (long) k;
    return fib(k-1) + fib(k-2); // would use memoized version
});

// Simple memoize helper
static <T, R> Function<T, R> memoize(Function<T, R> fn) {
    Map<T, R> cache = new ConcurrentHashMap<>();
    return input -> cache.computeIfAbsent(input, fn);
}
Function<Integer, Integer> memoizedExpensive = memoize(n -> expensiveComputation(n));
memoizedExpensive.apply(10); // computed and cached
memoizedExpensive.apply(10); // returned from cache (instant)
```

### Q55-Q80: Functional Programming Q&A

**Q55: What is a monad in Java?**
```
Optional and CompletableFuture are monad-like:
- Wrap a value (unit/return)
- flatMap for chaining (bind)
- Compose operations without explicit null/error handling
Optional.of(value).flatMap(f).flatMap(g) — chain without null checks
```

**Q56: Predicate.not (Java 11)?**
```java
List<String> nonEmpty = list.stream()
    .filter(Predicate.not(String::isEmpty))
    .collect(toList());
// Instead of: .filter(s -> !s.isEmpty())
```

**Q57: Comparator.comparing()?**
```java
employees.sort(Comparator.comparing(Employee::getName));
employees.sort(Comparator.comparing(Employee::getSalary).reversed());
employees.sort(Comparator.comparing(Employee::getDept)
    .thenComparing(Employee::getName)); // multi-field sort
employees.sort(Comparator.comparing(Employee::getName,
    Comparator.nullsFirst(Comparator.naturalOrder()))); // handle nulls
```

**Q58: Stream to map with getOrDefault?**
```java
Map<String, Integer> wordCount = words.stream()
    .collect(Collectors.toMap(w -> w, w -> 1, Integer::sum));
// Counts occurrences of each word
```

**Q59: Generating test data with streams?**
```java
List<User> testUsers = IntStream.range(1, 101)
    .mapToObj(i -> new User(i, "User" + i, "user" + i + "@example.com"))
    .collect(toList());
```

**Q60: Stream.ofNullable (Java 9)?**
```java
// Creates stream of 0 or 1 element (null-safe)
Stream<String> s = Stream.ofNullable(getString()); // empty if null
// Equivalent: Optional.ofNullable(x).stream()
```

**Q61-Q80: More Functional Tips**
```
Q61: Method refs for constructor: Stream.generate(User::new)
Q62: Collectors.toUnmodifiableMap (Java 10): unmodifiable Map
Q63: Stream.concat: combine two streams: Stream.concat(s1, s2)
Q64: flatMap for Optional: opt.flatMap(User::getAddress)
Q65: Collectors.filtering (Java 9): downstream filter in groupingBy
Q66: Collectors.flatMapping (Java 9): downstream flatMap in groupingBy
Q67: Stream.Builder: build stream element by element
Q68: IntStream.sum() faster than Stream<Integer>.mapToInt().sum()
Q69: Avoid side effects in sorted() comparator — comparators must be consistent
Q70: reduce identity must be neutral element: 0 for sum, 1 for product, "" for concat
Q71: Collectors.toMap with EnumMap: toMap(k, v, merge, () -> new EnumMap<>(Status.class))
Q72: Stream pipeline optimization: filter early, mapToInt to avoid boxing
Q73: mapMulti (Java 16): replace one element with zero or more
Q74: Stream.iterate for Fibonacci: Stream.iterate(new int[]{0,1}, f -> new int[]{f[1],f[0]+f[1]})
Q75: Function.andThen vs Function.compose: andThen(g)(x) = g(f(x)); compose(g)(x) = f(g(x))
Q76: Collectors.toConcurrentMap for parallel collection
Q77: groupingByConcurrent for parallel collection
Q78: summingInt/Long/Double as downstream collector
Q79: Stream.empty() returns empty stream — use in conditional returns
Q80: Optional.or() (Java 9): chain fallback Optionals
```

---

## SECTION 5: Interview Scenarios (Q81–Q100)

### Q81. Find second largest number in list?
```java
OptionalInt second = IntStream.of(3, 1, 4, 1, 5, 9, 2, 6)
    .distinct()
    .sorted()
    .skip(1)  // skip smallest
    // OR:
    .max();   // WRONG — this gets max of remaining

// Correct:
OptionalInt secondLargest = list.stream()
    .distinct()
    .sorted(Comparator.reverseOrder())
    .skip(1)
    .findFirst()
    .map(OptionalInt::of).orElse(OptionalInt.empty());
```

### Q82. Count words in sentence?
```java
String sentence = "the quick brown fox jumps over the lazy dog";
Map<String, Long> wordCount = Arrays.stream(sentence.split("\\s+"))
    .collect(Collectors.groupingBy(Function.identity(), Collectors.counting()));
```

### Q83. Find most frequent element?
```java
Optional<String> mostFrequent = list.stream()
    .collect(Collectors.groupingBy(Function.identity(), Collectors.counting()))
    .entrySet().stream()
    .max(Map.Entry.comparingByValue())
    .map(Map.Entry::getKey);
```

### Q84. Remove duplicates preserving order?
```java
List<Integer> deduped = list.stream().distinct().collect(toList());
// Or with LinkedHashSet for guaranteed insertion order
List<Integer> deduped = new ArrayList<>(new LinkedHashSet<>(list));
```

### Q85. Flatten nested list of lists?
```java
List<Integer> flat = nestedList.stream()
    .flatMap(Collection::stream)
    .collect(toList());
```

### Q86. Partition list into chunks of N?
```java
// Guava: Lists.partition(list, n)
// Custom:
IntStream.range(0, (list.size() + n - 1) / n)
    .mapToObj(i -> list.subList(i * n, Math.min(list.size(), (i + 1) * n)))
    .collect(toList());
```

### Q87. Sum of digits of all numbers?
```java
int sumOfDigits = IntStream.range(1, 101)
    .mapToObj(Integer::toString)
    .flatMapToInt(s -> s.chars().map(c -> c - '0'))
    .sum();
```

### Q88. Find first non-repeated character?
```java
Optional<Character> firstNonRepeated = "aabbcdde".chars()
    .mapToObj(c -> (char) c)
    .collect(Collectors.groupingBy(Function.identity(), LinkedHashMap::new, Collectors.counting()))
    .entrySet().stream()
    .filter(e -> e.getValue() == 1)
    .map(Map.Entry::getKey)
    .findFirst();
```

### Q89. Transpose a matrix?
```java
int[][] matrix = {{1,2,3},{4,5,6},{7,8,9}};
int rows = matrix.length, cols = matrix[0].length;
int[][] transposed = IntStream.range(0, cols)
    .mapToObj(col -> IntStream.range(0, rows).map(row -> matrix[row][col]).toArray())
    .toArray(int[][]::new);
```

### Q90. Find all employees earning above average?
```java
double avg = employees.stream().mapToDouble(Employee::getSalary).average().orElse(0);
List<Employee> aboveAvg = employees.stream()
    .filter(e -> e.getSalary() > avg)
    .collect(toList());
```

### Q91-Q100: More Interview Problems

**Q91: Sort strings by length then alphabetically?**
```java
list.stream()
    .sorted(Comparator.comparingInt(String::length).thenComparing(Comparator.naturalOrder()))
    .collect(toList());
```

**Q92: Group and count words by first character?**
```java
Map<Character, Long> countByFirst = words.stream()
    .collect(Collectors.groupingBy(w -> w.charAt(0), Collectors.counting()));
```

**Q93: Find intersection of two lists?**
```java
Set<Integer> set2 = new HashSet<>(list2);
list1.stream().filter(set2::contains).distinct().collect(toList());
```

**Q94: Convert list of strings to map (string → length)?**
```java
Map<String, Integer> strLenMap = list.stream()
    .collect(Collectors.toMap(Function.identity(), String::length));
```

**Q95: Find employees with max salary per department?**
```java
Map<String, Optional<Employee>> topPerDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDept,
        Collectors.maxBy(Comparator.comparingDouble(Employee::getSalary))));
```

**Q96: Check if all elements are distinct?**
```java
boolean allDistinct = list.stream().allMatch(new HashSet<>()::add);
// or: list.size() == list.stream().distinct().count()
```

**Q97: Joining with prefix/suffix?**
```java
String result = Stream.of("Java", "Python", "Go")
    .collect(Collectors.joining(", ", "Languages: [", "]"));
// "Languages: [Java, Python, Go]"
```

**Q98: Compute running total?**
```java
// No built-in scan; use iterate or external accumulator
int[] running = {0};
List<Integer> runningTotals = list.stream()
    .map(n -> running[0] += n)
    .collect(toList());
```

**Q99: Parallel stream with custom pool?**
```java
ForkJoinPool customPool = new ForkJoinPool(8);
List<Integer> result = customPool.submit(() ->
    list.parallelStream().filter(n -> n > 0).collect(toList())
).get();
```

**Q100: Top N elements by value?**
```java
List<Employee> top5 = employees.stream()
    .sorted(Comparator.comparingDouble(Employee::getSalary).reversed())
    .limit(5)
    .collect(toList());
```

---

*Good luck with your Streams & Lambda interviews! 🚀*
