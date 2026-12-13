# Principal architect mock interview scorecard

[Candidate brief](practice.md) · [Worked answer](README.md) · [Handbook](../README.md)

Score the first attempt before opening the worked answer. Record the minute and the candidate’s actual statement, calculation or diagram for every award. A credible alternative design earns the same credit when it meets the stated constraints. This is a practice rubric, not a hiring standard.

## Score eight dimensions out of four

Use **0** for missing or contradicted evidence, **1** for naming a concern without resolving it, **2** for a workable baseline, **3** for a defensible decision with one material gap and **4** for a decision supported by evidence and tested against a changed constraint.

| Dimension | Evidence for 2 | Evidence for 4 | Score and minute |
| --- | --- | --- | --- |
| Customer contract | Defines the customer action and at least one non-goal | Resolves when the action becomes binding, including expiry or cancellation | /4 |
| Capacity reasoning | Estimates a relevant rate or storage volume with units | Identifies the limiting resource, checks an independent constraint and gives a threshold that changes the design | /4 |
| Ownership and correctness | Identifies an authoritative record | Names the atomic transition and shows why a retry or concurrent action cannot violate the invariant | /4 |
| Architecture and interfaces | Traces a complete happy path | Shows where state survives, compares an alternative and explains what changes across the boundary | /4 |
| Failure recovery | Names a likely failure and retry behavior | Traces a lost reply, restart and delayed operation using durable evidence | /4 |
| Adaptation | Recognizes the changed requirement | Demonstrates the conflict, offers two choices and revises the original design explicitly | /4 |
| Operational leadership | Names useful metrics and a rollback | Assigns a decision owner, defines stop and resume conditions and proposes a measurable rehearsal | /4 |
| Communication | Explains a recommendation within the time limit | Keeps assumptions visible, answers interruptions and closes with quantified cost and residual risk | /4 |

**Total ____ / 32.** Use 26–32 as a cue to try a harder interruption, 19–25 to repeat the weakest two segments, and 0–18 to rebuild the core flow before adding features. Regardless of total, repeat the correctness and recovery segments if the design permits an unexplained charge, silently discards an accepted operation or relies on an unavailable authority.

## Calibrate the score

A candidate says, “I’ll send a new catalog to every store and track the percentage deployed.” This identifies distribution and an operational signal. It gives no decision about the store that has not received the release. Award at most 1 for operational leadership from that statement alone.

A stronger answer names the person who may suspend admissions, the evidence of a stale store, the condition for resuming and the customer-visible impact. Give 4 if the candidate also tests this procedure under a credible failure. A different choice, such as explicitly bounded offline pricing, can also earn 4 if it has an approved limit and an enforceable expiry.

## Interviewer follow-ups

Use one question at a time. Give the candidate room to update the board before asking another.

| If the candidate says | Ask | Listen for |
| --- | --- | --- |
| “The network is fast enough.” | Which shared link carries all the copies? | Aggregate bytes, effective throughput and deadline margin |
| “We can roll back.” | What happens when the original activation arrives after rollback? | A durable ordering rule separate from content identity |
| “We always use the latest.” | Which revision applies to the second scan after a restart? | A precise basket contract and durable evidence |
| “We can serve offline.” | How does an isolated store learn about an unplanned reversal? | An explicit business concession or a safe pause |
| “We need a distributed database.” | Which operation needs agreement and how often does it run? | A specific authority boundary and rate estimate |

## Debrief in five minutes

- **Keep** — Which number or failure timeline materially improved the decision?
- **Repair** — Which promise was asserted without a mechanism to enforce it?
- **Repeat** — Change one assumption and redraw only the affected flow. For example, halve the store link to 2 Mbit/s. The transfer alone now takes 256 seconds. Where does the remaining 44 seconds go?
- **Close** — Deliver a 60-second recommendation with the revised threshold and the decision still needed from the business owner.
