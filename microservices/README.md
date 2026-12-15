# Microservices design patterns

[Interview preparation](../README.md) · [Complete handbook](Complete-Handbook.md)

Use these 19 chapters to prepare for a design review. Choose a failure, explain which service owns the decision and identify the evidence you would need before changing the architecture.

## Choose a design decision

| Interview scenario | Read together |
| --- | --- |
| A refund succeeds but the order update fails | [Database per service](02-Database-Per-Service.md) · [Saga](07-Saga.md) · [Idempotency](../system-design/03-api-fundamentals/idempotency.md) |
| A slow dependency consumes the worker pool | [Circuit breaker](03-Circuit-Breaker.md) · [Bulkhead](09-Bulkhead.md) |
| A release needs a reversible migration | [Strangler fig](08-Strangler-Fig.md) · [Blue-green deployment](15-Blue-Green-Deployment.md) |
| Extra replicas shift the bottleneck to the database | [Horizontal scaling](16-Horizontal-Scaling.md) · [Autoscaling](18-Auto-Scaling.md) · [Database scaling](../system-design/04-database-fundamentals/scaling.md) |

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

Open the [complete handbook](Complete-Handbook.md) in a Markdown editor with local Mermaid support, or open this directory as an Obsidian vault. The diagrams, tables and examples are stored in the repository. External references require a connection.

> **About the examples**
> The snippets illustrate individual decisions and may omit dependencies, configuration and tests. The workloads and operational figures are illustrative. Validate them against your environment before deployment.

[Reference collection on GeeksforGeeks](https://www.geeksforgeeks.org/system-design/microservices-design-patterns/) · [Back to contents](#contents) · [System design handbook](../system-design/README.md)
