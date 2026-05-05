# Java 8 Features — 100 Interview Q&A

> **Covers:** Lambda Expressions · Functional Interfaces · Stream API · Optional · Method References · Default Methods · Date/Time API · CompletableFuture

---

## Table of Contents
| # | Section | Questions |
|---|---------|-----------|
| 1 | [Lambda Expressions](#1-lambda-expressions) | 1–15 |
| 2 | [Functional Interfaces](#2-functional-interfaces) | 16–28 |
| 3 | [Method References](#3-method-references) | 29–36 |
| 4 | [Default & Static Interface Methods](#4-default--static-interface-methods) | 37–45 |
| 5 | [Stream API](#5-stream-api) | 46–68 |
| 6 | [Optional](#6-optional) | 69–77 |
| 7 | [Date/Time API (java.time)](#7-datetime-api-javatime) | 78–88 |
| 8 | [CompletableFuture](#8-completablefuture) | 89–100 |

---

## 1. Lambda Expressions

### Q1. What is a lambda expression in Java 8?

**A:** A lambda expression is an **anonymous function** — a concise way to represent a method (behaviour) that can be passed around as a value.

```java
// Syntax:
// (parameters) -> expression
// (parameters) -> { statements; }

// Before Java 8 — anonymous inner class:
Runnable r = new Runnable() {
    @Override
    public void run() {
        System.out.println("Hello!");
    }
};

// Java 8 lambda — equivalent:
Runnable r = () -> System.out.println("Hello!");

// With parameters:
Comparator<String> cmp = (a, b) -> a.compareTo(b);

// With block body:
Comparator<String> cmp2 = (a, b) -> {
    int result = a.compareTo(b);
    System.out.println("Comparing: " + a + " vs " + b);
    return result;
};
```

---

### Q2. What are the components of a lambda expression?

**A:**

```
(int a, int b) -> a + b
^____________^  ^ ^____^
  Parameter     |  Body
  list          Arrow
```

| Component | Description | Examples |
|-----------|-------------|---------|
| Parameter list | Zero or more params (types optional) | `()`, `(x)`, `(int x, int y)` |
| Arrow token `->` | Separates params from body | `->` |
| Body | Expression or block | `x + y` or `{ return x+y; }` |

```java
// Zero parameters:
Runnable r = () -> System.out.println("hi");

// One parameter (parens optional):
Consumer<String> c = s -> System.out.println(s);
Consumer<String> c2 = (s) -> System.out.println(s); // same

// Two parameters:
BiFunction<Integer,Integer,Integer> add = (a, b) -> a + b;

// With explicit types:
BiFunction<Integer,Integer,Integer> add2 = (Integer a, Integer b) -> a + b;

// Block body with return:
Function<Integer, String> f = n -> {
    if (n > 0) return "positive";
    else if (n < 0) return "negative";
    return "zero";
};
```

---

### Q3. What is a functional interface and how does it relate to lambdas?

**A:** A **functional interface** is an interface with exactly **one abstract method**. Lambdas implement functional interfaces — the lambda's body becomes the implementation of that single method.

```java
@FunctionalInterface
interface Greeter {
    String greet(String name);   // single abstract method
}

// Lambda implements Greeter:
Greeter formal = name -> "Good day, " + name;
Greeter casual = name -> "Hey " + name + "!";

System.out.println(formal.greet("Alice")); // Good day, Alice
System.out.println(casual.greet("Bob"));   // Hey Bob!

// @FunctionalInterface is optional but recommended — causes compile error
// if more than one abstract method is added accidentally
```

---

### Q4. What is the target type of a lambda expression?

**A:** The **target type** is the functional interface type that the lambda is assigned to or passed as. Java infers the lambda's type from context.

```java
// Same lambda body — different target types:
Runnable r = () -> System.out.println("hi");   // target: Runnable
Callable<String> c = () -> "hi";              // target: Callable<String>

// Target type from:
// 1. Variable declaration
Comparator<String> comp = (a, b) -> a.compareTo(b);

// 2. Method argument
list.sort((a, b) -> a.compareTo(b));  // sort(Comparator<T>)

// 3. Return statement
public Runnable makeRunner() { return () -> System.out.println("run"); }

// 4. Ternary expression
Runnable r2 = flag ? () -> System.out.println("A")
                   : () -> System.out.println("B");
```

---

### Q5. Can a lambda expression throw checked exceptions?

**A:** A lambda can only throw exceptions that are **declared** by the target functional interface.

```java
// Runnable doesn't declare checked exceptions:
Runnable r = () -> {
    // throw new IOException("oops"); // compile error!
    throw new RuntimeException("ok"); // unchecked — allowed
};

// Callable<T> declares Exception:
Callable<String> c = () -> {
    throw new IOException("allowed!"); // OK — Callable throws Exception
};

// Custom functional interface with checked exception:
@FunctionalInterface
interface IOSupplier<T> {
    T get() throws IOException;
}

IOSupplier<String> reader = () -> {
    throw new IOException("file not found");
};

// Workaround wrapper to swallow checked exceptions:
public static Runnable sneakyThrow(IOSupplier<?> supplier) {
    return () -> {
        try { supplier.get(); }
        catch (IOException e) { throw new UncheckedIOException(e); }
    };
}
```

---

### Q6. What variables can a lambda capture from its enclosing scope?

**A:** Lambdas can capture:
- **Local variables** — must be **effectively final** (never reassigned)
- **Instance fields** — always accessible (via `this`)
- **Static fields** — always accessible

```java
public class Example {
    private String name = "Alice";  // instance field
    private static int count = 0;  // static field
    
    public Runnable createRunner() {
        String message = "hello";  // local — effectively final
        // message = "changed";   // would break lambda capture!
        
        return () -> {
            System.out.println(message);  // ✓ captured local (effectively final)
            System.out.println(name);     // ✓ instance field (via outer this)
            System.out.println(count);    // ✓ static field
        };
    }
}

// Effectively final — never reassigned after initial assignment:
int x = 10;
// int y = 20; y = 30;  // y is NOT effectively final
Runnable r = () -> System.out.println(x); // OK

// Workaround for mutable capture:
int[] counter = {0};          // array reference is final; contents can change
Runnable inc = () -> counter[0]++;
```

---

### Q7. How do lambdas differ from anonymous inner classes?

**A:**

| Feature | Lambda | Anonymous Inner Class |
|---------|--------|----------------------|
| Target type | Must be functional interface | Any interface/abstract class |
| `this` reference | Refers to **enclosing class** | Refers to the AIC instance |
| `super` | Refers to enclosing class's super | Refers to AIC's super |
| Shadowing | Cannot shadow enclosing vars | Can shadow enclosing vars |
| State | Cannot have fields | Can have fields |
| Bytecode | `invokedynamic` (lighter) | New class file per AIC |

```java
public class ThisDemo {
    public void demo() {
        // AIC — this is the AIC:
        Runnable aic = new Runnable() {
            public void run() {
                System.out.println(this);     // prints AIC object
                System.out.println(ThisDemo.this); // must qualify for outer
            }
        };
        
        // Lambda — this is ThisDemo:
        Runnable lambda = () -> {
            System.out.println(this);  // prints ThisDemo object (outer)
        };
    }
}
```

---

### Q8. What is the `invokedynamic` instruction and its role in lambdas?

**A:** `invokedynamic` (Java 7) is a JVM instruction that **defers method resolution to runtime**. Java 8 uses it for lambda implementation.

```
Source:  Runnable r = () -> System.out.println("hi");
Bytecode: invokedynamic #0, 0  [lambda$demo$0]

First invocation:
  → JVM calls LambdaMetafactory.metafactory()
  → Generates a class implementing Runnable (at runtime)
  → Caches the implementation

Subsequent invocations:
  → Uses cached implementation (very fast)
```

**Benefits over anonymous inner classes:**
- **No class file** generated at compile time
- **Lazy** — implementation class created on first use
- **Smaller** JAR files
- Can be optimised by JVM per situation

---

### Q9. Can you use lambdas with generic functional interfaces?

**A:** Yes — type inference works across generic functional interfaces.

```java
// Generic functional interface:
@FunctionalInterface
interface Transformer<T, R> { R transform(T input); }

// Lambda adapts to generic types:
Transformer<String, Integer> length = s -> s.length();
Transformer<Integer, String> str = n -> "num=" + n;
Transformer<List<String>, Integer> count = list -> list.size();

// Works with method parameters too:
public <T, R> List<R> mapList(List<T> list, Transformer<T, R> fn) {
    List<R> result = new ArrayList<>();
    for (T item : list) result.add(fn.transform(item));
    return result;
}

List<Integer> lengths = mapList(List.of("hello","world"), s -> s.length());
// [5, 5]
```

---

### Q10. What is a closure in the context of Java lambdas?

**A:** A **closure** is a lambda (or function) that **captures variables** from its enclosing scope.

```java
public static IntUnaryOperator makeAdder(int addend) {
    // addend is captured — lambda "closes over" addend
    return x -> x + addend;  // closure!
}

IntUnaryOperator add5 = makeAdder(5);
IntUnaryOperator add10 = makeAdder(10);

System.out.println(add5.applyAsInt(3));   // 8
System.out.println(add10.applyAsInt(3));  // 13

// Each closure has its own copy of addend
// (addend must be effectively final)

// Counter via AtomicInteger (effectively final reference):
AtomicInteger count = new AtomicInteger(0);
Runnable counter = () -> count.incrementAndGet();  // closure over count
counter.run();
counter.run();
System.out.println(count.get()); // 2
```

---

### Q11. What is lambda serialization?

**A:** Lambdas can be serialized if the target functional interface extends `Serializable`.

```java
// Serializable lambda:
Comparator<String> comp = (Comparator<String> & Serializable)
    (a, b) -> a.compareTo(b);

// Or use a serializable functional interface:
@FunctionalInterface
interface SerializableRunnable extends Runnable, Serializable {}

SerializableRunnable sr = () -> System.out.println("serializable!");

// Serialize:
ByteArrayOutputStream baos = new ByteArrayOutputStream();
new ObjectOutputStream(baos).writeObject(sr);

// Deserialize:
SerializableRunnable restored = (SerializableRunnable)
    new ObjectInputStream(new ByteArrayInputStream(baos.toByteArray()))
        .readObject();
restored.run();

// Caveat: capturing non-serializable locals will fail at serialization time
```

---

### Q12. How does lambda expression interact with exception handling?

**A:**

```java
// Checked exception propagation challenge:
List<String> files = List.of("a.txt", "b.txt");

// This won't compile — forEach expects Consumer which doesn't throw:
// files.forEach(f -> Files.readAllBytes(Path.of(f))); // ERROR

// Solution 1: try-catch inside lambda
files.forEach(f -> {
    try {
        byte[] data = Files.readAllBytes(Path.of(f));
        System.out.println(data.length);
    } catch (IOException e) {
        throw new UncheckedIOException(e);
    }
});

// Solution 2: wrapper utility
@FunctionalInterface
interface ThrowingConsumer<T> {
    void accept(T t) throws Exception;
    
    static <T> Consumer<T> wrap(ThrowingConsumer<T> tc) {
        return t -> {
            try { tc.accept(t); }
            catch (Exception e) { throw new RuntimeException(e); }
        };
    }
}

files.forEach(ThrowingConsumer.wrap(f -> {
    System.out.println(Files.readAllBytes(Path.of(f)).length);
}));
```

---

### Q13. Can a lambda expression implement multiple interfaces?

**A:** A lambda can only implement **one** functional interface directly. However, you can cast to intersection types.

```java
// Intersection type cast:
Runnable r = (Runnable & Serializable) () -> System.out.println("hi");
// r implements both Runnable and Serializable

// But you can't assign to a variable typed as both directly:
// (Runnable & Serializable) cannot be a variable type in Java

// Practical solution: parameterize a class with intersection bound
public <T extends Runnable & Serializable> void processSerializableTask(T task) {
    task.run();
    // can also serialize task
}

processSerializableTask((Runnable & Serializable) () -> System.out.println("hi"));
```

---

### Q14. What is the performance difference between lambdas and method calls?

**A:**

```java
// Performance characteristics:

// 1. First call — slightly higher latency (LambdaMetafactory, class generation)
// 2. Subsequent calls — comparable to or faster than AIC

// JIT compilation:
// Lambdas are effectively method calls; JIT can inline them aggressively

// Benchmark considerations:
// - Lambda call: invokedynamic → functional interface → lambda body
// - Direct method call: direct bytecode invocation
// - After JIT warm-up: usually indistinguishable

// The main overhead: BOXING when using non-primitive functional interfaces
// Avoid: Function<Integer, Integer> — boxes every int
// Prefer: IntUnaryOperator           — no boxing

IntUnaryOperator fast = x -> x * 2;      // no boxing
Function<Integer,Integer> slow = x -> x * 2; // boxes int ↔ Integer

// For tight loops with millions of iterations, prefer primitive specializations
long sum = LongStream.range(0, 1_000_000).sum(); // no boxing
```

---

### Q15. How does lambda scoping work with loops?

**A:**

```java
// Classic Java "gotcha":
List<Runnable> tasks = new ArrayList<>();
for (int i = 0; i < 3; i++) {
    // int i is NOT effectively final — reassigned each iteration
    // final int fi = i; // workaround in old Java
    tasks.add(() -> System.out.println(i)); // COMPILE ERROR in Java 8+
}

// Java automatically creates effectively final loop variable in for-each:
List<String> names = List.of("Alice", "Bob", "Charlie");
List<Runnable> printers = new ArrayList<>();
for (String name : names) {
    printers.add(() -> System.out.println(name)); // OK — name is new each iteration
}
printers.forEach(Runnable::run); // Alice, Bob, Charlie

// With streams (best approach):
names.stream()
     .map(name -> (Runnable)(() -> System.out.println(name)))
     .forEach(Runnable::run);
```

---

## 2. Functional Interfaces

### Q16. What are the four core functional interfaces in `java.util.function`?

**A:**

| Interface | Signature | SAM | Description |
|-----------|-----------|-----|-------------|
| `Function<T,R>` | `T → R` | `R apply(T t)` | Transform input to output |
| `Predicate<T>` | `T → boolean` | `boolean test(T t)` | Test a condition |
| `Consumer<T>` | `T → void` | `void accept(T t)` | Consume/process input |
| `Supplier<T>` | `() → T` | `T get()` | Supply/produce a value |

```java
// Function<T, R>:
Function<String, Integer> length = String::length;
System.out.println(length.apply("hello")); // 5

// Predicate<T>:
Predicate<String> isEmpty = String::isEmpty;
System.out.println(isEmpty.test(""));     // true
System.out.println(isEmpty.test("hi"));   // false

// Consumer<T>:
Consumer<String> print = System.out::println;
print.accept("Hello Consumer!");

// Supplier<T>:
Supplier<List<String>> listFactory = ArrayList::new;
List<String> newList = listFactory.get();
```

---

### Q17. What are `BiFunction`, `BiPredicate`, and `BiConsumer`?

**A:** The `Bi*` variants take **two** input arguments.

```java
// BiFunction<T, U, R>:
BiFunction<String, Integer, String> repeat = (s, n) -> s.repeat(n);
System.out.println(repeat.apply("ha", 3)); // hahaha

// BiPredicate<T, U>:
BiPredicate<String, Integer> longerThan = (s, n) -> s.length() > n;
System.out.println(longerThan.test("hello", 3)); // true

// BiConsumer<T, U>:
BiConsumer<String, Integer> printRepeat = (s, n) -> 
    System.out.println(s.repeat(n));
printRepeat.accept("ho", 3); // hohoho

// Used in Map.forEach:
Map<String, Integer> scores = Map.of("Alice", 95, "Bob", 87);
scores.forEach((name, score) -> System.out.println(name + ": " + score));
```

---

### Q18. What are `UnaryOperator` and `BinaryOperator`?

**A:** Specializations where input and output types are the same.

```java
// UnaryOperator<T> extends Function<T,T>:
UnaryOperator<String> upper = String::toUpperCase;
System.out.println(upper.apply("hello")); // HELLO

// Chaining with andThen:
UnaryOperator<String> trimAndUpper = 
    ((UnaryOperator<String>) String::trim).andThen(String::toUpperCase);
System.out.println(trimAndUpper.apply("  hello  ")); // HELLO

// BinaryOperator<T> extends BiFunction<T,T,T>:
BinaryOperator<Integer> add = (a, b) -> a + b;
BinaryOperator<String> concat = String::concat;

System.out.println(add.apply(3, 4));         // 7
System.out.println(concat.apply("hello", " world")); // hello world

// Used in Stream.reduce:
Optional<Integer> sum = Stream.of(1, 2, 3, 4).reduce(Integer::sum);
```

---

### Q19. What are the primitive specializations of functional interfaces?

**A:** Primitive specializations avoid autoboxing for `int`, `long`, and `double`.

| Category | Primitive | Interface | SAM |
|----------|-----------|-----------|-----|
| Function | int→R | `IntFunction<R>` | `R apply(int v)` |
| Function | T→int | `ToIntFunction<T>` | `int applyAsInt(T v)` |
| Function | int→int | `IntUnaryOperator` | `int applyAsInt(int v)` |
| Predicate | int | `IntPredicate` | `boolean test(int v)` |
| Consumer | int | `IntConsumer` | `void accept(int v)` |
| Supplier | int | `IntSupplier` | `int getAsInt()` |

```java
// Without specialization (boxing overhead):
Function<Integer, Integer> doubleIt = n -> n * 2;
Integer result = doubleIt.apply(5);  // boxes 5 → Integer, unboxes result

// With specialization (no boxing):
IntUnaryOperator fastDouble = n -> n * 2;
int fastResult = fastDouble.applyAsInt(5);  // pure int

// Practical: processing large arrays of primitives
int[] data = IntStream.range(0, 1_000_000).toArray();
IntStream.of(data).map(n -> n * 2).sum(); // fast, no boxing
```

---

### Q20. How does `Predicate.and()`, `or()`, and `negate()` work?

**A:** `Predicate` has default methods for composing predicates.

```java
Predicate<String> notEmpty = s -> !s.isEmpty();
Predicate<String> shortStr = s -> s.length() < 5;
Predicate<String> startsWithA = s -> s.startsWith("A");

// and() — both must be true:
Predicate<String> shortAndNotEmpty = notEmpty.and(shortStr);
System.out.println(shortAndNotEmpty.test("hi"));    // true
System.out.println(shortAndNotEmpty.test(""));      // false
System.out.println(shortAndNotEmpty.test("hello")); // false

// or() — at least one must be true:
Predicate<String> shortOrStartsWithA = shortStr.or(startsWithA);
System.out.println(shortOrStartsWithA.test("Alice")); // true (starts with A)
System.out.println(shortOrStartsWithA.test("hi"));    // true (short)

// negate() — logical NOT:
Predicate<String> notShort = shortStr.negate();
System.out.println(notShort.test("hello world")); // true

// Chain:
List<String> filtered = names.stream()
    .filter(notEmpty.and(shortStr).or(startsWithA))
    .collect(Collectors.toList());
```

---

### Q21. How does `Function.compose()` and `andThen()` work?

**A:**

```java
Function<Integer, Integer> doubleIt = n -> n * 2;
Function<Integer, Integer> addThree = n -> n + 3;

// andThen — apply first, then next: f.andThen(g) = g(f(x))
Function<Integer, Integer> doubleThreeAdd = doubleIt.andThen(addThree);
System.out.println(doubleThreeAdd.apply(5)); // 5*2=10, 10+3=13

// compose — apply second's arg to first: f.compose(g) = f(g(x))
Function<Integer, Integer> addThenDouble = doubleIt.compose(addThree);
System.out.println(addThenDouble.apply(5)); // 5+3=8, 8*2=16

// andThen vs compose:
// andThen: this → next  (left to right)
// compose: next → this  (right to left — mathematical composition)

// Pipeline example:
Function<String, String> pipeline = 
    ((Function<String, String>) String::trim)
    .andThen(String::toLowerCase)
    .andThen(s -> s.replace(" ", "_"));

System.out.println(pipeline.apply("  Hello World  ")); // hello_world
```

---

### Q22. What is `Consumer.andThen()`?

**A:**

```java
Consumer<String> print = System.out::println;
Consumer<String> log = s -> logger.info(s);

// andThen — execute both consumers:
Consumer<String> printAndLog = print.andThen(log);
printAndLog.accept("hello"); // prints to stdout AND logs

// Used for side effects:
List<String> processed = new ArrayList<>();
List<String> logged = new ArrayList<>();

Consumer<String> track = processed::add;
Consumer<String> logIt = logged::add;
Consumer<String> both = track.andThen(logIt);

List.of("a", "b", "c").forEach(both);
System.out.println(processed); // [a, b, c]
System.out.println(logged);    // [a, b, c]
```

---

### Q23. What is `Predicate.not()` (Java 11)?

**A:**

```java
// Before Java 11:
List<String> nonEmpty = list.stream()
    .filter(s -> !s.isEmpty())
    .collect(Collectors.toList());

// Java 11+ Predicate.not():
List<String> nonEmpty = list.stream()
    .filter(Predicate.not(String::isEmpty))  // negates the method reference
    .collect(Collectors.toList());

// More readable with method references:
Stream<String> words = Stream.of("hello", "", "world", "");
words.filter(Predicate.not(String::isBlank))
     .forEach(System.out::println);
// hello
// world
```

---

### Q24. What is `Function.identity()`?

**A:** `Function.identity()` returns a function that always returns its input unchanged — useful as a no-op or placeholder.

```java
// Identity function: x -> x
Function<String, String> id = Function.identity();
System.out.println(id.apply("hello")); // hello

// Common use: groupingBy with identity
Map<String, List<String>> grouped = 
    Stream.of("apple", "banana", "avocado", "blueberry")
          .collect(Collectors.groupingBy(s -> s.substring(0, 1)));
// {a=[apple, avocado], b=[banana, blueberry]}

// Collecting to map with identity values:
Map<String, String> selfMap = 
    Stream.of("a", "b", "c")
          .collect(Collectors.toMap(Function.identity(), Function.identity()));
// {a=a, b=b, c=c}

// As default transformer:
public <T, R> List<R> transform(List<T> list, Function<T, R> fn) { ... }
transform(stringList, Function.identity()); // no transformation
```

---

### Q25. How do you create a custom functional interface?

**A:**

```java
// Simple custom functional interface:
@FunctionalInterface
public interface Validator<T> {
    boolean validate(T value);
    
    // Default methods are allowed (not abstract):
    default Validator<T> and(Validator<T> other) {
        return value -> this.validate(value) && other.validate(value);
    }
    
    default Validator<T> or(Validator<T> other) {
        return value -> this.validate(value) || other.validate(value);
    }
    
    default Validator<T> negate() {
        return value -> !this.validate(value);
    }
}

// Usage:
Validator<String> notEmpty = s -> !s.isEmpty();
Validator<String> notTooLong = s -> s.length() <= 50;
Validator<String> noSpaces = s -> !s.contains(" ");

Validator<String> usernameRule = notEmpty.and(notTooLong).and(noSpaces);

System.out.println(usernameRule.validate("alice123")); // true
System.out.println(usernameRule.validate(""));         // false
System.out.println(usernameRule.validate("has space")); // false
```

---

### Q26. What is the `@FunctionalInterface` annotation?

**A:**

```java
// @FunctionalInterface is an informational annotation:
// 1. Documents intent — "this interface is meant for lambdas"
// 2. Compile-time check — compiler error if > 1 abstract method added

@FunctionalInterface
interface SingleAbstract {
    void doSomething();  // exactly one abstract method
    
    default void helper() { }         // OK — default method
    static void staticHelper() { }    // OK — static method
    // Object methods don't count:    
    String toString();                 // OK — overrides Object.toString()
}

// If you try to add another abstract method:
// @FunctionalInterface
// interface Broken {
//     void method1();
//     void method2(); // compile error: not a functional interface
// }

// Without annotation — still works as lambda target, but no compile protection:
interface NoAnnotation {
    void run();
}
Runnable r = (NoAnnotation) () -> {};  // technically legal but frowned upon
```

---

### Q27. Which standard functional interfaces allow checked exceptions?

**A:** None of the standard `java.util.function` interfaces declare checked exceptions. Workarounds:

```java
// Standard pattern — wrap with RuntimeException:
public static <T, R> Function<T, R> uncheckFunction(
        CheckedFunction<T, R> fn) {
    return t -> {
        try { return fn.apply(t); }
        catch (Exception e) { throw new RuntimeException(e); }
    };
}

@FunctionalInterface
interface CheckedFunction<T, R> {
    R apply(T t) throws Exception;
}

// Usage:
List<Path> paths = List.of(Path.of("a.txt"), Path.of("b.txt"));
paths.stream()
     .map(uncheckFunction(Files::readString))  // wraps IOException
     .forEach(System.out::println);

// Libraries like Vavr, jOOL provide CheckedFunction out of the box:
// org.jooq.lambda.fi.util.function.CheckedFunction
```

---

### Q28. What functional interface would you use for lazy initialization?

**A:**

```java
// Supplier<T> — produces a value lazily (no input needed):
public class LazyValue<T> {
    private final Supplier<T> initializer;
    private T value;
    private boolean initialized = false;
    
    public LazyValue(Supplier<T> initializer) {
        this.initializer = initializer;
    }
    
    public T get() {
        if (!initialized) {
            value = initializer.get();  // computed only on first call
            initialized = true;
        }
        return value;
    }
}

// Usage:
LazyValue<String> expensive = new LazyValue<>(() -> {
    System.out.println("Computing...");
    return "expensive result";
});

System.out.println("Before get");
System.out.println(expensive.get());  // Computing... expensive result
System.out.println(expensive.get());  // expensive result (cached)

// Also: Optional.orElseGet() uses Supplier for lazy default:
Optional<String> opt = Optional.empty();
String result = opt.orElseGet(() -> expensiveComputation()); // lazy!
```

---

## 3. Method References

### Q29. What are the four types of method references?

**A:**

| Type | Syntax | Equivalent Lambda |
|------|--------|------------------|
| Static method | `ClassName::staticMethod` | `(args) -> ClassName.staticMethod(args)` |
| Instance method of particular object | `instance::method` | `(args) -> instance.method(args)` |
| Instance method of arbitrary object | `ClassName::instanceMethod` | `(obj, args) -> obj.method(args)` |
| Constructor reference | `ClassName::new` | `(args) -> new ClassName(args)` |

```java
// 1. Static method reference:
Function<String, Integer> parseInt = Integer::parseInt;
// same as: s -> Integer.parseInt(s)

// 2. Particular instance method reference:
String prefix = "Hello, ";
Function<String, String> greet = prefix::concat;
// same as: s -> prefix.concat(s)

// 3. Arbitrary instance method reference:
Function<String, Integer> getLength = String::length;
// same as: s -> s.length()

// 4. Constructor reference:
Supplier<ArrayList<String>> listMaker = ArrayList::new;
// same as: () -> new ArrayList<String>()

Function<Integer, int[]> arrayMaker = int[]::new;
// same as: n -> new int[n]
```

---

### Q30. When should you prefer method references over lambdas?

**A:**

```java
// Prefer method references when the lambda just delegates to one method:

// Verbose lambda:
list.stream().map(s -> s.toLowerCase()).forEach(s -> System.out.println(s));

// Cleaner with method references:
list.stream().map(String::toLowerCase).forEach(System.out::println);

// Lambdas are better when:
// 1. Logic is non-trivial:
list.stream().filter(s -> s.length() > 3 && s.startsWith("A"))

// 2. Need to adapt parameter order:
// list.stream().map(s -> someMethod(s, extraArg))  // method ref won't work

// 3. Would need a lambda anyway to call the method:
// list.stream().map(s -> s.substring(0, Math.min(5, s.length())))

// Style rule: use method references when they make code MORE readable
// Readability is subjective — team should decide conventions
```

---

### Q31. What is an instance method reference of an arbitrary instance?

**A:**

```java
// "Arbitrary instance" — the first argument of the lambda becomes the receiver

// String::toUpperCase
// Lambda equivalent: (String s) -> s.toUpperCase()
// 'String' is the class, not a specific instance
// the method is called on whatever String argument is passed in

Function<String, String> upper = String::toUpperCase;
System.out.println(upper.apply("hello")); // HELLO

// More examples:
Function<String, Boolean> startsWithH = s -> s.startsWith("H");
// Cannot use String::startsWith directly because startsWith takes an arg:
BiPredicate<String, String> startsWith = String::startsWith;
// Lambda: (s, prefix) -> s.startsWith(prefix)
System.out.println(startsWith.test("Hello", "He")); // true

// Comparator using arbitrary instance reference:
Comparator<String> comp = String::compareTo;
// Lambda: (a, b) -> a.compareTo(b)
```

---

### Q32. How do constructor references work with `Function`?

**A:**

```java
// Constructor as Function<String, T>:
Function<String, Integer> toInt = Integer::new;
// Lambda: s -> new Integer(s)
System.out.println(toInt.apply("42")); // 42

// Constructor as BiFunction:
BiFunction<String, Integer, String> substr = String::new;
// Chooses: new String(original, offset, count) — no, this doesn't exist
// Actually: there's no String(String, int) constructor — this would fail

// Realistic example:
BiFunction<String, Integer, StringBuilder> sbMaker = 
    (s, cap) -> new StringBuilder(s);  // lambda when no matching constructor

// Single-arg constructor:
Function<String, StringBuilder> sbFromString = StringBuilder::new;
System.out.println(sbFromString.apply("hello")); // hello

// Zero-arg constructor via Supplier:
Supplier<ArrayList<String>> listSupplier = ArrayList::new;
ArrayList<String> list = listSupplier.get();

// Array constructor:
IntFunction<String[]> arrayMaker = String[]::new;
String[] arr = arrayMaker.apply(5); // new String[5]
```

---

### Q33. Can you use method references with overloaded methods?

**A:** Yes, but the target functional interface determines which overload is selected.

```java
// println is overloaded in PrintStream:
// void println(String x)
// void println(int x)
// void println(Object x)
// etc.

Consumer<String> printStr = System.out::println;  // picks println(String)
Consumer<Integer> printInt = System.out::println; // picks println(Integer) → println(Object)
IntConsumer printPrim = System.out::println;       // picks println(int)

printStr.accept("hello");
printInt.accept(42);
printPrim.accept(42); // no boxing!

// parseInt overloads:
// Integer.parseInt(String s)
// Integer.parseInt(String s, int radix)

Function<String, Integer> parse = Integer::parseInt; // picks (String) version
BiFunction<String, Integer, Integer> parseRadix = Integer::parseInt; // picks (String, int) version

System.out.println(parse.apply("42"));         // 42
System.out.println(parseRadix.apply("FF", 16)); // 255
```

---

### Q34. What is the difference between `instance::method` and `ClassName::method` for instance methods?

**A:**

```java
String specific = "Hello, World!";

// Bound (particular instance) — refers to specific object:
Supplier<Integer> boundRef = specific::length;
// Lambda: () -> specific.length()
// specific is captured at the time of reference creation
System.out.println(boundRef.get()); // 13

// Unbound (arbitrary instance) — first arg becomes the receiver:
Function<String, Integer> unboundRef = String::length;
// Lambda: (s) -> s.length()
// the object is supplied at call time
System.out.println(unboundRef.apply("hi")); // 2
System.out.println(unboundRef.apply(specific)); // 13

// Use case difference:
List<String> names = List.of("Alice", "Bob");
String prefix = "Hello ";

// Bound ref — always uses the same prefix:
names.stream()
     .map(prefix::concat)     // bound — prefix captured
     .forEach(System.out::println);

// Unbound ref — each element calls the method on itself:
names.stream()
     .map(String::toUpperCase)  // unbound — method called on each element
     .forEach(System.out::println);
```

---

### Q35. How do method references interact with generics?

**A:**

```java
// Generic methods — type inferred from target functional interface:
public static <T extends Comparable<T>> T max(T a, T b) {
    return a.compareTo(b) >= 0 ? a : b;
}

// T inferred as String:
BinaryOperator<String> maxStr = Example::max;

// T inferred as Integer:
BinaryOperator<Integer> maxInt = Example::max;

System.out.println(maxStr.apply("apple", "banana")); // banana
System.out.println(maxInt.apply(5, 3)); // 5

// Collections.sort with method reference:
List<Integer> nums = new ArrayList<>(List.of(3, 1, 4, 1, 5));
nums.sort(Integer::compareTo);  // Comparator<Integer> — unbound instance ref
System.out.println(nums); // [1, 1, 3, 4, 5]
```

---

### Q36. Can you use method references as Comparator?

**A:**

```java
// Comparator.comparing + method reference:
List<Person> people = List.of(
    new Person("Alice", 30),
    new Person("Bob", 25),
    new Person("Charlie", 35)
);

// Sort by name using method reference:
people.sort(Comparator.comparing(Person::getName));

// Sort by age:
people.sort(Comparator.comparingInt(Person::getAge));

// Chained comparators:
people.sort(
    Comparator.comparingInt(Person::getAge)
              .thenComparing(Person::getName)
);

// Reversed:
people.sort(Comparator.comparing(Person::getName).reversed());

// Natural order using method reference:
List<String> names = Arrays.asList("Charlie", "Alice", "Bob");
names.sort(String::compareTo);  // Comparator<String> via unbound instance ref
```

---

## 4. Default & Static Interface Methods

### Q37. What are default methods in interfaces?

**A:** Default methods (Java 8) allow interfaces to provide **concrete method implementations**, enabling interface evolution without breaking existing implementations.

```java
public interface Vehicle {
    String getType();
    
    // Default method — concrete implementation:
    default String describe() {
        return "This is a " + getType() + " vehicle";
    }
    
    default void printInfo() {
        System.out.println(describe());
    }
}

class Car implements Vehicle {
    public String getType() { return "car"; }
    // describe() and printInfo() inherited — no need to implement
}

class ElectricCar implements Vehicle {
    public String getType() { return "electric car"; }
    
    @Override
    public String describe() { // can override if needed
        return "Zero-emission " + getType();
    }
}

Vehicle car = new Car();
car.printInfo(); // This is a car vehicle
```

---

### Q38. Why were default methods introduced?

**A:** Default methods solve the **interface evolution problem** — adding new methods to interfaces in existing libraries without breaking all implementing classes.

```java
// Before Java 8: adding a method to an interface breaks ALL implementors
interface Collection {
    boolean add(Object e);
    // Suppose we want to add: default void forEach(Consumer<E> action)
    // Every existing class implementing Collection would break!
}

// With Java 8: default methods allow safe evolution
interface Collection<E> {
    boolean add(E e);
    
    // Existing implementors are NOT broken — they inherit the default:
    default void forEach(Consumer<? super E> action) {
        for (E e : this) action.accept(e);
    }
    
    default Stream<E> stream() { ... }
    default Stream<E> parallelStream() { ... }
}

// Real example: List.sort() was added in Java 8 as default method
// Without default, every List impl (ArrayList, LinkedList, ...) would need updating
```

---

### Q39. What happens when a class implements two interfaces with the same default method?

**A:** **Compile error** — the class must override the conflicting default method.

```java
interface A {
    default void hello() { System.out.println("A"); }
}

interface B {
    default void hello() { System.out.println("B"); }
}

// class C implements A, B { }  // COMPILE ERROR: inherits unrelated defaults

class C implements A, B {
    @Override
    public void hello() {
        A.super.hello();  // explicitly call A's version
        // or: B.super.hello();
        // or: System.out.println("C"); // own implementation
    }
}

// Resolution rules:
// 1. Class/superclass method wins over interface default
// 2. More specific interface wins over less specific
// 3. Otherwise: must override (compiler error)
```

---

### Q40. What is the priority rule for default method resolution?

**A:**

```java
// Rule: Classes > More specific interface > Less specific interface > Error

interface A { default void method() { System.out.println("A"); } }
interface B extends A { default void method() { System.out.println("B"); } }
class C { public void method() { System.out.println("C"); } }

// Case 1: B more specific than A — B wins:
class Test1 implements A, B {
    // inherits B's version (more specific interface)
}
new Test1().method(); // B

// Case 2: Class wins over interface:
class Test2 extends C implements A {
    // inherits C's version (class wins)
}
new Test2().method(); // C

// Case 3: Ambiguous — must override:
interface X { default void method() { System.out.println("X"); } }
interface Y { default void method() { System.out.println("Y"); } }
class Test3 implements X, Y {
    @Override
    public void method() { X.super.method(); } // must choose
}
```

---

### Q41. What are static methods in interfaces?

**A:** Static interface methods (Java 8) are utility methods that belong to the interface itself, not to implementing classes.

```java
public interface Validator<T> {
    boolean validate(T value);
    
    // Static factory methods:
    static <T> Validator<T> nonNull() {
        return value -> value != null;
    }
    
    static Validator<String> minLength(int min) {
        return s -> s != null && s.length() >= min;
    }
    
    static Validator<String> pattern(String regex) {
        return s -> s != null && s.matches(regex);
    }
    
    // Default method using static helpers:
    default Validator<T> and(Validator<T> other) {
        return t -> this.validate(t) && other.validate(t);
    }
}

// Usage:
Validator<String> emailValidator = 
    Validator.<String>nonNull()
    .and(Validator.minLength(5))
    .and(Validator.pattern("[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}"));

System.out.println(emailValidator.validate("user@example.com")); // true
```

---

### Q42. Can you call a static interface method via an instance?

**A:** **No** — static interface methods must be called via the **interface name**, not through an instance or implementing class.

```java
interface Greet {
    void greet(String name);
    
    static Greet casual() { return name -> System.out.println("Hey " + name); }
    static Greet formal() { return name -> System.out.println("Good day, " + name); }
}

// Call via interface name:
Greet g = Greet.casual();  // ✓
g.greet("Alice");

// NOT through instance:
// g.casual();  // compile error!

// NOT through implementing class:
class EnglishGreeter implements Greet {
    public void greet(String name) { System.out.println("Hello " + name); }
    // cannot call Greet.casual() as EnglishGreeter.casual() — not inherited!
}
// EnglishGreeter.casual(); // compile error!
```

---

### Q43. What is the difference between abstract class and interface with default methods?

**A:**

| Feature | Abstract Class | Interface + Default Methods |
|---------|---------------|----------------------------|
| State (fields) | ✅ Instance fields | ❌ Only `public static final` |
| Constructors | ✅ Yes | ❌ No |
| Multiple inheritance | ❌ Single only | ✅ Multiple interfaces |
| Access modifiers | Any | Public (default) |
| `this` in default method | Refers to implementing class | Refers to implementing class |

```java
// Abstract class — can have state:
abstract class AbstractGreeter {
    protected String prefix;  // instance field
    
    AbstractGreeter(String prefix) { this.prefix = prefix; }
    
    abstract String getName();
    
    String greet() { return prefix + getName(); }  // uses state
}

// Interface — stateless helpers:
interface Greetable {
    String getName();
    
    default String greet() { return "Hello, " + getName(); }  // no state
    default String greetFormal() { return "Good day, " + getName(); }
}
// Use abstract class when you need: state, constructors, protected access
// Use interface when you need: multiple inheritance, pure behavior
```

---

### Q44. What is interface default method inheritance in abstract classes?

**A:**

```java
interface Flyable {
    default void fly() { System.out.println("Flying!"); }
}

// Abstract class can inherit and optionally override:
abstract class Bird implements Flyable {
    // fly() is inherited from Flyable
    abstract void makeSound();
}

// Concrete class — fly() available from Flyable via Bird:
class Eagle extends Bird {
    public void makeSound() { System.out.println("Screech!"); }
    // fly() available without implementing
}

// Abstract class can also re-abstract an interface default:
abstract class Penguin implements Flyable {
    @Override
    public abstract void fly();  // re-abstract — forces subclasses to implement
}

class EmperorPenguin extends Penguin {
    @Override
    public void fly() { throw new UnsupportedOperationException("Can't fly!"); }
    // Must implement — re-abstracted
}
```

---

### Q45. What are `private` interface methods (Java 9)?

**A:** Java 9 added **private** and **private static** interface methods to share code between default/static methods.

```java
public interface Converter<T, R> {
    R convert(T input);
    
    default R convertWithLogging(T input) {
        log("Converting: " + input);  // calls private helper
        R result = convert(input);
        log("Result: " + result);
        return result;
    }
    
    default R convertOrDefault(T input, R defaultValue) {
        try {
            return convert(input);
        } catch (Exception e) {
            log("Conversion failed: " + e.getMessage()); // reuses private helper
            return defaultValue;
        }
    }
    
    // Private method — not visible to implementing classes:
    private void log(String msg) {
        System.out.println("[Converter] " + msg);
    }
    
    // Private static method:
    private static void validateNotNull(Object obj) {
        if (obj == null) throw new NullPointerException();
    }
}
```

---

## 5. Stream API

### Q46. What is the Stream API and what problem does it solve?

**A:** The **Stream API** (`java.util.stream`) provides a declarative, functional approach to processing collections of data.

```java
// Imperative approach (before Java 8):
List<String> names = Arrays.asList("Alice", "Bob", "Charlie", "Dave");
List<String> result = new ArrayList<>();
for (String name : names) {
    if (name.length() > 3) {
        result.add(name.toUpperCase());
    }
}
Collections.sort(result);

// Declarative with Stream API:
List<String> result = names.stream()
    .filter(name -> name.length() > 3)
    .map(String::toUpperCase)
    .sorted()
    .collect(Collectors.toList());

// Benefits:
// - Readable pipeline of operations
// - Lazy evaluation (only processes what's needed)
// - Parallel execution (just change .stream() to .parallelStream())
// - Separation of "what" from "how"
```

---

### Q47. What is the difference between intermediate and terminal operations?

**A:**

| | Intermediate | Terminal |
|---|---|---|
| Returns | `Stream<T>` | Non-stream result |
| Execution | **Lazy** — not executed until terminal op | **Eager** — triggers execution |
| Count | Multiple per pipeline | Exactly one per pipeline |
| Examples | `filter`, `map`, `sorted`, `distinct`, `limit` | `collect`, `forEach`, `count`, `reduce`, `findFirst` |

```java
Stream<String> stream = List.of("a", "bb", "ccc", "dd")
    .stream()
    .filter(s -> s.length() > 1)  // intermediate — lazy
    .map(String::toUpperCase)      // intermediate — lazy
    .sorted();                     // intermediate — lazy

// Nothing executes until:
long count = stream.count();       // terminal — triggers execution
// Or: stream.collect(Collectors.toList());
// Or: stream.forEach(System.out::println);

// Streams cannot be reused after terminal operation:
// stream.count(); // IllegalStateException: stream already operated upon or closed
```

---

### Q48. What is lazy evaluation in streams?

**A:**

```java
// Lazy evaluation: intermediate operations are not executed until a terminal
// operation is called. This enables short-circuiting optimisations.

// Example — stream stops as soon as findFirst() gets a result:
Optional<Integer> first = IntStream.iterate(1, n -> n + 1)
    .filter(n -> n % 3 == 0)
    .map(n -> n * n)
    .findFirst();  // stops after finding 9 (3^2)

System.out.println(first); // Optional[9]
// Without lazy eval, would need infinite computation!

// Short-circuit demo:
Stream.of(1, 2, 3, 4, 5)
    .filter(n -> { System.out.println("filter: " + n); return n % 2 == 0; })
    .map(n -> { System.out.println("map: " + n); return n * 10; })
    .findFirst();
// Output (not filter-all then map-all, but one element at a time):
// filter: 1
// filter: 2
// map: 2
// Result: Optional[20]
```

---

### Q49. What are the main stream creation methods?

**A:**

```java
// From collections:
List<String> list = List.of("a", "b", "c");
Stream<String> fromList = list.stream();
Stream<String> parallel = list.parallelStream();

// From array:
String[] arr = {"a", "b", "c"};
Stream<String> fromArr = Arrays.stream(arr);
Stream<String> fromRange = Arrays.stream(arr, 1, 3); // ["b", "c"]

// From values:
Stream<String> ofValues = Stream.of("a", "b", "c");
Stream<String> single = Stream.of("only");
Stream<String> empty = Stream.empty();

// Infinite streams:
Stream<Integer> iterate = Stream.iterate(0, n -> n + 1);    // 0, 1, 2, ...
Stream<Integer> iterate2 = Stream.iterate(0, n -> n < 10, n -> n + 1); // Java 9
Stream<Double> generate = Stream.generate(Math::random);    // random doubles

// Primitive streams:
IntStream range = IntStream.range(0, 10);          // 0..9
IntStream rangeClosed = IntStream.rangeClosed(1, 5); // 1..5
LongStream longs = LongStream.of(1L, 2L, 3L);
DoubleStream doubles = DoubleStream.of(1.0, 2.0);

// From file/string:
Stream<String> lines = Files.lines(Path.of("file.txt")); // each line
Stream<String> chars = "hello".chars().mapToObj(c -> String.valueOf((char)c));
```

---

### Q50. Explain `map()` vs `flatMap()`.

**A:**

```java
// map(): 1-to-1 transformation — each element maps to exactly one result
Stream<String> words = Stream.of("hello", "world");
Stream<Integer> lengths = words.map(String::length);
// [5, 5]

// flatMap(): 1-to-many — each element maps to a stream, then flattened
Stream<String> sentences = Stream.of("hello world", "foo bar");
Stream<String> words2 = sentences.flatMap(s -> Arrays.stream(s.split(" ")));
// ["hello", "world", "foo", "bar"]

// Another example — flattening nested lists:
List<List<Integer>> nested = List.of(
    List.of(1, 2, 3),
    List.of(4, 5),
    List.of(6)
);
List<Integer> flat = nested.stream()
    .flatMap(Collection::stream)  // flatMap flattens
    .collect(Collectors.toList());
// [1, 2, 3, 4, 5, 6]

// vs map() which gives Stream<List<Integer>>:
Stream<List<Integer>> notFlat = nested.stream().map(l -> l);
// [[1,2,3], [4,5], [6]] — still nested
```

---

### Q51. What are the key collectors in `Collectors`?

**A:**

```java
List<String> names = List.of("Alice", "Bob", "Charlie", "Dave", "Alice");

// toList / toSet / toUnmodifiableList (Java 10+):
List<String> list = names.stream().collect(Collectors.toList());
Set<String> set = names.stream().collect(Collectors.toSet());

// joining:
String joined = names.stream().collect(Collectors.joining(", ", "[", "]"));
// [Alice, Bob, Charlie, Dave, Alice]

// counting:
long count = names.stream().collect(Collectors.counting()); // 5

// groupingBy:
Map<Integer, List<String>> byLength = names.stream()
    .collect(Collectors.groupingBy(String::length));
// {3=[Bob], 5=[Alice, Dave, Alice], 7=[Charlie]}

// partitioningBy:
Map<Boolean, List<String>> partition = names.stream()
    .collect(Collectors.partitioningBy(s -> s.length() > 4));
// {false=[Bob], true=[Alice, Charlie, Dave, Alice]}

// toMap:
Map<String, Integer> nameLengths = names.stream()
    .distinct()
    .collect(Collectors.toMap(s -> s, String::length));
// {Alice=5, Bob=3, Charlie=7, Dave=4}

// summarizingInt:
IntSummaryStatistics stats = names.stream()
    .collect(Collectors.summarizingInt(String::length));
System.out.println(stats.getAverage()); // 4.4
System.out.println(stats.getMax());     // 7
```

---

### Q52. What is `reduce()` and how does it work?

**A:** `reduce()` combines stream elements into a single value using an accumulator function.

```java
// reduce with identity and accumulator:
int sum = Stream.of(1, 2, 3, 4, 5)
    .reduce(0, (a, b) -> a + b);  // 0+1+2+3+4+5 = 15

// reduce without identity — returns Optional<T>:
Optional<Integer> product = Stream.of(1, 2, 3, 4, 5)
    .reduce((a, b) -> a * b);     // Optional[120]

// Using method reference:
Optional<String> longest = Stream.of("hello", "world", "!")
    .reduce((a, b) -> a.length() >= b.length() ? a : b);

// Three-arg reduce (for parallel streams):
int parallelSum = Stream.of(1, 2, 3, 4, 5)
    .parallel()
    .reduce(
        0,                    // identity
        (a, b) -> a + b,      // accumulator
        (a, b) -> a + b       // combiner (merges partial results)
    );

// Built-in numeric reductions (more efficient):
OptionalInt sum2 = IntStream.of(1, 2, 3, 4, 5).reduce(Integer::sum);
int sum3 = IntStream.of(1, 2, 3, 4, 5).sum(); // even simpler
```

---

### Q53. What is the difference between `findFirst()` and `findAny()`?

**A:**

```java
List<Integer> nums = List.of(1, 2, 3, 4, 5, 6);

// findFirst() — always returns the FIRST matching element
Optional<Integer> first = nums.stream()
    .filter(n -> n % 2 == 0)
    .findFirst();  // always Optional[2]

// findAny() — returns ANY matching element (unspecified, useful for parallel)
Optional<Integer> any = nums.parallelStream()
    .filter(n -> n % 2 == 0)
    .findAny();  // could be 2, 4, or 6 — whichever thread finds first

// findFirst() on sequential stream: deterministic — always first in encounter order
// findAny() on sequential stream: usually first, but spec doesn't guarantee it

// Use findFirst() when order matters
// Use findAny() in parallel streams when any result is acceptable (faster)
```

---

### Q54. What is the difference between `anyMatch()`, `allMatch()`, and `noneMatch()`?

**A:**

```java
List<Integer> nums = List.of(1, 2, 3, 4, 5);

// anyMatch — true if ANY element matches:
boolean hasEven = nums.stream().anyMatch(n -> n % 2 == 0); // true (2,4)

// allMatch — true if ALL elements match:
boolean allPositive = nums.stream().allMatch(n -> n > 0); // true
boolean allEven = nums.stream().allMatch(n -> n % 2 == 0); // false

// noneMatch — true if NO element matches:
boolean noneNegative = nums.stream().noneMatch(n -> n < 0); // true
boolean noneEven = nums.stream().noneMatch(n -> n % 2 == 0); // false

// Short-circuit behavior:
// anyMatch stops at first true
// allMatch stops at first false
// noneMatch stops at first true

// Empty stream behavior:
Stream.empty().anyMatch(x -> true);   // false (vacuously false)
Stream.empty().allMatch(x -> false);  // true  (vacuously true)
Stream.empty().noneMatch(x -> true);  // true  (vacuously true)
```

---

### Q55. How does `distinct()`, `sorted()`, `limit()`, and `skip()` work?

**A:**

```java
List<Integer> nums = List.of(3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5);

// distinct() — removes duplicates:
List<Integer> unique = nums.stream()
    .distinct()
    .collect(Collectors.toList());
// [3, 1, 4, 5, 9, 2, 6]

// sorted() — natural order:
List<Integer> sorted = nums.stream()
    .sorted()
    .collect(Collectors.toList());
// [1, 1, 2, 3, 3, 4, 5, 5, 5, 6, 9]

// sorted(Comparator) — custom order:
List<String> byLength = Stream.of("bob", "alice", "charlie")
    .sorted(Comparator.comparingInt(String::length))
    .collect(Collectors.toList());
// [bob, alice, charlie]

// limit(n) — take first n elements:
List<Integer> firstThree = nums.stream()
    .limit(3)
    .collect(Collectors.toList());
// [3, 1, 4]

// skip(n) — skip first n elements:
List<Integer> afterThree = nums.stream()
    .skip(3)
    .collect(Collectors.toList());
// [1, 5, 9, 2, 6, 5, 3, 5]

// Combined — pagination:
int page = 1, size = 3;
List<Integer> page1 = nums.stream()
    .skip((long) page * size)
    .limit(size)
    .collect(Collectors.toList());
```

---

### Q56. What is `peek()` and when would you use it?

**A:** `peek()` is an intermediate operation for **debugging/observing** elements as they pass through the pipeline without modifying them.

```java
List<Integer> result = Stream.of(1, 2, 3, 4, 5)
    .filter(n -> n % 2 == 0)
    .peek(n -> System.out.println("After filter: " + n))
    .map(n -> n * 10)
    .peek(n -> System.out.println("After map: " + n))
    .collect(Collectors.toList());
// After filter: 2
// After map: 20
// After filter: 4
// After map: 40

// WARNING: Do NOT use peek() for side effects in production code
// (it's lazy — may not execute in all cases, especially with short-circuit ops)

// BAD — don't rely on peek for side effects:
Stream.of(1, 2, 3).peek(System.out::println).count();
// May not print anything! (JVM can short-circuit if count doesn't need elements)

// GOOD — use for debugging only:
// .peek(e -> logger.debug("Processing: {}", e))
```

---

### Q57. What is `Collectors.groupingBy()` with a downstream collector?

**A:**

```java
List<Employee> employees = List.of(
    new Employee("Alice", "Engineering", 90000),
    new Employee("Bob", "Engineering", 85000),
    new Employee("Charlie", "Marketing", 70000),
    new Employee("Dave", "Marketing", 75000)
);

// Simple grouping:
Map<String, List<Employee>> byDept = employees.stream()
    .collect(Collectors.groupingBy(Employee::getDepartment));

// With downstream — count per department:
Map<String, Long> countPerDept = employees.stream()
    .collect(Collectors.groupingBy(
        Employee::getDepartment,
        Collectors.counting()
    ));
// {Engineering=2, Marketing=2}

// Average salary per department:
Map<String, Double> avgSalary = employees.stream()
    .collect(Collectors.groupingBy(
        Employee::getDepartment,
        Collectors.averagingInt(Employee::getSalary)
    ));
// {Engineering=87500.0, Marketing=72500.0}

// Nested grouping:
Map<String, Map<Boolean, List<Employee>>> nested = employees.stream()
    .collect(Collectors.groupingBy(
        Employee::getDepartment,
        Collectors.partitioningBy(e -> e.getSalary() > 80000)
    ));
```

---

### Q58. What are parallel streams and when should you use them?

**A:**

```java
// Parallel stream — uses ForkJoinPool.commonPool():
List<Integer> nums = IntStream.range(0, 1_000_000)
    .boxed()
    .collect(Collectors.toList());

// Sequential:
long seqSum = nums.stream().mapToLong(Integer::longValue).sum();

// Parallel:
long parSum = nums.parallelStream().mapToLong(Integer::longValue).sum();

// When parallel streams HELP:
// ✓ Large data sets (>10,000 elements)
// ✓ CPU-bound operations (independent, no shared state)
// ✓ Split-friendly sources (ArrayList, arrays — not LinkedList)

// When parallel streams HURT:
// ✗ Small datasets (thread overhead dominates)
// ✗ IO-bound operations (threads wait, not compute)
// ✗ Ordered operations (findFirst, forEachOrdered — need synchronization)
// ✗ Stateful operations with shared mutable state (race conditions!)

// WRONG — shared mutable state in parallel:
List<Integer> shared = new ArrayList<>();
nums.parallelStream().filter(n -> n % 2 == 0)
    .forEach(shared::add);  // RACE CONDITION! ArrayList not thread-safe

// CORRECT:
List<Integer> correct = nums.parallelStream()
    .filter(n -> n % 2 == 0)
    .collect(Collectors.toList());  // thread-safe collection
```

---

### Q59. What is a `Collector` and how do you create a custom one?

**A:**

```java
// Collector has 4 components:
// 1. supplier()    — creates mutable result container
// 2. accumulator() — adds element to container
// 3. combiner()    — merges two containers (parallel)
// 4. finisher()    — final transformation
// 5. characteristics() — set of Collector.Characteristics

// Custom collector — join strings with custom logic:
Collector<String, StringBuilder, String> customJoiner = Collector.of(
    StringBuilder::new,                          // supplier
    (sb, s) -> sb.append(s).append("|"),         // accumulator
    (sb1, sb2) -> sb1.append(sb2),               // combiner (for parallel)
    sb -> sb.length() > 0 ? sb.deleteCharAt(sb.length() - 1).toString() : "" // finisher
);

String result = Stream.of("a", "b", "c").collect(customJoiner);
System.out.println(result); // a|b|c

// Using Collector.of with characteristics:
Collector<Integer, ?, IntSummaryStatistics> statsCollector = 
    Collector.of(
        IntSummaryStatistics::new,
        (stats, n) -> stats.accept(n),
        (s1, s2) -> { s1.combine(s2); return s1; },
        Collector.Characteristics.IDENTITY_FINISH
    );
```

---

### Q60. What is `toUnmodifiableList()` / `toUnmodifiableMap()` (Java 10)?

**A:**

```java
// Java 8:
List<String> old = names.stream()
    .collect(Collectors.collectingAndThen(
        Collectors.toList(),
        Collections::unmodifiableList
    ));

// Java 10+ — cleaner:
List<String> immutable = names.stream()
    .collect(Collectors.toUnmodifiableList());

Map<String, Integer> immutableMap = names.stream()
    .collect(Collectors.toUnmodifiableMap(
        Function.identity(), String::length
    ));

// Attempting to modify throws UnsupportedOperationException:
// immutable.add("new");  // UnsupportedOperationException

// Also in Java 16: Collectors.teeing() — collect into two collectors at once:
Map<Boolean, Long> result = Stream.of(1, 2, 3, 4, 5)
    .collect(Collectors.teeing(
        Collectors.filtering(n -> n % 2 == 0, Collectors.counting()),
        Collectors.filtering(n -> n % 2 != 0, Collectors.counting()),
        Map::entry
    ));
```

---

### Q61. What is `Stream.collect()` vs `Stream.toList()` (Java 16)?

**A:**

```java
// Java 8-15:
List<String> list = stream.collect(Collectors.toList()); // mutable ArrayList
List<String> unmod = stream.collect(Collectors.toUnmodifiableList()); // immutable

// Java 16+:
List<String> directList = stream.toList(); // UNMODIFIABLE list (like List.of())
// stream.toList() is equivalent to:
// stream.collect(Collectors.toUnmodifiableList())

// Difference from Collectors.toList():
List<String> mutable = stream.collect(Collectors.toList()); // can add/remove
List<String> immutable = stream.toList();                   // cannot modify

mutable.add("extra");   // OK
// immutable.add("extra"); // UnsupportedOperationException

// toList() also preserves encounter order (even for parallel streams)
```

---

### Q62. What is `IntStream`, `LongStream`, `DoubleStream`?

**A:** Primitive stream specializations that avoid autoboxing overhead.

```java
// IntStream:
IntStream ints = IntStream.range(1, 6);           // 1,2,3,4,5
int sum = ints.sum();                              // 15
OptionalDouble avg = IntStream.of(1,2,3).average(); // 2.0
IntSummaryStatistics stats = IntStream.of(1,2,3,4,5).summaryStatistics();

// Box to Object stream:
Stream<Integer> boxed = IntStream.range(1, 4).boxed();

// Convert Object stream to primitive:
IntStream lengths = Stream.of("hello", "world").mapToInt(String::length);

// Numeric operations (only on primitive streams):
int min = IntStream.of(3, 1, 4, 1, 5).min().getAsInt();
int max = IntStream.of(3, 1, 4, 1, 5).max().getAsInt();
long count = IntStream.of(3, 1, 4, 1, 5).count();

// Generate:
int[] squares = IntStream.range(1, 6).map(n -> n * n).toArray();
// [1, 4, 9, 16, 25]
```

---

### Q63. What is `Stream.generate()` vs `Stream.iterate()`?

**A:**

```java
// Stream.generate() — calls Supplier<T> repeatedly (infinite, stateless):
Stream<Double> randoms = Stream.generate(Math::random);
Stream<String> hellos = Stream.generate(() -> "hello");
Stream<UUID> ids = Stream.generate(UUID::randomUUID);

// Stream.iterate() — applies UnaryOperator repeatedly (infinite, stateful):
Stream<Integer> naturals = Stream.iterate(0, n -> n + 1);        // 0,1,2,...
Stream<Long> powers = Stream.iterate(1L, n -> n * 2);             // 1,2,4,8,...
Stream<LocalDate> dates = Stream.iterate(
    LocalDate.now(), d -> d.plusDays(1));                          // today, tomorrow,...

// Java 9: iterate with termination predicate (finite):
Stream<Integer> finite = Stream.iterate(0, n -> n < 10, n -> n + 2);
// 0, 2, 4, 6, 8 — stops when predicate is false

// Usage (always limit infinite streams!):
List<Integer> firstTen = naturals.limit(10).collect(Collectors.toList());
List<Integer> powers8 = powers.limit(8).mapToLong(Long::longValue)
                               .boxed().collect(Collectors.toList());
```

---

### Q64. What are `mapToObj()`, `mapToInt()`, `mapToLong()`, `mapToDouble()`?

**A:**

```java
// Convert between object and primitive streams:

// Stream<T> → IntStream
IntStream lengths = Stream.of("hello", "world").mapToInt(String::length);

// IntStream → Stream<T>
Stream<String> strs = IntStream.range(1, 4).mapToObj(Integer::toString);
// "1", "2", "3"

// IntStream → LongStream
LongStream longs = IntStream.range(1, 6).mapToLong(n -> (long) n * n);

// Stream<T> → DoubleStream
DoubleStream prices = Stream.of("1.5", "2.3", "4.0").mapToDouble(Double::parseDouble);

// Practical — sum of string lengths:
int totalLength = Stream.of("hello", "world", "!")
    .mapToInt(String::length)
    .sum();  // 11

// Average salary:
OptionalDouble avgSalary = employees.stream()
    .mapToDouble(Employee::getSalary)
    .average();
```

---

### Q65. What is a `Spliterator` and how is it related to streams?

**A:**

```java
// Spliterator = Splittable Iterator — enables parallel processing
// Created automatically when you call collection.stream() or .parallelStream()

List<String> list = List.of("a", "b", "c", "d", "e");
Spliterator<String> spliterator = list.spliterator();

// Characteristics:
System.out.println(spliterator.estimateSize());    // 5 (exact for List)
System.out.println(spliterator.characteristics()); // ORDERED | SIZED | SUBSIZED | IMMUTABLE

// tryAdvance — process one element:
spliterator.tryAdvance(System.out::println); // a

// trySplit — split for parallel processing:
Spliterator<String> second = spliterator.trySplit();
// second: [a, b] (approximately half), spliterator: [c, d, e]

// forEachRemaining:
second.forEachRemaining(System.out::println); // b, c

// Custom Spliterator for a custom data source:
public class RangeSpliterator implements Spliterator.OfInt {
    private int start, end;
    RangeSpliterator(int start, int end) { this.start = start; this.end = end; }
    
    public boolean tryAdvance(IntConsumer action) {
        if (start < end) { action.accept(start++); return true; }
        return false;
    }
    
    public Spliterator.OfInt trySplit() {
        int mid = (start + end) / 2;
        if (mid == start) return null;
        int oldStart = start;
        start = mid;
        return new RangeSpliterator(oldStart, mid);
    }
    // ... estimateSize, characteristics
}
```

---

### Q66. Explain `Collectors.teeing()` (Java 12).

**A:**

```java
// teeing() — applies TWO collectors to the same stream, then merges results
// Collectors.teeing(collector1, collector2, mergeFunction)

List<Integer> nums = List.of(1, 2, 3, 4, 5, 6, 7, 8, 9, 10);

// Min and max in one pass:
record MinMax(int min, int max) {}
MinMax minMax = nums.stream()
    .collect(Collectors.teeing(
        Collectors.minBy(Integer::compareTo),
        Collectors.maxBy(Integer::compareTo),
        (min, max) -> new MinMax(min.orElse(0), max.orElse(0))
    ));
System.out.println(minMax); // MinMax[min=1, max=10]

// Sum and count (for average) in one pass:
double average = nums.stream()
    .collect(Collectors.teeing(
        Collectors.summingLong(Integer::longValue),
        Collectors.counting(),
        (sum, count) -> count == 0 ? 0.0 : (double) sum / count
    ));
System.out.println(average); // 5.5
```

---

### Q67. What is `Stream.ofNullable()` (Java 9)?

**A:**

```java
// Stream.ofNullable() — creates a stream of 0 or 1 elements
// Avoids NullPointerException when source might be null

// Java 8 approach (verbose):
String value = getValue(); // might return null
Stream<String> stream = value != null ? Stream.of(value) : Stream.empty();

// Java 9:
Stream<String> stream = Stream.ofNullable(getValue()); // 0 or 1 elements

// Useful in flatMap:
Map<String, List<String>> cache = Map.of("key", List.of("a", "b", "c"));

List<String> result = Stream.of("key", "missing", "key")
    .flatMap(k -> Stream.ofNullable(cache.get(k)))  // skips nulls
    .flatMap(Collection::stream)
    .collect(Collectors.toList());
// [a, b, c, a, b, c] (missing key skipped)
```

---

### Q68. What is `Stream.takeWhile()` and `dropWhile()` (Java 9)?

**A:**

```java
// takeWhile — take elements while predicate is true, stop at first false:
List<Integer> taken = Stream.of(1, 2, 3, 4, 5, 1, 2)
    .takeWhile(n -> n < 4)
    .collect(Collectors.toList());
// [1, 2, 3] — stops at 4, even though later 1,2 would match

// dropWhile — skip elements while predicate is true, take the rest:
List<Integer> dropped = Stream.of(1, 2, 3, 4, 5, 1, 2)
    .dropWhile(n -> n < 4)
    .collect(Collectors.toList());
// [4, 5, 1, 2] — drops 1,2,3 then takes everything from 4 onwards

// Difference from filter:
// filter: tests EVERY element
// takeWhile/dropWhile: stop/start at first match transition

Stream.of(1, 2, 3, 4, 5)
    .filter(n -> n < 4)       // [1, 2, 3]
    .collect(Collectors.toList());

Stream.of(1, 2, 3, 4, 5)
    .takeWhile(n -> n < 4)    // [1, 2, 3] — same here, but different with non-monotonic
    .collect(Collectors.toList());

Stream.of(1, 3, 2, 4, 5)
    .filter(n -> n < 4)       // [1, 3, 2]
    .collect(Collectors.toList());

Stream.of(1, 3, 2, 4, 5)
    .takeWhile(n -> n < 4)    // [1, 3, 2] — stops at 4
    .collect(Collectors.toList());
```

---

## 6. Optional

### Q69. What is `Optional<T>` and why was it introduced?

**A:** `Optional<T>` is a **container** that may or may not hold a non-null value. It was introduced to make the **possibility of absence explicit** in APIs, reducing `NullPointerException`s.

```java
// Before Optional — methods returned null to signal absence:
public String findUserEmail(int userId) {
    // might return null — caller has to remember to check!
    return database.get(userId);
}
String email = findUserEmail(42); // NPE risk!
email.toUpperCase(); // NPE if null

// With Optional — absence is explicit:
public Optional<String> findUserEmail(int userId) {
    String email = database.get(userId);
    return Optional.ofNullable(email);
}
Optional<String> email = findUserEmail(42);
email.map(String::toUpperCase).ifPresent(System.out::println);
// No NPE possible!
```

---

### Q70. How do you create an Optional?

**A:**

```java
// Optional.of() — value MUST be non-null:
Optional<String> present = Optional.of("hello");
// Optional.of(null); // NullPointerException!

// Optional.empty() — explicitly empty:
Optional<String> empty = Optional.empty();

// Optional.ofNullable() — handles null, creates empty if null:
Optional<String> maybe = Optional.ofNullable(null);    // empty
Optional<String> maybe2 = Optional.ofNullable("hi");  // present

// Checking:
System.out.println(present.isPresent()); // true
System.out.println(empty.isEmpty());     // true (Java 11+)

// Getting value:
String val = present.get();  // "hello" (throws NoSuchElementException if empty)
```

---

### Q71. What methods does Optional provide for safe access?

**A:**

```java
Optional<String> opt = Optional.of("hello");
Optional<String> empty = Optional.empty();

// orElse — provide default:
String s1 = empty.orElse("default");         // "default"
String s2 = opt.orElse("default");           // "hello"

// orElseGet — lazy default via Supplier:
String s3 = empty.orElseGet(() -> computeDefault()); // computed lazily
// opt.orElseGet — still calls opt.get() since value present

// orElseThrow — throw exception if empty (Java 10+):
String s4 = opt.orElseThrow();               // "hello"
String s5 = empty.orElseThrow(() -> new RuntimeException("Missing!")); // throws

// ifPresent — consume value if present:
opt.ifPresent(System.out::println);          // prints "hello"
empty.ifPresent(System.out::println);        // does nothing

// ifPresentOrElse (Java 9+):
opt.ifPresentOrElse(
    System.out::println,                     // called with "hello"
    () -> System.out.println("empty")        // not called
);
```

---

### Q72. How does `Optional.map()` and `Optional.flatMap()` work?

**A:**

```java
Optional<String> opt = Optional.of("  hello  ");

// map — transforms value if present:
Optional<String> trimmed = opt.map(String::trim);         // Optional["hello"]
Optional<Integer> length = opt.map(String::trim).map(String::length); // Optional[5]

Optional<String> empty = Optional.empty();
Optional<Integer> emptyLength = empty.map(String::length); // Optional.empty() — no NPE

// flatMap — when mapper returns Optional:
public Optional<User> findUser(int id) { ... }
public Optional<String> getEmail(User user) { ... }

// Without flatMap — Optional<Optional<String>>:
Optional<Optional<String>> nested = findUser(42).map(user -> getEmail(user));

// With flatMap — flattened:
Optional<String> email = findUser(42).flatMap(this::getEmail); // Optional<String>

// Chaining:
Optional<String> result = Optional.ofNullable(rawData)
    .map(String::trim)
    .filter(s -> !s.isEmpty())
    .map(String::toUpperCase);
```

---

### Q73. What is `Optional.or()` (Java 9)?

**A:**

```java
// or() — provide alternative Optional if empty:
Optional<String> primary = Optional.empty();
Optional<String> fallback = Optional.of("fallback value");

Optional<String> result = primary.or(() -> fallback); // Optional["fallback value"]
Optional<String> result2 = Optional.of("present").or(() -> fallback); // Optional["present"]

// Chained fallbacks:
Optional<String> email = findByEmail("alice@example.com")
    .or(() -> findByUsername("alice"))
    .or(() -> findById(42))
    .map(User::getEmail);

// vs orElseGet which returns T, not Optional<T>:
String val = primary.orElseGet(() -> "fallback");   // returns String
Optional<String> opt = primary.or(() -> fallback);  // returns Optional
```

---

### Q74. How should `Optional` be used (and not used)?

**A:**

```java
// ✓ USE Optional for method return types when absence is possible:
public Optional<User> findUserByEmail(String email) { ... }

// ✓ USE Optional.ofNullable when wrapping nullable API:
Optional<String> name = Optional.ofNullable(person.getName());

// ✓ USE Optional in stream pipeline:
users.stream()
     .map(User::getOptionalMiddleName)
     .flatMap(Optional::stream)  // Java 9: Optional.stream()
     .collect(Collectors.toList());

// ✗ DON'T use Optional as method parameter:
// public void process(Optional<String> name) // use overloads instead

// ✗ DON'T use Optional as field type:
// private Optional<String> middleName; // use null or separate boolean

// ✗ DON'T call get() without checking:
Optional<String> opt = Optional.empty();
// opt.get(); // NoSuchElementException!

// ✗ DON'T use Optional for primitive collections (boxing overhead):
// Optional<Integer> — use OptionalInt instead:
OptionalInt optInt = OptionalInt.of(42);
OptionalLong optLong = OptionalLong.of(123L);
OptionalDouble optDouble = OptionalDouble.of(3.14);
```

---

### Q75. What is `Optional.stream()` (Java 9)?

**A:**

```java
// Optional.stream() — converts Optional to Stream of 0 or 1 elements

Optional<String> present = Optional.of("hello");
Optional<String> empty = Optional.empty();

Stream<String> stream1 = present.stream(); // Stream["hello"]
Stream<String> stream2 = empty.stream();   // Stream[] (empty)

// VERY useful in flatMap to filter out empty Optionals:
List<Optional<String>> optionals = List.of(
    Optional.of("Alice"),
    Optional.empty(),
    Optional.of("Bob"),
    Optional.empty(),
    Optional.of("Charlie")
);

// Collect non-empty values:
List<String> names = optionals.stream()
    .flatMap(Optional::stream)  // or .flatMap(opt -> opt.stream())
    .collect(Collectors.toList());
// [Alice, Bob, Charlie]

// vs Java 8 approach (verbose):
List<String> names8 = optionals.stream()
    .filter(Optional::isPresent)
    .map(Optional::get)
    .collect(Collectors.toList());
```

---

### Q76. What is the difference between `orElse` and `orElseGet`?

**A:**

```java
// CRITICAL DIFFERENCE: orElse always evaluates the default; orElseGet is lazy!

public static String expensiveComputation() {
    System.out.println("Computing...");
    return "expensive result";
}

Optional<String> present = Optional.of("hello");

// orElse — evaluates default EVEN IF value is present:
String s1 = present.orElse(expensiveComputation());
// "Computing..." IS printed even though we use "hello"

// orElseGet — evaluates supplier ONLY IF value is absent:
String s2 = present.orElseGet(() -> expensiveComputation());
// "Computing..." is NOT printed

// When it matters:
Optional<String> empty = Optional.empty();
String s3 = empty.orElse(expensiveComputation());    // "Computing..." printed, returns result
String s4 = empty.orElseGet(() -> expensiveComputation()); // same result, same print

// Rule: ALWAYS prefer orElseGet if the default involves computation/DB call/IO
Optional<User> user = userCache.get(id);
// BAD:  user.orElse(database.findUser(id));    // hits DB even if cached!
// GOOD: user.orElseGet(() -> database.findUser(id)); // hits DB only if not cached
```

---

### Q77. What is `OptionalInt`, `OptionalLong`, `OptionalDouble`?

**A:** Primitive specializations of `Optional` that avoid boxing overhead.

```java
// OptionalInt — for int values:
OptionalInt opt = OptionalInt.of(42);
OptionalInt empty = OptionalInt.empty();

opt.isPresent();           // true
opt.getAsInt();            // 42
opt.orElse(0);             // 42
opt.orElseGet(() -> -1);   // 42

// From IntStream:
OptionalInt max = IntStream.of(1, 5, 3, 8, 2).max();
max.ifPresent(m -> System.out.println("Max: " + m)); // Max: 8

// OptionalDouble from DoubleStream:
OptionalDouble avg = IntStream.range(1, 6).average();
System.out.println(avg.getAsDouble()); // 3.0

// Comparison with Optional<Integer>:
OptionalInt primitive = OptionalInt.of(42);    // no boxing
Optional<Integer> boxed = Optional.of(42);    // Integer object created

// Use primitive specializations in performance-critical code
```

---

## 7. Date/Time API (java.time)

### Q78. What is the `java.time` API and why was it introduced?

**A:** The `java.time` package (Java 8, based on Joda-Time) was introduced to fix the **serious design flaws** in the old `java.util.Date` and `java.util.Calendar`.

| Issue | Old API | `java.time` |
|-------|---------|------------|
| Thread safety | ❌ Mutable, not thread-safe | ✅ Immutable and thread-safe |
| Month indexing | ❌ 0-based (Jan=0) | ✅ 1-based (Jan=1) |
| Year base | ❌ Year-1900 in Date | ✅ Actual year |
| Timezone | ❌ Complex, error-prone | ✅ Clear ZoneId system |
| API design | ❌ Inconsistent | ✅ Fluent, consistent |

```java
// Old API problems:
Date date = new Date(2024 - 1900, 0, 1); // January 1, 2024 (confusing!)
Calendar cal = Calendar.getInstance();
cal.set(Calendar.MONTH, Calendar.JANUARY); // 0-based month!

// New API — clear and immutable:
LocalDate date = LocalDate.of(2024, 1, 1);         // clear
LocalDate today = LocalDate.now();
LocalDate tomorrow = today.plusDays(1);             // returns new instance (immutable)
```

---

### Q79. What are the main classes in the `java.time` package?

**A:**

| Class | Description | Example |
|-------|-------------|---------|
| `LocalDate` | Date without time/timezone | `2024-03-15` |
| `LocalTime` | Time without date/timezone | `14:30:45.123` |
| `LocalDateTime` | Date + time without timezone | `2024-03-15T14:30:45` |
| `ZonedDateTime` | Date + time + timezone | `2024-03-15T14:30+05:30[Asia/Kolkata]` |
| `OffsetDateTime` | Date + time + UTC offset | `2024-03-15T14:30+05:30` |
| `Instant` | Machine timestamp (UTC) | `2024-03-15T09:00:00Z` |
| `Duration` | Time-based amount | `PT8H30M` (8h 30m) |
| `Period` | Date-based amount | `P1Y2M3D` (1y 2m 3d) |
| `ZoneId` | Timezone identifier | `Asia/Kolkata` |

```java
LocalDate today = LocalDate.now();                    // 2024-03-15
LocalTime now = LocalTime.now();                      // 14:30:45.123
LocalDateTime datetime = LocalDateTime.now();         // 2024-03-15T14:30:45
ZonedDateTime zoned = ZonedDateTime.now(ZoneId.of("Asia/Kolkata")); // with tz
Instant instant = Instant.now();                      // UTC timestamp
```

---

### Q80. How do you create and manipulate `LocalDate`?

**A:**

```java
// Creation:
LocalDate today = LocalDate.now();
LocalDate specific = LocalDate.of(2024, 3, 15);
LocalDate fromString = LocalDate.parse("2024-03-15");
LocalDate fromEpoch = LocalDate.ofEpochDay(0); // 1970-01-01

// Information:
today.getYear();           // 2024
today.getMonth();          // MARCH (enum)
today.getMonthValue();     // 3 (1-based!)
today.getDayOfMonth();     // 15
today.getDayOfWeek();      // FRIDAY (enum)
today.getDayOfYear();      // 75
today.isLeapYear();        // false

// Arithmetic (immutable — returns new instance):
LocalDate tomorrow = today.plusDays(1);
LocalDate nextWeek = today.plusWeeks(1);
LocalDate nextMonth = today.plusMonths(1);
LocalDate nextYear = today.plusYears(1);
LocalDate yesterday = today.minusDays(1);

// Comparison:
today.isBefore(tomorrow);        // true
today.isAfter(yesterday);        // true
today.isEqual(LocalDate.now());  // true

// Adjusters:
LocalDate firstOfMonth = today.withDayOfMonth(1);
LocalDate lastOfMonth = today.with(TemporalAdjusters.lastDayOfMonth());
LocalDate nextFriday = today.with(TemporalAdjusters.next(DayOfWeek.FRIDAY));
```

---

### Q81. How does `Duration` differ from `Period`?

**A:**

```java
// Duration — time-based (hours, minutes, seconds, nanoseconds):
Duration d1 = Duration.ofHours(2);
Duration d2 = Duration.ofMinutes(90);
Duration d3 = Duration.between(
    LocalTime.of(9, 0), 
    LocalTime.of(17, 30)
); // PT8H30M

d3.toHours();     // 8
d3.toMinutes();   // 510
d3.toSeconds();   // 30600
d3.getSeconds();  // 30600

// Period — date-based (years, months, days):
Period p1 = Period.ofYears(1);
Period p2 = Period.ofMonths(6);
Period p3 = Period.of(1, 2, 15); // 1 year, 2 months, 15 days
Period p4 = Period.between(
    LocalDate.of(2020, 1, 1),
    LocalDate.of(2024, 3, 15)
); // P4Y2M14D

p4.getYears();    // 4
p4.getMonths();   // 2
p4.getDays();     // 14

// Applying:
LocalDateTime later = LocalDateTime.now().plus(d3);   // +8h30m
LocalDate future = LocalDate.now().plus(p4);          // +4y2m14d

// KEY DIFFERENCE:
// Duration: seconds-based — works with LocalTime, LocalDateTime, Instant
// Period: calendar-based — works with LocalDate, LocalDateTime
```

---

### Q82. How do you format and parse dates?

**A:**

```java
import java.time.format.DateTimeFormatter;

LocalDate date = LocalDate.of(2024, 3, 15);
LocalDateTime datetime = LocalDateTime.of(2024, 3, 15, 14, 30, 45);

// Pre-defined formatters:
String iso = date.format(DateTimeFormatter.ISO_LOCAL_DATE); // "2024-03-15"
String basic = date.format(DateTimeFormatter.BASIC_ISO_DATE); // "20240315"

// Custom pattern:
DateTimeFormatter custom = DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm");
String formatted = datetime.format(custom); // "15/03/2024 14:30"

// Locale-aware:
DateTimeFormatter localised = DateTimeFormatter
    .ofPattern("MMMM d, yyyy", Locale.US);
System.out.println(date.format(localised)); // "March 15, 2024"

// Parsing:
LocalDate parsed = LocalDate.parse("15/03/2024",
    DateTimeFormatter.ofPattern("dd/MM/yyyy"));

LocalDateTime parsedDT = LocalDateTime.parse(
    "2024-03-15T14:30:45",
    DateTimeFormatter.ISO_LOCAL_DATE_TIME
);

// Thread-safe: DateTimeFormatter is immutable (unlike SimpleDateFormat!)
// Safe to use as a static field:
private static final DateTimeFormatter FMT = 
    DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
```

---

### Q83. How do you work with timezones using `ZonedDateTime`?

**A:**

```java
// Creating with timezone:
ZonedDateTime kolkata = ZonedDateTime.now(ZoneId.of("Asia/Kolkata"));
ZonedDateTime utc = ZonedDateTime.now(ZoneOffset.UTC);
ZonedDateTime london = ZonedDateTime.now(ZoneId.of("Europe/London"));

// Converting between timezones:
ZonedDateTime nyTime = ZonedDateTime.of(2024, 3, 15, 9, 0, 0, 0,
    ZoneId.of("America/New_York"));
ZonedDateTime londonTime = nyTime.withZoneSameInstant(ZoneId.of("Europe/London"));
ZonedDateTime istTime = nyTime.withZoneSameInstant(ZoneId.of("Asia/Kolkata"));

System.out.println(nyTime);     // 2024-03-15T09:00-04:00[America/New_York]
System.out.println(londonTime); // 2024-03-15T13:00Z[Europe/London]
System.out.println(istTime);    // 2024-03-15T18:30+05:30[Asia/Kolkata]

// List all available zones:
Set<String> zones = ZoneId.getAvailableZoneIds();

// Instant — timezone-independent timestamp:
Instant instant = nyTime.toInstant();
ZonedDateTime back = instant.atZone(ZoneId.of("Asia/Tokyo"));
```

---

### Q84. What is `Instant` and how does it relate to `ZonedDateTime`?

**A:**

```java
// Instant — exact point on timeline (UTC nanoseconds since epoch)
Instant now = Instant.now();
Instant epoch = Instant.EPOCH;            // 1970-01-01T00:00:00Z
Instant future = Instant.now().plusSeconds(3600); // 1 hour from now

now.getEpochSecond(); // seconds since epoch
now.toEpochMilli();   // milliseconds since epoch

// Instant → ZonedDateTime (add timezone):
ZonedDateTime zdt = now.atZone(ZoneId.of("Asia/Kolkata"));

// ZonedDateTime → Instant (remove timezone):
Instant instant = zdt.toInstant();

// Legacy Date ↔ Instant:
Date legacyDate = Date.from(Instant.now());    // java.time → legacy
Instant fromLegacy = new Date().toInstant();    // legacy → java.time

// Use Instant for:
// - Logging and timestamps (always UTC)
// - Storing in databases (timezone-independent)
// - Measuring elapsed time

// Use ZonedDateTime for:
// - User-facing display (show in their timezone)
// - Calendar events, scheduling
```

---

### Q85. How do you compare dates and calculate differences?

**A:**

```java
LocalDate d1 = LocalDate.of(2020, 1, 1);
LocalDate d2 = LocalDate.of(2024, 3, 15);

// Comparison:
d1.isBefore(d2);  // true
d1.isAfter(d2);   // false
d1.isEqual(d2);   // false
d1.compareTo(d2); // negative (d1 < d2)

// Period difference (calendar-based):
Period period = Period.between(d1, d2);
System.out.println(period); // P4Y2M14D
System.out.printf("%d years, %d months, %d days%n",
    period.getYears(), period.getMonths(), period.getDays());
// 4 years, 2 months, 14 days

// Total days between:
long totalDays = ChronoUnit.DAYS.between(d1, d2);   // 1535
long totalMonths = ChronoUnit.MONTHS.between(d1, d2); // 50
long totalYears = ChronoUnit.YEARS.between(d1, d2);  // 4

// Duration difference (time-based):
LocalDateTime dt1 = LocalDateTime.of(2024, 3, 15, 9, 0);
LocalDateTime dt2 = LocalDateTime.of(2024, 3, 15, 17, 30);
Duration duration = Duration.between(dt1, dt2);
System.out.println(duration.toHours()); // 8
```

---

### Q86. What are `TemporalAdjusters`?

**A:**

```java
import java.time.temporal.TemporalAdjusters;

LocalDate date = LocalDate.of(2024, 3, 15);

// Built-in adjusters:
date.with(TemporalAdjusters.firstDayOfMonth());     // 2024-03-01
date.with(TemporalAdjusters.lastDayOfMonth());      // 2024-03-31
date.with(TemporalAdjusters.firstDayOfNextMonth()); // 2024-04-01
date.with(TemporalAdjusters.firstDayOfYear());      // 2024-01-01
date.with(TemporalAdjusters.lastDayOfYear());       // 2024-12-31
date.with(TemporalAdjusters.next(DayOfWeek.MONDAY));     // 2024-03-18
date.with(TemporalAdjusters.previous(DayOfWeek.FRIDAY)); // 2024-03-08
date.with(TemporalAdjusters.nextOrSame(DayOfWeek.FRIDAY)); // 2024-03-15 (already Friday)
date.with(TemporalAdjusters.dayOfWeekInMonth(1, DayOfWeek.MONDAY)); // 1st Monday in March

// Custom adjuster:
TemporalAdjuster nextWorkingDay = temporal -> {
    LocalDate current = LocalDate.from(temporal);
    LocalDate next = current.plusDays(1);
    while (next.getDayOfWeek() == DayOfWeek.SATURDAY 
        || next.getDayOfWeek() == DayOfWeek.SUNDAY) {
        next = next.plusDays(1);
    }
    return next;
};

LocalDate nextBusiness = date.with(nextWorkingDay); // skips weekend
```

---

### Q87. How do you migrate from `java.util.Date` to `java.time`?

**A:**

```java
// Legacy Date ↔ modern java.time (via Instant bridge):

// Date → LocalDate:
Date legacyDate = new Date();
LocalDate localDate = legacyDate.toInstant()
    .atZone(ZoneId.systemDefault())
    .toLocalDate();

// Date → LocalDateTime:
LocalDateTime ldt = legacyDate.toInstant()
    .atZone(ZoneId.systemDefault())
    .toLocalDateTime();

// LocalDate → Date:
LocalDate date = LocalDate.of(2024, 3, 15);
Date fromLocalDate = Date.from(
    date.atStartOfDay(ZoneId.systemDefault()).toInstant()
);

// Calendar → ZonedDateTime:
Calendar cal = Calendar.getInstance();
ZonedDateTime zdt = cal.toInstant().atZone(cal.getTimeZone().toZoneId());

// Timestamp (SQL) ↔ LocalDateTime:
java.sql.Timestamp ts = java.sql.Timestamp.valueOf(LocalDateTime.now());
LocalDateTime fromTs = ts.toLocalDateTime();

// Date → Instant:
Instant instant = legacyDate.toInstant();
Date fromInstant = Date.from(instant);
```

---

### Q88. What is `Clock` in `java.time`?

**A:** `Clock` provides an abstraction over the current time, enabling **testability**.

```java
// Default clock (system):
Clock systemClock = Clock.systemDefaultZone();
Clock utcClock = Clock.systemUTC();

LocalDateTime now = LocalDateTime.now(systemClock);
Instant inst = Instant.now(utcClock);

// Fixed clock — for testing:
Clock fixedClock = Clock.fixed(
    Instant.parse("2024-03-15T10:00:00Z"),
    ZoneId.of("UTC")
);

LocalDateTime fixedNow = LocalDateTime.now(fixedClock);
// Always "2024-03-15T10:00:00" — predictable for tests!

// Offset clock:
Clock offsetClock = Clock.offset(systemClock, Duration.ofHours(5));

// Testable service:
public class OrderService {
    private final Clock clock;
    
    public OrderService(Clock clock) { this.clock = clock; }
    
    public Order createOrder(String item) {
        return new Order(item, LocalDateTime.now(clock)); // uses injected clock
    }
}

// In tests:
OrderService service = new OrderService(Clock.fixed(Instant.parse("2024-01-01T00:00:00Z"), ZoneOffset.UTC));
Order order = service.createOrder("Widget");
assertEquals("2024-01-01T00:00", order.getCreatedAt().toString());
```

---

## 8. CompletableFuture

### Q89. What is `CompletableFuture` and how does it improve on `Future`?

**A:**

| Feature | `Future` | `CompletableFuture` |
|---------|---------|---------------------|
| Manual completion | ❌ No | ✅ `complete()`, `completeExceptionally()` |
| Non-blocking chaining | ❌ Only blocking `get()` | ✅ `thenApply`, `thenCompose`, etc. |
| Combining futures | ❌ Complex manual code | ✅ `thenCombine`, `allOf`, `anyOf` |
| Exception handling | ❌ Only in `get()` | ✅ `exceptionally`, `handle` |
| Async callbacks | ❌ No | ✅ Built-in |

```java
// Old Future — blocking, no chaining:
ExecutorService es = Executors.newFixedThreadPool(4);
Future<String> future = es.submit(() -> fetchData());
String result = future.get(); // BLOCKS until done

// CompletableFuture — non-blocking, chainable:
CompletableFuture<String> cf = CompletableFuture
    .supplyAsync(() -> fetchData())             // async execution
    .thenApply(data -> process(data))           // transform result
    .thenApply(String::toUpperCase)             // chain more transforms
    .exceptionally(e -> "fallback: " + e.getMessage()); // handle errors

cf.thenAccept(System.out::println); // non-blocking callback
```

---

### Q90. How do you create a `CompletableFuture`?

**A:**

```java
// From value (already completed):
CompletableFuture<String> done = CompletableFuture.completedFuture("hello");
CompletableFuture<Void> voidDone = CompletableFuture.completedStage(null)
    .toCompletableFuture();

// Failed future (Java 9+):
CompletableFuture<String> failed = CompletableFuture.failedFuture(
    new RuntimeException("error"));

// Supply value asynchronously (uses ForkJoinPool.commonPool()):
CompletableFuture<String> async = CompletableFuture.supplyAsync(
    () -> fetchFromDatabase());

// With custom executor:
ExecutorService pool = Executors.newFixedThreadPool(10);
CompletableFuture<String> withPool = CompletableFuture.supplyAsync(
    () -> fetchFromDatabase(), pool);

// Runnable (no return value):
CompletableFuture<Void> runAsync = CompletableFuture.runAsync(
    () -> System.out.println("Running async!"));

// Manual completion:
CompletableFuture<String> manual = new CompletableFuture<>();
// Later: manual.complete("result");
// Or:    manual.completeExceptionally(new RuntimeException("failed"));
```

---

### Q91. What is the difference between `thenApply()`, `thenAccept()`, and `thenRun()`?

**A:**

```java
CompletableFuture<String> base = CompletableFuture.supplyAsync(() -> "hello");

// thenApply — transform result T → U, returns CompletableFuture<U>:
CompletableFuture<Integer> length = base.thenApply(String::length);

// thenAccept — consume result T → void, returns CompletableFuture<Void>:
CompletableFuture<Void> print = base.thenAccept(System.out::println);

// thenRun — ignore result, run action, returns CompletableFuture<Void>:
CompletableFuture<Void> log = base.thenRun(() -> System.out.println("Done!"));

// Async variants (run on different thread):
CompletableFuture<Integer> asyncLength = base.thenApplyAsync(String::length);
CompletableFuture<Integer> asyncLengthPool = base.thenApplyAsync(
    String::length, customExecutor);

// Chaining:
CompletableFuture.supplyAsync(() -> "  hello  ")
    .thenApply(String::trim)
    .thenApply(String::toUpperCase)
    .thenAccept(System.out::println)  // "HELLO"
    .thenRun(() -> System.out.println("All done!"));
```

---

### Q92. What is `thenCompose()` and when do you use it?

**A:** `thenCompose()` is used when the transformation itself returns a `CompletableFuture` (flatMap for futures).

```java
// thenApply — wraps result in another future (nested):
CompletableFuture<CompletableFuture<String>> nested = 
    CompletableFuture.supplyAsync(() -> "userId-42")
        .thenApply(userId -> fetchUserDetails(userId)); // returns CF<String>

// thenCompose — flattens the nested future:
CompletableFuture<String> flat = 
    CompletableFuture.supplyAsync(() -> "userId-42")
        .thenCompose(userId -> fetchUserDetails(userId)); // returns CF<String>

// Real example — async chain:
CompletableFuture<Order> order = 
    CompletableFuture.supplyAsync(() -> getUserId())         // CF<Integer>
        .thenCompose(id -> fetchUser(id))                    // CF<User>
        .thenCompose(user -> validateUser(user))             // CF<User>
        .thenCompose(user -> createOrder(user));             // CF<Order>

// vs thenApply — when mapper returns a plain value (not CF):
CompletableFuture<String> upper = 
    CompletableFuture.supplyAsync(() -> "hello")
        .thenApply(String::toUpperCase);  // String, not CF<String>
```

---

### Q93. How do you combine multiple CompletableFutures?

**A:**

```java
CompletableFuture<String> cf1 = CompletableFuture.supplyAsync(() -> "Hello");
CompletableFuture<String> cf2 = CompletableFuture.supplyAsync(() -> "World");

// thenCombine — combine two CFs when BOTH complete:
CompletableFuture<String> combined = cf1.thenCombine(cf2,
    (s1, s2) -> s1 + " " + s2);
System.out.println(combined.get()); // "Hello World"

// allOf — wait for ALL to complete (returns Void):
CompletableFuture<Void> all = CompletableFuture.allOf(cf1, cf2);
all.thenRun(() -> {
    // all futures done
    String r1 = cf1.join(); // safe — already complete
    String r2 = cf2.join();
    System.out.println(r1 + " " + r2);
});

// anyOf — complete when ANY one completes:
CompletableFuture<Object> any = CompletableFuture.anyOf(cf1, cf2);
Object firstResult = any.get(); // whichever finishes first

// Collect results from allOf:
List<CompletableFuture<String>> futures = List.of(cf1, cf2);
CompletableFuture<List<String>> allResults = CompletableFuture.allOf(
    futures.toArray(new CompletableFuture[0])
).thenApply(v -> futures.stream()
    .map(CompletableFuture::join)
    .collect(Collectors.toList()));
```

---

### Q94. How do you handle exceptions in CompletableFuture?

**A:**

```java
CompletableFuture<String> risky = CompletableFuture.supplyAsync(() -> {
    if (Math.random() > 0.5) throw new RuntimeException("Something went wrong!");
    return "success";
});

// exceptionally — provide fallback value when exception occurs:
CompletableFuture<String> safe = risky.exceptionally(
    ex -> "fallback: " + ex.getMessage()
);
System.out.println(safe.get()); // "success" or "fallback: Something went wrong!"

// handle — always called (success OR failure):
CompletableFuture<String> handled = risky.handle((result, ex) -> {
    if (ex != null) return "Error: " + ex.getMessage();
    return "OK: " + result;
});

// whenComplete — like handle but no transformation (returns same type):
CompletableFuture<String> logged = risky.whenComplete((result, ex) -> {
    if (ex != null) logger.error("Failed", ex);
    else logger.info("Success: " + result);
}); // still returns original CF<String>, not modified

// exceptionallyCompose (Java 12) — async fallback:
CompletableFuture<String> asyncFallback = risky.exceptionallyCompose(
    ex -> CompletableFuture.supplyAsync(() -> fetchFromCache())
);
```

---

### Q95. What is the difference between `get()` and `join()`?

**A:**

```java
CompletableFuture<String> cf = CompletableFuture.supplyAsync(() -> "result");

// get() — blocks, throws checked exceptions:
try {
    String result = cf.get();                 // throws InterruptedException, ExecutionException
    String withTimeout = cf.get(5, TimeUnit.SECONDS); // with timeout
} catch (InterruptedException | ExecutionException | TimeoutException e) {
    // must handle checked exceptions
}

// join() — blocks, throws unchecked exceptions:
String result = cf.join(); // throws CompletionException (unchecked)
// More convenient in lambda chains

// In streams (join() preferred):
List<CompletableFuture<String>> futures = ...;
List<String> results = futures.stream()
    .map(CompletableFuture::join)  // can't use get() here (checked exception)
    .collect(Collectors.toList());

// getNow() — returns immediately (value or default if not done):
String immediate = cf.getNow("not ready yet");

// isDone() / isCompletedExceptionally() / isCancelled():
cf.isDone();
cf.isCompletedExceptionally();
cf.isCancelled();
```

---

### Q96. How does `CompletableFuture` handle thread pools?

**A:**

```java
// Default: ForkJoinPool.commonPool() — shared, sized by CPU cores
CompletableFuture<String> usesCommon = CompletableFuture.supplyAsync(() -> "result");

// Custom executor — IO-bound tasks need more threads:
ExecutorService ioPool = Executors.newFixedThreadPool(50);
CompletableFuture<String> usesCustom = CompletableFuture.supplyAsync(
    () -> blockingIO(), ioPool);

// Async vs non-async methods and threading:
CompletableFuture<String> base = CompletableFuture.supplyAsync(() -> "hello");

// thenApply — runs on the SAME thread that completed the previous stage:
base.thenApply(String::toUpperCase); // may run on ForkJoinPool or completing thread

// thenApplyAsync — always runs on ForkJoinPool.commonPool():
base.thenApplyAsync(String::toUpperCase);

// thenApplyAsync with executor:
base.thenApplyAsync(String::toUpperCase, customExecutor);

// Best practices:
// - CPU-intensive: ForkJoinPool (default) — uses all cores
// - IO-intensive: custom fixed/cached thread pool — allows many waiting threads
// - Always shut down custom executors when done:
ioPool.shutdown();
```

---

### Q97. What is `CompletableFuture.delayedExecutor()` (Java 9)?

**A:**

```java
// delayedExecutor — creates an executor that delays task submission:
Executor delayed = CompletableFuture.delayedExecutor(3, TimeUnit.SECONDS);

CompletableFuture<String> delayedCF = CompletableFuture.supplyAsync(
    () -> "delayed result",
    delayed
);
// The supplier runs after 3 second delay

// With base executor:
Executor pool = Executors.newFixedThreadPool(5);
Executor delayedPool = CompletableFuture.delayedExecutor(1, TimeUnit.SECONDS, pool);

CompletableFuture<String> retried = CompletableFuture.supplyAsync(
    () -> tryOperation(),
    delayedPool
);

// Useful for retry logic with backoff:
CompletableFuture<String> withRetry = CompletableFuture.supplyAsync(() -> tryOp())
    .exceptionallyCompose(ex -> CompletableFuture.supplyAsync(
        () -> tryOp(),
        CompletableFuture.delayedExecutor(1, TimeUnit.SECONDS) // retry after 1s
    ));
```

---

### Q98. How do you implement a timeout with CompletableFuture?

**A:**

```java
// Java 8 approach — external timeout:
CompletableFuture<String> cf = CompletableFuture.supplyAsync(() -> slowOperation());
try {
    String result = cf.get(5, TimeUnit.SECONDS); // TimeoutException if too slow
} catch (TimeoutException e) {
    cf.cancel(true); // cancel the future
}

// Java 9+ — orTimeout():
CompletableFuture<String> withTimeout = 
    CompletableFuture.supplyAsync(() -> slowOperation())
        .orTimeout(5, TimeUnit.SECONDS); // throws TimeoutException if > 5s

try {
    System.out.println(withTimeout.join());
} catch (CompletionException e) {
    if (e.getCause() instanceof TimeoutException) {
        System.out.println("Timed out!");
    }
}

// completeOnTimeout() — provide fallback instead of exception (Java 9+):
CompletableFuture<String> withFallback = 
    CompletableFuture.supplyAsync(() -> slowOperation())
        .completeOnTimeout("fallback value", 5, TimeUnit.SECONDS);

System.out.println(withFallback.join()); // "fallback value" if timed out
```

---

### Q99. How do you implement parallel processing with CompletableFuture?

**A:**

```java
// Sequential processing (slow):
List<String> urls = List.of("url1", "url2", "url3", "url4", "url5");
List<String> results = new ArrayList<>();
for (String url : urls) {
    results.add(fetchContent(url)); // each blocks until complete
}

// Parallel with CompletableFuture:
ExecutorService pool = Executors.newFixedThreadPool(10);

List<CompletableFuture<String>> futures = urls.stream()
    .map(url -> CompletableFuture.supplyAsync(
        () -> fetchContent(url), pool))
    .collect(Collectors.toList());

// Wait for all and collect results:
List<String> parallelResults = CompletableFuture
    .allOf(futures.toArray(new CompletableFuture[0]))
    .thenApply(v -> futures.stream()
        .map(CompletableFuture::join)
        .collect(Collectors.toList()))
    .join();

// Process results as they complete (Java 9 approach):
futures.forEach(f -> f.thenAccept(result -> {
    System.out.println("Got result: " + result); // prints as each completes
}));

pool.shutdown();
```

---

### Q100. What are best practices for using CompletableFuture?

**A:**

```java
// 1. Always use custom executor for IO-bound work:
// BAD: uses limited ForkJoinPool for blocking IO
CompletableFuture.supplyAsync(() -> database.query(sql)); // may starve CPU tasks!
// GOOD: dedicated IO pool
ExecutorService ioPool = Executors.newCachedThreadPool();
CompletableFuture.supplyAsync(() -> database.query(sql), ioPool);

// 2. Handle exceptions explicitly:
// BAD: unhandled exception silently dropped
CompletableFuture.supplyAsync(() -> riskyOp());
// GOOD:
CompletableFuture.supplyAsync(() -> riskyOp())
    .exceptionally(ex -> { logger.error("Failed", ex); return null; });

// 3. Avoid blocking in async chain:
// BAD: blocks a thread
cf.thenApply(v -> { cf2.get(); return v; }); // blocks inside async!
// GOOD: compose futures
cf.thenCompose(v -> cf2.thenApply(v2 -> combine(v, v2)));

// 4. Use join() in streams, get() with timeout elsewhere:
List<String> results = futures.stream().map(CompletableFuture::join).toList();
String single = cf.get(30, TimeUnit.SECONDS); // always set timeout!

// 5. Cancel properly:
cf.cancel(true); // also sends interrupt to running thread

// 6. Prefer completeOnTimeout over orTimeout when fallback makes sense:
cf.completeOnTimeout(defaultValue, 5, TimeUnit.SECONDS);

// 7. Shut down custom executors:
Runtime.getRuntime().addShutdownHook(new Thread(ioPool::shutdown));

// 8. Use CompletableFuture.allOf() to fan-out and collect:
CompletableFuture.allOf(futures.toArray(new CompletableFuture[0]))
    .thenApply(v -> futures.stream().map(CompletableFuture::join).toList());
```

---

## Quick Reference Summary

### Stream Operation Categories

```
Source → [Intermediate ops: lazy] → Terminal op: eager
         filter, map, flatMap,          collect, reduce,
         sorted, distinct, limit,       forEach, count,
         skip, peek, mapToInt...        findFirst, anyMatch...
```

### Functional Interface Decision Tree

```
Need to:          Use:
T → R             Function<T,R>
T → boolean       Predicate<T>
T → void          Consumer<T>
() → T            Supplier<T>
T → T             UnaryOperator<T>
T, T → T          BinaryOperator<T>
T, U → R          BiFunction<T,U,R>
int → R           IntFunction<R>
T → int           ToIntFunction<T>
int → int         IntUnaryOperator
```

### CompletableFuture Method Summary

```
Create:       supplyAsync, runAsync, completedFuture
Transform:    thenApply, thenCompose (flatMap), thenCombine
Side effects: thenAccept, thenRun, whenComplete
Error:        exceptionally, handle, exceptionallyCompose
Combine:      allOf, anyOf
Block:        get (checked), join (unchecked), getNow
Timeout:      orTimeout, completeOnTimeout (Java 9+)
```

### java.time Key Classes

```
LocalDate      — date only (no time, no zone)
LocalTime      — time only (no date, no zone)  
LocalDateTime  — date + time (no zone)
ZonedDateTime  — date + time + zone
Instant        — machine timestamp (UTC epoch)
Duration       — time-based amount (seconds/nanos)
Period         — date-based amount (years/months/days)
ZoneId         — timezone identifier
DateTimeFormatter — format/parse
```

---

*Total: 100 Q&A | Java 8 Features — Lambdas to CompletableFuture*
