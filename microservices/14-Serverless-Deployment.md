# 14. Serverless Deployment Pattern

[Back to index](README.md) | [Previous](13-Service-Instance-per-Container.md) | [Next](15-Blue-Green-Deployment.md)

**Deployment patterns — 4 of 5 | Principal Architect interview preparation**

## 1. Definition and motivation

Serverless deployment abstracts much of server provisioning, infrastructure lifecycle and scaling from the application team. Servers still exist. The team remains responsible for code, data, IAM, observability, business consistency, dependencies and cost. Function-as-a-Service (FaaS), such as AWS Lambda, is one implementation; managed container platforms such as Fargate and Cloud Run are also serverless approaches. This chapter focuses on conventional AWS Lambda event functions with Java 21 rather than newer specialized Lambda execution models. Verify current limits for the selected execution model and region.

```mermaid
flowchart TD
    H[HTTP via API Gateway] --> L[Lambda function]
    S[S3 event] --> L
    Q[SQS event source mapping] --> L
    T[EventBridge schedule] --> L
    L --> E1[Execution environment 1]
    L --> E2[Execution environment 2]
    L --> EN[Execution environment N]
    E1 --> D[(Durable state)]
    E2 --> D
    EN --> D
```

A document-processing system may have traffic ranging from 5 to 1000 requests/s. Fixed capacity sized for peak can be underutilized. Serverless can dynamically provision capacity subject to quotas, scaling rates and downstream limits. It is useful for intermittent, asynchronous and bursty workloads but is not automatically cheaper or faster.

## 2. Microservice vs function; comparison with previous deployment patterns

One bounded context may own multiple function entry points. Do not equate each handler with a microservice. For example CreateOrder, GetOrder, CancelOrder and OrderEventHandler can share the Order domain model and database ownership. A different bounded context should not bypass that ownership.

```mermaid
flowchart TD
    G[API Gateway] --> A[CreateOrder]
    G --> B[GetOrder]
    G --> C[CancelOrder]
    Q[Order events] --> E[OrderEventHandler]
    subgraph Order[Order bounded context]
        A --> D[(Order DB)]
        B --> D
        C --> D
        E --> D
    end
```

| Dimension | VM | Kubernetes | Lambda event functions |
|---|---|---|---|
| Deployment unit | JAR or VM image | Pod/container image | Function package or compatible image |
| Scaling | VM fleet | Pod/controller | Execution environments |
| Idle cost | Usually provisioned time | Node/pod resources | Usually usage-based on demand |
| Runtime control | High | High | More constrained |
| Startup | OS + app | Image + app | Initialization or restoration |
| Long-running work | Suitable | Suitable | Bounded invocation duration |
| Best fit | OS-specific services | Steady or complex workloads | Intermittent and event-driven work |

## 3. Lambda internals and cold starts

```mermaid
sequenceDiagram
    participant C as Client
    participant G as API Gateway
    participant L as Lambda service
    participant E as Execution environment
    participant D as Database
    C->>G: GET order
    G->>L: Invoke
    alt Cold invocation
        L->>E: Initialize runtime and code
    else Warm invocation
        L->>E: Reuse available environment
    end
    E->>D: Retrieve order
    D-->>E: Result
    E-->>G: Response via Lambda
    G-->>C: HTTP response
```

```mermaid
stateDiagram-v2
    [*] --> Init
    Init --> Invoke
    Invoke --> Idle
    Idle --> Invoke: reuse
    Idle --> Shutdown: retire
    Invoke --> Shutdown: failure or retirement
    Shutdown --> [*]
```

An environment may be retained or frozen after execution, then reused. Reuse is not guaranteed. The ordinary event-function model handles one invocation at a time per environment; concurrent requests generally require additional environments. Java cold starts may include JVM startup, class loading, dependency injection and SDK initialization. Example (hypothetical): 1500 ms initialization + 200 ms handler = 1700 ms cold response; warm handler = 200 ms. Actual end-to-end times also include network, gateway and downstream delays. Warm environments can still encounter JIT compilation, stale connections or downstream latency.

## 4. Java 21 handler and client reuse

Use Maven dependencies `com.amazonaws:aws-lambda-java-core`, `com.amazonaws:aws-lambda-java-events`, `software.amazon.awssdk:dynamodb` with compatible pinned versions (an AWS SDK BOM can manage SDK module versions). Package dependencies in a deployment ZIP or shaded JAR using supported build tooling. Set the handler class to `com.example.orders.OrderHandler::handleRequest`. The example uses direct JSON invocation, not API Gateway proxy event types.

```java
package com.example.orders;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;

public class OrderHandler
        implements RequestHandler<OrderRequest, OrderResponse> {
    @Override
    public OrderResponse handleRequest(OrderRequest request, Context context) {
        context.getLogger().log("Processing order: " + request.orderId());
        return new OrderResponse(request.orderId(), "CONFIRMED");
    }
}
```

```java
public record OrderRequest(String orderId) {}
public record OrderResponse(String orderId, String status) {}
```

The records can be placed in separate source files. The hardcoded success is an instructional stub, not real payment/order logic.

```java
public class OrderRepository {
    private static final DynamoDbClient CLIENT = DynamoDbClient.create();

    public Map<String, AttributeValue> find(String orderId) {
        return CLIENT.getItem(builder -> builder
            .tableName(System.getenv("ORDER_TABLE"))
            .key(Map.of("orderId", AttributeValue.fromS(orderId)))
            .consistentRead(true)).item();
    }
}
```

A reusable SDK client can remain available across warm invocations. Avoid authoritative state, user-specific data, credentials or operation identifiers in static mutable state. `/tmp` is temporary and scoped to an environment. Validate cached connections after idle time. For HTTP use corresponding API Gateway event types. Plain Java is a good lightweight option; Spring Cloud Function, AWS Serverless Java Container, Micronaut, Quarkus or native images may fit different requirements. Benchmark startup and steady-state throughput.

## 5. Concurrency, reserved and provisioned capacity

Little's Law: average concurrency = invocation rate (per second) × average duration (seconds). 100 RPS × 2 s = 200 concurrent invocations. With concurrency capped at 100, theoretical steady-state throughput is 50 RPS at 2 seconds, excluding quotas, scaling delay and workload variation. Short invocations can be constrained by request-rate quotas as well as concurrency. Increasing downstream latency consumes more slots.

| Concept | Meaning | Typical use |
|---|---|---|
| Unreserved concurrency | Shared regional account capacity | General functions |
| Reserved concurrency | Exclusive capacity allocation and upper concurrency bound | Protect critical functions and downstream systems |
| Provisioned concurrency | Preinitialized execution environments for published versions/aliases | Latency-sensitive workload |
| SnapStart | Restore initialized snapshot for compatible published versions | Reduce Java cold-start latency |

Reserved concurrency does not prewarm execution environments and does not add an extra compute charge by itself. Provisioned concurrency adds capacity charges; demand above it may spill into on-demand environments if allowed. Reserved concurrency is still bounded by account quotas. If both are configured, provisioned concurrency must fit within reserved concurrency. Example: reserved 100, provisioned 30, 70 concurrent invocations -> roughly 30 preinitialized slots and 40 on-demand slots, subject to availability and routing. At 120 simultaneous invocations, up to 100 admitted at that point; excess is throttled or retained/retried according to source.

```mermaid
flowchart TD
    A[Invocation demand] --> B{Reserved limit reached?}
    B -->|Yes| T[Throttle or event-source retry]
    B -->|No| C{Preinitialized slot available?}
    C -->|Yes| P[Provisioned environment]
    C -->|No| W[On-demand environment]
    W --> D[Cold start or warm reuse]
```

AWS CLI example:

```bash
aws lambda put-function-concurrency \
  --function-name order-worker \
  --reserved-concurrent-executions 20

aws lambda put-provisioned-concurrency-config \
  --function-name order-api \
  --qualifier live \
  --provisioned-concurrent-executions 10
```

Assumes deployed functions and a published version or alias `live`. Do not use provisioned concurrency and SnapStart together for the same function version.

## 6. Java SnapStart and security

```mermaid
flowchart TD
    P[Publish version] --> I[Initialize Java runtime and app]
    I --> S[Encrypted environment snapshot]
    S --> R1[Restore environment A]
    S --> R2[Restore environment B]
    R1 --> A[Handle request A]
    R2 --> B[Handle request B]
```

SnapStart initializes at version publication and restores from an encrypted snapshot rather than repeating full initialization for every new environment. Java 11 and later managed runtimes are supported according to current AWS documentation. Use published versions/aliases, not `$LATEST`. Check supported packaging, storage and region constraints. Java managed runtime SnapStart has no additional SnapStart charge per AWS docs; normal invocation billing still applies. It cannot be combined with provisioned concurrency. No guarantee of zero cold-start latency.

A snapshot can replicate initial application state. Do not generate a per-execution-environment unique ID, key, nonce, cached timestamp or custom PRNG state during initialization and assume uniqueness after restoration. Generate unique values after restoration/in invocation; use approved randomness and assess validated crypto module behavior. Reconnect or validate DB connections; refresh temporary credentials. CRaC runtime hooks are available for compatible Java implementations. Example of incorrect uniqueness:

```java
private static final String INSTANCE_ID = UUID.randomUUID().toString();
```

If captured in snapshot, restored environments may share the value. Generate a per-operation identifier at the appropriate business boundary and preserve the same logical idempotency key across retries instead of generating a fresh one on every retry.

## 7. SQS integration: push vs pull

```mermaid
sequenceDiagram
    participant P as Producer
    participant Q as SQS standard queue
    participant E as Lambda event source mapping
    participant L as Java handler
    P->>Q: Send message
    E->>Q: Poll for messages
    Q-->>E: Batch (temporarily invisible)
    E->>L: Invoke with batch
    L-->>E: Success or item failures
    E->>Q: Delete successful messages
    Note over Q: Failed messages become visible for retry
```

SQS does not directly push the message to Lambda. The managed event source mapping polls and invokes the function with a batch. Messages remain hidden during visibility timeout; successful processing leads to deletion. Failed messages can be delivered again. Standard queues permit duplicates and unordered delivery. FIFO ordering is scoped to message group, not the entire queue unless one group is used. FIFO deduplication does not guarantee exactly-once business effects.

AWS recommends visibility timeout at least six times the Lambda timeout plus configured batching window. Example: timeout 20 seconds, batching window 2 seconds -> at least 122 seconds. Use 130 seconds for illustration. Configure redrive policy and DLQ, partial batch responses, alarms and replay procedures. Batch size 10, mean batch time 2 s, max concurrency 20 -> theoretical 100 messages/s, assuming full batches and serial processing per invocation; actual throughput depends on source scaling, failures and dependencies.

```java
public class OrderQueueHandler
        implements RequestHandler<SQSEvent, SQSBatchResponse> {
    @Override
    public SQSBatchResponse handleRequest(SQSEvent event, Context context) {
        var failures = new ArrayList<SQSBatchResponse.BatchItemFailure>();
        for (SQSEvent.SQSMessage message : event.getRecords()) {
            try {
                processIdempotently(message.getBody());
            } catch (Exception ex) {
                context.getLogger().log("Failed message: " + message.getMessageId());
                failures.add(new SQSBatchResponse.BatchItemFailure(message.getMessageId()));
            }
        }
        return new SQSBatchResponse(failures);
    }
}
```

`processIdempotently` represents a transactional domain implementation. This is a standard-queue example. For FIFO stop after first failure and return failed plus unprocessed messages (or apply a verified group-aware processor). Do not swallow exceptions without reporting failures. Enable `ReportBatchItemFailures` on the mapping; if handler throws, entire batch is treated as failed. Queue redrive, not Lambda asynchronous invocation DLQ settings, controls the SQS failure destination.

### SAM template fragment

```yaml
Transform: AWS::Serverless-2016-10-31
Resources:
  OrderDLQ:
    Type: AWS::SQS::Queue
  OrderQueue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 130
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt OrderDLQ.Arn
        maxReceiveCount: 5
  OrderWorker:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: java21
      Handler: com.example.orders.OrderQueueHandler::handleRequest
      CodeUri: target/order-worker.jar
      MemorySize: 1024
      Timeout: 20
      ReservedConcurrentExecutions: 20
      Policies:
        - SQSPollerPolicy:
            QueueName: !GetAtt OrderQueue.QueueName
      Events:
        Orders:
          Type: SQS
          Properties:
            Queue: !GetAtt OrderQueue.Arn
            BatchSize: 10
            MaximumBatchingWindowInSeconds: 2
            FunctionResponseTypes:
              - ReportBatchItemFailures
            ScalingConfig:
              MaximumConcurrency: 20
```

Package the Java deployment artifact with dependencies; use `sam build` / `sam deploy --guided` as applicable to your build. Configure additional least-privilege domain DB access, encryption, logs and networking separately. This snippet is illustrative and untested. Event-source maximum concurrency limits the mapping, whereas reserved concurrency limits the whole function. Multiple mappings must share the function's reserved budget. For other SQS scaling modes check their specific settings.

## 8. Exactly-once business outcomes and single aggregator

Lambda and SQS can redeliver work. An atomic inbox plus domain mutation plus outbox avoids duplicate business effects for local transactional changes.

```sql
CREATE TABLE processed_operations (
    operation_id UUID PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

```java
@Transactional
public void apply(OrderEvent event) {
    if (!inbox.tryInsert(event.operationId())) return;
    orders.apply(event);
    outbox.save(OrderUpdated.from(event));
}
```

Insert via `INSERT ... ON CONFLICT DO NOTHING`, check affected rows, and commit all three changes in the same transaction. Spring proxy transaction configuration must actually be present; a plain Lambda handler alone does not create a Spring transaction. Use stable domain operation IDs, not Lambda request IDs. For external payment use provider idempotency keys, durable attempt records and reconciliation. Timeout is ambiguous, not proof of failure.

Single aggregator: reserved concurrency 1 on a conventional event function caps it at one concurrent invocation across its versions, but does not guarantee only-once execution or fixed physical environment. SQS maximum concurrency setting is not a single-worker knob (minimum 2 in standard mode); for serialized SQS work consider FIFO with one message group, idempotency and correct FIFO failure handling. If strict singleton ownership is required across different functions/processes, use durable conditional ownership/fencing and transactional business invariants. Do not rely on a Java static lock across environments.

## 9. Database connections and backpressure

```mermaid
flowchart TD
    Q[SQS backlog] --> E[Event source mapping max concurrency 20]
    E --> L[Up to 20 active invocations]
    L --> P[RDS Proxy or bounded connection management]
    P --> D[(PostgreSQL)]
```

100 environments each with a pool maximum of 10 could create up to 1000 DB connections, even if only 100 invocations run concurrently. Idle retained environments, deployment versions and other consumers also matter. If database safe active-work budget is 40 and other services need 10 slots, allocate at most 30 active DB operations to this function fleet, with extra operational headroom. Small per-environment pools, concurrency limits, RDS Proxy when compatible, query timeouts and queue buffering can help. RDS Proxy does not remove database capacity limits or guarantee multiplexing for pinned sessions. Avoid open transactions across invocation boundaries.

## 10. Invocation semantics and orchestration

| Source | Invocation style | Recovery responsibility |
|---|---|---|
| API Gateway | Synchronous | Caller/API retry with idempotency and deadlines |
| S3/EventBridge | Asynchronous integration | Configured source and Lambda async retry/destinations |
| SQS | Managed poller | Visibility timeout, batch response and redrive |
| Kafka/Kinesis | Managed event source mapping | Batch/partition/shard ordering and source-specific retry policy |

For multi-step workflows use durable orchestration rather than nested synchronous Lambda calls or a function waiting for human approval. Step Functions or another durable workflow engine coordinates steps, timeouts and compensation. A Saga still requires explicit business compensation.

```mermaid
flowchart TD
    A[Create order] --> B[Reserve inventory]
    B --> C[Authorize payment]
    C --> D{Success?}
    D -->|Yes| E[Confirm order]
    D -->|No definitive success| F[Reconcile or release reservation]
    F --> G[Cancel or manual review]
```

## 11. Cost estimation and memory tuning

Illustrative rates only (not live AWS pricing): $0.20 per million requests and $0.0000166667 per GB-second. For 1 million invocations × 1 GB × 0.2 seconds = 200,000 GB-seconds. Compute $3.33 + request $0.20 = $3.53, before free tier, taxes, API Gateway, SQS, data transfer, logs, database and other services. Provisioned concurrency adds charges. Check selected region/architecture pricing. Example memory tuning: 512 MiB × 1 s = 0.5 GB-s; 1024 MiB × 0.4 s = 0.4 GB-s. Increasing memory can increase CPU resources, reduce runtime and lower cost in some cases. Use measured billed duration and SLOs. Lambda isn't always cheaper for continuous workloads; compare the full cost for equivalent availability/performance.

## 12. Deployment and security

```mermaid
flowchart LR
    G[Git commit] --> B[Build and test Java]
    B --> S[Scan artifact and dependencies]
    S --> V[Publish immutable function version]
    V --> A[Alias weighted rollout]
    A --> M[Monitor and promote or roll back]
```

Use versioned function artifacts, aliases, IaC (SAM/CDK/Terraform) and safe schema changes. Version rollback cannot reverse previously committed business effects. Least-privilege IAM roles per bounded workload, scoped resource policies, encrypted durable stores, Secrets Manager or appropriate credential services, VPC/private connectivity where required and redacted logs. Serverless does not mean no operational responsibility. Use bounded timeout/deadline, retry budgets and idempotency; protect the function with concurrency limits and upstream rate limiting. Keep durable business state outside the execution environment. Check timeout, memory, payload, ephemeral storage and networking constraints against current quotas for chosen compute type.

## 13. Hypothetical enterprise data-security architecture

```mermaid
flowchart TD
    U[Customer uploads batch file] --> S[(Object storage)]
    S --> Q[SQS job queue]
    Q --> L[Lambda validates metadata and creates job]
    L --> W[Durable workflow]
    W --> B[Container or batch workers]
    B --> H[Authorized HSM / tokenization backend]
    B --> R[(Staged results)]
    R --> V[Validate and publish]
    V --> N[Lambda notification]
```

Use functions for job intake, metadata validation, event routing and notifications. Long-running or HSM-session-intensive transformation may be better on Kubernetes, Fargate or AWS Batch. Use bounded workers, per-tenant authorization, safe retries, audit and explicit reconciliation. Never log raw sensitive values or key material. SnapStart requires special scrutiny for unique entropy, cryptographic state and reconnecting HSM sessions. FIPS 140-3 depends on validated modules, approved operating modes and actual boundaries, not serverless branding. This is illustrative, not actual CipherTrust architecture.

## 14. Observability and architect decisions

| Signal | Interpretation |
|---|---|
| Invocations, Errors, Throttles | Invocation health and admission pressure |
| Duration p95/p99 | Handler latency (measure external end-to-end separately) |
| Init/Restore duration | Cold-start impact |
| ConcurrentExecutions | Fleet capacity consumption |
| ProvisionedConcurrencySpilloverInvocations | Requests beyond provisioned capacity |
| ApproximateAgeOfOldestMessage | SQS backlog age |
| DLQ depth | Failed work requiring reconciliation |
| Database connection utilization | Downstream constraint |
| Cost per successful business operation | Efficiency incl. retries |

Use CloudWatch, structured logs, tracing and correlation IDs. Avoid putting high-cardinality IDs into metric dimensions. Alarm on backlog age, errors, throttles and business SLO. Diagnose upstream throttles, downstream latency, configuration and scaling separately. Choose Lambda for event-driven bursty work, Kubernetes/VMs for long-running, stable high utilization or specific runtime/security/network requirements. Hybrid architecture is often best. Balance reduced infrastructure management against provider coupling, quotas, cold starts, observability and workload fit.

## 15. Interview questions and answers

1. **Does serverless mean no servers?** No; provider manages much of the infrastructure lifecycle.
2. **Is one Lambda one microservice?** Not necessarily. A bounded context can have several handlers.
3. **What is a cold start?** Initialization or restoration of an execution environment before invocation.
4. **Can a Java static field retain state?** It may survive warm reuse in one environment but is neither durable nor globally shared.
5. **Reserved vs provisioned concurrency?** Reserved isolates account capacity and caps execution; provisioned preinitializes environments.
6. **Can reserved concurrency eliminate cold starts?** No.
7. **Can provisioned concurrency guarantee no cold start ever?** No; spillover and environment reset can still cause latency.
8. **What is SnapStart?** Snapshot initialized state at publication and restore compatible environments on demand.
9. **Can SnapStart and provisioned concurrency be combined?** Not for the same function version.
10. **What risks exist when snapshotting Java state?** Replicated unique identifiers, entropy, stale credentials and invalid network sessions.
11. **Is SQS push or pull with Lambda?** Managed event source mapping polls SQS and invokes Lambda.
12. **Why partial batch response?** Avoid retrying successful messages when individual items fail.
13. **Does FIFO guarantee exactly-once processing?** No; business effects need idempotency and durable state.
14. **How to ensure only one aggregator invocation?** Reserved concurrency 1 for a conventional event function, but use durable coordination for cross-process singleton and deduplication. FIFO single group can serialize queue processing.
15. **How to protect database from scale-out?** Bound concurrency, connection pools and event-source admission; optionally use compatible RDS Proxy.
16. **What if the payment handler times out?** Reconcile using original operation ID; do not assume failure or charge again blindly.
17. **When choose Kubernetes over Lambda?** Long-lived, predictable, intensive or specialized workloads; validate cost and operational requirements.
18. **Does Lambda remove the need for Saga?** No, distributed business consistency still needs explicit coordination and compensation.
19. **What is the difference between DLQ and retry?** Retry repeats transient failure; DLQ isolates unresolved records for diagnosis and controlled replay.
20. **Can more memory reduce cost?** Sometimes, since faster completion can reduce GB-seconds; benchmark.

## 16. Principal Architect interview answer

The Serverless Deployment Pattern delegates infrastructure lifecycle and scaling to managed services. I select it based on workload duration, traffic variability, latency, security and cost. For Java Lambda I evaluate cold starts, SnapStart, provisioned concurrency, connection reuse and JVM memory. I protect shared downstream services using concurrency budgets and queue-based backpressure, and design idempotent event processing, partial batch failures, dead-letter handling and durable state. I compare the full operational and infrastructure cost against containers and VMs and use durable workflow orchestration for multi-step processes. Serverless is a deployment model, not a replacement for business domain boundaries or distributed consistency.

## References

- [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/)
- [AWS Lambda execution environment](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)
- [Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
- [SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html)
- [SQS integration](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)
- [SQS configuration](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [SQS error handling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [SQS scaling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html)
- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Lambda pricing](https://aws.amazon.com/lambda/pricing/)

Code/configuration is illustrative and not integration-tested. Diagrams are Mermaid source for offline rendering. Numerical examples are hypothetical, not measured results or current region-specific prices. Next pattern: Blue-Green Deployment.
