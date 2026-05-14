# 100 Java SQL, JPA & Database Interview Questions & Answers

> Covers: SQL Fundamentals, JPA/Hibernate, Spring Data JPA, Transactions,
> Connection Pooling, Performance, NoSQL, Database Design

---

## SECTION 1: SQL Fundamentals (Q1–Q25)

### Q1. What are the different types of SQL JOINs?
**Answer:**
```sql
-- INNER JOIN: only matching rows from both tables
SELECT o.id, o.total, u.name
FROM orders o INNER JOIN users u ON o.user_id = u.id;

-- LEFT JOIN (LEFT OUTER): all rows from left, matching from right (NULL if no match)
SELECT u.name, COUNT(o.id) as order_count
FROM users u LEFT JOIN orders o ON u.id = o.user_id
GROUP BY u.id, u.name; -- includes users with 0 orders

-- RIGHT JOIN: all rows from right, matching from left
SELECT o.id, u.name FROM orders o RIGHT JOIN users u ON o.user_id = u.id;

-- FULL OUTER JOIN: all rows from both tables
SELECT u.name, o.id FROM users u FULL OUTER JOIN orders o ON u.id = o.user_id;

-- CROSS JOIN: Cartesian product (every row × every row)
SELECT p.name, c.name FROM products p CROSS JOIN categories c; -- no ON clause

-- SELF JOIN: join table to itself
SELECT e.name as employee, m.name as manager
FROM employees e LEFT JOIN employees m ON e.manager_id = m.id;
```

### Q2. What is the difference between WHERE and HAVING?
**Answer:**
```sql
-- WHERE: filters ROWS before grouping (operates on individual rows)
-- HAVING: filters GROUPS after grouping (operates on aggregated results)

-- WRONG: aggregate in WHERE
SELECT department, COUNT(*) FROM employees WHERE COUNT(*) > 5 GROUP BY department;
-- Error: cannot use aggregate functions in WHERE

-- CORRECT: use HAVING for aggregate conditions
SELECT department, COUNT(*) as emp_count
FROM employees
WHERE salary > 50000          -- filter individual rows FIRST
GROUP BY department
HAVING COUNT(*) > 5           -- then filter groups
ORDER BY emp_count DESC;

-- Both together:
SELECT department, AVG(salary) as avg_sal
FROM employees
WHERE status = 'ACTIVE'       -- WHERE: filter active employees only
GROUP BY department
HAVING AVG(salary) > 75000    -- HAVING: only departments with high avg salary
ORDER BY avg_sal DESC;
```

### Q3. What are Window Functions?
**Answer:**
```sql
-- Window functions: perform calculation across related rows WITHOUT collapsing them
-- Syntax: function() OVER (PARTITION BY ... ORDER BY ... ROWS/RANGE ...)

-- ROW_NUMBER: unique sequential number within partition
SELECT name, department, salary,
       ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) as rank_in_dept
FROM employees;

-- RANK: rank with gaps for ties (1,1,3)
-- DENSE_RANK: rank without gaps (1,1,2)
SELECT name, salary,
       RANK() OVER (ORDER BY salary DESC) as salary_rank,
       DENSE_RANK() OVER (ORDER BY salary DESC) as dense_rank
FROM employees;

-- LAG/LEAD: access previous/next row values
SELECT order_date, total,
       LAG(total, 1) OVER (ORDER BY order_date) as prev_total,
       total - LAG(total, 1) OVER (ORDER BY order_date) as growth
FROM orders;

-- SUM as running total:
SELECT order_date, total,
       SUM(total) OVER (ORDER BY order_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) as running_total
FROM orders;

-- NTILE: divide into N buckets
SELECT name, salary, NTILE(4) OVER (ORDER BY salary) as quartile
FROM employees;
```

### Q4. What are CTEs (Common Table Expressions)?
**Answer:**
```sql
-- CTE: named temporary result set for complex queries
-- Improves readability and reusability within a query

-- Simple CTE:
WITH active_users AS (
    SELECT id, name, email FROM users WHERE status = 'ACTIVE'
),
high_value_orders AS (
    SELECT user_id, SUM(total) as total_spent
    FROM orders WHERE status = 'COMPLETED'
    GROUP BY user_id HAVING SUM(total) > 1000
)
SELECT u.name, u.email, hvo.total_spent
FROM active_users u
JOIN high_value_orders hvo ON u.id = hvo.user_id
ORDER BY hvo.total_spent DESC;

-- Recursive CTE: traverse hierarchical data
WITH RECURSIVE org_hierarchy AS (
    -- Base case: top-level manager (no manager)
    SELECT id, name, manager_id, 0 as level
    FROM employees WHERE manager_id IS NULL
    UNION ALL
    -- Recursive case: employees reporting to previous level
    SELECT e.id, e.name, e.manager_id, h.level + 1
    FROM employees e
    INNER JOIN org_hierarchy h ON e.manager_id = h.id
)
SELECT name, level FROM org_hierarchy ORDER BY level, name;
```

### Q5. What are database indexes and when to use them?
**Answer:**
```sql
-- B-Tree Index (default): best for equality and range queries
CREATE INDEX idx_users_email ON users(email);           -- single column
CREATE INDEX idx_orders_user_date ON orders(user_id, created_at); -- composite
CREATE UNIQUE INDEX idx_users_email_unique ON users(email); -- unique

-- Partial Index: index only a subset of rows
CREATE INDEX idx_active_users ON users(email) WHERE status = 'ACTIVE';

-- When to CREATE an index:
-- ✅ Columns frequently used in WHERE, JOIN, ORDER BY
-- ✅ Foreign key columns (for JOIN performance)
-- ✅ High cardinality columns (many unique values)
-- ✅ Columns used in GROUP BY with large tables

-- When NOT to create an index:
-- ❌ Small tables (full scan may be faster)
-- ❌ Columns rarely used in queries
-- ❌ Low cardinality (gender: M/F — not selective)
-- ❌ Frequently updated columns (index slows INSERT/UPDATE/DELETE)

-- Composite index key order matters:
-- (user_id, created_at): efficient for WHERE user_id=? ORDER BY created_at
-- (created_at, user_id): efficient for WHERE created_at > ? but NOT user_id alone
-- Leftmost prefix rule: index (a,b,c) helps queries with: a, a+b, a+b+c, but NOT b alone
```

### Q6. What is query optimization and EXPLAIN?
**Answer:**
```sql
-- EXPLAIN ANALYZE: show query execution plan with actual timing
EXPLAIN ANALYZE
SELECT u.name, COUNT(o.id)
FROM users u
LEFT JOIN orders o ON u.id = o.user_id
WHERE u.status = 'ACTIVE'
GROUP BY u.id, u.name;

-- Plan shows:
-- Seq Scan: full table scan (bad for large tables)
-- Index Scan: using an index (good)
-- Nested Loop: O(n*m) joins
-- Hash Join: better for large datasets
-- Merge Join: best when both sides sorted

-- N+1 Query Problem:
-- BAD:
List<User> users = userRepo.findAll(); // 1 query
for (User user : users) {
    user.getOrders().size(); // N additional queries!
}

-- GOOD: use JOIN FETCH or EntityGraph
@Query("SELECT u FROM User u LEFT JOIN FETCH u.orders WHERE u.status = 'ACTIVE'")
List<User> findActiveUsersWithOrders();
```

### Q7. What is transaction isolation levels?
**Answer:**
```
TRANSACTION ISOLATION LEVELS (from least to most strict):

READ UNCOMMITTED:
- Can read uncommitted data (dirty reads possible)
- Rarely used; theoretical maximum concurrency

READ COMMITTED (default in PostgreSQL, Oracle):
- Only reads committed data
- Prevents dirty reads
- Non-repeatable reads still possible

REPEATABLE READ (default in MySQL InnoDB):
- Same row reads return same value within transaction
- Prevents dirty reads + non-repeatable reads
- Phantom reads still possible

SERIALIZABLE (strictest):
- Transactions appear to execute sequentially
- Prevents all concurrency anomalies
- Highest overhead, lowest concurrency

Concurrency Problems:
Dirty Read: read uncommitted data (rollback makes data disappear)
Non-repeatable Read: same row returns different values in same transaction
Phantom Read: same query returns different set of rows (new rows added)

                READ_UNCOMMITTED READ_COMMITTED REPEATABLE_READ SERIALIZABLE
Dirty Read          ❌                ✅              ✅              ✅
Non-rep Read        ❌                ❌              ✅              ✅
Phantom Read        ❌                ❌              ❌              ✅
```

### Q8. What are SQL aggregation functions?
**Answer:**
```sql
-- Core aggregate functions:
SELECT
    COUNT(*) as total_rows,           -- all rows including nulls
    COUNT(email) as with_email,       -- excludes NULL values
    COUNT(DISTINCT department) as depts,
    SUM(salary) as total_payroll,
    AVG(salary) as avg_salary,
    MIN(salary) as min_salary,
    MAX(salary) as max_salary,
    -- String aggregation:
    STRING_AGG(name, ', ') as all_names,         -- PostgreSQL
    GROUP_CONCAT(name ORDER BY name) as all_names -- MySQL
FROM employees
WHERE status = 'ACTIVE';

-- Conditional aggregation:
SELECT
    COUNT(*) as total,
    COUNT(CASE WHEN status='ACTIVE' THEN 1 END) as active_count,
    SUM(CASE WHEN region='US' THEN total ELSE 0 END) as us_revenue,
    AVG(CASE WHEN age >= 18 THEN salary END) as adult_avg_salary
FROM employees;
```

### Q9-Q25: SQL Quick Reference

**Q9: UNION vs UNION ALL?**
```sql
-- UNION: combines results, removes duplicates (sorts to deduplicate — slower)
SELECT email FROM users UNION SELECT email FROM admins;
-- UNION ALL: combines results, keeps ALL (including duplicates) — faster
SELECT email FROM users UNION ALL SELECT email FROM deleted_users;
```

**Q10: Subquery vs JOIN performance?**
```sql
-- Correlated subquery (slow for large tables — runs for each row):
SELECT name FROM employees e
WHERE salary > (SELECT AVG(salary) FROM employees WHERE department = e.department);
-- Better with JOIN/CTE:
WITH dept_avg AS (SELECT department, AVG(salary) avg FROM employees GROUP BY department)
SELECT e.name FROM employees e JOIN dept_avg d ON e.department = d.department
WHERE e.salary > d.avg;
```

**Q11: What is a covering index?**
```sql
-- Covering index: index contains ALL columns needed by query (no table lookup)
CREATE INDEX idx_covering ON orders(user_id, status) INCLUDE (total, created_at);
-- Query: SELECT total, created_at FROM orders WHERE user_id=1 AND status='SHIPPED'
-- → satisfied entirely from index (index scan only, no heap fetch)
```

**Q12: Optimistic vs Pessimistic locking?**
```sql
-- Pessimistic: lock row immediately
SELECT * FROM orders WHERE id = 1 FOR UPDATE; -- exclusive lock
SELECT * FROM orders WHERE id = 1 FOR SHARE;  -- shared lock

-- Optimistic: check version before update
UPDATE orders SET status='SHIPPED', version=version+1
WHERE id=1 AND version=5; -- if version changed: 0 rows affected = conflict
-- JPA: @Version annotation implements optimistic locking
```

**Q13: What is a materialized view?**
```sql
CREATE MATERIALIZED VIEW monthly_sales AS
SELECT DATE_TRUNC('month', created_at) as month, SUM(total) as revenue
FROM orders WHERE status='COMPLETED'
GROUP BY 1;

REFRESH MATERIALIZED VIEW monthly_sales; -- update snapshot
REFRESH MATERIALIZED VIEW CONCURRENTLY monthly_sales; -- non-blocking refresh
-- Use for: expensive aggregations that don't need real-time accuracy
```

**Q14: Pagination with OFFSET vs keyset?**
```sql
-- OFFSET pagination (simple but slow on large tables):
SELECT * FROM orders ORDER BY id LIMIT 20 OFFSET 10000;
-- Problem: DB must read and skip 10000 rows

-- Keyset pagination (cursor-based, fast):
SELECT * FROM orders WHERE id > 10000 ORDER BY id LIMIT 20;
-- Uses index seek — O(log n) instead of O(n)
-- Use last_id from previous page as cursor
```

**Q15-Q25: More SQL Q&A**
```
Q15: TRUNCATE vs DELETE: TRUNCATE = DDL, faster, non-transactional, resets identity; DELETE = DML, slower, logged, WHERE clause
Q16: NULL handling: IS NULL/IS NOT NULL; NULL ≠ NULL (use COALESCE for defaults)
Q17: COALESCE vs NULLIF: COALESCE(a,b,c) = first non-null; NULLIF(a,b) = NULL if a=b
Q18: CAST vs CONVERT: CAST(price AS INTEGER); CONVERT(price, UNSIGNED) — MySQL syntax
Q19: BETWEEN inclusive: WHERE age BETWEEN 18 AND 65 = WHERE age >= 18 AND age <= 65
Q20: LIKE vs ILIKE: LIKE = case-sensitive; ILIKE = case-insensitive (PostgreSQL)
Q21: EXISTS vs IN: EXISTS stops at first match (faster for correlated subqueries); IN materializes all values
Q22: Database normalization: 1NF (atomic values), 2NF (no partial dependency), 3NF (no transitive dependency)
Q23: Deadlock: two transactions waiting for each other's locks; resolved by timeout/rollback
Q24: Stored procedure vs function: procedure = side effects + no return value; function = returns value, no side effects
Q25: CHECK constraint: column-level validation in DB (complementary to application validation)
```

---

## SECTION 2: JPA & Hibernate (Q26–Q60)

### Q26. What is JPA and Hibernate?
**Answer:**
```java
// JPA (Jakarta Persistence API): Java standard for ORM
// Hibernate: most popular JPA implementation
// Spring Data JPA: abstraction over JPA (repository pattern)

@Entity
@Table(name = "users",
       indexes = {@Index(name="idx_email", columnList="email", unique=true)})
public class User {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY) // DB auto-increment
    private Long id;

    @Column(nullable = false, length = 100)
    private String name;

    @Column(unique = true, nullable = false)
    private String email;

    @Enumerated(EnumType.STRING) // store as "ACTIVE" not 0
    private UserStatus status;

    @OneToMany(mappedBy = "user", cascade = CascadeType.ALL, fetch = FetchType.LAZY)
    private List<Order> orders = new ArrayList<>();

    @CreationTimestamp
    private Instant createdAt;

    @UpdateTimestamp
    private Instant updatedAt;

    @Version // optimistic locking
    private Long version;
}
```

### Q27. What are JPA relationships?
**Answer:**
```java
// @OneToMany / @ManyToOne (most common)
@Entity
class Order {
    @ManyToOne(fetch = FetchType.LAZY) // LAZY = don't load user automatically
    @JoinColumn(name = "user_id", nullable = false)
    private User user;

    @OneToMany(mappedBy = "order", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<OrderItem> items = new ArrayList<>();
}

// @ManyToMany
@Entity
class Student {
    @ManyToMany
    @JoinTable(name = "student_courses",
        joinColumns = @JoinColumn(name = "student_id"),
        inverseJoinColumns = @JoinColumn(name = "course_id"))
    private Set<Course> courses = new HashSet<>();
}

// @OneToOne
@Entity
class UserProfile {
    @OneToOne
    @JoinColumn(name = "user_id", unique = true)
    private User user;

    // Or: share primary key:
    @OneToOne(mappedBy = "profile")
    @MapsId
    private User user;
}

// Cascade types:
// PERSIST: save child when parent saved
// MERGE: merge child when parent merged
// REMOVE: delete child when parent deleted
// REFRESH: refresh child when parent refreshed
// DETACH: detach child when parent detached
// ALL: all of the above
```

### Q28. What is the N+1 query problem?
**Answer:**
```java
// N+1 problem: 1 query to get list + N queries for each item's relation
List<User> users = userRepo.findAll(); // 1 query: SELECT * FROM users
for (User user : users) {
    System.out.println(user.getOrders().size()); // N queries: SELECT * FROM orders WHERE user_id=?
}
// Total: 1 + N queries (terrible for large N!)

// Solutions:
// 1. JOIN FETCH (JPQL):
@Query("SELECT u FROM User u LEFT JOIN FETCH u.orders")
List<User> findAllWithOrders();

// 2. EntityGraph:
@EntityGraph(attributePaths = {"orders", "orders.items"})
List<User> findAll();

// 3. Batch size (Hibernate):
@BatchSize(size = 20) // load 20 users' orders in one query
@OneToMany private List<Order> orders;

// 4. @Fetch(FetchMode.SUBSELECT):
@Fetch(FetchMode.SUBSELECT) // single subselect query for all orders
@OneToMany private List<Order> orders;
```

### Q29. What are Spring Data JPA repository methods?
**Answer:**
```java
public interface UserRepository extends JpaRepository<User, Long> {
    // Derived queries from method names:
    Optional<User> findByEmail(String email);
    List<User> findByStatus(UserStatus status);
    boolean existsByEmail(String email);
    long countByStatus(UserStatus status);
    void deleteByStatus(UserStatus status);

    // Multiple conditions:
    List<User> findByStatusAndAgeGreaterThan(UserStatus status, int age);
    List<User> findByNameContainingIgnoreCase(String namePart);
    List<User> findByCreatedAtBetween(Instant from, Instant to);

    // Paging:
    Page<User> findByStatus(UserStatus status, Pageable pageable);
    Slice<User> findByDepartment(String dept, Pageable pageable); // no total count

    // Custom JPQL:
    @Query("SELECT u FROM User u WHERE u.email = :email AND u.status = 'ACTIVE'")
    Optional<User> findActiveByEmail(@Param("email") String email);

    // Native SQL:
    @Query(value = "SELECT * FROM users WHERE MATCH(name,bio) AGAINST (?1)",
           nativeQuery = true)
    List<User> fullTextSearch(String searchTerm);

    // Projection (return fewer columns):
    @Query("SELECT u.name as name, u.email as email FROM User u WHERE u.id = :id")
    Optional<UserSummary> findSummaryById(@Param("id") Long id);

    // Modifying query:
    @Modifying
    @Query("UPDATE User u SET u.status = :status WHERE u.id IN :ids")
    int updateStatusForUsers(@Param("ids") List<Long> ids,
                              @Param("status") UserStatus status);
}
```

### Q30. How to manage transactions in Spring?
**Answer:**
```java
@Service
@Transactional // applies to all methods; can override per method
public class OrderService {

    @Transactional(
        isolation = Isolation.READ_COMMITTED,    // isolation level
        propagation = Propagation.REQUIRED,      // join existing or create new
        timeout = 30,                            // 30 seconds timeout
        readOnly = false,                        // allow writes
        rollbackFor = {SQLException.class},      // rollback on these exceptions
        noRollbackFor = {EmailException.class}   // don't rollback on these
    )
    public Order createOrder(CreateOrderRequest req) {
        Order order = orderRepo.save(new Order(req));
        inventoryService.reserve(req.getItems()); // same transaction
        kafkaTemplate.send("orders", order); // committed only if transaction commits
        return order;
    }

    @Transactional(readOnly = true) // read-only: no dirty checking, may use replica
    public List<Order> getOrders(Long userId) {
        return orderRepo.findByUserId(userId);
    }

    // Propagation options:
    // REQUIRED: join existing or create new (default)
    // REQUIRES_NEW: always new (suspend current)
    // NESTED: nested transaction with savepoint
    // NOT_SUPPORTED: suspend current transaction
    // NEVER: throw if transaction exists
    // SUPPORTS: join if exists, no transaction if not
    // MANDATORY: must have existing transaction
}
```

### Q31-Q50: JPA/Hibernate Quick Reference

**Q31: Lazy vs Eager loading?**
```java
// LAZY: load related entity on demand (default for @OneToMany, @ManyToMany)
@OneToMany(fetch = FetchType.LAZY) // SELECT orders only when user.getOrders() called
List<Order> orders;

// EAGER: load related entity immediately (default for @ManyToOne, @OneToOne)
@ManyToOne(fetch = FetchType.EAGER) // always joins user in every order query

// Best practice: always LAZY, use JOIN FETCH when you need the relation
// EAGER causes over-fetching and unexpected queries
```

**Q32: @Transient vs @Column(insertable=false)?**
```java
// @Transient: not mapped to DB column at all (not persisted)
@Transient
String fullName; // computed from firstName + lastName, not in DB

// insertable=false, updatable=false: mapped to DB (can read) but not written by JPA
@Column(name="created_at", insertable=false, updatable=false)
Instant createdAt; // DB manages this via DEFAULT CURRENT_TIMESTAMP
```

**Q33: Optimistic locking with @Version?**
```java
@Entity class Product {
    @Version Long version; // Hibernate manages automatically
}

// Hibernate generates:
// UPDATE products SET name=?, version=2 WHERE id=1 AND version=1
// If 0 rows updated: StaleObjectStateException → merge conflict

// Catch and retry:
@Retryable(value = OptimisticLockingFailureException.class, maxAttempts = 3)
void updateProduct(Product product) { productRepo.save(product); }
```

**Q34: Hibernate first/second level cache?**
```
First-level cache: EntityManager/Session cache (always on)
- Scoped to one transaction
- Same entity retrieved twice in same transaction = 1 DB query

Second-level cache: shared across transactions (optional)
- Providers: EHCache, Caffeine, Redis
- @Cacheable on entity
- Good for: reference data, rarely changed data
- application.properties: spring.jpa.properties.hibernate.cache.use_second_level_cache=true
```

**Q35: @EntityListeners / Auditing?**
```java
@EntityListeners(AuditingEntityListener.class) // Spring Data auditing
@Entity
class User {
    @CreatedBy String createdBy;     // who created
    @CreatedDate Instant createdAt;  // when created
    @LastModifiedBy String modifiedBy;
    @LastModifiedDate Instant modifiedAt;
}
// Enable: @EnableJpaAuditing on config class
// Set current user: AuditorAware<String> bean
```

**Q36: Inheritance strategies in JPA?**
```java
// SINGLE_TABLE: all subclasses in one table (default, fastest queries)
@Inheritance(strategy = InheritanceType.SINGLE_TABLE)
@DiscriminatorColumn(name="type")
abstract class Payment { Long id; BigDecimal amount; }
@DiscriminatorValue("CREDIT") class CreditPayment extends Payment { String cardNumber; }
@DiscriminatorValue("BANK") class BankPayment extends Payment { String iban; }
// Pros: no JOINs; Cons: nullable columns for subclass-specific fields

// TABLE_PER_CLASS: separate table per class
// Pros: no NULLs; Cons: UNION queries for polymorphic queries

// JOINED: common columns in parent table, unique columns in child table
// Pros: normalized; Cons: JOIN required for every query
```

**Q37: Spring Data JPA Specification?**
```java
// Dynamic query with Specification:
Specification<User> spec = Specification.where(null);
if (name != null) spec = spec.and((root, query, cb) ->
    cb.like(cb.lower(root.get("name")), "%" + name.toLowerCase() + "%"));
if (status != null) spec = spec.and((root, query, cb) ->
    cb.equal(root.get("status"), status));
userRepo.findAll(spec, pageable);
```

**Q38: @OneToMany orphanRemoval?**
```java
@OneToMany(mappedBy="order", cascade=CascadeType.ALL, orphanRemoval=true)
List<OrderItem> items;
// When item removed from collection: automatically DELETE from DB
order.getItems().remove(item); // triggers DELETE item
// Without orphanRemoval: item remains in DB (just FK cleared)
```

**Q39: Connection pooling with HikariCP?**
```yaml
spring:
  datasource:
    hikari:
      maximum-pool-size: 10      # max connections in pool
      minimum-idle: 5            # min idle connections
      idle-timeout: 600000       # remove idle connections after 10min
      connection-timeout: 30000  # wait max 30s for connection
      max-lifetime: 1800000      # connection lifetime 30min
      leak-detection-threshold: 2000 # warn if connection held > 2s
```

**Q40-Q50: More JPA Q&A**
```
Q40: @Query + @Modifying: required for UPDATE/DELETE JPQL; @Transactional also needed
Q41: Projection interface: interface with getters for subset of entity fields (no entity loading)
Q42: @Embeddable vs @Entity: Embeddable = no own table; Entity = own table
Q43: criteria API vs JPQL: criteria = type-safe programmatic; JPQL = string-based (readable)
Q44: Spring Data vs raw JPA: Spring Data adds boilerplate-free repository; raw JPA for complex queries
Q45: flush() behavior: session-level write to DB within transaction; auto-flushed before queries
Q46: Hibernate statistics: spring.jpa.properties.hibernate.generate_statistics=true
Q47: @NaturalId: Hibernate-specific; unique business key (email, ISBN) for secondary lookup
Q48: Database migrations: Flyway (SQL scripts versioned) or Liquibase (XML/YAML/JSON changesets)
Q49: Read replica: route @Transactional(readOnly=true) to replica; write to primary
Q50: JPQL vs SQL: JPQL uses entity/field names (not table/column); portable across DB
```

---

## SECTION 3: NoSQL & Advanced Topics (Q51–Q100)

### Q51. When to use SQL vs NoSQL?
**Answer:**
```
SQL (Relational):
✅ Complex relationships between entities
✅ ACID transactions required
✅ Complex queries (JOINs, aggregations)
✅ Schema enforcement important
✅ Data consistency critical
Use: financial systems, user data, order management

NoSQL Categories:
Document (MongoDB): flexible schema, rich documents, no JOINs
  Use: user profiles, product catalogs, content management

Key-Value (Redis): ultra-fast, simple get/set
  Use: caching, sessions, rate limiting, leaderboards

Wide-Column (Cassandra): time-series, high write throughput
  Use: IoT data, logs, events, analytics

Graph (Neo4j): relationships ARE the data
  Use: social networks, fraud detection, recommendations

Choose NoSQL when:
- Horizontal scaling needed (TB/PB of data)
- Flexible/evolving schema
- High write throughput
- Simple access patterns (no complex joins)
```

### Q52. Spring Data MongoDB example?
**Answer:**
```java
@Document(collection = "products")
public class Product {
    @Id private String id;
    private String name;
    private double price;
    private List<String> tags;
    private Map<String, Object> attributes; // flexible schema!
    @CreatedDate private Instant createdAt;
}

public interface ProductRepository extends MongoRepository<Product, String> {
    List<Product> findByTagsContaining(String tag);
    List<Product> findByPriceBetween(double min, double max);

    @Query("{'name': {$regex: ?0, $options: 'i'}}")
    List<Product> findByNameRegex(String pattern);
}

// MongoTemplate for complex queries:
Query query = new Query();
query.addCriteria(Criteria.where("price").gte(100).lte(500)
    .and("tags").in("electronics"));
query.with(Sort.by("price")).limit(20);
List<Product> products = mongoTemplate.find(query, Product.class);
```

### Q53. Spring Data Redis example?
**Answer:**
```java
// Redis as cache:
@Cacheable(value="products", key="#id")
Product findById(String id) { return productRepo.findById(id).orElseThrow(); }

// Redis as data store:
@RedisHash("sessions")
class UserSession {
    @Id String sessionId;
    Long userId;
    @TimeToLive Long ttl = 3600L; // expire after 1 hour
}

// Redis Template for custom operations:
@Autowired StringRedisTemplate redisTemplate;

// Increment counter (atomic):
redisTemplate.opsForValue().increment("api:calls:userId:" + userId);

// Rate limiting:
String key = "rate:" + userId + ":" + minute;
Long count = redisTemplate.opsForValue().increment(key);
redisTemplate.expire(key, Duration.ofMinutes(1));
if (count > 100) throw new RateLimitException();

// Pub/Sub:
redisTemplate.convertAndSend("notifications", message);
```

### Q54-Q70: Database Design Q&A

**Q54: Database sharding vs partitioning?**
```
Partitioning: divide table within same DB instance
  - Horizontal: rows (range, list, hash partitioning)
  - Vertical: columns (rarely used)
  - Transparent to application
  
Sharding: distribute across MULTIPLE DB instances
  - Each shard is independent DB server
  - Application must know which shard to query
  - Much more complex (distributed transactions, cross-shard queries)
  - Use when single server can't handle load
```

**Q55: ACID properties?**
```
A - Atomicity: transaction is all-or-nothing
C - Consistency: data always in valid state
I - Isolation: concurrent transactions don't interfere
D - Durability: committed data survives system failures

BASE (NoSQL trade-off):
B - Basically Available: system always responds
S - Soft state: state may change without input
E - Eventually consistent: system eventually consistent
```

**Q56: Database denormalization?**
```
Denormalization: intentionally introduce redundancy for performance
When to use:
- Read-heavy workloads (avoid expensive JOINs)
- Pre-compute aggregations
- Reporting tables

Example: orders table with user_name (redundant from users)
Pro: no JOIN needed for order listing
Con: update anomaly if user changes name

Balance: normalize for write-heavy, denormalize for read-heavy
```

**Q57: Flyway vs Liquibase?**
```java
// Flyway: SQL migration files
// V1__create_users_table.sql
// V2__add_email_index.sql
// V3__add_orders_table.sql

// application.properties:
spring.flyway.enabled=true
spring.flyway.locations=classpath:db/migration
spring.flyway.baseline-on-migrate=true

// Liquibase: XML/YAML changesets with rollback support
// Pros: rollback support, supports multiple formats
// Cons: more complex syntax

// Recommendation: Flyway for simplicity; Liquibase for rollback needs
```

**Q58: Database connection pool sizing?**
```
Rule of thumb: pool_size = (core_count * 2) + effective_spindle_count
For SSD: pool_size = core_count * 2
For SSD 4-core: pool_size ~= 10

Too many connections:
- Context switching overhead
- DB memory exhaustion
- Diminishing returns

Too few connections:
- Request queueing
- Latency spikes
- Under-utilization

Start with: maxPoolSize=10; tune with metrics
```

**Q59: Read/Write splitting?**
```java
// Route read queries to replica, writes to primary
@Configuration
class DataSourceConfig {
    @Bean @Primary
    AbstractRoutingDataSource routingDataSource() {
        Map<Object, Object> dataSources = new HashMap<>();
        dataSources.put("primary", primaryDataSource());
        dataSources.put("replica", replicaDataSource());
        
        RoutingDataSource routing = new RoutingDataSource();
        routing.setTargetDataSources(dataSources);
        routing.setDefaultTargetDataSource(primaryDataSource());
        return routing;
    }
}

class RoutingDataSource extends AbstractRoutingDataSource {
    @Override
    protected Object determineCurrentLookupKey() {
        return TransactionSynchronizationManager.isCurrentTransactionReadOnly()
            ? "replica" : "primary";
    }
}
// @Transactional(readOnly=true) → replica
// @Transactional → primary
```

**Q60-Q70: More Database Q&A**
```
Q60: Database index types: B-Tree (default), Hash (equality only), GIN (full-text, arrays), GiST (geometric)
Q61: EXPLAIN output: cost=startup..total, rows=estimated, width=bytes per row
Q62: Sequence vs Identity: SEQUENCE = reusable, can share; IDENTITY = per-column auto-increment
Q63: Schema migrations in production: always backward-compatible; expand-contract pattern
Q64: Database foreign keys: enforce referential integrity; index FK columns always
Q65: Soft deletes in JPA: @Where("deleted = false") on entity class; @SQLDelete for custom delete
Q66: Spring Data Specifications with Pageable: findAll(spec, pageable) for dynamic paging+filtering
Q67: JPA @Formula: @Formula("(SELECT COUNT(*) FROM orders WHERE orders.user_id = id)") int orderCount
Q68: Hibernate dialect: specify DB-specific SQL generation; auto-detected in Spring Boot
Q69: Database connection validation: hikari.connection-test-query=SELECT 1 (validates before use)
Q70: Batch inserts: spring.jpa.properties.hibernate.jdbc.batch_size=50 for bulk inserts
```

---

## SECTION 4: Performance & Best Practices (Q71–Q100)

**Q71: Most important JPA performance tips?**
```java
// ✅ Always use LAZY loading for @OneToMany
// ✅ Use JOIN FETCH only when needed
// ✅ Use projections for read-only queries (not full entities)
// ✅ @Transactional(readOnly=true) for queries (skips dirty checking)
// ✅ Use @BatchSize or @Fetch(SUBSELECT) to reduce N+1
// ✅ Set appropriate pool size (not too large/small)
// ✅ Use database-level indexes
// ✅ Avoid @GeneratedValue(AUTO) → use SEQUENCE or IDENTITY
// ✅ Bulk updates with @Modifying @Query instead of iterating
// ✅ Use native queries for complex reporting
```

**Q72: Bulk insert performance?**
```java
// BAD: individual saves in loop
for (User user : users) userRepo.save(user); // N queries

// GOOD: saveAll with batch settings
userRepo.saveAll(users); // one roundtrip with batching

// Config for batch inserts:
// spring.jpa.properties.hibernate.jdbc.batch_size=100
// spring.jpa.properties.hibernate.order_inserts=true
// spring.jpa.properties.hibernate.order_updates=true

// FASTEST: native batch insert
@Modifying
@Query(value = "INSERT INTO users (name, email) VALUES (:name, :email)", nativeQuery=true)
void batchInsert(@Param("name") String name, @Param("email") String email);
// Or use JdbcTemplate.batchUpdate() for pure JDBC batch
```

**Q73-Q100: Final Quick-fire Q&A**
```
Q73: DTO projection: interface with getters matched to JPQL aliases; Spring creates proxy
Q74: @Cacheable with custom key: @Cacheable(key="#user.id + ':' + #user.email")
Q75: Hibernate Statistics logging: log N+1 problems, query counts, cache hit rates
Q76: SQL injection prevention: always use parameterized queries; never string concatenation
Q77: @Transactional self-invocation issue: calling @Transactional method from same class skips proxy
Q78: Optimistic vs Pessimistic: optimistic=no DB lock (check version); pessimistic=SELECT FOR UPDATE
Q79: JPQL DELETE with JOIN: not supported in JPQL; use native query or IN subquery
Q80: Spring Data auditing: @EnableJpaAuditing + AuditorAware bean for auto created/updated by
Q81: Database trigger vs application logic: triggers hard to test/debug; prefer application logic
Q82: JSON columns in PostgreSQL: @JdbcTypeCode(SqlTypes.JSON) or @Type for JSON column
Q83: Cascade DELETE: DB-level (ON DELETE CASCADE) vs JPA-level (cascade=CascadeType.REMOVE)
Q84: Sequence generation strategy: SEQUENCE generates IDs in bulk (allocationSize=50 default)
Q85: @Column precision/scale: @Column(precision=10, scale=2) for BigDecimal columns
Q86: Spring Data Page vs Slice: Page has totalElements count; Slice is faster (no count query)
Q87: @NamedQuery vs @Query: NamedQuery = static on entity class; @Query = on repository method
Q88: DISTINCT in JPQL: SELECT DISTINCT u FROM User u JOIN FETCH u.orders to avoid duplicates
Q89: @Filter and @FilterDef: Hibernate filter for dynamic WHERE clause (multi-tenancy, soft delete)
Q90: Database timeout: query timeout with @QueryHints + @QueryHint(name=HINT_QUERY_TIMEOUT, value="5000")
Q91: Elasticsearch with Spring Boot: spring-boot-starter-data-elasticsearch + @Document
Q92: Spring Data Reactive: R2DBC for reactive SQL; ReactiveCrudRepository; no JDBC
Q93: @Async with @Transactional: async methods run in new thread = new transaction
Q94: Savepoints: NESTED propagation creates savepoint; rollback to savepoint not outer transaction
Q95: Connection leak detection: HikariCP leakDetectionThreshold; logs stack trace if connection held too long
Q96: Full-text search options: DB native (PostgreSQL FTS), Elasticsearch, Solr, Lucene
Q97: Partitioning strategy for time series: partition by date range (monthly/yearly)
Q98: Multi-tenancy: schema-per-tenant (separate schemas), row-per-tenant (tenant_id column)
Q99: @CreationTimestamp vs @CreatedDate: Hibernate vs Spring Data Auditing (both work)
Q100: Slow query log: enable in MySQL/PostgreSQL to find queries > threshold duration for optimization
```

---

*Strong DB skills = applications that don't fall over under load! 🗄️*
