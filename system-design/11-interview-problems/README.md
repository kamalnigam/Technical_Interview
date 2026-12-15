# System design interview problems

[Handbook](../README.md) · [All 45 planned problems](../ROADMAP.md) · [45-minute framework](../10-interview-framework/README.md) · [Scoring rubric](../10-interview-framework/scorecard.md)

Pick a prompt, start a 45-minute timer and draw the design before opening the answer. At minute 25 introduce the failure. At minute 33 change one constraint. Use the last two minutes to state your recommendation and its cost.

| Problem | Opening prompt | Failure to introduce | Worked solution and exercise |
| --- | --- | --- | --- |
| 01 | Design a short-link service for printed retail campaigns. | The owner revokes a viral link while an edge is disconnected. | [URL shortener](short-links.md) · [SQLite and cache exercise](short_links_lab.py) |
| 02 | Design product suggestions for a multilingual search bar. | A global removal arrives between hourly ranking builds. | [Search autocomplete](autocomplete.md) · [Prefix exercise](autocomplete_lab.py) |
| 03 | Retire a host with open streams in five minutes. | A proxy sends new work through an old connection. | [Load balancer](load-balancer.md) · [Drain exercise](drain_lab.py) |
| 04 | Deliver a viral video through 120 edge locations. | A regional shield fails during synchronized expiry. | [CDN](cdn.md) · [Origin exercise](origin_lab.py) |

**Follow-up for problems 03–04.** A control-plane partition lasts ten minutes. Which local decisions remain safe, which require a deadline and how would you measure the customer impact?

**Follow-up for problems 01–02.** The product owner changes the removal deadline from seconds to immediate enforcement. Identify which previously local decision now needs coordination, which clients can still use stale data and what availability the business would give up.
