# Microservices design patterns

[Interview preparation](../README.md) · [Complete handbook](Complete-Handbook.md)

These 19 chapters cover architecture decisions, worked examples, diagrams and interview questions for principal architect interviews.

## Contents

| No. | Chapter | Focus |
|---|---|---|
| 01 | [API Gateway Pattern](01-API-Gateway.md) | Routing, gateway security, rate limiting, HA |
| 02 | [Database per Service Pattern](02-Database-Per-Service.md) | Data ownership, cross-service joins, outbox |
| 03 | [Circuit Breaker Pattern](03-Circuit-Breaker.md) | Failure isolation, sliding windows, recovery |
| 04 | [Service Discovery Pattern](04-Service-Discovery.md) | Eureka, Kubernetes DNS and EndpointSlices |
| 05 | [Event Sourcing Pattern](05-Event-Sourcing.md) | Immutable event history, replay, concurrency |
| 06 | [CQRS — Command Query Responsibility Segregation](06-CQRS.md) | Read/write models, projections and consistency |
| 07 | [Saga Pattern](07-Saga.md) | Distributed transactions, compensation and orchestration |
| 08 | [Strangler Fig Pattern](08-Strangler-Fig.md) | Incremental modernization, CDC, ownership and rollback |
| 09 | [Bulkhead Pattern](09-Bulkhead.md) | Concurrency, resource isolation, capacity and failure containment |
| 10 | [Sidecar Pattern](10-Sidecar.md) | Kubernetes native sidecars, proxy, mTLS, telemetry and resource overhead |
| 11 | [Multiple Service Instances per Host](11-Multiple-Service-Instances-per-Host.md) | JVMs, cgroups, placement, resource isolation, HA |
| 12 | [Service Instance per Host](12-Service-Instance-per-Host.md) | VM isolation, EC2 tenancy, capacity and immutable deployment |
| 13 | [Service Instance per Container](13-Service-Instance-per-Container.md) | Docker, OCI, JVM container awareness, Kubernetes, security and resource limits |
| 14 | [Serverless Deployment Pattern](14-Serverless-Deployment.md) | Lambda, Java cold starts, concurrency, SQS, idempotency and cost |
| 15 | [Blue-Green Deployment Pattern](15-Blue-Green-Deployment.md) | Kubernetes, Argo, schema compatibility, cutover, rollback |
| 16 | [Horizontal Scaling Pattern](16-Horizontal-Scaling.md) | Stateless replicas, HPA, Kafka, database bottlenecks, capacity and correctness |
| 17 | [Vertical Scaling Pattern](17-Vertical-Scaling.md) | JVM sizing, VPA, database scaling, capacity and hardware limits |
| 18 | [Auto-Scaling Pattern](18-Auto-Scaling.md) | HPA, KEDA, scaling delays, AWS ASG, capacity and reliability |
| 19 | [Service Mesh Pattern](19-Service-Mesh.md) | Istio, Envoy, xDS, mTLS, routing, ambient and operations |

## Studying offline

Open this folder as a vault in Obsidian or use a Markdown editor with Mermaid support. All text, code, tables and Mermaid source are local. Rendering the diagrams offline requires a locally available Mermaid renderer (Obsidian includes one). Reference URLs require internet to open but are not required to read the guide.

**Important:** Code snippets are instructional, not a compiled, tested application. Imports, domain definitions, full security/transaction configuration, dependency versions, deployment configuration, serialization and integration tests may be omitted. Validate compatibility and requirements before production use. Numerical examples, dashboard data, service names and security-platform architectures are illustrative. Do not treat them as measured performance or actual proprietary implementation details.

Original reading: [GeeksforGeeks — Microservices Design Patterns](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/).
