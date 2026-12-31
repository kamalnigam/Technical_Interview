# Design an online code editor that survives a runtime restart

[Handbook](../README.md) · [← Flight reservations](flight-reservations.md) · [Problem index](README.md) · [Draft recovery exercise](editor_lab.py)

**Interviewer** — A candidate spends 35 minutes solving an interview problem. They press Run. The execution environment restarts. The browser reconnects and the editor shows the starter template. Can we get the solution back?

**Candidate** — I would ask which copy the editor loaded and what the last save indicator promised. A runtime restart should have no authority to replace the draft. I want the browser to retain unacknowledged edits, the workspace service to own saved revisions and the runner to receive an immutable input. Then we can recover each independently.

## Minutes 0–5 · Decide what can be recovered

Assume a browser editor with several files, autosave, a Run button, test results and final submission. One active writer per workspace is enough for the first release. An interviewer can observe. A second tab may request control. Simultaneous collaborative editing is a follow-up.

| UI state | Evidence | What survives |
| --- | --- | --- |
| Editing | Text is present in memory | A remote runner restart while the tab remains alive |
| Saved on this device | The browser committed the pending edit batch locally | An ordinary reload while the browser retains that storage |
| Saved to workspace | The service durably committed a named revision | Browser loss and runtime replacement within the storage failure model |
| Submitted | A submission receipt references a sealed workspace revision | Later edits cannot change the graded input |

Aim for an online save acknowledgment within two seconds at p99 and restoration of the last server revision within five seconds after reconnect. Declare what happens if the browser crashes before a local write finishes. The most recent keystrokes may be lost. If the device is destroyed while offline, no server can reconstruct edits it never received.

## Minutes 5–10 · Size autosave and execution independently

Assume 100,000 open editors, 40% actively typing and one batch per active editor every two seconds. That is 20,000 batch writes/s. At 1 KiB per batch, ingest roughly 19.5 MiB/s before replication. Reuploading a 200 KiB project on each flush would consume about 3.8 GiB/s.

Snapshot every 100 accepted batches or when the accumulated patch size reaches a configured threshold. At steady state, 20,000 batches/s implies around 200 snapshots/s under the count trigger alone. At 200 KiB per snapshot, budget another 39 MiB/s of logical writes before chunk reuse. Stagger compaction and measure how many patches a reconnect actually replays.

If 5% of the 100,000 users press Run in the same ten-second interval, the service receives 500 jobs/s. At a mean four-second execution time, sustained demand is about 2,000 concurrent jobs. A surge in execution must not consume the storage connections needed for saving drafts. Separate the queues, resource budgets and failure domains.

## Minutes 10–16 · Give the workspace an independent lifetime

```mermaid
flowchart LR
    E[Browser editor] --> J[Local pending edit journal]
    J --> W[Workspace API]
    W --> L[(Revision log and receipts)]
    L --> S[Immutable workspace snapshots]
    E --> R[Run API]
    R --> S
    R --> Q[Execution queue]
    Q --> X[Disposable isolated runner]
    X --> O[Run output store]
    O --> E
```

Partition the revision log by workspace ID. Each accepted batch changes one workspace head. A batch may contain edits to several files so a rename and its import changes can land together. Use stable file IDs and validate paths within the workspace. Keep the initial template as revision zero. Only explicit creation or reset may select it.

| Record | Identity and purpose |
| --- | --- |
| Workspace head | Workspace, current revision, writer epoch and access policy |
| Edit batch | Workspace, client incarnation, sequence, base revision, operations and digest |
| Receipt | Stable batch identity, request digest and committed revision |
| Snapshot | Workspace revision, file manifest and immutable content references |
| Run | Run ID, input revision, toolchain version, test-set version, attempt and status |
| Submission | Submission ID, candidate, workspace revision and acceptance receipt |

A worker receives only the selected inputs and a bounded output destination. Keep runtime storage disposable, constrain compute and execution time, isolate users and restrict access to workspace credentials. The runner cannot update the workspace head.

## Minutes 16–25 · Walk a keystroke through Run

1. Apply the change immediately in the editor. Persist a local batch with its original base revision and stable ID. Use a short debounce plus a maximum flush interval so continuous typing cannot postpone transmission forever. Keep one in-flight write per workspace and collect subsequent edits separately.
2. Send a conditional update for the expected revision. A strong entity tag and [HTTP If-Match](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1) can express that precondition. Authenticate the workspace and verify the writer epoch. A repeated batch with an existing receipt must never reapply its operations. Provide a receipt lookup so the client can resolve an uncertain update even after the head advances.
3. For a new batch, validate the base revision and file operations. Persist the patch, advance the head and record the receipt atomically. Return the committed revision. Remove only the acknowledged batch from local storage. Typing during the network round trip must survive the response.
4. On Run, capture a boundary in the local edit sequence. Flush all batches through that boundary. If the workspace is offline, show that the current run is waiting for synchronization. Offer an explicitly labeled run of the previous saved revision only if the candidate chooses it.
5. Materialize the exact accepted revision from a snapshot and its remaining patches. Verify the manifest before queueing the job. Later edits can move the head while this job waits. An execution retry always uses the same revision and toolchain.
6. Bind output to run ID and attempt. If the user is now editing revision 44 while revision 42 finishes, label the result accordingly. A late output stream cannot replace a newer run's output or write source files back into the editor.

## Minutes 25–33 · Lose a save acknowledgment and restart the runtime

The server and browser agree on revision 40. The candidate types two changes, A and B. Follow the durable copies through the failure.

| Event | Workspace head | Browser pending | Recovery consequence |
| --- | ---: | --- | --- |
| A committed, response lost | 41 | A | The same batch identity can recover receipt 41 |
| Candidate types B | 41 | A, B | Keep B behind A in the journal |
| Runtime disappears | 41 | A, B | Execution state changes independently |
| Browser reconnects | 41 | B after receipt lookup | Apply B against its known predecessor |
| B committed | 42 | Empty after acknowledgment | Run can pin revision 42 |

**Interviewer** — Why not download revision 41 and append the entire local draft?

**Candidate** — A is already present on the server. Reapplying it might duplicate a line or shift the offsets used by B. Recover the receipt chain first. Rebuild from the latest common base and apply each uncommitted operation once. If the server has advanced through someone else's changes, preserve the local draft as a recovery copy and reconcile it with the remote version.

A workspace fetch error must show a reconnect state. Returning an empty workspace or a starter template on timeout risks turning a temporary outage into a permanent overwrite at the next autosave.

## Minutes 33–39 · Reopen the interview in a second tab

When the second tab takes control, advance the writer epoch durably. Reject new mutations from the first tab even if its WebSocket is still connected. Let the old tab export its draft. If both users must edit simultaneously, revisit the document model, conflict semantics and offline merge tests before choosing operational transformation or a replicated data type.

Browser storage can be evicted or reach quota. [MDN's storage and eviction guide](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria) describes those limits. If a local write fails, keep the visible buffer, disclose the reduced recovery guarantee and offer an export. Do not display a local-save success indicator.

Compaction must preserve the recovery contract. Publish a verified snapshot before pruning covered patches. Keep the receipts needed for the supported offline retry window. Pin submissions and active run inputs independently. If a client returns after receipt retention expires, offer comparison with its preserved local copy instead of guessing whether an edit was applied.

## Minutes 39–45 · Test recovery before testing the compiler

Run `python3 editor_lab.py`. It uses SQLite to model atomic patch acceptance and receipt recovery. Interrupt two saves before commit, after commit but before acknowledgment, or after acknowledgment. Restart the runner, retry the same batches and verify the submitted input stays pinned across later edits.

In staging, restart the runtime during a save, close the tab with the network disconnected, exhaust local storage and let another tab take over. Compare the exact recovered files, acknowledged revision and executed manifest. Track time since last durable save, recovery conflicts, unacknowledged bytes and run results displayed against the wrong revision. Keep candidate source out of ordinary telemetry.

**Closing recommendation** — Fund the durability of the candidate's work separately from execution capacity. A runtime outage can delay feedback. It should never decide which draft the candidate sees.

Further practice · [WebSocket recovery](../03-api-fundamentals/websockets.md) · [Worker takeover](job-scheduler.md)
