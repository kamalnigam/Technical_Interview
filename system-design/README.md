# System design for principal architects

[Repository](../README.md) · [Full roadmap and progress](ROADMAP.md)

**Would you sign off on a flash sale if every dashboard were green except one?** The first two chapters examine the same launch from the perspectives of capacity and correctness. Start with the decision you would make in the room. Then change one assumption and defend the revised design.

## Interview lab 01 · Flash sale

| Time | Interview exercise | What to produce |
| --- | --- | --- |
| 5 min | Clarify what “confirmed” means and whether buyers can wait | A customer promise and measurable objectives |
| 15 min | [Scalability under contention](01-core-concepts/README.md) | A capacity estimate for a lost zone, cold cache and hot product |
| 15 min | [Database types and the last unit of inventory](04-database-fundamentals/README.md) | A storage decision and the transaction boundary |
| 10 min | Drop the response after commit, then lose the writer | A recovery sequence and a list of unresolved business decisions |
| 5 min | Present your recommendation to the launch owner | A go or no-go decision, rollback trigger and cost of the alternative |

**Practice files** · [Python capacity model](01-core-concepts/capacity.py) · [PostgreSQL reservation lab](04-database-fundamentals/reservation.sql)

### What a strong answer demonstrates

- **Quantitative reasoning.** Distinguish logical orders from attempts, average load from skew, and observed limits from assumed inputs.
- **Correctness.** Identify the component authorized to allocate stock. Explain why a timeout leaves the outcome uncertain and how a retry recovers it.
- **Operational judgment.** Show how to reproduce the failure and identify the metric that would halt rollout.
- **Ownership.** State which changes engineering can make independently and which alter what customers are promised.

A useful final challenge is to halve the budget. Ask which guarantee the candidate would preserve, which feature they would defer and what evidence would change their mind.

## Learning sequence

| Stage | Scope | Design review |
| --- | --- | --- |
| 1 | Core concepts, networking and APIs | Trace a request from DNS through deadlines, retries and failure handling |
| 2 | Databases, caching and asynchronous communication | Establish ownership, replay rules and staleness budgets |
| 3 | Distributed systems, architectural patterns and trade-offs | Defend a deployment boundary under a regional outage |
| 4 | Interview framework and 45 system design problems | Produce a timed design and revise it under new constraints |
| 5 | Courses, newsletters, books, channels, engineering cases and papers | Compare public evidence with the assumptions in your design |

The [coverage checklist](ROADMAP.md) tracks the entire reference page. The next paired exercise will examine **availability and ACID transactions** through a writer failure during checkout.

## Related guides

[System design for Java](../Java_System_desing.md) · [Software architecture](../Software_Architecture.md) · [Microservices patterns](../microservices/README.md) · [PostgreSQL for principal architects](../postgresql/01_PostgreSQL_QA_Principal_Architect.md) · [Database performance](../DatabasePerformance.md)
