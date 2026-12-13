# Mock interview · Publish a flash-sale price list

[Handbook](../README.md) · [Timed prompts](rehearse.py) · [Scorecard](scorecard.md) · [Worked answer](README.md)

## Candidate brief

> A retailer wants to publish a new price list for a nationwide flash sale. Stores must be able to explain the price a customer paid, even when a sale crosses a price change. Design the publishing and checkout paths.

Use a blank board and 45 minutes. Start by asking the interviewer questions. If working alone, open each disclosure only at its assigned time. Write decisions as you go. Preserve the original diagram when the interviewer changes a requirement.

| Clock | What to produce |
| --- | --- |
| 00–05 | Clarifying questions, one customer promise and exclusions |
| 05–10 | Two estimates that change the design |
| 10–16 | Write and read contracts, identity and authoritative state |
| 16–25 | One diagram and one end-to-end checkout |
| 25–33 | A failure timeline and recovery procedure |
| 33–39 | Revised design under a changed constraint |
| 39–43 | Rollout, operational ownership and evidence for release |
| 43–45 | Recommendation, residual risk and a condition for changing course |

<details>
<summary>Minute 5 · Workload and product answers</summary>

There are 400 stores. Each has a local checkout service and multiple tills. All stores receive the same one-million-item price list. Assume 64 bytes per encoded item. Every store has a dedicated 4 Mbit/s distribution allowance. The central publisher can send 500 Mbit/s. Stores must stage a full release within five minutes of artifact availability. Publication is scheduled at least ten minutes after the artifact becomes available.

A basket must use one complete revision. Eligible stores open new baskets on the scheduled revision at noon. Existing baskets retain their original prices for at most 15 minutes. Assume clocks have a verified error bound of one second for connected stores. Agree how to handle boundary uncertainty. At peak, each store opens five baskets/s with 20 items each. The target for a local price lookup is p99 below 20 ms. Payment and tax calculation are out of scope.

</details>

<details>
<summary>Minute 16 · Architecture challenge</summary>

A teammate wants one central price API call per line item. A second teammate wants each till to download the entire list. Compare both with your proposal. Draw what is shared by a store and what survives its restart.

</details>

<details>
<summary>Minute 25 · Failure injection</summary>

A basket opens at 11:59:58. At noon the store activates a new list. Its acknowledgment disappears. The store restarts at 12:01 and the buyer returns to the till. At 12:02 central operations discovers a pricing error and wants to reverse the release. A delayed copy of the noon activation arrives at 12:03. Explain which prices are used and why.

</details>

<details>
<summary>Minute 33 · Change one constraint</summary>

Twenty stores are unreachable from 11:55 until 12:20. Operations wants uninterrupted sales everywhere. Merchandising requires that no new basket uses obsolete prices after a central emergency reversal. You may change one promise with explicit approval. Present two alternatives and recommend one.

</details>

<details>
<summary>Minute 39 · Release review</summary>

Name the operational owner of the decision to pause sales, the signal that triggers it and the evidence required to resume. Explain how you would test this before the sale.

</details>

<details>
<summary>Minute 43 · Executive close</summary>

You have two minutes. Give a recommendation, one number that changed your architecture, the failure you cannot eliminate and the product decision still required.

</details>

## Run without opening disclosures manually

From the repository root, run `python3 system-design/10-interview-framework/rehearse.py` for the 45-minute session. Use `--preview` to print the prompts immediately for an interviewer. The timer prints to the terminal, accepts no input and records no answers. Stop it with Ctrl+C.

At the end, grade the evidence on your board using the [scorecard](scorecard.md) before comparing with the [worked design](README.md). The worked design is one defensible answer. A different architecture can earn full credit.
