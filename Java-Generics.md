# Java Generics — 100 Interview Q&A

> **Covers:** Type Parameters · Bounded Types · Wildcards (PECS) · Type Erasure · Generic Methods · Restrictions · Advanced Patterns

---

## Table of Contents
| # | Section | Questions |
|---|---------|-----------|
| 1 | [Generics Basics](#1-generics-basics) | 1–15 |
| 2 | [Type Parameters & Generic Classes](#2-type-parameters--generic-classes) | 16–25 |
| 3 | [Bounded Type Parameters](#3-bounded-type-parameters) | 26–35 |
| 4 | [Wildcards & PECS](#4-wildcards--pecs) | 36–50 |
| 5 | [Type Erasure](#5-type-erasure) | 51–62 |
| 6 | [Generic Methods](#6-generic-methods) | 63–72 |
| 7 | [Restrictions on Generics](#7-restrictions-on-generics) | 73–82 |
| 8 | [Advanced Patterns](#8-advanced-patterns) | 83–100 |

---

## 1. Generics Basics

### Q1. What are Java Generics and why were they introduced?

**A:** Java Generics (introduced in Java 5) allow you to write **type-safe, reusable** code by parameterising classes, interfaces, and methods with types.

**Problems before generics:**
```java
// Pre-generics: raw types — no compile-time safety
List list = new ArrayList();
list.add("hello");
list.add(42);          // compiles fine!
String s = (String) list.get(1); // ClassCastException at runtime!
```

**With generics:**
```java
List<String> list = new ArrayList<>();
list.add("hello");
// list.add(42);       // compile-time error ✓
String s = list.get(0); // no cast needed ✓
```

**Benefits:**
| Benefit | Description |
|---------|-------------|
| Type safety | Errors caught at compile time |
| Elimination of casts | Cleaner, safer code |
| Reusability | Write once, use with any type |
| Better APIs | Self-documenting method signatures |

---

### Q2. What is a raw type and why is it dangerous?

**A:** A **raw type** is a generic class or interface used without a type argument.

```java
List raw = new ArrayList();  // raw type
List<String> typed = new ArrayList<>();  // parameterized type

raw.add("hello");
raw.add(100);  // no error!

// Mixing raw and generic
List<String> strings = new ArrayList<>();
List rawRef = strings;      // unchecked warning
rawRef.add(42);             // heap pollution!
String s = strings.get(0);  // ClassCastException at runtime
```

**Why dangerous:**
- Bypasses compile-time type checking
- Can cause **heap pollution** (variable of parameterized type refers to object of wrong type)
- Produces `ClassCastException` at runtime
- Generates unchecked warnings

---

### Q3. What is the difference between `List<Object>` and `List<?>`?

**A:**

| Feature | `List<Object>` | `List<?>` |
|---------|---------------|-----------|
| Can add any object | ✅ Yes | ❌ No (except null) |
| Is supertype of `List<String>` | ❌ No | ✅ Yes |
| Reading elements | Returns `Object` | Returns `Object` |
| Use case | Store mixed types | Read-only access to unknown type list |

```java
List<String> strings = new ArrayList<>();
// List<Object> objs = strings;  // compile error!
List<?> wildcard = strings;       // OK

// List<Object> — you can add:
List<Object> objs = new ArrayList<>();
objs.add("hello");
objs.add(42);

// List<?> — you cannot add (except null):
wildcard.add(null);
// wildcard.add("hello");  // compile error!
```

---

### Q4. What is the difference between `List<String>` and `List<? extends String>`?

**A:**

```java
List<String> list1 = new ArrayList<>();
List<? extends String> list2 = new ArrayList<>();

// list1: only accepts List<String>
// list2: accepts List<String> or any subtype (but String is final,
//         so effectively same in this case)

// Generic principle:
List<? extends Number> numbers;
numbers = new ArrayList<Integer>(); // OK
numbers = new ArrayList<Double>();  // OK

// Cannot add to extends-bounded wildcard:
// numbers.add(1);  // compile error
```

Key difference: `List<String>` is **invariant** — only accepts exactly `List<String>`. `List<? extends String>` is covariant — accepts `List<String>` or subtypes.

---

### Q5. What does "generics are invariant" mean?

**A:** Invariance means `List<SubType>` is **not** a subtype of `List<SuperType>`, even if `SubType extends SuperType`.

```java
Integer[] ints = new Integer[3];
Number[] nums = ints;    // Arrays are COVARIANT — allowed
nums[0] = 3.14;          // ArrayStoreException at runtime!

List<Integer> intList = new ArrayList<>();
// List<Number> numList = intList;  // COMPILE ERROR — Generics are invariant
```

**Why invariant?** To prevent heap pollution. If `List<Integer>` were assignable to `List<Number>`, you could add a `Double` through the `Number` reference, breaking type safety.

**The fix:** Use wildcards when you need flexibility:
```java
List<? extends Number> numList = intList; // OK — but read-only
```

---

### Q6. How do generics improve code reusability?

**A:** Generics let you write a single implementation that works for multiple types:

```java
// Without generics — need separate methods or casts
public int findIndex(String[] arr, String target) { ... }
public int findIndex(int[] arr, int target) { ... }

// With generics — one method for all reference types
public <T> int findIndex(T[] arr, T target) {
    for (int i = 0; i < arr.length; i++) {
        if (arr[i].equals(target)) return i;
    }
    return -1;
}

// Usage:
int idx1 = findIndex(new String[]{"a","b","c"}, "b");   // 1
int idx2 = findIndex(new Integer[]{1,2,3}, 2);           // 1
```

---

### Q7. Can you use primitive types as type arguments?

**A:** **No.** Generics only work with **reference types** (objects).

```java
List<int> list = new ArrayList<>();      // compile error!
List<Integer> list = new ArrayList<>();  // OK — use wrapper class

// Autoboxing/unboxing bridges the gap:
List<Integer> nums = new ArrayList<>();
nums.add(42);        // autoboxing: int → Integer
int n = nums.get(0); // unboxing:   Integer → int
```

**Performance implication:** Autoboxing creates wrapper objects, increasing memory usage. For performance-critical code with primitives, consider specialized libraries (Eclipse Collections, Trove, or arrays).

---

### Q8. What is the diamond operator `<>` and when was it introduced?

**A:** The diamond operator `<>` (introduced in **Java 7**) allows the compiler to **infer type arguments** from context, reducing verbosity.

```java
// Java 6 and earlier — verbose:
Map<String, List<Integer>> map = new HashMap<String, List<Integer>>();

// Java 7+ — diamond operator:
Map<String, List<Integer>> map = new HashMap<>();  // compiler infers type

// Java 9+ — diamond with anonymous classes:
Comparator<String> cmp = new Comparator<>() {  // Java 9+
    public int compare(String a, String b) { return a.compareTo(b); }
};
```

---

### Q9. What is type inference in generics?

**A:** Type inference is the compiler's ability to determine type arguments automatically.

```java
// Method type inference:
public static <T> List<T> emptyList() { return new ArrayList<>(); }

List<String> strings = emptyList();  // T inferred as String
List<Integer> ints = emptyList();    // T inferred as Integer

// Target-type inference (Java 8+):
List<String> list = Collections.emptyList(); // inferred from target

// Multi-step inference:
public <T> T identity(T t) { return t; }
String s = identity("hello");   // T = String
Integer i = identity(42);       // T = Integer
```

---

### Q10. What are the naming conventions for type parameters?

**A:**

| Letter | Convention | Example |
|--------|-----------|---------|
| `T` | Type | `class Box<T>` |
| `E` | Element | `class List<E>` |
| `K` | Key | `class Map<K, V>` |
| `V` | Value | `class Map<K, V>` |
| `N` | Number | `<N extends Number>` |
| `R` | Return type | `Function<T, R>` |
| `S`, `U`, `V` | 2nd, 3rd, 4th types | `<T, S, U>` |

```java
public class Pair<F, S> {  // First, Second
    private F first;
    private S second;
}

public <K, V> Map<V, K> invertMap(Map<K, V> original) { ... }
```

---

### Q11. What is the difference between generic classes and generic interfaces?

**A:**

```java
// Generic interface
public interface Repository<T, ID> {
    T findById(ID id);
    List<T> findAll();
    void save(T entity);
}

// Generic class implementing generic interface
public class UserRepository implements Repository<User, Long> {
    public User findById(Long id) { ... }
    public List<User> findAll() { ... }
    public void save(User user) { ... }
}

// Generic class still generic after implementing
public class GenericRepository<T> implements Repository<T, Long> {
    public T findById(Long id) { ... }
    // T is still a parameter
}

// Interface extending generic interface
public interface AuditableRepository<T> extends Repository<T, Long> {
    List<T> findByCreatedAfter(Date date);
}
```

---

### Q12. Can a class extend multiple generic interfaces?

**A:** Yes, but a class cannot implement the same generic interface with **different type arguments**.

```java
// OK — different interfaces
class MyClass<T> implements Comparable<T>, Serializable { ... }

// OK — specific instantiations
class StringProcessor implements Comparable<String>, Cloneable { }

// ERROR — same raw interface with different types
// class Broken implements Comparable<String>, Comparable<Integer> { }
// compile error: cannot inherit with different arguments
```

---

### Q13. What is a generic method vs a method in a generic class?

**A:**

```java
// Generic class — T is class-level parameter
public class Container<T> {
    private T value;
    
    // Uses class's T
    public T get() { return value; }
    
    // Generic method — introduces its OWN R parameter
    public <R> R transform(Function<T, R> fn) {
        return fn.apply(value);
    }
}

// Non-generic class with generic method
public class Utils {
    // <T> is method-level
    public static <T> T getFirst(List<T> list) {
        return list.isEmpty() ? null : list.get(0);
    }
}
```

---

### Q14. How does the compiler handle generics at the source level vs bytecode level?

**A:**

```
Source code:          List<String> list = new ArrayList<>()
After compilation:    List list = new ArrayList() + type casts
                     (type info is erased at bytecode level)
```

The compiler:
1. Performs **type checking** using generic type info
2. Inserts **casts** where needed
3. **Erases** generic type info from bytecode
4. Issues **bridge methods** for generic method override compatibility

---

### Q15. What is heap pollution?

**A:** Heap pollution occurs when a variable of a parameterized type refers to an object that is not of that type.

```java
@SafeVarargs
static <T> List<T> asList(T... elements) {
    return new ArrayList<>(Arrays.asList(elements));
}

// Heap pollution example:
List<String>[] stringLists = new List[2];     // unchecked warning
Object[] objects = stringLists;               // arrays are covariant
objects[0] = List.of(42);                     // heap pollution!
String s = stringLists[0].get(0);            // ClassCastException!
```

**Prevention:**
- Avoid arrays of parameterized types
- Use `@SafeVarargs` only when the method doesn't expose the varargs array
- Heed unchecked warnings

---

## 2. Type Parameters & Generic Classes

### Q16. How do you define a generic class with multiple type parameters?

**A:**

```java
public class Triple<A, B, C> {
    private final A first;
    private final B second;
    private final C third;
    
    public Triple(A first, B second, C third) {
        this.first = first;
        this.second = second;
        this.third = third;
    }
    
    public A getFirst() { return first; }
    public B getSecond() { return second; }
    public C getThird() { return third; }
    
    @Override
    public String toString() {
        return "(" + first + ", " + second + ", " + third + ")";
    }
}

// Usage:
Triple<String, Integer, Boolean> t = new Triple<>("hello", 42, true);
```

---

### Q17. Can type parameters have default values?

**A:** **No**, Java generics do not support default type parameters (unlike C++ templates). You must always specify type arguments explicitly or rely on type inference.

```java
// C++ (for comparison): template<typename T = int> class Box { };
// Java: NO equivalent — you must specify the type

// Workaround: use raw type (not recommended) or specific subclass
class StringBox extends Box<String> { }  // "default" to String

// Or factory method:
public static Box<String> stringBox() { return new Box<>(); }
```

---

### Q18. Can static fields be of generic type?

**A:** **No.** Static fields cannot use the class's type parameter because they are shared across all instances.

```java
public class Box<T> {
    private T value;           // OK — instance field
    // private static T shared; // COMPILE ERROR!
    
    // But static methods CAN have their own type parameters:
    public static <U> Box<U> of(U value) {
        Box<U> box = new Box<>();
        box.value = value;
        return box;
    }
}
```

**Reason:** `Box<String>` and `Box<Integer>` are the same class at runtime (type erasure). A static `T` field would be shared, but `T` is different for each parameterization — a contradiction.

---

### Q19. How do you create a generic class that extends another generic class?

**A:**

```java
// Generic parent
public class Container<T> {
    protected T value;
    public T get() { return value; }
}

// Child still generic — preserves T
public class LoggedContainer<T> extends Container<T> {
    @Override
    public T get() {
        System.out.println("Getting: " + value);
        return super.get();
    }
}

// Child specializes parent
public class StringContainer extends Container<String> {
    public String getUpperCase() { return value.toUpperCase(); }
}

// Child adds more type params
public class Pair<A, B> extends Container<A> {
    private B second;
}
```

---

### Q20. Can you instantiate a generic type parameter directly?

**A:** **No** — because of type erasure, the JVM doesn't know the actual type at runtime.

```java
public class Box<T> {
    // private T value = new T();  // COMPILE ERROR!
    
    // Workarounds:
    
    // 1. Pass a Class<T> token
    private T value;
    public Box(Class<T> clazz) throws Exception {
        this.value = clazz.getDeclaredConstructor().newInstance();
    }
    
    // 2. Use a Supplier<T>
    private Supplier<T> supplier;
    public Box(Supplier<T> supplier) {
        this.value = supplier.get();
    }
}

// Usage:
Box<String> b1 = new Box<>(String.class);
Box<String> b2 = new Box<>(String::new);
```

---

### Q21. Can you create an array of a generic type?

**A:** **No** — arrays require runtime type information, which generics erase.

```java
// ILLEGAL:
// T[] array = new T[10];          // compile error
// List<String>[] arr = new List<String>[10]; // compile error

// LEGAL workarounds:
@SuppressWarnings("unchecked")
T[] array = (T[]) new Object[10];  // unchecked cast — use carefully

// Better: use List<T> instead of T[]
List<T> list = new ArrayList<>();

// Or pass Class<T> and use Array.newInstance:
T[] arr = (T[]) Array.newInstance(clazz, 10);
```

---

### Q22. What is a recursive generic type (self-referential generics)?

**A:**

```java
// Classic: Comparable<T> where T is the implementing class
public class Temperature implements Comparable<Temperature> {
    private double value;
    public int compareTo(Temperature other) {
        return Double.compare(this.value, other.value);
    }
}

// Builder pattern with recursive generics:
public abstract class Builder<T, B extends Builder<T, B>> {
    @SuppressWarnings("unchecked")
    public B withName(String name) {
        this.name = name;
        return (B) this;  // returns subtype — enables fluent chaining
    }
    public abstract T build();
}

public class PersonBuilder extends Builder<Person, PersonBuilder> {
    public PersonBuilder withAge(int age) { this.age = age; return this; }
    public Person build() { return new Person(name, age); }
}

Person p = new PersonBuilder()
    .withName("Alice")
    .withAge(30)
    .build();
```

---

### Q23. What is a generic singleton pattern?

**A:**

```java
// The standard Singleton:
public class Singleton {
    private static Singleton INSTANCE = new Singleton();
    public static Singleton getInstance() { return INSTANCE; }
}

// Generic function singleton (used in Java Collections):
public class Collections {
    @SuppressWarnings("unchecked")
    public static final <T> Comparator<T> reverseOrder() {
        return (Comparator<T>) ReverseComparator.REVERSE_ORDER;
    }
}

// Custom generic singleton:
public class EmptyList<T> extends AbstractList<T> {
    @SuppressWarnings("unchecked")
    public static <T> List<T> emptyList() {
        return (List<T>) EMPTY_LIST;  // safe because list is immutable
    }
    private static final EmptyList<?> EMPTY_LIST = new EmptyList<>();
    public T get(int index) { throw new IndexOutOfBoundsException(); }
    public int size() { return 0; }
}
```

---

### Q24. How do you implement a generic stack?

**A:**

```java
public class Stack<E> {
    private Object[] elements;
    private int size = 0;
    private static final int DEFAULT_CAPACITY = 16;
    
    @SuppressWarnings("unchecked")
    public Stack() {
        elements = new Object[DEFAULT_CAPACITY];
    }
    
    public void push(E element) {
        ensureCapacity();
        elements[size++] = element;
    }
    
    @SuppressWarnings("unchecked")
    public E pop() {
        if (size == 0) throw new EmptyStackException();
        E element = (E) elements[--size];
        elements[size] = null;  // prevent memory leak
        return element;
    }
    
    @SuppressWarnings("unchecked")
    public E peek() {
        if (size == 0) throw new EmptyStackException();
        return (E) elements[size - 1];
    }
    
    public boolean isEmpty() { return size == 0; }
    public int size() { return size; }
    
    private void ensureCapacity() {
        if (size == elements.length)
            elements = Arrays.copyOf(elements, 2 * size + 1);
    }
}
```

---

### Q25. Can you explain the concept of generic type tokens?

**A:** A **type token** is a `Class<T>` object used to carry runtime type information that generics erase.

```java
// Basic type token
Class<String> stringToken = String.class;
Class<Integer> intToken = Integer.class;

// Typesafe heterogeneous container (Joshua Bloch's pattern):
public class TypesafeContainer {
    private Map<Class<?>, Object> map = new HashMap<>();
    
    public <T> void put(Class<T> type, T instance) {
        map.put(Objects.requireNonNull(type), type.cast(instance));
    }
    
    public <T> T get(Class<T> type) {
        return type.cast(map.get(type));
    }
}

TypesafeContainer c = new TypesafeContainer();
c.put(String.class, "hello");
c.put(Integer.class, 42);

String s = c.get(String.class);   // "hello"
Integer i = c.get(Integer.class); // 42
// No ClassCastException possible!
```

---

## 3. Bounded Type Parameters

### Q26. What are bounded type parameters?

**A:** Bounded type parameters **restrict** what types can be used as type arguments.

```java
// Upper bound — T must be Number or subclass
public <T extends Number> double sum(List<T> list) {
    return list.stream().mapToDouble(Number::doubleValue).sum();
}

sum(List.of(1, 2, 3));       // Integer — OK
sum(List.of(1.5, 2.5));     // Double — OK
// sum(List.of("a", "b")); // compile error — String not a Number

// Bound gives access to Number's methods:
public <T extends Number> void print(T num) {
    System.out.println(num.intValue());  // can call Number methods
}
```

---

### Q27. What is the syntax for multiple bounds?

**A:** Use `&` to specify multiple bounds. **At most one class bound** (must come first), any number of interface bounds.

```java
// T must extend Comparable AND implement Serializable
public <T extends Comparable<T> & Serializable> T findMax(List<T> list) {
    return list.stream().max(Comparator.naturalOrder()).orElseThrow();
}

// Multiple interface bounds:
public <T extends Runnable & Serializable & Cloneable> void process(T t) {
    t.run();
}

// Class bound must be first:
// public <T extends Serializable & ArrayList> // ERROR — class after interface
public <T extends ArrayList & Serializable> void foo(T t) { } // OK

// Practical example:
public <T extends Number & Comparable<T>> T clamp(T value, T min, T max) {
    if (value.compareTo(min) < 0) return min;
    if (value.compareTo(max) > 0) return max;
    return value;
}
```

---

### Q28. What is the difference between upper bound and lower bound?

**A:**

| | Upper Bound `<T extends X>` | Lower Bound `<? super X>` |
|---|---|---|
| Syntax | `extends` keyword | `super` keyword |
| Meaning | T is X or subtype of X | T is X or supertype of X |
| Reading | Returns T (known as X) | Returns Object |
| Writing | Cannot add (wildcard only) | Can add X or subtypes |
| Use case | Producing/reading values | Consuming/writing values |

```java
// Upper bound — reading
public double sum(List<? extends Number> list) {
    double total = 0;
    for (Number n : list) total += n.doubleValue(); // reads as Number
    return total;
}

// Lower bound — writing
public void addNumbers(List<? super Integer> list) {
    list.add(1);  // can add Integer
    list.add(2);
}

List<Number> nums = new ArrayList<>();
addNumbers(nums);   // OK — Number is supertype of Integer
```

---

### Q29. Can you use lower bounds with type parameters (not wildcards)?

**A:** **No.** Lower bounds (`super`) are **only** valid with wildcards, **not** with type parameters.

```java
// VALID:
public void copy(List<? super Integer> dest, List<? extends Integer> src) {
    dest.addAll(src);
}

// INVALID — lower bound on type parameter:
// public <T super Integer> void foo(List<T> list) { } // compile error!

// The only way to get lower-bound-like behavior with type parameters
// is to specify it as a wildcard in the parameter:
public <T> void addToList(List<? super T> list, T item) {
    list.add(item);  // works because ? super T accepts T
}
```

---

### Q30. What is a recursive bound and give a real-world example?

**A:** A recursive bound is when a type parameter references itself in its own bound.

```java
// Classic: Comparable
public <T extends Comparable<T>> T max(T a, T b) {
    return a.compareTo(b) >= 0 ? a : b;
}

// Real-world: Enum uses recursive bound internally:
// public abstract class Enum<E extends Enum<E>> implements Comparable<E>

// Builder pattern:
public abstract class AbstractBuilder<T, B extends AbstractBuilder<T, B>> {
    protected String name;
    
    @SuppressWarnings("unchecked")
    public B name(String name) { this.name = name; return (B) this; }
    public abstract T build();
}

public class CarBuilder extends AbstractBuilder<Car, CarBuilder> {
    private int doors;
    public CarBuilder doors(int n) { this.doors = n; return this; }
    public Car build() { return new Car(name, doors); }
}

Car car = new CarBuilder().name("Tesla").doors(4).build();
```

---

### Q31. How does bounded type parameter affect method accessibility?

**A:** The bound determines which methods are accessible through the type parameter.

```java
// No bound — only Object methods
public <T> void printLength(T obj) {
    // obj.length(); // ERROR — not on Object
    System.out.println(obj.toString()); // OK — Object method
}

// Upper bounded — bound's methods accessible
public <T extends CharSequence> void printLength(T cs) {
    System.out.println(cs.length()); // OK — CharSequence method
    cs.charAt(0);                    // OK
}

// Multiple bounds — all bound methods accessible
public <T extends Number & Comparable<T>> void process(T n) {
    n.intValue();    // Number method
    n.compareTo(n);  // Comparable method
}
```

---

### Q32. Can a generic class have bounded type parameters?

**A:** Yes, bounds are valid on both class-level and method-level type parameters.

```java
// Bounded class type parameter
public class SortedList<T extends Comparable<T>> {
    private List<T> items = new ArrayList<>();
    
    public void add(T item) {
        items.add(item);
        Collections.sort(items);  // works because T is Comparable
    }
    
    public T getMin() { return items.isEmpty() ? null : items.get(0); }
    public T getMax() { return items.isEmpty() ? null : items.get(items.size()-1); }
}

SortedList<Integer> ints = new SortedList<>();
ints.add(3); ints.add(1); ints.add(2);
System.out.println(ints.getMin()); // 1
// SortedList<Object> objs = new SortedList<>(); // ERROR — Object not Comparable
```

---

### Q33. What is the erasure of a bounded type parameter?

**A:** The erased type of a bounded parameter is its **leftmost bound**.

```java
// <T extends Number>         → erases to Number
// <T extends Comparable<T>>  → erases to Comparable
// <T extends Number & Cloneable> → erases to Number (leftmost)
// <T> (unbounded)            → erases to Object

// Effect on bytecode:
public <T extends Number> T process(T n) { return n; }
// Erases to:
public Number process(Number n) { return n; }
// Plus cast at call site when T is more specific
```

---

### Q34. How do wildcards differ from bounded type parameters?

**A:**

```java
// Bounded type parameter — can use T multiple times, relate types
public <T extends Number> void copy(List<T> src, List<T> dest) {
    dest.addAll(src); // src and dest must be same type
}

// Wildcard — flexible but can't relate types
public void print(List<? extends Number> list) {
    list.forEach(System.out::println);
}

// Key difference — with type parameter you can return T:
public <T extends Comparable<T>> T max(List<T> list) { ... }
// With wildcard you cannot:
// public ? max(List<? extends Comparable<?>> list) // invalid

// Rule of thumb:
// - Use type parameter when types must be related across parameters/return
// - Use wildcard for maximum flexibility when type doesn't need to be named
```

---

### Q35. What is an intersection type and how is it used with generics?

**A:** An intersection type (`T extends A & B`) means T must satisfy **all** specified bounds.

```java
// Intersection type in generic method
public <T extends Serializable & Comparable<T>> void store(T value) {
    // can serialize it
    // can compare it
}

// Cast to intersection type (Java 8+):
Serializable & Comparable<?> x = (Serializable & Comparable<?>) someObject;

// In lambdas (Java 8+):
Runnable r = (Runnable & Serializable) () -> System.out.println("hi");

// Practical use:
public <T extends AutoCloseable & Flushable> void flushAndClose(T resource) 
        throws Exception {
    resource.flush();
    resource.close();
}
```

---

## 4. Wildcards & PECS

### Q36. What is a wildcard in generics?

**A:** A **wildcard** (`?`) represents an **unknown type** in generic code. It's used to allow flexibility when the exact type is not known or doesn't need to be constrained.

```java
// Unbounded wildcard
public void printList(List<?> list) {
    for (Object element : list) {
        System.out.println(element);
    }
}

printList(List.of(1, 2, 3));       // works
printList(List.of("a", "b", "c")); // works
printList(List.of(1.5, true, 'x')); // works
```

Three forms:
1. `List<?>` — unbounded
2. `List<? extends T>` — upper bounded
3. `List<? super T>` — lower bounded

---

### Q37. Explain the PECS principle.

**A:** **PECS = Producer Extends, Consumer Super**

> If a parameterized type produces T values → use `? extends T`
> If a parameterized type consumes T values → use `? super T`

```java
// Producer: produces T → use extends (you READ from it)
public <T> void copyFrom(List<? extends T> producer, List<T> dest) {
    dest.addAll(producer);  // reads from producer
}

// Consumer: consumes T → use super (you WRITE to it)
public <T> void copyTo(List<T> src, List<? super T> consumer) {
    consumer.addAll(src);  // writes to consumer
}

// Classic Collections.copy():
public static <T> void copy(List<? super T> dest, List<? extends T> src) {
    for (T t : src) dest.add(t);  // src produces, dest consumes
}

// Usage:
List<Integer> ints = List.of(1, 2, 3);
List<Number> nums = new ArrayList<>();
Collections.copy(nums, ints);  // works! Integer extends Number
```

---

### Q38. What can and cannot be done with an unbounded wildcard `List<?>`?

**A:**

```java
List<?> list = new ArrayList<String>();
list = new ArrayList<Integer>();    // reassignment OK

// CANNOT add (except null):
// list.add("hello");  // compile error
// list.add(42);       // compile error
list.add(null);         // OK

// CAN read as Object:
Object obj = list.get(0);  // returns Object

// CAN call non-type methods:
int size = list.size();
boolean empty = list.isEmpty();
list.clear();

// CAN pass to methods expecting List<?>:
void print(List<?> l) { l.forEach(System.out::println); }
print(list);  // OK
```

---

### Q39. Why can't you add to a `List<? extends Number>`?

**A:** The compiler cannot guarantee type safety because it doesn't know the **exact** type.

```java
List<? extends Number> list = new ArrayList<Integer>();

// What if we could add:
// list.add(3.14);  // Is it List<Integer>? 3.14 doesn't fit!
// list.add(1);     // Is it List<Double>? 1 might not fit!
// The compiler doesn't know, so it forbids ALL additions.

// You CAN read:
Number n = list.get(0);     // safe — whatever it is, it IS a Number
// int i = list.get(0);     // still need cast to int

// Only null is allowed (type-safe because null fits any type):
list.add(null);  // OK
```

---

### Q40. Why can't you read a specific type from `List<? super Number>`?

**A:** You don't know how far up the hierarchy the actual type is.

```java
List<? super Number> list = new ArrayList<Object>();

// Can add Number or subtype (safe — they all fit):
list.add(1);       // Integer extends Number
list.add(3.14);    // Double extends Number

// Can't read as Number:
// Number n = list.get(0); // compile error!
// List might be List<Object> — get(0) returns Object, not Number

// Can only read as Object:
Object obj = list.get(0);  // OK
```

---

### Q41. Give a real-world example of PECS in action.

**A:**

```java
// Scenario: copying elements from source to destination,
// allowing flexibility in both directions

public class DataTransfer {
    
    // Source produces Integer → extends
    // Destination consumes Integer → super
    public static void transfer(
            List<? extends Integer> source,   // producer
            List<? super Integer> destination) { // consumer
        for (Integer item : source) {
            destination.add(item);
        }
    }
}

// Flexibility:
List<Integer> ints = List.of(1, 2, 3);
List<Number> nums = new ArrayList<>();
List<Object> objs = new ArrayList<>();

DataTransfer.transfer(ints, nums);  // ✓ Number is supertype of Integer
DataTransfer.transfer(ints, objs);  // ✓ Object is supertype of Integer

// Compare without PECS:
public static void badTransfer(List<Integer> src, List<Integer> dst) { ... }
// badTransfer(ints, nums);  // ✗ List<Number> is not List<Integer>
```

---

### Q42. What is the "Get and Put" principle?

**A:** The **Get and Put** principle is another name for PECS:

- **Get (use extends):** If you only GET values out of a collection, use `? extends T`
- **Put (use super):** If you only PUT values into a collection, use `? super T`
- **Both:** Use the exact type `T` (no wildcard)

```java
// GET only — use extends:
public double sumList(List<? extends Number> list) {
    return list.stream().mapToDouble(Number::doubleValue).sum();
    // Reading/getting from list
}

// PUT only — use super:
public void fillList(List<? super Integer> list, int count) {
    for (int i = 0; i < count; i++) list.add(i);
    // Writing/putting into list
}

// GET and PUT — use exact type:
public void swap(List<Integer> list, int i, int j) {
    Integer temp = list.get(i);  // GET
    list.set(i, list.get(j));    // GET and PUT
    list.set(j, temp);           // PUT
}
```

---

### Q43. What is a wildcard capture and how does it work?

**A:** Wildcard capture allows a method to work with `?` by having the compiler infer the actual type via a helper method.

```java
// Cannot modify list in place:
public void reverse(List<?> list) {
    // list.set(0, list.get(1)); // ERROR — can't set on List<?>
}

// Solution: wildcard capture with helper:
public void reverse(List<?> list) {
    reverseHelper(list);  // calls helper with capture
}

private <T> void reverseHelper(List<T> list) {
    // now T is captured — can read and write
    for (int i = 0, j = list.size()-1; i < j; i++, j--) {
        T temp = list.get(i);
        list.set(i, list.get(j));
        list.set(j, temp);
    }
}

// Java compiler infers T = captured type from ?
reverse(List.of(1, 2, 3));  // works!
```

---

### Q44. What is the difference between `<?>`, `<? extends Object>`, and `<Object>`?

**A:**

| Type | Accepts | Can Add | Reads As |
|------|---------|---------|----------|
| `List<?>` | Any parameterization | null only | Object |
| `List<? extends Object>` | Any parameterization | null only | Object |
| `List<Object>` | Only `List<Object>` | Any Object | Object |

```java
List<String> strings = new ArrayList<>();

List<?> a = strings;              // OK
List<? extends Object> b = strings; // OK
// List<Object> c = strings;     // compile error!

// <?> and <? extends Object> are effectively identical
// Both accept List<String>, List<Integer>, etc.
// Neither allows adding elements
```

---

### Q45. Can you use wildcards in generic class definitions?

**A:** **No** — wildcards are for **use sites** (method parameters, variable declarations), **not** for class or method type parameter definitions.

```java
// INVALID class definitions:
// class Box<?> { }              // error
// class Box<? extends Number> { } // error

// VALID use sites:
class Processor {
    void process(List<?> items) { }              // OK
    void processNumbers(List<? extends Number> nums) { } // OK
    
    List<?> getItems() { return new ArrayList<>(); } // OK as return type
}

// Type parameters use bounds with 'extends', not wildcards:
class NumberBox<T extends Number> { }  // OK
```

---

### Q46. What are nested wildcards?

**A:** Nested wildcards involve wildcards within parameterized types that are themselves wildcard-bounded.

```java
// Nested wildcard example:
List<List<?>> listOfLists = new ArrayList<>();
listOfLists.add(List.of(1, 2, 3));       // List<Integer> — OK
listOfLists.add(List.of("a", "b"));      // List<String> — OK

// vs:
List<List<String>> strictList = new ArrayList<>();
// strictList.add(List.of(1, 2));  // compile error

// More complex nesting:
Map<String, List<? extends Number>> map = new HashMap<>();
map.put("ints", List.of(1, 2, 3));
map.put("doubles", List.of(1.5, 2.5));

// Working with nested wildcards:
for (List<? extends Number> nums : map.values()) {
    Number first = nums.get(0); // OK
}
```

---

### Q47. What does "use-site variance" mean in Java?

**A:** Java uses **use-site variance** — you specify variance (covariance/contravariance) at the **use site** (call site) with wildcards, not at the class definition site.

```java
// Use-site variance (Java approach):
class Box<T> { T value; }

// At use site, specify variance:
Box<? extends Number> covariantBox = new Box<Integer>(); // covariant
Box<? super Integer> contravariantBox = new Box<Number>(); // contravariant

// Compare to declaration-site variance (Kotlin/Scala):
// class Box<out T>  // covariant everywhere
// class Box<in T>   // contravariant everywhere
```

Java chose use-site because:
- More flexible (same class can be used with different variances)
- But more verbose at use sites

---

### Q48. What is a bounded wildcard in an interface?

**A:**

```java
// Interface using bounded wildcards:
public interface Transformer {
    // Takes a producer, consumes it, returns result
    <R> R transform(List<? extends R> items, Function<List<? extends R>, R> fn);
}

// Practical: a sorter interface
public interface Sorter {
    <T extends Comparable<? super T>> void sort(List<T> list);
}

// Using Comparator with wildcards (from Java API):
// Collections.sort(List<T>, Comparator<? super T>)
// The Comparator can be for T or any supertype of T
List<Integer> nums = Arrays.asList(3, 1, 2);
Collections.sort(nums, (Comparator<? super Integer>) Comparator.naturalOrder());
```

---

### Q49. Explain `Comparator<? super T>` in Collections.sort.

**A:**

```java
// Signature:
public static <T> void sort(List<T> list, Comparator<? super T> c)

// Why ? super T?
// A Comparator<Number> can compare Integers (because Integer IS-A Number)
// So if T = Integer, Comparator<Number> and Comparator<Object> also work

List<Integer> ints = Arrays.asList(3, 1, 2);

Comparator<Integer> intComp = Integer::compareTo;
Comparator<Number> numComp = (a, b) -> Double.compare(a.doubleValue(), b.doubleValue());
Comparator<Object> objComp = (a, b) -> a.toString().compareTo(b.toString());

Collections.sort(ints, intComp);  // T=Integer, Comparator<Integer> ✓
Collections.sort(ints, numComp);  // T=Integer, Comparator<Number>  ✓ (super)
Collections.sort(ints, objComp);  // T=Integer, Comparator<Object>  ✓ (super)
```

---

### Q50. When should you NOT use wildcards?

**A:**

```java
// Don't use wildcards when:

// 1. You need to refer to the type in multiple places
public <T> T identity(T value) { return value; }  // must use T
// public ? identity(? value) { return value; } // nonsensical

// 2. Return type must be specific
public <T> List<T> makeList(T item) { return List.of(item); }
// List<?> makeList(? item) — caller can't do anything useful

// 3. You need to relate two parameters
public <T> void copy(List<T> src, List<T> dst) { dst.addAll(src); }
// With wildcards, you can't guarantee they're the same type

// 4. In class/method type parameter declarations
// class Foo<?> { } // invalid

// USE wildcards when:
// - Method doesn't need to know the type name
// - Maximum flexibility for callers
// - Single usage of the type parameter
public void print(List<?> items) { items.forEach(System.out::println); }
```

---

## 5. Type Erasure

### Q51. What is type erasure?

**A:** Type erasure is the process by which the Java compiler **removes all generic type information** from bytecode. At runtime, generic types are replaced with their bounds (or `Object` if unbounded).

```java
// Source code:
public class Box<T> {
    private T value;
    public T get() { return value; }
    public void set(T value) { this.value = value; }
}

// After type erasure (bytecode equivalent):
public class Box {
    private Object value;    // T → Object (unbounded)
    public Object get() { return value; }
    public void set(Object value) { this.value = value; }
}

// <T extends Number>:
public class NumberBox<T extends Number> {
    private T value;
    public T get() { return value; }
}
// After erasure:
public class NumberBox {
    private Number value;   // T → Number (leftmost bound)
    public Number get() { return value; }
}
```

---

### Q52. Why does Java use type erasure instead of reification?

**A:**

**Type erasure** was chosen for **backward compatibility** with pre-Java-5 code.

| | Type Erasure (Java) | Reification (C#/.NET) |
|---|---|---|
| Backward compat | ✅ Excellent | ❌ Breaking change |
| Runtime type info | ❌ Lost | ✅ Available |
| Array of generics | ❌ Not possible | ✅ Possible |
| instanceof | ❌ Can't check | ✅ Can check |
| Performance | ✅ No overhead | Slight overhead |
| Code size | ✅ One class | Multiple specializations |

```java
// With type erasure:
List<String> strings = new ArrayList<>();
System.out.println(strings.getClass()); // class java.util.ArrayList
// No way to know it's List<String> at runtime

// Reified generics would allow:
// if (list instanceof List<String>) { } // impossible in Java!
```

---

### Q53. What are the consequences of type erasure?

**A:**

```java
// 1. Cannot use instanceof with parameterized types:
List<String> list = new ArrayList<>();
// if (list instanceof List<String>) // compile error!
if (list instanceof List<?>) { }  // OK — wildcard works

// 2. Cannot create instances of type parameters:
// T obj = new T(); // compile error

// 3. Cannot create arrays of parameterized types:
// List<String>[] arr = new List<String>[10]; // compile error

// 4. Method overloading based on type parameter not possible:
// void process(List<String> list) { }
// void process(List<Integer> list) { } // DUPLICATE! same erasure

// 5. Cannot catch/throw generic exceptions:
// catch (SomeException<String> e) { } // compile error

// 6. Static fields cannot be of type T:
// class Box<T> { static T defaultValue; } // compile error
```

---

### Q54. What is a bridge method and why does the compiler generate it?

**A:** Bridge methods are **synthetic methods** generated by the compiler to preserve polymorphism after type erasure.

```java
// Source:
interface Comparable<T> {
    int compareTo(T o);
}

class MyString implements Comparable<MyString> {
    public int compareTo(MyString other) { ... }  // specific
}

// After erasure, MyString has:
// int compareTo(MyString other) — specific method (user's)
// int compareTo(Object o)       — bridge method (compiler-generated)
//   which casts and delegates: return compareTo((MyString) o);

// Why needed?
// Code compiled against Comparable (pre-generics) calls compareTo(Object)
// Bridge ensures that call reaches the actual implementation
```

---

### Q55. How can you check generic type information at runtime using reflection?

**A:**

```java
import java.lang.reflect.*;

public class GenericExample {
    private List<String> strings;
    private Map<String, Integer> map;
}

// Get field type info:
Field f = GenericExample.class.getDeclaredField("strings");
Type genericType = f.getGenericType();
// genericType is ParameterizedType

if (genericType instanceof ParameterizedType pt) {
    Type[] args = pt.getActualTypeArguments();
    System.out.println(args[0]); // class java.lang.String
}

// Super type token pattern to preserve generic info:
abstract class TypeToken<T> {
    final Type type;
    protected TypeToken() {
        // Gets the type argument from the subclass
        type = ((ParameterizedType) getClass().getGenericSuperclass())
                   .getActualTypeArguments()[0];
    }
}

TypeToken<List<String>> token = new TypeToken<List<String>>() {};
System.out.println(token.type); // java.util.List<java.lang.String>
```

---

### Q56. What is the super type token pattern?

**A:** A technique to preserve generic type information at runtime by capturing it in a class hierarchy.

```java
// Used by Jackson, Gson, Spring, Guice:
public abstract class TypeReference<T> {
    private final Type type;
    
    protected TypeReference() {
        // The subclass's superclass is TypeReference<T>
        // T is captured in generic superclass info
        Type superclass = getClass().getGenericSuperclass();
        this.type = ((ParameterizedType) superclass).getActualTypeArguments()[0];
    }
    
    public Type getType() { return type; }
}

// Usage:
TypeReference<List<String>> ref = new TypeReference<List<String>>() {};
System.out.println(ref.getType()); // java.util.List<java.lang.String>

// Jackson uses it:
ObjectMapper mapper = new ObjectMapper();
List<User> users = mapper.readValue(json, new TypeReference<List<User>>() {});
```

---

### Q57. Can two overloaded methods have the same erasure?

**A:** No — if two methods would have the same **erasure** after type erasure, the compiler rejects them.

```java
// Compile error — same erasure:
public void process(List<String> list) { }
public void process(List<Integer> list) { } // ERROR!
// Both erase to: process(List list)

// OK — different erasure:
public void process(List<String> list) { }
public void process(Set<Integer> set) { }  // OK

// Tricky case:
public <T> void foo(T t) { }
public void foo(Object o) { } // possible in some cases,
                               // but may cause ambiguity errors
```

---

### Q58. What is an unchecked warning and when does it occur?

**A:** An **unchecked warning** is issued when the compiler cannot verify type safety due to type erasure.

```java
// Unchecked cast:
List list = new ArrayList();       // raw type
List<String> strings = (List<String>) list;  // unchecked cast warning

// Unchecked call:
@SuppressWarnings("unchecked")
public <T> T[] toArray(Object[] arr) {
    return (T[]) arr;  // unchecked cast
}

// Unchecked method invocation:
List rawList = new ArrayList();
rawList.add("hello");  // unchecked call warning

// To suppress:
@SuppressWarnings("unchecked")
private void unsafeMethod() {
    // ... code with unchecked operations
}

// Always document WHY suppression is safe!
```

---

### Q59. Explain non-reifiable types and reifiable types.

**A:**

- **Reifiable type:** Type whose runtime representation carries full type info
- **Non-reifiable type:** Generic type that loses type info at runtime (due to erasure)

```java
// REIFIABLE types (runtime type = compile-time type):
int[], String[], String, List, List<?>, int

// NON-REIFIABLE types (runtime type ≠ compile-time type):
List<String>, Map<String, Integer>, Comparable<String>

// Consequences:
Object[] arr = new String[10];
arr[0] = 42;  // ArrayStoreException — arrays know element type (reifiable)

List<String>[] arr2 = new List[10];  // WARNING — can't make generic array
Object[] objs = arr2;
objs[0] = List.of(42);  // no exception! type check bypassed

// instanceof with non-reifiable:
// x instanceof List<String>  // compile error — non-reifiable
x instanceof List<?>          // OK — reifiable (bounded wildcard)
x instanceof List             // OK — raw type is reifiable
```

---

### Q60. How does type erasure affect performance?

**A:**

```java
// Type erasure → casts inserted at call sites:
List<String> list = new ArrayList<>();
list.add("hello");
String s = list.get(0);  // compiler inserts: (String) list.get(0)

// Performance impact:
// - Cast check is generally very cheap (JIT-optimized)
// - Auto-boxing/unboxing for primitives is more significant
// - No overhead from maintaining generic type metadata at runtime

// Autoboxing impact (bigger concern):
List<Integer> ints = new ArrayList<>();
for (int i = 0; i < 1_000_000; i++) {
    ints.add(i);  // autobox each int → Integer object
}
// Creates 1M Integer objects!
// Alternative: use int[] or IntStream directly

// Generally, erasure itself has negligible performance impact.
// The bigger issue is autoboxing with primitive wrappers.
```

---

### Q61. What is the difference between `List.class` and `List<String>.class`?

**A:**

```java
// Valid:
Class<List> listClass = List.class;       // raw class literal
Class<?> wildcardClass = List.class;

// INVALID:
// Class<List<String>> c = List<String>.class; // compile error!
// Generic class literals are not allowed

// Workaround using cast (type unsafe):
@SuppressWarnings("unchecked")
Class<List<String>> c = (Class<List<String>>) (Class<?>) List.class;

// Better: use TypeToken/TypeReference pattern
// Or parameterize with Class<?> and document assumptions

// This is a consequence of type erasure:
// At runtime, List<String>.class doesn't exist — it's just List.class
System.out.println(new ArrayList<String>().getClass()); // class java.util.ArrayList
System.out.println(new ArrayList<Integer>().getClass()); // class java.util.ArrayList (same!)
```

---

### Q62. What is a checkable cast vs unchecked cast?

**A:**

```java
// Checkable cast — compiler/JVM can verify:
Object obj = "hello";
String s = (String) obj;         // JVM checks at runtime: ClassCastException if wrong
Integer i = (Integer) obj;       // throws ClassCastException ✓ (checkable)

// Unchecked cast — compiler/JVM CANNOT verify:
Object rawObj = new ArrayList<Integer>();
List<String> strings = (List<String>) rawObj;  // unchecked warning
// No ClassCastException here! (erasure — at runtime it's just ArrayList)
strings.add("hello");   // works
int n = strings.get(0).length();  // ClassCastException later when reading!

// The cast is "unchecked" because the JVM can't verify the type arg
// The exception happens lazily when you try to USE the element
```

---

## 6. Generic Methods

### Q63. How do you declare a generic method?

**A:**

```java
public class GenericMethods {
    
    // Type parameter declared BEFORE return type
    public static <T> T identity(T value) {
        return value;
    }
    
    // Multiple type parameters
    public static <K, V> Map<K, V> singletonMap(K key, V value) {
        Map<K, V> map = new HashMap<>();
        map.put(key, value);
        return map;
    }
    
    // Bounded type parameter
    public static <T extends Comparable<T>> T max(T a, T b) {
        return a.compareTo(b) >= 0 ? a : b;
    }
    
    // Instance generic method
    public <R> R convert(Function<String, R> converter) {
        return converter.apply("hello");
    }
}

// Calling:
String s = GenericMethods.identity("hello");
Integer n = GenericMethods.identity(42);      // type inferred
Map<String, Integer> m = GenericMethods.singletonMap("age", 30);
String bigger = GenericMethods.<String>max("apple", "banana"); // explicit type arg
```

---

### Q64. When should you use a generic method vs a generic class?

**A:**

```java
// Generic CLASS — when state involves the type
public class Cache<K, V> {          // stateful — stores K→V
    private Map<K, V> store = new HashMap<>();
    public void put(K k, V v) { store.put(k, v); }
    public V get(K k) { return store.get(k); }
}

// Generic METHOD — when only behavior involves the type (stateless)
public class Utils {
    // No state — just behavior
    public static <T> List<T> repeat(T value, int times) {
        List<T> list = new ArrayList<>();
        for (int i = 0; i < times; i++) list.add(value);
        return list;
    }
}

// Rule: If the type parameter is needed only for the method, use generic method.
// If the class needs to remember the type across methods, use generic class.
```

---

### Q65. Can constructors be generic?

**A:** Yes — constructors can have their own type parameters independent of the class.

```java
public class Container<T> {
    private T value;
    private Object extra;
    
    // Constructor with its own type parameter <U>
    public <U> Container(T value, U extra) {
        this.value = value;
        this.extra = extra;
    }
}

// Factory method pattern (more common than generic constructors):
public class Result<T> {
    private final T value;
    private final String error;
    
    private Result(T value, String error) { ... }
    
    public static <T> Result<T> success(T value) {
        return new Result<>(value, null);
    }
    
    public static <T> Result<T> failure(String error) {
        return new Result<>(null, error);
    }
}

Result<String> ok = Result.success("hello");
Result<String> err = Result.failure("not found");
```

---

### Q66. How does the compiler perform type inference for generic methods?

**A:** The compiler uses **type argument inference** based on:
1. Argument types
2. Target type (left side of assignment)

```java
public static <T> List<T> listOf(T item) { return List.of(item); }
public static <K, V> Map<K, V> mapOf(K k, V v) { return Map.of(k, v); }

// Inference from arguments:
List<String> ss = listOf("hello");   // T inferred as String from arg
List<Integer> is = listOf(42);       // T inferred as Integer from arg

// Multi-argument inference:
Map<String, Integer> m = mapOf("age", 30); // K=String, V=Integer

// Target type inference (Java 8+):
List<String> emptyStr = Collections.emptyList();  // T inferred from target
List<Integer> emptyInt = Collections.emptyList(); // different inference!

// Explicit type argument (when inference fails):
this.<String>doSomething(); // explicit
GenericClass.<Integer>staticMethod(args); // explicit for static
```

---

### Q67. What is the return type of a method with both a type parameter and a wildcard?

**A:**

```java
// Type parameter in return type — caller knows the type
public <T> T getFirst(List<T> list) {
    return list.get(0);
}
String s = getFirst(List.of("a", "b")); // String inferred

// Wildcard in return type — caller gets Object
public Object getFirstWild(List<?> list) {
    return list.get(0);
}
Object o = getFirstWild(List.of("a", "b")); // just Object

// Rule: avoid wildcards in return types
// Use wildcards in parameters, not returns
// (Return wildcards force callers to use Object or cast)

// Bad:
public List<?> getBadList() { return new ArrayList<String>(); }
List<?> bad = getBadList();
// bad.add("x");  // can't add anything!

// Better:
public <T> List<T> getGoodList(Class<T> type) { ... }
```

---

### Q68. Can you override a generic method?

**A:**

```java
abstract class Animal {
    public abstract <T extends Food> T eat(T food);
}

class Dog extends Animal {
    @Override
    public <T extends Food> T eat(T food) {  // must match signature
        System.out.println("Dog eating: " + food);
        return food;
    }
}

// Bridge method generated for:
interface Printable<T> {
    void print(T item);
}
class StringPrinter implements Printable<String> {
    @Override
    public void print(String item) { System.out.println(item); }
    // Compiler generates bridge: void print(Object item) { print((String)item); }
}
```

---

### Q69. What is the `@SafeVarargs` annotation?

**A:** `@SafeVarargs` suppresses unchecked warnings for varargs methods with generic type params.

```java
// Problem: varargs + generics = potential heap pollution
@SuppressWarnings("unchecked")
public static <T> void dangerous(List<T>... lists) {
    Object[] array = lists;
    array[0] = List.of(42);      // heap pollution!
    T first = lists[0].get(0);   // ClassCastException
}

// Safe: method doesn't expose the varargs array
@SafeVarargs
public static <T> List<T> safeList(T... elements) {
    return Arrays.asList(elements);  // wraps — doesn't expose
}

// Rules for @SafeVarargs:
// 1. Method must not store into or expose the varargs array
// 2. Can only be on static, final, or private methods (Java 7)
//    or constructors (Java 7+)
//    Also allowed on default methods (Java 9+)
```

---

### Q70. How does generic method chaining work?

**A:**

```java
// Fluent API with generics:
public class Builder<T> {
    private List<T> items = new ArrayList<>();
    
    public Builder<T> add(T item) {
        items.add(item);
        return this;
    }
    
    public Builder<T> addAll(Collection<? extends T> more) {
        items.addAll(more);
        return this;
    }
    
    public List<T> build() { return Collections.unmodifiableList(items); }
}

List<String> names = new Builder<String>()
    .add("Alice")
    .add("Bob")
    .addAll(List.of("Charlie", "Dave"))
    .build();

// Optional chaining (Java's Optional uses generics):
Optional<String> result = Optional.of("hello")
    .filter(s -> s.length() > 3)
    .map(String::toUpperCase)
    .map(s -> s + "!");
```

---

### Q71. What is a generic functional interface?

**A:**

```java
// Generic functional interfaces:
@FunctionalInterface
interface Transformer<T, R> {
    R transform(T input);
}

@FunctionalInterface
interface BiTransformer<A, B, R> {
    R transform(A a, B b);
}

// Java's built-in generic functional interfaces:
// Function<T, R>     — T → R
// BiFunction<T,U,R>  — T,U → R
// Predicate<T>       — T → boolean
// Consumer<T>        — T → void
// Supplier<T>        — () → T
// UnaryOperator<T>   — T → T (extends Function<T,T>)
// BinaryOperator<T>  — T,T → T (extends BiFunction<T,T,T>)

// Usage:
Transformer<String, Integer> lengthOf = String::length;
System.out.println(lengthOf.transform("hello")); // 5

Function<String, Integer> javaBuiltin = String::length;
System.out.println(javaBuiltin.apply("world")); // 5
```

---

### Q72. What is the difference between a generic method and method overloading?

**A:**

```java
// Method overloading — different signatures, compiled separately
public int add(int a, int b) { return a + b; }
public double add(double a, double b) { return a + b; }
public String add(String a, String b) { return a + b; }

// Generic method — single implementation, type-parameterized
public <T extends Number> T add(T a, T b) {
    // Can't do a + b directly (+ not defined for generic T)
    // Must use Number methods or reflection
    if (a instanceof Integer) return (T)(Integer)(a.intValue() + b.intValue());
    if (a instanceof Double) return (T)(Double)(a.doubleValue() + b.doubleValue());
    throw new UnsupportedOperationException();
}

// When overloading is better: fundamentally different behaviour per type
// When generics are better: same behaviour regardless of type

// Overloading + Generics combined:
public static <T> void print(T single) { System.out.println(single); }
public static <T> void print(List<T> list) { list.forEach(System.out::println); }
```

---

## 7. Restrictions on Generics

### Q73. List the main restrictions on Java generics.

**A:**

| Restriction | Reason | Workaround |
|-------------|--------|------------|
| Cannot instantiate type parameter | Type erasure | Pass `Class<T>` |
| Cannot create generic array | Type safety + erasure | Use `List<T>` |
| Static fields/methods can't use class T | Shared across parameterizations | Use method-level `<T>` |
| Cannot use `instanceof` with parameterized types | Type info erased | Use `instanceof List<?>` |
| Cannot catch/throw generic exceptions | Erasure | Use concrete exception |
| Cannot overload with same erasure | Would be ambiguous | Use different names |
| Cannot extend Throwable generically | Safety | — |

---

### Q74. Why can't you use `instanceof` with parameterized types?

**A:**

```java
Object obj = new ArrayList<String>();

// ILLEGAL:
// if (obj instanceof ArrayList<String>) { }  // compile error
// At runtime, ArrayList<String> is just ArrayList — can't check

// LEGAL alternatives:
if (obj instanceof ArrayList<?>) { }       // unbounded wildcard OK
if (obj instanceof ArrayList) { }          // raw type OK
if (obj instanceof List) { }               // interface OK

// Pattern matching with instanceof (Java 16+):
if (obj instanceof List<?> list) {
    list.forEach(System.out::println);  // list is List<?>
}
```

---

### Q75. Why can't you throw or catch generic types?

**A:**

```java
// ILLEGAL — cannot extend generic Throwable:
// class GenericException<T> extends Exception { T detail; }  // error!

// Reason: catch clauses require exact types, but generic types are erased
// class GenericException<String> is same as GenericException<Integer> at runtime

// LEGAL: use generic exception (but can't catch parameterized):
class TypedResult<T> {
    T value;
    Exception error;
}

// WORKAROUND — use type tokens:
class AppException extends RuntimeException {
    private final Object payload;
    
    public <T> AppException(T payload) {
        this.payload = payload;
    }
    
    @SuppressWarnings("unchecked")
    public <T> T getPayload(Class<T> type) {
        return type.cast(payload);
    }
}

// Can use T in throws clause of generic method:
public <T extends Exception> void execute(Callable<Void> task) throws T {
    try { task.call(); }
    catch (Exception e) { throw (T) e; }  // unchecked cast
}
```

---

### Q76. Why can't you overload methods that differ only by generic type arguments?

**A:**

```java
// After erasure, both would be: void process(List list)
public void process(List<String> strings) { }
// public void process(List<Integer> ints) { } // COMPILE ERROR — same erasure

// Workaround 1: different method names
public void processStrings(List<String> strings) { }
public void processIntegers(List<Integer> ints) { }

// Workaround 2: different raw types
public void process(List<String> strings) { }
public void process(Set<Integer> ints) { }  // OK — List vs Set

// Workaround 3: additional non-generic parameter to distinguish
public void process(List<String> strings, String marker) { }
public void process(List<Integer> ints, Integer marker) { }

// Workaround 4: use a visitor pattern or method dispatch
public <T> void process(List<T> items, Class<T> type) {
    if (type == String.class) { ... }
    else if (type == Integer.class) { ... }
}
```

---

### Q77. Can you use generics with enums?

**A:**

```java
// ILLEGAL — enum cannot be generic:
// enum Status<T> { ACTIVE, INACTIVE }  // compile error

// But enums CAN implement generic interfaces:
public enum Operation implements BinaryOperator<Double> {
    ADD {
        public Double apply(Double a, Double b) { return a + b; }
    },
    SUBTRACT {
        public Double apply(Double a, Double b) { return a - b; }
    };
}

// Enums with generic methods:
public enum Converter {
    INSTANCE;
    
    public <T> T convert(String value, Class<T> type) {
        if (type == Integer.class) return type.cast(Integer.parseInt(value));
        if (type == Double.class) return type.cast(Double.parseDouble(value));
        return type.cast(value);
    }
}

Integer n = Converter.INSTANCE.convert("42", Integer.class);

// Enum uses recursive generics internally:
// public abstract class Enum<E extends Enum<E>>
```

---

### Q78. Can you use generics with annotations?

**A:**

```java
// ILLEGAL — annotations cannot be generic:
// @interface MyAnnotation<T> { }  // compile error

// But annotations can reference generic types:
@Retention(RetentionPolicy.RUNTIME)
@Target(ElementType.FIELD)
public @interface Validate {
    Class<?> type() default Object.class;  // Class with wildcard OK
}

public class User {
    @Validate(type = String.class)
    private String name;
    
    @Validate(type = Integer.class)
    private Integer age;
}

// Annotations on generic type usage:
public class Box<@NonNull T> { }  // type use annotation (Java 8+)
```

---

### Q79. Can you make a generic class implement Comparable to itself?

**A:**

```java
// Yes — using recursive generic bound:
public class Money implements Comparable<Money> {
    private final BigDecimal amount;
    private final Currency currency;
    
    @Override
    public int compareTo(Money other) {
        if (!this.currency.equals(other.currency))
            throw new IllegalArgumentException("Cannot compare different currencies");
        return this.amount.compareTo(other.amount);
    }
}

// Generic version using recursive bound:
public abstract class SelfComparable<T extends SelfComparable<T>> 
        implements Comparable<T> {
    // Subclasses must implement compareTo(T)
}

public class Temperature extends SelfComparable<Temperature> {
    private double celsius;
    
    @Override
    public int compareTo(Temperature other) {
        return Double.compare(this.celsius, other.celsius);
    }
}
```

---

### Q80. What happens when you call a generic method with a raw type argument?

**A:**

```java
public class Utils {
    public static <T> List<T> repeat(T item, int n) {
        List<T> list = new ArrayList<>();
        for (int i = 0; i < n; i++) list.add(item);
        return list;
    }
}

// With raw type argument — triggers "unchecked" warning
List raw = Utils.repeat("hello", 3);  // T inferred as Object (raw context)
// No warning because caller uses raw List

// When mixing raw and parameterized:
List rawList = new ArrayList();
rawList.addAll(List.of(1, 2, 3));     // unchecked call!

// Member types of raw type are also raw:
Map rawMap = new HashMap();
rawMap.put("key", "value");           // unchecked call
Set rawEntrySet = rawMap.entrySet();  // returns raw Set, not Set<Map.Entry>
```

---

### Q81. Why can't a class simultaneously extend two different instantiations of the same generic interface?

**A:**

```java
// ILLEGAL:
// class Broken implements Comparable<String>, Comparable<Integer> { }
// compile error: cannot inherit with different type arguments

// Reason: after erasure both become Comparable
// JVM sees duplicate interface implementation with conflicting bridge methods

// Bridge method conflict:
// Both require: int compareTo(Object o)
// But they have different semantics — JVM can't reconcile

// Solutions:
// 1. Use just one parameterization
class StringComparable implements Comparable<String> {
    public int compareTo(String s) { ... }
}

// 2. Compose instead of implement
class DualComparator {
    private final Comparator<String> strComp;
    private final Comparator<Integer> intComp;
    
    public int compareStrings(String a, String b) { return strComp.compare(a, b); }
    public int compareIntegers(Integer a, Integer b) { return intComp.compare(a, b); }
}
```

---

### Q82. What is the restriction on using type parameters in static context?

**A:**

```java
public class Box<T> {
    
    private T value;           // ✅ instance field
    private static T shared;   // ❌ compile error
    
    public T getValue() { return value; }    // ✅ instance method
    
    public static T getDefault() { return null; }  // ❌ compile error
    
    // Static method CAN have its OWN type parameter:
    public static <U> Box<U> of(U val) {  // ✅ U is method's own param
        Box<U> box = new Box<>();
        box.value = val;                  // uses box's T (which is U here)
        return box;
    }
    
    // Static nested class CAN use its own type params:
    public static class StaticNested<N> {  // ✅ N is its own param
        private N item;
    }
}
```

---

## 8. Advanced Patterns

### Q83. What is the Typesafe Heterogeneous Container pattern?

**A:**

```java
// From Effective Java (Josh Bloch):
public class TypesafeContainer {
    private Map<Class<?>, Object> map = new HashMap<>();
    
    public <T> void put(Class<T> type, T value) {
        map.put(Objects.requireNonNull(type), value);
    }
    
    public <T> T get(Class<T> type) {
        return type.cast(map.get(type));  // dynamic cast — safe
    }
    
    // Extension: support subtypes via supertype keys
    public <T> T getOrDefault(Class<T> type, T defaultValue) {
        T value = get(type);
        return value != null ? value : defaultValue;
    }
}

TypesafeContainer container = new TypesafeContainer();
container.put(String.class, "hello");
container.put(Integer.class, 42);
container.put(List.class, List.of(1, 2, 3));

String s = container.get(String.class);  // "hello"
Integer i = container.get(Integer.class); // 42
// ClassCastException impossible — type.cast() ensures safety
```

---

### Q84. What is the Generic Builder pattern?

**A:**

```java
public class Builder<T, B extends Builder<T, B>> {
    protected Map<String, Object> fields = new HashMap<>();
    
    @SuppressWarnings("unchecked")
    public B field(String name, Object value) {
        fields.put(name, value);
        return (B) this;
    }
    
    public abstract T build();
}

public class PersonBuilder extends Builder<Person, PersonBuilder> {
    public PersonBuilder name(String name) { return field("name", name); }
    public PersonBuilder age(int age) { return field("age", age); }
    
    @Override
    public Person build() {
        return new Person(
            (String) fields.get("name"),
            (Integer) fields.get("age")
        );
    }
}

// Usage:
Person p = new PersonBuilder()
    .name("Alice")
    .age(30)
    .build();
```

---

### Q85. Explain the generic Observer pattern.

**A:**

```java
// Generic Observer
@FunctionalInterface
public interface Observer<E> {
    void onEvent(E event);
}

public class EventBus<E> {
    private final List<Observer<? super E>> observers = new CopyOnWriteArrayList<>();
    
    public void subscribe(Observer<? super E> observer) {
        observers.add(observer);
    }
    
    public void publish(E event) {
        observers.forEach(obs -> obs.onEvent(event));
    }
}

// Usage:
EventBus<String> bus = new EventBus<>();
bus.subscribe(s -> System.out.println("Observer 1: " + s));
bus.subscribe(s -> System.out.println("Observer 2: " + s.toUpperCase()));
bus.publish("hello");

// Typed event bus:
EventBus<OrderPlacedEvent> orderBus = new EventBus<>();
orderBus.subscribe(event -> processOrder(event));
```

---

### Q86. What is the Strategy pattern with generics?

**A:**

```java
// Generic Strategy interface
public interface SortStrategy<T extends Comparable<T>> {
    void sort(List<T> list);
}

public class BubbleSort<T extends Comparable<T>> implements SortStrategy<T> {
    @Override
    public void sort(List<T> list) {
        int n = list.size();
        for (int i = 0; i < n-1; i++)
            for (int j = 0; j < n-i-1; j++)
                if (list.get(j).compareTo(list.get(j+1)) > 0) {
                    T temp = list.get(j);
                    list.set(j, list.get(j+1));
                    list.set(j+1, temp);
                }
    }
}

public class Sorter<T extends Comparable<T>> {
    private SortStrategy<T> strategy;
    
    public Sorter(SortStrategy<T> strategy) { this.strategy = strategy; }
    
    public void sort(List<T> list) { strategy.sort(list); }
    
    public void setStrategy(SortStrategy<T> strategy) { this.strategy = strategy; }
}

Sorter<Integer> sorter = new Sorter<>(new BubbleSort<>());
List<Integer> nums = new ArrayList<>(List.of(3, 1, 4, 1, 5, 9));
sorter.sort(nums);
```

---

### Q87. What is the Phantom Type pattern?

**A:** Phantom types use type parameters that **don't appear in the actual data**, only in the type for compile-time checks.

```java
// State machine using phantom types:
public final class Door<State> {
    // State parameter is phantom — no field of type State
    private Door() {}
    
    public static Door<Closed> closed() { return new Door<>(); }
}

// Phantom state markers:
public final class Open {}
public final class Closed {}

// Operations only valid in certain states:
public static Door<Open> open(Door<Closed> closedDoor) {
    System.out.println("Opening door...");
    return new Door<>();
}

public static Door<Closed> close(Door<Open> openDoor) {
    System.out.println("Closing door...");
    return new Door<>();
}

// Usage — type system prevents invalid state transitions:
Door<Closed> closed = Door.closed();
Door<Open> open = open(closed);       // OK
Door<Closed> closedAgain = close(open); // OK
// close(closed); // compile error! Can't close an already closed door
```

---

### Q88. What is the Curiously Recurring Template Pattern (CRTP) equivalent in Java?

**A:**

```java
// CRTP equivalent using recursive generics:
abstract class Shape<S extends Shape<S>> {
    private String color;
    
    @SuppressWarnings("unchecked")
    public S withColor(String color) {
        this.color = color;
        return (S) this;     // returns actual subtype
    }
    
    public abstract double area();
}

class Circle extends Shape<Circle> {
    private double radius;
    
    public Circle(double radius) { this.radius = radius; }
    
    public Circle withRadius(double r) { this.radius = r; return this; }
    
    @Override
    public double area() { return Math.PI * radius * radius; }
}

class Rectangle extends Shape<Rectangle> {
    private double width, height;
    
    public Rectangle withSize(double w, double h) {
        this.width = w; this.height = h; return this;
    }
    
    @Override
    public double area() { return width * height; }
}

// Fluent chaining preserves subtype:
Circle c = new Circle(5).withColor("red").withRadius(10); // returns Circle!
```

---

### Q89. What is the generic Command pattern?

**A:**

```java
// Generic Command
@FunctionalInterface
public interface Command<T, R> {
    R execute(T input) throws Exception;
}

// Command executor with undo support:
public class CommandExecutor<T, R> {
    private final Deque<Command<T, R>> history = new ArrayDeque<>();
    private final Deque<Command<R, T>> undos = new ArrayDeque<>();
    
    public R execute(Command<T, R> command, Command<R, T> undo, T input) throws Exception {
        R result = command.execute(input);
        history.push(command);
        undos.push(undo);
        return result;
    }
}

// Async Command:
public interface AsyncCommand<T, R> {
    CompletableFuture<R> executeAsync(T input);
}

// Usage:
Command<String, Integer> parseLength = s -> s.length();
Command<List<String>, List<Integer>> parseLengths = 
    list -> list.stream().map(String::length).collect(Collectors.toList());

System.out.println(parseLength.execute("hello")); // 5
```

---

### Q90. How do generics work with the Decorator pattern?

**A:**

```java
// Generic Decorator
public interface Transformer<T> {
    T transform(T input);
}

public class UpperCaseDecorator implements Transformer<String> {
    private final Transformer<String> wrapped;
    
    public UpperCaseDecorator(Transformer<String> wrapped) {
        this.wrapped = wrapped;
    }
    
    @Override
    public String transform(String input) {
        return wrapped.transform(input).toUpperCase();
    }
}

// Generic decorator:
public class LoggingDecorator<T> implements Transformer<T> {
    private final Transformer<T> wrapped;
    private final String label;
    
    public LoggingDecorator(Transformer<T> wrapped, String label) {
        this.wrapped = wrapped;
        this.label = label;
    }
    
    @Override
    public T transform(T input) {
        System.out.println("[" + label + "] Input: " + input);
        T result = wrapped.transform(input);
        System.out.println("[" + label + "] Output: " + result);
        return result;
    }
}

Transformer<String> t = new LoggingDecorator<>(
    new UpperCaseDecorator(s -> s.trim()),
    "PROCESS"
);
String result = t.transform("  hello  ");
```

---

### Q91. What is a covariant return type and how does it relate to generics?

**A:**

```java
// Covariant return — subclass can narrow return type:
class Animal {
    public Animal create() { return new Animal(); }
}

class Dog extends Animal {
    @Override
    public Dog create() { return new Dog(); }  // narrower return type
}

// With generics — enables covariant factory method:
abstract class Factory<T> {
    abstract T create();
    
    public List<T> createMany(int n) {
        List<T> list = new ArrayList<>();
        for (int i = 0; i < n; i++) list.add(create());
        return list;
    }
}

class DogFactory extends Factory<Dog> {
    @Override
    public Dog create() { return new Dog(); }
}

DogFactory df = new DogFactory();
Dog dog = df.create();     // Dog (not Animal) — covariant return
List<Dog> dogs = df.createMany(3); // works!
```

---

### Q92. What is a generic Result/Either type?

**A:**

```java
// Algebraic type for representing success or failure:
public sealed interface Result<T> permits Result.Success, Result.Failure {
    
    record Success<T>(T value) implements Result<T> {}
    record Failure<T>(Exception error) implements Result<T> {}
    
    static <T> Result<T> success(T value) { return new Success<>(value); }
    static <T> Result<T> failure(Exception e) { return new Failure<>(e); }
    
    default boolean isSuccess() { return this instanceof Success; }
    
    @SuppressWarnings("unchecked")
    default T getValue() {
        if (this instanceof Success<T> s) return s.value();
        throw new NoSuchElementException("Result is failure");
    }
    
    default <R> Result<R> map(Function<T, R> mapper) {
        if (this instanceof Success<T> s) {
            try { return Result.success(mapper.apply(s.value())); }
            catch (Exception e) { return Result.failure(e); }
        }
        return Result.failure(((Failure<T>) this).error());
    }
}

// Usage:
Result<Integer> r = Result.success(42)
    .map(n -> n * 2)
    .map(n -> n + 1);
System.out.println(r.getValue()); // 85
```

---

### Q93. What is the generic Chain of Responsibility pattern?

**A:**

```java
public abstract class Handler<T, R> {
    private Handler<T, R> next;
    
    public Handler<T, R> then(Handler<T, R> nextHandler) {
        this.next = nextHandler;
        return nextHandler;
    }
    
    public final R handle(T request) {
        if (canHandle(request)) return doHandle(request);
        if (next != null) return next.handle(request);
        return defaultValue();
    }
    
    protected abstract boolean canHandle(T request);
    protected abstract R doHandle(T request);
    protected R defaultValue() { return null; }
}

class NumberHandler extends Handler<Integer, String> {
    private final int threshold;
    
    NumberHandler(int threshold) { this.threshold = threshold; }
    
    @Override
    protected boolean canHandle(Integer n) { return n <= threshold; }
    
    @Override
    protected String doHandle(Integer n) { return "Handled " + n + " by " + threshold; }
}

Handler<Integer, String> chain = new NumberHandler(10);
chain.then(new NumberHandler(100)).then(new NumberHandler(1000));
System.out.println(chain.handle(50));   // "Handled 50 by 100"
System.out.println(chain.handle(500));  // "Handled 500 by 1000"
```

---

### Q94. What are higher-kinded types and does Java support them?

**A:** Higher-kinded types (HKTs) are type constructors that take other type constructors as arguments (e.g., `F<?>` where `F` itself is generic). Java does **not natively support** HKTs.

```java
// HKT conceptually: functor F where F can be List, Optional, etc.
// In Haskell: fmap :: Functor f => (a -> b) -> f a -> f b

// Java workaround using encoding (witness types):
public interface HKT<F, A> {}  // F is type constructor, A is element type

public interface Functor<F> {
    <A, B> HKT<F, B> fmap(Function<A, B> fn, HKT<F, A> fa);
}

// Simulated List functor:
final class ListK<A> implements HKT<ListK<?>, A> {
    final List<A> value;
    ListK(List<A> value) { this.value = value; }
}

// In practice, Java devs use abstractions from Vavr or functional libraries
// that emulate HKTs via encoding tricks.
```

---

### Q95. What is the Reader Monad pattern using generics?

**A:**

```java
// Reader monad: a function from environment E to value A
@FunctionalInterface
public interface Reader<E, A> {
    A run(E env);
    
    default <B> Reader<E, B> map(Function<A, B> f) {
        return env -> f.apply(this.run(env));
    }
    
    default <B> Reader<E, B> flatMap(Function<A, Reader<E, B>> f) {
        return env -> f.apply(this.run(env)).run(env);
    }
    
    static <E, A> Reader<E, A> ask() {
        return env -> (A) env;  // returns environment itself
    }
    
    static <E, A> Reader<E, A> pure(A value) {
        return env -> value;
    }
}

// Usage — dependency injection via Reader:
record Config(String dbUrl, int timeout) {}

Reader<Config, String> dbReader = config -> config.dbUrl();
Reader<Config, Integer> timeoutReader = config -> config.timeout();
Reader<Config, String> combined = dbReader
    .flatMap(url -> timeoutReader.map(t -> url + " (timeout=" + t + ")"));

Config cfg = new Config("jdbc:h2:mem:test", 30);
System.out.println(combined.run(cfg));
// jdbc:h2:mem:test (timeout=30)
```

---

### Q96. Explain variance in the context of Java Generics.

**A:**

| Variance | Meaning | Java Mechanism |
|----------|---------|---------------|
| **Invariant** | `List<Cat>` is NOT a `List<Animal>` | Default generics |
| **Covariant** | `List<Cat>` IS usable as `List<? extends Animal>` | `? extends T` |
| **Contravariant** | `List<Animal>` IS usable as `List<? super Cat>` | `? super T` |

```java
class Animal {}
class Cat extends Animal {}

// Invariant (default):
List<Animal> animals = new ArrayList<Cat>(); // ❌ compile error

// Covariant with wildcard:
List<? extends Animal> covariant = new ArrayList<Cat>(); // ✅
// covariant.add(new Cat());    // ❌ can't add
Animal a = covariant.get(0);   // ✅ can read as Animal

// Contravariant with wildcard:
List<? super Cat> contravariant = new ArrayList<Animal>(); // ✅
contravariant.add(new Cat());  // ✅ can add Cat
// Cat c = contravariant.get(0); // ❌ get returns Object, not Cat
Object o = contravariant.get(0); // ✅
```

---

### Q97. What is the difference between `Comparable<T>` and `Comparator<T>` generically?

**A:**

```java
// Comparable<T>: natural ordering, implemented by the class itself
public class Student implements Comparable<Student> {
    private String name;
    private int grade;
    
    @Override
    public int compareTo(Student other) {
        return this.name.compareTo(other.name); // natural order by name
    }
}

// Comparator<T>: external, flexible ordering
Comparator<Student> byGrade = Comparator.comparingInt(s -> s.grade);
Comparator<Student> byNameThenGrade = 
    Comparator.comparing((Student s) -> s.name)
              .thenComparingInt(s -> s.grade);

List<Student> students = new ArrayList<>(List.of(...));
students.sort(byGrade);          // sort by grade
students.sort(byNameThenGrade);  // sort by name, then grade

// Generic utility using both:
public <T extends Comparable<? super T>> T findMin(List<T> list) {
    return list.stream().min(Comparator.naturalOrder()).orElseThrow();
}

// The ? super T in Comparable<? super T> allows:
// A class to use a supertype's natural ordering
```

---

### Q98. How does Java's `Optional<T>` use generics effectively?

**A:**

```java
// Optional is a generic container that may or may not hold a value:
Optional<String> present = Optional.of("hello");
Optional<String> empty = Optional.empty();
Optional<String> nullable = Optional.ofNullable(null); // empty

// Chaining generic operations:
Optional<Integer> length = Optional.of("  hello  ")
    .map(String::trim)          // Optional<String>
    .filter(s -> !s.isEmpty())  // Optional<String>
    .map(String::length);       // Optional<Integer>

// flatMap for nested Optionals:
Optional<String> opt = Optional.of("42");
Optional<Integer> parsed = opt.flatMap(s -> {
    try { return Optional.of(Integer.parseInt(s)); }
    catch (NumberFormatException e) { return Optional.empty(); }
});

// orElseGet with Supplier<T>:
String result = empty.orElseGet(() -> "default");

// ifPresentOrElse (Java 9+):
Optional.of("hello").ifPresentOrElse(
    System.out::println,           // Consumer<T>
    () -> System.out.println("empty") // Runnable
);
```

---

### Q99. What are generic interfaces in Java's type system (Iterable, Comparable, etc.)?

**A:**

```java
// Key generic interfaces from java.lang / java.util:

// Iterable<T> — enables for-each loop
public class Range implements Iterable<Integer> {
    private final int start, end;
    Range(int start, int end) { this.start = start; this.end = end; }
    
    @Override
    public Iterator<Integer> iterator() {
        return new Iterator<>() {
            int current = start;
            public boolean hasNext() { return current < end; }
            public Integer next() { return current++; }
        };
    }
}

for (int i : new Range(1, 5)) System.out.print(i + " "); // 1 2 3 4

// Comparable<T> — natural ordering
public class Version implements Comparable<Version> {
    private final int major, minor;
    public int compareTo(Version other) {
        int c = Integer.compare(this.major, other.major);
        return c != 0 ? c : Integer.compare(this.minor, other.minor);
    }
}

// Functional interfaces (Java 8+):
// Function<T,R>, Predicate<T>, Consumer<T>, Supplier<T>
// All leverage generics for type-safe functional programming
```

---

### Q100. What are best practices for using generics in Java?

**A:**

```java
// 1. Prefer generic types over raw types
List<String> good = new ArrayList<>();  // ✓
List bad = new ArrayList();            // ✗

// 2. Use bounded wildcards for API flexibility (PECS)
// Producer → extends, Consumer → super
public <T> void copy(List<? extends T> src, List<? super T> dst) { ... }

// 3. Eliminate unchecked warnings
@SuppressWarnings("unchecked")  // only when provably safe
private <T> T[] toArray(Object[] arr) { return (T[]) arr; }

// 4. Prefer lists to arrays for generic containers
List<T> list = new ArrayList<>();  // ✓ safe
// T[] array = new T[10];          // ✗ compile error anyway

// 5. Consider performance (autoboxing) for primitives
// Use IntStream, LongStream, DoubleStream for primitives
IntStream.range(0, 1000).sum();  // no boxing
List<Integer> nums = ...;        // boxing overhead

// 6. Don't use raw types in new code
// 7. Use bounded type parameters to increase API usability
// 8. Prefer generic methods over raw/Object methods
// 9. Use wildcards on input parameters for maximum flexibility
// 10. Document type parameter contracts

/**
 * @param <T> the element type; must be Comparable and Serializable
 */
public class SortedStore<T extends Comparable<T> & Serializable> { ... }
```

---

## Quick Reference Summary

### Wildcard Decision Matrix

```
                  Read   Write   Use Case
List<T>           ✓      ✓       Both read & write, relate types
List<?>           ✓(obj) ✗       Read-only, unknown type
List<? ext T>     ✓(T)   ✗       Producer / source (PECS-E)
List<? sup T>     ✓(obj) ✓(T)    Consumer / sink  (PECS-S)
```

### Type Erasure Quick Reference

```
Generic Type          → Erased To
<T>                   → Object
<T extends Number>    → Number
<T extends A & B>     → A (leftmost)
List<String>          → List
Map<K,V>              → Map
```

### Common Generic Patterns

| Pattern | Key Generic Feature |
|---------|-------------------|
| Builder | `B extends Builder<T,B>` recursive |
| Visitor | `<T> T accept(Visitor<T> v)` |
| Observer | `Observer<? super E>` PECS |
| Strategy | `<T extends Comparable<T>>` bounds |
| Factory | Covariant return type |
| Phantom Types | Unused type param for safety |
