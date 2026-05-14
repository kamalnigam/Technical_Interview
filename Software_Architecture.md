# 🏛️ Software Architecture, Tradeoffs, Antipatterns & Design Patterns — 100 Q&A

> Covers: Software Architecture Fundamentals, Architectural Styles, Design Patterns (GoF), Antipatterns, Tradeoffs, Quality Attributes, Distributed Systems, and more.

---

## 📚 Table of Contents

1. [Software Architecture Fundamentals (Q1–Q20)](#fundamentals)
2. [Architectural Styles & Patterns (Q21–40)](#architectural-styles)
3. [GoF Design Patterns (Q41–60)](#gof-patterns)
4. [Antipatterns (Q61–75)](#antipatterns)
5. [Tradeoffs & Quality Attributes (Q76–90)](#tradeoffs)
6. [Distributed Systems & Modern Architecture (Q91–100)](#distributed)

---

## 🏗️ Software Architecture Fundamentals (Q1–Q20) <a name="fundamentals"></a>

---

### Q1. What is Software Architecture?

**Answer:**
Software Architecture is the **high-level structure** of a software system, defining:
- The **components** (modules, services, layers)
- Their **relationships** and interactions
- The **principles and guidelines** governing their design and evolution

It serves as the **blueprint** for both the system and the project, balancing technical and business requirements.

> "Architecture is the set of decisions that are hard to change later." — Martin Fowler

---

### Q2. What is the difference between Software Architecture and Software Design?

**Answer:**

| Aspect | Software Architecture | Software Design |
|--------|----------------------|-----------------|
| Scope | High-level, system-wide | Low-level, component/module-level |
| Focus | Structure, components, interactions | Classes, algorithms, data structures |
| Audience | Stakeholders, teams | Developers |
| Change Cost | High (hard to change) | Lower (easier to refactor) |
| Examples | Microservices, Layered, Event-driven | Factory pattern, Singleton, SOLID |

---

### Q3. What are the key goals of Software Architecture?

**Answer:**
1. **Fulfilling functional requirements** — what the system must do
2. **Meeting quality attributes** — performance, scalability, security, maintainability
3. **Managing complexity** — decomposing large systems into manageable pieces
4. **Enabling change** — making the system easy to evolve
5. **Guiding the team** — providing a shared vision and constraints
6. **Risk reduction** — identifying and mitigating technical risks early

---

### Q4. What are Quality Attributes (Non-Functional Requirements)?

**Answer:**
Quality attributes define **how well** a system performs its functions. Common ones include:

| Attribute | Description |
|-----------|-------------|
| **Performance** | Response time, throughput |
| **Scalability** | Ability to handle increased load |
| **Availability** | Uptime, fault tolerance |
| **Security** | Protection against threats |
| **Maintainability** | Ease of change and bug fixing |
| **Testability** | Ease of testing components |
| **Reliability** | Consistent correct operation |
| **Interoperability** | Integration with other systems |
| **Portability** | Running on different platforms |
| **Observability** | Monitoring, logging, tracing |

---

### Q5. What is the C4 Model in Software Architecture?

**Answer:**
The **C4 Model** (by Simon Brown) provides 4 levels of abstraction for documenting software:

1. **Context (Level 1)** — Shows the system and its external users/systems
2. **Container (Level 2)** — Shows the high-level technical building blocks (apps, databases, microservices)
3. **Component (Level 3)** — Shows the internal components of each container
4. **Code (Level 4)** — Shows classes, functions (UML diagrams)

> Each level drills deeper into detail, suited for different audiences.

---

### Q6. What are Architectural Drivers?

**Answer:**
Architectural drivers are the **key factors** that shape architectural decisions:

1. **Functional Requirements** — core business capabilities the system must support
2. **Quality Attribute Requirements** — NFRs like performance, security
3. **Constraints** — budget, technology mandates, regulations, team skills
4. **Concerns** — cross-cutting issues like logging, error handling

> The architecture must satisfy these drivers without unnecessary complexity.

---

### Q7. What is the SOLID principle and how does it relate to architecture?

**Answer:**
SOLID is a set of 5 design principles that guide low-level design, but they also **influence architectural decisions**:

| Principle | Full Form | Meaning |
|-----------|-----------|---------|
| **S** | Single Responsibility | A class/module should have one reason to change |
| **O** | Open/Closed | Open for extension, closed for modification |
| **L** | Liskov Substitution | Subtypes must be substitutable for their base types |
| **I** | Interface Segregation | Many specific interfaces > one general interface |
| **D** | Dependency Inversion | Depend on abstractions, not concretions |

At the architectural level, these translate to:
- **Microservices** (SRP at service level)
- **Plugin architectures** (OCP)
- **Hexagonal architecture** (DIP)

---

### Q8. What is the difference between Coupling and Cohesion?

**Answer:**

| Concept | Definition | Goal |
|---------|-----------|------|
| **Coupling** | Degree of interdependence between modules | **Low coupling** (modules are independent) |
| **Cohesion** | Degree to which elements within a module belong together | **High cohesion** (focused, single purpose) |

**Low coupling + High cohesion = Well-designed system**

```
High Cohesion: UserService only handles user-related logic
Low Coupling:  UserService doesn't directly call OrderService internals
```

---

### Q9. What is Conway's Law?

**Answer:**
> "Organizations which design systems are constrained to produce designs which are copies of the communication structures of those organizations." — Melvin Conway (1967)

**In practice:** If you have 3 teams, you'll likely end up with 3 subsystems/services that mirror team boundaries.

**Inverse Conway Maneuver:** Deliberately organize teams around the desired architecture (e.g., microservices teams) to produce that architecture naturally.

---

### Q10. What is the difference between Horizontal and Vertical Scaling?

**Answer:**

| Type | Also Called | What it Does | Pros | Cons |
|------|------------|--------------|------|------|
| **Horizontal Scaling** | Scale Out | Add more machines/instances | Unlimited, fault-tolerant | Complex, needs load balancing |
| **Vertical Scaling** | Scale Up | Add more CPU/RAM to one machine | Simple, no code changes | Limited by hardware, single point of failure |

**Most modern architectures prefer horizontal scaling** via containerization (Docker/Kubernetes).

---

### Q11. What is Separation of Concerns (SoC)?

**Answer:**
Separation of Concerns is the principle of **dividing a system into distinct sections**, each addressing a separate concern (a specific functionality or responsibility).

**Examples:**
- **Layered Architecture:** Presentation, Business Logic, Data Access layers
- **MVC Pattern:** Model (data), View (UI), Controller (logic)
- **Microservices:** Each service owns one domain concern

**Benefits:** Maintainability, reusability, testability, parallel development

---

### Q12. What is the difference between Stateful and Stateless architecture?

**Answer:**

| Aspect | Stateful | Stateless |
|--------|----------|-----------|
| Session data | Stored on the server | Not stored (client sends all context) |
| Scalability | Harder (sticky sessions needed) | Easier (any instance can handle any request) |
| Example | Traditional web apps with server sessions | REST APIs with JWT tokens |
| Fault tolerance | Lower | Higher |

**REST APIs should be stateless** — each request contains all info needed to process it.

---

### Q13. What is a Monolith vs. a Distributed System?

**Answer:**

| Aspect | Monolith | Distributed System |
|--------|----------|-------------------|
| Deployment | Single deployable unit | Multiple services/nodes |
| Development | Simpler initially | Complex coordination |
| Scaling | Scale entire app | Scale individual services |
| Fault isolation | Low (one bug can crash all) | High (isolated failures) |
| Latency | Low (in-process calls) | Higher (network calls) |
| Examples | Traditional WAR apps | Microservices, SOA |

---

### Q14. What is the difference between synchronous and asynchronous communication?

**Answer:**

| Aspect | Synchronous | Asynchronous |
|--------|------------|--------------|
| Waiting | Caller waits for response | Caller continues immediately |
| Coupling | Tight (both must be available) | Loose (producer/consumer independent) |
| Examples | REST HTTP, gRPC | Message queues (Kafka, RabbitMQ), events |
| Failure impact | Cascading failures likely | More resilient |
| Use case | Real-time queries, CRUD | Long-running tasks, event streaming |

---

### Q15. What is the CAP Theorem?

**Answer:**
The **CAP Theorem** (Brewer's Theorem) states that a distributed system can only guarantee **2 out of 3** properties simultaneously:

- **C** — **Consistency**: Every read gets the most recent write
- **A** — **Availability**: Every request gets a (possibly stale) response
- **P** — **Partition Tolerance**: System continues despite network partitions

Since **network partitions are unavoidable** in distributed systems, the real choice is:
- **CP Systems** (Consistent + Partition Tolerant): HBase, ZooKeeper — sacrifice availability
- **AP Systems** (Available + Partition Tolerant): Cassandra, DynamoDB — sacrifice consistency

---

### Q16. What is a Domain-Driven Design (DDD)?

**Answer:**
**Domain-Driven Design** (by Eric Evans) is an approach that focuses the design on the **core business domain and domain logic**.

Key concepts:
- **Domain** — the business problem space
- **Bounded Context** — explicit boundary within which a model applies
- **Aggregate** — cluster of domain objects treated as a unit
- **Entity** — object with identity (e.g., User with ID)
- **Value Object** — immutable object without identity (e.g., Money, Address)
- **Repository** — abstraction for data access
- **Domain Events** — events that signal something happened in the domain
- **Ubiquitous Language** — shared language between developers and domain experts

---

### Q17. What is a Bounded Context?

**Answer:**
A **Bounded Context** is a **conceptual boundary** within which a domain model is consistent and well-defined.

**Example:** In an e-commerce system:
- **Order Context:** "Customer" = who placed an order (name, address)
- **Support Context:** "Customer" = who raised a ticket (ticket history)
- **Marketing Context:** "Customer" = segmentation/preferences

Each context has its own model of "Customer" — they are isolated and communicate through well-defined contracts.

---

### Q18. What are Architectural Tactics?

**Answer:**
Architectural **tactics** are design decisions that directly affect the achievement of a quality attribute:

| Quality Attribute | Example Tactics |
|------------------|----------------|
| Performance | Caching, connection pooling, async processing |
| Availability | Redundancy, health monitoring, failover |
| Security | Encryption, authentication, authorization |
| Scalability | Load balancing, horizontal scaling, partitioning |
| Maintainability | Modularization, code reviews, documentation |

> Tactics are the **building blocks** of architectural patterns.

---

### Q19. What is the difference between Architecture Patterns and Design Patterns?

**Answer:**

| Aspect | Architectural Patterns | Design Patterns (GoF) |
|--------|----------------------|----------------------|
| Scope | Entire system or large subsystem | Individual class/component level |
| Examples | MVC, Microservices, Event-Driven | Singleton, Observer, Factory |
| Impact | Technology stack, team structure | Code structure, reusability |
| Visibility | High — visible to all stakeholders | Low — internal implementation detail |

---

### Q20. What is Technical Debt?

**Answer:**
**Technical Debt** is the **implied cost** of future rework caused by choosing an easy (but limited) solution now instead of a better approach that would take longer.

**Types:**
- **Deliberate** — consciously taking shortcuts to meet deadlines
- **Inadvertent** — poor practices due to lack of knowledge
- **Bit rot** — good code that becomes outdated over time

**Managing Technical Debt:**
- Regular refactoring sprints
- Code reviews
- Definition of Done standards
- Architecture reviews
- Continuous improvement culture

---

## 🏛️ Architectural Styles & Patterns (Q21–Q40) <a name="architectural-styles"></a>

---

### Q21. What is Layered (N-Tier) Architecture?

**Answer:**
Layered architecture organizes the system into **horizontal layers**, each with a specific role. Each layer only communicates with the layer directly below it.

```
┌────────────────────────┐
│  Presentation Layer    │  (UI, API controllers)
├────────────────────────┤
│  Business Logic Layer  │  (Domain logic, services)
├────────────────────────┤
│  Data Access Layer     │  (Repositories, DAOs)
├────────────────────────┤
│  Database Layer        │  (SQL, NoSQL)
└────────────────────────┘
```

**Pros:** Separation of concerns, easy to understand  
**Cons:** Performance overhead, tendency to become a "Big Ball of Mud," layers can become dumbed-down pass-throughs

---

### Q22. What is Microservices Architecture?

**Answer:**
Microservices is an architectural style where an application is built as a **collection of small, independently deployable services**, each:
- Running in its own process
- Communicating via APIs (REST, gRPC) or messages (Kafka)
- Owning its own database
- Focused on a single business capability

**Pros:** Independent deployment, scalability per service, technology diversity, fault isolation  
**Cons:** Distributed systems complexity, network latency, data consistency challenges, operational overhead

---

### Q23. What is an Event-Driven Architecture (EDA)?

**Answer:**
Event-Driven Architecture is a pattern where components **communicate by producing and consuming events** (asynchronously).

**Key components:**
- **Event Producer** — publishes events (e.g., "OrderPlaced")
- **Event Broker** — routes events (e.g., Kafka, RabbitMQ)
- **Event Consumer** — subscribes to and processes events

**Patterns within EDA:**
- Event Notification
- Event-Carried State Transfer
- Event Sourcing
- CQRS

**Pros:** Loose coupling, scalability, resilience  
**Cons:** Eventual consistency, harder to debug, event ordering challenges

---

### Q24. What is the CQRS Pattern?

**Answer:**
**Command Query Responsibility Segregation (CQRS)** separates **read** (query) and **write** (command) operations into different models.

```
Write Side (Commands):            Read Side (Queries):
  - CreateOrder                    - GetOrderById
  - UpdateOrder                    - ListOrders
  - DeleteOrder                    - OrderSummary
      ↓                                ↓
  Write DB (normalized)         Read DB (denormalized/view)
```

**Why?**
- Read and write workloads have different performance/scaling needs
- Read models can be optimized for specific queries
- Enables Event Sourcing integration

**Cons:** Eventual consistency between read and write stores, increased complexity

---

### Q25. What is Event Sourcing?

**Answer:**
**Event Sourcing** stores the **state changes** of an entity as a sequence of events, rather than storing just the current state.

```
Traditional: user = { name: "Alice", balance: 100 }

Event Sourced:
  [AccountOpened(balance: 500)]
  [MoneyWithdrawn(amount: 200)]
  [MoneyDeposited(amount: 100)]
  [MoneyWithdrawn(amount: 300)]
  → Current balance: 100 (replayed from events)
```

**Benefits:**
- Complete audit trail
- Time-travel debugging
- Replay events to rebuild state
- Natural fit with CQRS

**Challenges:**
- Event schema evolution
- Query complexity
- Storage growth over time

---

### Q26. What is Service-Oriented Architecture (SOA)?

**Answer:**
**SOA** is an architectural style where software is structured as a collection of **interoperable services** communicating over a network via standard protocols (SOAP, WSDL, ESB).

| Aspect | SOA | Microservices |
|--------|-----|---------------|
| Service size | Larger, coarse-grained | Smaller, fine-grained |
| Communication | ESB (Enterprise Service Bus) | Direct API or message broker |
| Data | Shared database common | Each service owns its DB |
| Governance | Centralized | Decentralized |
| Technology | Often standardized (SOAP/WSDL) | Polyglot |

---

### Q27. What is Hexagonal Architecture (Ports and Adapters)?

**Answer:**
Also known as **Ports and Adapters** (by Alistair Cockburn), this pattern isolates the **core domain logic** from external systems.

```
         [REST API Adapter]
              ↓
[Port] ← [Core Domain] → [Port]
              ↑
         [DB Adapter]
```

- **Port** — Interface (inbound: API; outbound: DB)
- **Adapter** — Implementation of a port (REST controller, JPA repository)
- **Core** — Pure business logic, framework-free

**Benefits:** Testability (swap adapters in tests), technology independence, clear boundaries

---

### Q28. What is Clean Architecture?

**Answer:**
**Clean Architecture** (by Robert C. Martin) organizes code into **concentric layers** where dependencies point **inward** only:

```
┌──────────────────────────────┐
│  Frameworks & Drivers        │  (outermost: Web, DB, UI)
│  ┌──────────────────────┐    │
│  │  Interface Adapters  │    │  (Controllers, Presenters, Gateways)
│  │  ┌────────────────┐  │    │
│  │  │  Use Cases     │  │    │  (Application business rules)
│  │  │  ┌──────────┐  │  │    │
│  │  │  │ Entities │  │  │    │  (Enterprise business rules - innermost)
│  │  │  └──────────┘  │  │    │
│  │  └────────────────┘  │    │
│  └──────────────────────┘    │
└──────────────────────────────┘
```

**The Dependency Rule:** Source code dependencies must point **inward** only. Inner layers know nothing about outer layers.

---

### Q29. What is the Strangler Fig Pattern?

**Answer:**
The **Strangler Fig Pattern** (by Martin Fowler) is a migration strategy for **gradually replacing a legacy monolith** with microservices.

**Process:**
1. New features are built as microservices
2. A **facade/proxy** routes requests to either the monolith or new services
3. Existing functionality is **incrementally migrated** to new services
4. Eventually, the monolith is "strangled" (retired)

```
Client → [Facade/Proxy] → Legacy Monolith (shrinking)
                        → New Microservice A
                        → New Microservice B
```

**Benefit:** Zero big-bang rewrite risk; continuous delivery during migration

---

### Q30. What is the Saga Pattern?

**Answer:**
The **Saga Pattern** manages **distributed transactions** across multiple microservices without a two-phase commit.

**Two types:**
1. **Choreography-based Saga** — Services publish events; each service listens and reacts
2. **Orchestration-based Saga** — A central **Saga Orchestrator** coordinates the steps

**Example (Order Saga):**
```
1. Order Service → creates order (PENDING)
2. Payment Service → reserves payment
3. Inventory Service → reserves stock
4. Shipping Service → schedules delivery
5. Order Service → confirms order (CONFIRMED)

If step 3 fails → compensating transactions:
  - Payment Service → releases reservation
  - Order Service → cancels order
```

---

### Q31. What is the API Gateway Pattern?

**Answer:**
An **API Gateway** is a single entry point for all clients, sitting in front of microservices.

**Responsibilities:**
- Request routing
- Authentication/Authorization
- Rate limiting
- SSL termination
- Request/Response transformation
- Load balancing
- Caching
- Logging and monitoring

```
Client → [API Gateway] → Service A
                       → Service B
                       → Service C
```

**Examples:** AWS API Gateway, Kong, NGINX, Apigee

---

### Q32. What is the Backend for Frontend (BFF) Pattern?

**Answer:**
**BFF** creates a **dedicated backend** for each type of frontend (mobile, web, third-party), tailored to its specific needs.

```
Mobile App   → [Mobile BFF]  → Microservices
Web Browser  → [Web BFF]     → Microservices
Partner API  → [Partner BFF] → Microservices
```

**Why?** Different frontends have different data needs and response formats. A BFF optimizes per client.

**Cons:** Code duplication across BFFs if not managed carefully

---

### Q33. What is the Sidecar Pattern?

**Answer:**
The **Sidecar Pattern** attaches a **helper container/process** alongside a main application component to provide supporting features.

```
[Pod]
 ├── [Main App Container]
 └── [Sidecar Container] → handles logging, monitoring, security, service mesh
```

**Use cases:**
- Service mesh (Envoy proxy in Istio)
- Log aggregation
- Configuration updates
- TLS termination
- Health monitoring

**Benefit:** The main app doesn't need to implement cross-cutting concerns — the sidecar handles them.

---

### Q34. What is the Circuit Breaker Pattern?

**Answer:**
The **Circuit Breaker** prevents cascading failures in distributed systems by **stopping calls to a failing service** temporarily.

**States:**
```
CLOSED → (normal operation)
  ↓ (failure threshold exceeded)
OPEN → (fast-fail, no calls to service)
  ↓ (after timeout)
HALF-OPEN → (allow one test request)
  ↓ (success) → CLOSED
  ↓ (failure) → OPEN
```

**Libraries:** Resilience4j (Java), Polly (.NET), Hystrix (Netflix, deprecated)

---

### Q35. What is the Bulkhead Pattern?

**Answer:**
The **Bulkhead Pattern** (inspired by ship compartments) **isolates failures** by partitioning resources for different consumers.

```
Without Bulkhead:  One slow service uses all threads → all services suffer
With Bulkhead:     Thread pool A for Service X
                   Thread pool B for Service Y
                   → Service X slowness only affects pool A
```

**Implementation:** Separate thread pools, separate connection pools, separate semaphores per service

---

### Q36. What is the Outbox Pattern?

**Answer:**
The **Outbox Pattern** solves the **dual-write problem** — atomically saving a database record AND publishing a message/event.

**Problem:** Writing to DB and publishing to message broker are two separate operations → can fail independently.

**Solution:**
1. Write business data + event to an **outbox table** in the **same DB transaction**
2. A **message relay/poller** reads the outbox and publishes to the message broker
3. Delete/mark the outbox entry as processed

```
[Service] → [DB Transaction] → [business_table]
                             → [outbox_table]

[Message Relay] → reads outbox → publishes to Kafka
```

---

### Q37. What is the CQRS + Event Sourcing combo?

**Answer:**
CQRS and Event Sourcing are often used together:

- **Event Sourcing** — Write side stores events (not current state)
- **CQRS** — Events are replayed/projected into **read models** optimized for queries

```
Command → [Command Handler] → [Event Store] (sequence of events)
                                    ↓ (event projection)
                              [Read Model DB] ← Query
```

**Benefits:**
- Complete audit log (Event Sourcing)
- Optimized read models (CQRS)
- Temporal queries (what was the state at time T?)

**Challenges:** Complexity, eventual consistency, event schema evolution

---

### Q38. What is Service Mesh?

**Answer:**
A **Service Mesh** is an infrastructure layer that handles **service-to-service communication** in microservices via sidecar proxies.

**Capabilities:**
- Traffic management (routing, retries, timeouts)
- Security (mTLS between services)
- Observability (distributed tracing, metrics)
- Circuit breaking
- Load balancing

**Architecture:**
- **Data Plane** — Sidecar proxies (Envoy) alongside each service
- **Control Plane** — Manages and configures proxies (Istio, Linkerd)

---

### Q39. What is the Pipe and Filter Architecture?

**Answer:**
**Pipe and Filter** breaks a process into a sequence of **independent processing steps (filters)** connected by **channels (pipes)**.

```
Input → [Filter 1] → pipe → [Filter 2] → pipe → [Filter 3] → Output
```

**Examples:**
- Unix shell pipelines: `cat file | grep "error" | sort | uniq`
- ETL pipelines
- Image processing pipelines
- Compiler stages (lexer → parser → semantic analyzer → code generator)

**Benefits:** Reusability, parallel processing, easy to add/remove filters

---

### Q40. What is Space-Based Architecture?

**Answer:**
**Space-Based Architecture** (also called Tuple Space) is designed for **high scalability** by removing the central database as a bottleneck.

**Key elements:**
- **Processing Units** — self-sufficient application instances with in-memory data
- **Virtualized Middleware** — messaging, data replication between units
- **Data Pumps** — asynchronously sync to persistent storage

**Use case:** High-concurrency, high-throughput applications (betting, trading platforms)

**Examples:** JavaSpaces, GigaSpaces, Apache Ignite

---

## 🎨 GoF Design Patterns (Q41–Q60) <a name="gof-patterns"></a>

---

### Q41. What are the three categories of GoF Design Patterns?

**Answer:**
The **Gang of Four (GoF)** book "Design Patterns" (1994) categorizes 23 patterns into 3 groups:

| Category | Purpose | Examples |
|----------|---------|---------|
| **Creational** | Object creation mechanisms | Singleton, Factory Method, Abstract Factory, Builder, Prototype |
| **Structural** | Composing classes/objects | Adapter, Bridge, Composite, Decorator, Facade, Flyweight, Proxy |
| **Behavioral** | Communication between objects | Strategy, Observer, Command, Iterator, Template Method, Chain of Responsibility, State, Visitor, Mediator, Memento, Interpreter |

---

### Q42. What is the Singleton Pattern? When is it problematic?

**Answer:**
**Singleton** ensures a class has **only one instance** and provides a global access point.

```java
public class Singleton {
    private static volatile Singleton instance;
    private Singleton() {}
    
    public static Singleton getInstance() {
        if (instance == null) {
            synchronized (Singleton.class) {
                if (instance == null) instance = new Singleton();
            }
        }
        return instance;
    }
}
```

**When it's problematic:**
- **Global state** — causes hidden dependencies
- **Testing** — hard to mock/replace
- **Concurrency** — must be carefully implemented
- **Violates SRP** — manages its own lifecycle + does its job
- **Anti-pattern** in many contexts — prefer dependency injection

---

### Q43. What is the Factory Method Pattern vs. Abstract Factory?

**Answer:**

| Aspect | Factory Method | Abstract Factory |
|--------|---------------|-----------------|
| Level | Single product | Family of related products |
| Creator | Subclass decides which class to create | Factory interface creates product families |
| Use case | One product type, multiple variants | Multiple product types that must work together |

**Factory Method:**
```java
interface Logger { void log(String msg); }
class FileLogger implements Logger { ... }
class ConsoleLogger implements Logger { ... }

abstract class App {
    abstract Logger createLogger(); // Factory Method
}
```

**Abstract Factory:**
```java
interface GUIFactory {
    Button createButton();
    Checkbox createCheckbox();
}
class WindowsFactory implements GUIFactory { ... }
class MacFactory implements GUIFactory { ... }
```

---

### Q44. What is the Builder Pattern? When should you use it?

**Answer:**
**Builder** separates the construction of a complex object from its representation.

```java
Pizza pizza = new Pizza.Builder("Large")
    .cheese(true)
    .pepperoni(true)
    .mushrooms(false)
    .build();
```

**Use when:**
- Object has many optional parameters (avoids telescoping constructors)
- Complex step-by-step construction is needed
- Want immutable objects

**Real-world examples:** `StringBuilder`, `Stream.Builder`, Lombok's `@Builder`, `HttpClient.Builder`

---

### Q45. What is the Adapter Pattern?

**Answer:**
**Adapter** allows incompatible interfaces to work together. It wraps an existing class and provides the interface expected by the client.

```
Client → [Target Interface] → [Adapter] → [Adaptee (incompatible class)]
```

```java
// Adaptee has: void specificRequest()
// Target needs: void request()

class Adapter implements Target {
    private Adaptee adaptee;
    public void request() {
        adaptee.specificRequest(); // translates
    }
}
```

**Real-world examples:** `Arrays.asList()`, JDBC drivers, power adapters

---

### Q46. What is the Decorator Pattern?

**Answer:**
**Decorator** attaches additional responsibilities to an object **dynamically** without changing its class.

```java
// Base component
interface Coffee { double getCost(); String getDescription(); }

class SimpleCoffee implements Coffee { ... }

// Decorator
class MilkDecorator implements Coffee {
    private Coffee coffee;
    public double getCost() { return coffee.getCost() + 0.25; }
    public String getDescription() { return coffee.getDescription() + ", milk"; }
}

// Usage
Coffee coffee = new MilkDecorator(new SugarDecorator(new SimpleCoffee()));
```

**Real-world examples:** Java I/O streams (`BufferedReader`, `InputStreamReader`), Servlet filters

---

### Q47. What is the Facade Pattern?

**Answer:**
**Facade** provides a **simplified interface** to a complex subsystem.

```java
// Complex subsystems
class CPU { void freeze() {} void jump(long position) {} void execute() {} }
class Memory { void load(long position, byte[] data) {} }
class HardDrive { byte[] read(long lba, int size) { return null; } }

// Facade
class ComputerFacade {
    public void start() {
        cpu.freeze();
        memory.load(0, hardDrive.read(0, 1024));
        cpu.jump(0);
        cpu.execute();
    }
}

// Client only calls: computer.start()
```

**Use case:** Library wrappers, framework entry points, API clients

---

### Q48. What is the Proxy Pattern and its types?

**Answer:**
**Proxy** provides a surrogate/placeholder for another object to control access.

**Types:**

| Type | Purpose | Example |
|------|---------|---------|
| **Virtual Proxy** | Lazy initialization of expensive objects | Loading large images on demand |
| **Remote Proxy** | Represents object in different address space | RMI stubs |
| **Protection Proxy** | Access control | Security check before method call |
| **Caching Proxy** | Cache results | HTTP proxy cache |
| **Logging Proxy** | Intercept and log calls | AOP-based logging |

---

### Q49. What is the Observer Pattern?

**Answer:**
**Observer** defines a **one-to-many dependency** so that when one object (Subject) changes state, all dependents (Observers) are notified automatically.

```java
interface Observer { void update(String event); }

class EventBus { // Subject
    private List<Observer> observers = new ArrayList<>();
    
    public void subscribe(Observer o) { observers.add(o); }
    public void publish(String event) {
        observers.forEach(o -> o.update(event));
    }
}
```

**Real-world examples:**
- Event listeners in Java/JavaScript
- MVC pattern (Model notifies Views)
- Reactive programming (RxJava, Project Reactor)
- Spring ApplicationEventPublisher

---

### Q50. What is the Strategy Pattern?

**Answer:**
**Strategy** defines a family of algorithms, encapsulates each one, and makes them interchangeable.

```java
interface SortStrategy { void sort(int[] data); }

class BubbleSort implements SortStrategy { ... }
class QuickSort implements SortStrategy { ... }
class MergeSort implements SortStrategy { ... }

class Sorter {
    private SortStrategy strategy;
    public Sorter(SortStrategy strategy) { this.strategy = strategy; }
    public void sort(int[] data) { strategy.sort(data); }
}

// Usage
Sorter sorter = new Sorter(new QuickSort());
sorter.sort(data);
```

**Use when:** Multiple algorithms/behaviors that can be swapped at runtime

---

### Q51. What is the Command Pattern?

**Answer:**
**Command** encapsulates a request as an object, allowing parameterization, queuing, logging, and undo operations.

```java
interface Command { void execute(); void undo(); }

class TurnOnTV implements Command {
    private TV tv;
    public void execute() { tv.turnOn(); }
    public void undo() { tv.turnOff(); }
}

class RemoteControl {
    private Command command;
    public void setCommand(Command c) { this.command = c; }
    public void pressButton() { command.execute(); }
    public void pressUndo() { command.undo(); }
}
```

**Use cases:** Undo/redo, macros, transactional operations, task queues

---

### Q52. What is the Template Method Pattern?

**Answer:**
**Template Method** defines the **skeleton of an algorithm** in a base class, deferring some steps to subclasses.

```java
abstract class DataMiner {
    // Template method
    public final void mine() {
        openFile();
        extractData();
        parseData();     // abstract — subclass decides
        analyzeData();   // abstract
        sendReport();
        closeFile();
    }
    abstract void extractData();
    abstract void analyzeData();
}

class CSVMiner extends DataMiner {
    void extractData() { /* CSV parsing */ }
    void analyzeData() { /* CSV analysis */ }
}
```

**Difference from Strategy:** Template Method uses inheritance; Strategy uses composition.

---

### Q53. What is the Chain of Responsibility Pattern?

**Answer:**
**Chain of Responsibility** passes a request along a chain of handlers. Each handler either processes it or passes it to the next.

```java
abstract class Handler {
    protected Handler next;
    public void setNext(Handler next) { this.next = next; }
    public abstract void handle(Request request);
}

class AuthHandler extends Handler {
    public void handle(Request r) {
        if (!r.isAuthenticated()) { /* reject */ }
        else if (next != null) next.handle(r);
    }
}
```

**Real-world examples:**
- Java Servlet Filters
- Spring Security filter chain
- Exception handling chains
- Middleware pipelines (Express.js)

---

### Q54. What is the State Pattern?

**Answer:**
**State** allows an object to **alter its behavior** when its internal state changes. The object appears to change its class.

```java
interface TrafficLightState { void handle(TrafficLight context); }

class RedState implements TrafficLightState {
    public void handle(TrafficLight c) {
        System.out.println("RED — Stop");
        c.setState(new GreenState());
    }
}
// Similar: GreenState, YellowState

class TrafficLight {
    private TrafficLightState state = new RedState();
    public void setState(TrafficLightState s) { state = s; }
    public void change() { state.handle(this); }
}
```

---

### Q55. What is the Composite Pattern?

**Answer:**
**Composite** lets you compose objects into **tree structures** to represent part-whole hierarchies. Clients treat individual objects and compositions uniformly.

```java
interface FileSystemItem { void print(String indent); }

class File implements FileSystemItem {
    public void print(String indent) { System.out.println(indent + name); }
}

class Directory implements FileSystemItem {
    private List<FileSystemItem> children = new ArrayList<>();
    public void add(FileSystemItem item) { children.add(item); }
    public void print(String indent) {
        System.out.println(indent + name);
        children.forEach(c -> c.print(indent + "  "));
    }
}
```

**Use cases:** File systems, UI component trees, organization charts, XML/JSON trees

---

### Q56. What is the Flyweight Pattern?

**Answer:**
**Flyweight** minimizes memory usage by **sharing common state** among many objects.

**Intrinsic state** (shared) vs. **Extrinsic state** (unique per object):

```java
class TreeType { // Flyweight (shared)
    String name, color;
    Texture texture;
    void draw(int x, int y) { /* draw at position */ }
}

class Tree { // Context
    int x, y;
    TreeType type; // shared
}
// 1 million trees share a few TreeType objects
```

**Real-world examples:** Java `String.intern()`, `Integer.valueOf()` cache (-128 to 127), character objects in text editors

---

### Q57. What is the Bridge Pattern?

**Answer:**
**Bridge** decouples an abstraction from its implementation so both can vary independently.

```
Abstraction ──────── Implementor (interface)
     |                     |
RefinedAbstraction    ConcreteImplementor
```

```java
interface DrawingAPI { void drawCircle(int x, int y, int radius); }
class DirectXDrawing implements DrawingAPI { ... }
class OpenGLDrawing implements DrawingAPI { ... }

abstract class Shape {
    protected DrawingAPI api;
    Shape(DrawingAPI api) { this.api = api; }
    abstract void draw();
}
class Circle extends Shape {
    void draw() { api.drawCircle(x, y, radius); }
}
```

---

### Q58. What is the Mediator Pattern?

**Answer:**
**Mediator** defines an object that **encapsulates how a set of objects interact**, promoting loose coupling.

```
Without mediator: A ↔ B ↔ C ↔ D (all know each other)
With mediator:    A → [Mediator] ← B
                  C → [Mediator] ← D
```

**Real-world examples:**
- Air Traffic Control (ATC) — aircraft don't talk to each other, only to ATC
- Chat rooms (users send to room, room distributes)
- Java `java.util.Timer`
- Spring's `ApplicationEventPublisher`

---

### Q59. What is the Visitor Pattern?

**Answer:**
**Visitor** lets you add further operations to objects without modifying them, by separating the algorithm from the object structure.

```java
interface ShapeVisitor { 
    void visit(Circle c); 
    void visit(Rectangle r); 
}

class AreaCalculator implements ShapeVisitor {
    public void visit(Circle c) { area = Math.PI * c.radius * c.radius; }
    public void visit(Rectangle r) { area = r.width * r.height; }
}

interface Shape { void accept(ShapeVisitor visitor); }
class Circle implements Shape {
    public void accept(ShapeVisitor v) { v.visit(this); }
}
```

**Use when:** Need to add new operations frequently to a stable object hierarchy

---

### Q60. What is the Memento Pattern?

**Answer:**
**Memento** captures and externalizes an object's **internal state** so it can be restored later (undo/rollback).

**Participants:**
- **Originator** — creates and restores mementos
- **Memento** — stores the state snapshot
- **Caretaker** — keeps mementos but doesn't inspect them

```java
class Editor { // Originator
    private String text;
    public EditorMemento save() { return new EditorMemento(text); }
    public void restore(EditorMemento m) { text = m.getText(); }
}

class History { // Caretaker
    private Stack<EditorMemento> history = new Stack<>();
    public void push(EditorMemento m) { history.push(m); }
    public EditorMemento pop() { return history.pop(); }
}
```

---

## 🚨 Antipatterns (Q61–Q75) <a name="antipatterns"></a>

---

### Q61. What is an Antipattern?

**Answer:**
An **antipattern** is a commonly used but **ineffective or counterproductive** solution to a recurring problem.

Unlike patterns (best practices), antipatterns describe:
- What NOT to do
- Why it's harmful
- The **root cause** (often temptation or ignorance)
- The **refactored solution** (how to fix it)

**Key antipattern categories:**
- Software Architecture antipatterns
- Object-Oriented Design antipatterns
- Management antipatterns
- Testing antipatterns

---

### Q62. What is the "Big Ball of Mud" antipattern?

**Answer:**
**Big Ball of Mud** is a system with **no recognizable structure** — spaghetti code, haphazardly structured, sprawling, inconsistent.

**Symptoms:**
- No separation of concerns
- Everything depends on everything
- Impossible to understand without years of experience
- Changes break unexpected parts of the system

**Causes:**
- Pressure for quick delivery
- No architecture governance
- Lack of refactoring discipline
- Accumulation of technical debt

**Solution:** Gradual refactoring, identify bounded contexts, apply strangler fig pattern

---

### Q63. What is the "God Object" (God Class) antipattern?

**Answer:**
A **God Object** is a class that **knows too much or does too much** — a single class that controls most of the system.

**Symptoms:**
```java
class Application {
    void handleUserLogin() { ... }
    void processPayment() { ... }
    void sendEmail() { ... }
    void generateReport() { ... }
    void manageInventory() { ... }
    // 500+ methods
}
```

**Problems:** Violates SRP, impossible to test, creates tight coupling, merge conflicts

**Solution:** Decompose into specialized classes/services, apply SRP

---

### Q64. What is the "Golden Hammer" antipattern?

**Answer:**
**Golden Hammer** (or "Law of the Instrument") occurs when a familiar technology is applied to **every problem regardless of fit**.

> "If all you have is a hammer, everything looks like a nail."

**Examples:**
- Using a relational database for every data model (when document/graph DB would fit better)
- Applying microservices to every project regardless of size
- Using message queues even for simple synchronous operations
- Over-using design patterns when simpler code would suffice

**Solution:** Evaluate the right tool for each problem, expand the team's technology toolkit

---

### Q65. What is the "Spaghetti Code" antipattern?

**Answer:**
**Spaghetti Code** has a **complex and tangled control flow**, resembling strands of spaghetti — hard to follow, impossible to maintain.

**Symptoms:**
- Deeply nested conditions and loops
- Excessive GOTOs (in older code)
- No clear structure or flow
- Business logic scattered everywhere

**Causes:** Quick fixes, no design, copy-paste coding, poor understanding of the language

**Solution:** Refactor with clear methods, apply SOLID, use design patterns, code reviews

---

### Q66. What is the "Lasagna Code" antipattern?

**Answer:**
**Lasagna Code** has **too many layers** — each layer adds minimal value, making the code unnecessarily complex.

**Symptoms:**
- Method calls pass through 10+ layers without transformation
- Every class is wrapped by another class for no reason
- Simple operation requires navigation through many files

**Example:**
```
Controller → Service → Manager → Handler → Processor → DAO → Repository
(each just delegates to the next with no logic added)
```

**Solution:** Flatten unnecessary layers, follow YAGNI (You Aren't Gonna Need It)

---

### Q67. What is the "Distributed Monolith" antipattern?

**Answer:**
A **Distributed Monolith** looks like microservices but behaves like a monolith — you have **the complexity of distributed systems without their benefits**.

**Symptoms:**
- Services must be deployed together (shared deployment)
- Services share a database schema
- One service change requires changes in many others
- Not independently scalable
- Services call each other synchronously in long chains

**Causes:** Splitting a monolith along the wrong boundaries, shared databases, no proper API contracts

**Solution:** Apply DDD bounded contexts, separate databases per service, use async communication

---

### Q68. What is the "Chatty Services" antipattern?

**Answer:**
**Chatty Services** make **too many fine-grained network calls** to accomplish a task, causing performance degradation.

**Example:**
```
Client makes 20 sequential HTTP calls to assemble one page
→ Each call: 50ms network latency
→ Total: 1 second wasted just on network overhead
```

**Solutions:**
- **API Composition/Aggregation** — one call returns composite data
- **GraphQL** — client specifies exactly what data it needs
- **Batch APIs** — batch multiple operations in one call
- **BFF Pattern** — backend aggregates for the specific client's needs

---

### Q69. What is the "Anemic Domain Model" antipattern?

**Answer:**
**Anemic Domain Model** (coined by Martin Fowler) occurs when domain objects are just **data containers (DTOs)** with no behavior — all logic lives in service classes.

**Antipattern (Anemic):**
```java
class Order {
    private List<OrderItem> items;
    private BigDecimal total;
    // Only getters/setters, no business logic
}

class OrderService {
    void calculateTotal(Order order) { ... }
    void validateOrder(Order order) { ... }
    void applyDiscount(Order order) { ... }
}
```

**Rich Domain Model (correct):**
```java
class Order {
    public void addItem(OrderItem item) { ... }
    public BigDecimal calculateTotal() { ... }
    public void applyDiscount(Discount discount) { ... }
}
```

**Problem:** Violates OOP principles, business logic scattered, hard to understand domain

---

### Q70. What is the "Premature Optimization" antipattern?

**Answer:**
**Premature Optimization** is the practice of optimizing code **before knowing if it's a bottleneck**, adding complexity without proven benefit.

> "Premature optimization is the root of all evil." — Donald Knuth

**Problems:**
- Makes code harder to read/maintain
- Wastes development time
- Optimizes the wrong things (not actual bottlenecks)
- Creates micro-optimizations that compilers often do anyway

**Solution:**
1. Write clean, correct code first
2. Measure with profiling tools
3. Identify actual bottlenecks
4. Optimize only what matters

---

### Q71. What is the "Resume-Driven Development" antipattern?

**Answer:**
**Resume-Driven Development (RDD)** occurs when **technology choices are made to enhance developers' resumes** rather than solve actual problems.

**Examples:**
- Adding microservices, Kubernetes, Kafka to a small internal tool with 100 users
- Using blockchain for a simple database use case
- Choosing trendy but immature frameworks over proven solutions

**Problems:**
- Unnecessary complexity
- High operational overhead
- Poor fit for the actual problem
- Future maintainers struggle with over-engineered system

**Solution:** Choose technology based on requirements, constraints, and team expertise — not trends

---

### Q72. What is "Over-Engineering"?

**Answer:**
**Over-Engineering** is designing a solution that is **far more complex than the problem requires** — solving problems you don't have yet.

**Manifestations:**
- Building a distributed system for a 10-user app
- Adding caching for data that changes every request
- Creating 15 abstraction layers for a CRUD app
- Applying CQRS/Event Sourcing to a simple app

**Root causes:**
- YAGNI violations ("You Aren't Gonna Need It")
- Fear of future requirements
- Resume-driven development
- Applying patterns for their own sake

**Solution:** YAGNI, KISS (Keep It Simple, Stupid), solve today's problems

---

### Q73. What is the "Magic Numbers" antipattern?

**Answer:**
**Magic Numbers** are hard-coded numeric (or string) values with **no explanation of their meaning**.

**Antipattern:**
```java
if (user.getAge() >= 18) { ... }
double price = quantity * 19.99 * 1.08;
Thread.sleep(3000);
```

**Good practice:**
```java
private static final int LEGAL_AGE = 18;
private static final double UNIT_PRICE = 19.99;
private static final double TAX_RATE = 1.08;
private static final long RETRY_DELAY_MS = 3000;
```

**Problems:** Unclear intent, hard to change consistently, bugs when same value used in multiple places

---

### Q74. What is the "Lava Flow" antipattern?

**Answer:**
**Lava Flow** describes **dead code and poorly designed code** that has solidified over time and is too risky to remove (like hardened lava).

**Symptoms:**
- Code with comments like "// Don't touch this!"
- Old code paths that nobody knows if they're still used
- Commented-out code blocks preserved "just in case"
- Variables and functions that exist but are never called

**Root cause:** Original developer left, fear of breaking things, no tests

**Solution:**
- Code coverage analysis
- Feature flags to safely remove code
- Comprehensive test suite to enable safe refactoring

---

### Q75. What is the "Copy-Paste Programming" antipattern?

**Answer:**
**Copy-Paste Programming** (also "Shotgun Surgery") is the practice of **duplicating code** rather than creating reusable abstractions.

**Problems:**
- DRY violation (Don't Repeat Yourself)
- Bugs fixed in one place but not others
- Inconsistent behavior across duplicated code
- Code bloat

**Example:**
```java
// Copied 5 times with slight variations
double calculateTax(double amount) {
    return amount * 0.18; // What if tax rate changes?
}
```

**Solution:**
- Extract to methods, classes, or utilities
- Apply DRY principle
- Code reviews to catch duplication
- Automated duplicate detection tools (SonarQube)

---

## ⚖️ Tradeoffs & Quality Attributes (Q76–Q90) <a name="tradeoffs"></a>

---

### Q76. What is the fundamental architecture tradeoff?

**Answer:**
Every architectural decision involves **tradeoffs** — improving one quality attribute often degrades another.

**Common tradeoffs:**

| If you optimize for... | You often sacrifice... |
|-----------------------|----------------------|
| Performance | Maintainability (complex optimizations) |
| Scalability | Consistency (eventual consistency) |
| Security | Performance (encryption overhead) |
| Flexibility | Simplicity |
| Consistency | Availability (CAP theorem) |
| Autonomy (microservices) | Simplicity, data consistency |

> "There are no right answers, only tradeoffs." — Every experienced architect

---

### Q77. What is the Consistency vs. Availability tradeoff in distributed systems?

**Answer:**
Based on the **CAP Theorem**, in the presence of network partition:

**Choosing Consistency (CP):**
- All nodes see the same data at the same time
- System may reject requests during partition
- Examples: ZooKeeper, HBase, MongoDB (in certain configs)
- Use case: Financial systems, inventory (correctness critical)

**Choosing Availability (AP):**
- System always responds (possibly with stale data)
- Eventual consistency guaranteed
- Examples: Cassandra, DynamoDB, CouchDB
- Use case: Social media feeds, DNS, content delivery

**The PACELC extension:** Even without partition (E), there's a tradeoff: **Latency vs. Consistency**

---

### Q78. What is the Performance vs. Consistency tradeoff in caching?

**Answer:**
Caching improves performance but introduces **staleness** (consistency issues):

| Cache Strategy | Consistency | Performance | Complexity |
|---------------|-------------|-------------|------------|
| **Cache-Aside** | Medium | High | Low |
| **Read-Through** | Medium | High | Low |
| **Write-Through** | High | Medium | Medium |
| **Write-Behind (Write-Back)** | Low | Very High | High |
| **Refresh-Ahead** | Medium | High | Medium |

**Cache Invalidation** is one of the hardest problems in computer science (along with naming things and off-by-one errors 😄)

---

### Q79. What is the Coupling vs. Cohesion tradeoff in microservices?

**Answer:**
**Service Decomposition Tradeoffs:**

**Too fine-grained (chatty services):**
- High network overhead
- Distributed transactions needed
- More operational complexity
- But: high flexibility, independent scaling

**Too coarse-grained (mini-monolith):**
- Lower network overhead
- Simpler consistency
- But: harder to scale specific parts, slower deployments

**The sweet spot:** Services aligned to **bounded contexts** (DDD) — independently deployable, minimal inter-service communication

---

### Q80. What is the Synchronous vs. Asynchronous communication tradeoff?

**Answer:**

| Aspect | Synchronous | Asynchronous |
|--------|------------|--------------|
| Simplicity | ✅ Easier to reason about | ❌ Complex (event ordering, retries) |
| Latency | ❌ Waiting time | ✅ Non-blocking |
| Availability | ❌ Both services must be up | ✅ Producer/consumer independent |
| Consistency | ✅ Immediate consistency | ❌ Eventual consistency |
| Error handling | ✅ Errors return immediately | ❌ Failed events need DLQ/replay |
| Debugging | ✅ Simple call stacks | ❌ Distributed tracing needed |

**When to use async:** Long-running operations, high throughput, decoupling, batch processing  
**When to use sync:** Simple CRUD, real-time queries, when immediate response needed

---

### Q81. What is the Monolith vs. Microservices tradeoff?

**Answer:**

| Aspect | Monolith | Microservices |
|--------|----------|--------------|
| Development speed (initially) | ✅ Faster | ❌ Slower |
| Operational complexity | ✅ Simple | ❌ Complex (orchestration, service discovery) |
| Deployment | ✅ Single deployment | ❌ Multiple deployments |
| Scaling | ❌ Scale everything | ✅ Scale per service |
| Technology flexibility | ❌ One stack | ✅ Polyglot |
| Testing | ✅ Easier (in-process) | ❌ Integration testing complex |
| Fault isolation | ❌ One bug can crash all | ✅ Isolated failures |
| Team autonomy | ❌ Shared codebase | ✅ Independent teams |

**Rule of thumb:** Start with a monolith; migrate to microservices when the pain of the monolith outweighs the complexity of distribution.

---

### Q82. What is the SQL vs. NoSQL tradeoff?

**Answer:**

| Aspect | SQL (Relational) | NoSQL |
|--------|-----------------|-------|
| Schema | Fixed schema | Flexible/Schema-less |
| Consistency | ACID guarantees | Varies (eventual to strong) |
| Scalability | Vertical (harder horizontal) | Horizontal (designed for it) |
| Query flexibility | Rich SQL queries | Limited query patterns |
| Relationships | First-class (JOINs) | Denormalization needed |
| Use case | Complex queries, transactions | High volume, flexible structure |
| Examples | PostgreSQL, MySQL | MongoDB, Cassandra, Redis, DynamoDB |

---

### Q83. What are the tradeoffs of REST vs. gRPC?

**Answer:**

| Aspect | REST | gRPC |
|--------|------|------|
| Protocol | HTTP/1.1 (text) | HTTP/2 (binary - protobuf) |
| Performance | Lower | Higher (binary, multiplexing) |
| Readability | Human-readable (JSON) | Binary (not human-readable) |
| Browser support | Native | Requires gRPC-web |
| Streaming | Limited | Built-in bidirectional streaming |
| Schema | Optional (OpenAPI) | Mandatory (protobuf) |
| Code generation | Optional | Automatic |
| Use case | Public APIs, simple CRUD | Internal microservices, high-performance |

---

### Q84. What is the "Build vs. Buy" tradeoff?

**Answer:**

**Build:**
- ✅ Custom fit for exact needs
- ✅ Full control
- ✅ Competitive advantage if core differentiator
- ❌ Time, cost, maintenance burden
- ❌ Risk of reinventing the wheel

**Buy/Use Open Source:**
- ✅ Faster time to market
- ✅ Community support, battle-tested
- ✅ Lower initial cost
- ❌ May not fit exact needs
- ❌ Vendor lock-in risk
- ❌ License costs

**Rule:** Buy for non-core capabilities; build for core differentiators.

---

### Q85. What are the tradeoffs of Event Sourcing?

**Answer:**

**Benefits:**
- Complete audit log
- Temporal queries (state at any point in time)
- Event replay for debugging/bug fixes
- Natural fit with CQRS
- Decoupled event consumers

**Costs:**
- **Eventual consistency** — read models lag behind
- **Event schema evolution** — changing old events is hard
- **Storage growth** — events accumulate over time
- **Query complexity** — can't query current state directly (need projections)
- **Snapshots needed** — for performance (replaying thousands of events is slow)
- **Learning curve** — significant mindset shift from CRUD

---

### Q86. What is the Latency vs. Throughput tradeoff?

**Answer:**

- **Latency** — time for a single request to complete (milliseconds)
- **Throughput** — number of requests processed per unit time (req/sec)

**Tradeoffs:**
- **Batching** — improves throughput, increases latency (wait to accumulate batch)
- **Caching** — reduces latency, may reduce throughput if cache misses cause thundering herd
- **Compression** — reduces bandwidth but adds CPU overhead (latency)
- **Connection pooling** — improves throughput by reusing connections

**Little's Law:** `L = λ × W` (Queue length = arrival rate × response time)

---

### Q87. What are the tradeoffs of using a Message Queue?

**Answer:**

**Benefits:**
- Decoupling (producer/consumer independent)
- Load leveling (absorb traffic spikes)
- Reliability (messages persisted)
- Scalability (consumers scale independently)

**Costs:**
- Eventual consistency (not immediate)
- Operational complexity (broker management)
- Message ordering challenges
- At-least-once delivery → idempotency required
- Dead letter queue management
- Debugging (distributed tracing needed)

**When to use:** Background processing, event streaming, decoupled services, load leveling

---

### Q88. What is the "Strong Consistency vs. Eventual Consistency" tradeoff?

**Answer:**

| Aspect | Strong Consistency | Eventual Consistency |
|--------|-------------------|---------------------|
| Guarantee | Every read sees the latest write | Reads eventually converge to latest write |
| Availability | Lower (must coordinate) | Higher (serve from any replica) |
| Latency | Higher (coordination overhead) | Lower |
| Complexity | Lower (no conflict resolution) | Higher (conflict resolution needed) |
| Use case | Bank balances, inventory | Shopping cart, social media likes |

**Techniques for eventual consistency:** Vector clocks, CRDTs (Conflict-free Replicated Data Types), Last-Write-Wins, application-level conflict resolution

---

### Q89. What is the "Normalization vs. Denormalization" tradeoff?

**Answer:**

| Aspect | Normalized | Denormalized |
|--------|-----------|-------------|
| Storage | Efficient (no duplication) | Inefficient (data repeated) |
| Write performance | Better (update one place) | Worse (update multiple copies) |
| Read performance | Worse (JOINs needed) | Better (no JOINs) |
| Consistency | Easy (single source of truth) | Harder (sync multiple copies) |
| Use case | OLTP (transactional systems) | OLAP/CQRS read models, reporting |

**In microservices:** Denormalization is often intentional — each service stores what it needs in its own DB.

---

### Q90. How do you make architectural decisions with clear tradeoffs?

**Answer:**
Use structured **Architecture Decision Records (ADRs)**:

**ADR Template:**
```markdown
# ADR-001: Use Kafka for async service communication

## Status: Accepted

## Context
Services need to communicate without tight coupling.
We need durability and at-least-once delivery.

## Decision
Use Apache Kafka as the message broker.

## Consequences
✅ Loose coupling, high throughput, replay capability
❌ Operational complexity, eventual consistency

## Alternatives Considered
- RabbitMQ: simpler but no log compaction/replay
- REST webhooks: simpler but point-to-point coupling
```

Also use:
- **ATAM** (Architecture Tradeoff Analysis Method)
- **Fitness Functions** (verify quality attribute continuously)
- **Decision matrices** for comparing alternatives

---

## 🌐 Distributed Systems & Modern Architecture (Q91–Q100) <a name="distributed"></a>

---

### Q91. What are the "8 Fallacies of Distributed Computing"?

**Answer:**
Originally identified by Peter Deutsch and colleagues at Sun Microsystems:

1. **The network is reliable** — Networks fail all the time
2. **Latency is zero** — Network calls have significant overhead
3. **Bandwidth is infinite** — Large payloads cause problems
4. **The network is secure** — Security must be explicitly designed
5. **Topology doesn't change** — Services move, IPs change
6. **There is one administrator** — Multiple teams/vendors involved
7. **Transport cost is zero** — Serialization/deserialization has cost
8. **The network is homogeneous** — Mixed protocols and technologies

**Impact:** These fallacies influence every architectural decision in distributed systems.

---

### Q92. What is the Twelve-Factor App methodology?

**Answer:**
The **12-Factor App** (by Heroku) defines best practices for cloud-native applications:

| Factor | Description |
|--------|-------------|
| **Codebase** | One codebase, many deploys |
| **Dependencies** | Explicitly declare and isolate dependencies |
| **Config** | Store config in environment (not code) |
| **Backing services** | Treat as attached resources |
| **Build, Release, Run** | Strictly separate stages |
| **Processes** | Execute app as stateless processes |
| **Port binding** | Export services via port binding |
| **Concurrency** | Scale out via process model |
| **Disposability** | Fast startup, graceful shutdown |
| **Dev/prod parity** | Keep environments similar |
| **Logs** | Treat logs as event streams |
| **Admin processes** | Run admin tasks as one-off processes |

---

### Q93. What is Observability and its three pillars?

**Answer:**
**Observability** is the ability to understand what's happening inside a system from its external outputs.

**Three Pillars:**

1. **Logs** — Timestamped records of discrete events
   - Structured logging (JSON)
   - Centralized (ELK Stack, Splunk)

2. **Metrics** — Numeric measurements over time
   - RED metrics: **R**ate, **E**rrors, **D**uration
   - Tools: Prometheus, Grafana, Datadog

3. **Traces** — End-to-end request journey across services
   - Distributed tracing
   - Tools: Jaeger, Zipkin, AWS X-Ray

> **Monitoring** tells you WHEN something is wrong; **Observability** helps you understand WHY.

---

### Q94. What is the difference between Orchestration and Choreography in microservices?

**Answer:**

| Aspect | Orchestration | Choreography |
|--------|--------------|-------------|
| Control | Central orchestrator commands services | Services react to events independently |
| Coupling | Services coupled to orchestrator | Services coupled to event schema only |
| Visibility | Easy — orchestrator has full view | Harder — need distributed tracing |
| Failure handling | Centralized | Distributed |
| Example | BPMN workflow engine, Saga orchestrator | Kafka event bus, Saga choreography |

**Orchestration:** 
```
[Orchestrator] → tells Service A → then Service B → then Service C
```

**Choreography:**
```
Service A publishes "OrderCreated" →
  Service B listens and publishes "PaymentProcessed" →
    Service C listens and publishes "ShipmentScheduled"
```

---

### Q95. What is the difference between Horizontal Partitioning (Sharding) and Vertical Partitioning?

**Answer:**

**Horizontal Partitioning (Sharding):**
- Split rows across multiple databases/tables
- Each shard contains a subset of rows
- Example: Users A-M in Shard 1, N-Z in Shard 2
- Challenge: Cross-shard queries, hot spots, rebalancing

**Vertical Partitioning:**
- Split columns across tables/databases
- Each partition contains a subset of columns
- Example: User profile in one DB, user activity in another
- Often aligned with microservice data ownership

---

### Q96. What is the Saga Pattern vs. Two-Phase Commit (2PC)?

**Answer:**

| Aspect | Saga | 2PC |
|--------|------|-----|
| Type | Async, eventual consistency | Synchronous, strong consistency |
| Availability | High (services can fail independently) | Low (coordinator is single point of failure) |
| Performance | Better (no locking) | Worse (global locks) |
| Complexity | Higher (compensating transactions) | Lower (database handles it) |
| Failure recovery | Compensating transactions | Rollback by coordinator |
| Use case | Microservices distributed transactions | Single DB or within one service |

**Saga is preferred** in microservices because 2PC across services violates service autonomy and is impractical.

---

### Q97. What is the difference between Push and Pull models in distributed systems?

**Answer:**

**Push Model:**
- Server pushes data to clients when available
- Real-time, low latency
- Risk: Overwhelming consumers (backpressure needed)
- Examples: WebSockets, Server-Sent Events, Push notifications, Kafka with consumer groups

**Pull Model:**
- Consumer polls for data on its own schedule
- Easier consumer-side rate control
- Higher latency (polling interval)
- Examples: REST polling, SQS, scheduled jobs

**Reactive Streams (backpressure)** — Hybrid: consumer signals how much it can handle; producer sends that amount.

---

### Q98. What is the Health Check and Graceful Degradation pattern?

**Answer:**

**Health Checks:**
- **Liveness probe** — Is the application running? (If not, restart it)
- **Readiness probe** — Is the application ready to serve traffic? (If not, remove from load balancer)
- **Startup probe** — Has the application finished initializing?

**Graceful Degradation:**
- When a dependency fails, serve **reduced functionality** rather than complete failure
- Example: If recommendation service is down, show popular products instead

```
Feature X depends on Service A
Service A is down
→ Without graceful degradation: Feature X fails with error
→ With graceful degradation: Feature X shows cached/default data
```

**Techniques:** Circuit Breaker, Fallbacks, Cached responses, Feature flags

---

### Q99. What is a Fitness Function in architecture?

**Answer:**
A **Fitness Function** (from "Building Evolutionary Architectures" by Ford, Parsons, Kua) is an objective, automated assessment of one or more architectural characteristics.

**Purpose:** Continuously verify that the architecture meets its quality attribute requirements.

**Examples:**

| Architectural Concern | Fitness Function |
|----------------------|-----------------|
| Performance | Automated load tests in CI; fail if p99 > 200ms |
| Dependency management | ArchUnit tests: no circular dependencies |
| Security | Automated security scans (SAST/DAST) in pipeline |
| Scalability | Chaos engineering tests |
| Coupling | Check number of service dependencies doesn't grow |

**Goal:** Treat architectural requirements like automated tests — continuously verified.

---

### Q100. What makes a "Good" Software Architect?

**Answer:**
A great software architect possesses:

**Technical Skills:**
- Deep knowledge of architectural patterns, styles, and tradeoffs
- Understanding of distributed systems, scalability, security
- Proficiency in multiple technology stacks
- System thinking — understanding the whole system

**Soft Skills:**
- **Communication** — translate technical concepts to business stakeholders
- **Collaboration** — work across teams, not in isolation
- **Decisiveness** — make decisions with incomplete information
- **Humility** — acknowledge uncertainty, learn from mistakes

**Key Practices:**
- Document decisions (ADRs)
- Involve teams in architectural decisions
- Balance pragmatism with principles
- Continuously evaluate and evolve the architecture
- Measure quality attributes with fitness functions

**Key Mindset:**
> "The best architecture is the simplest one that meets all current requirements and allows the system to evolve."

---

## 📋 Quick Reference Summary

| Topic | Key Concepts |
|-------|-------------|
| **Fundamentals** | Coupling, Cohesion, SOLID, Conway's Law, Quality Attributes |
| **Architectural Styles** | Layered, Microservices, Event-Driven, Hexagonal, Clean, SOA |
| **Distributed Patterns** | Saga, Circuit Breaker, API Gateway, Outbox, BFF, Sidecar |
| **GoF Patterns** | Creational (23 patterns), Structural, Behavioral |
| **Antipatterns** | God Object, Big Ball of Mud, Anemic Model, Distributed Monolith |
| **Tradeoffs** | CAP Theorem, ACID vs BASE, Sync vs Async, SQL vs NoSQL |
| **Modern Architecture** | 12-Factor, CQRS, Event Sourcing, Service Mesh, Observability |

---

*Generated for study and interview preparation purposes.*  
*Topics: Software Architecture · Design Patterns · Antipatterns · Architectural Tradeoffs · Distributed Systems*
