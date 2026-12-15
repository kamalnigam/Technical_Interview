# Design authentication when a region misses every logout event

[Handbook](../README.md) · [← Distributed cache](distributed-cache.md) · [Problem index](README.md) · [Revocation exercise](revocation_lab.py) · [UPI-style transfers →](upi-transfers.md)

**Interviewer** — A customer signs out a lost phone from a laptop in Mumbai. The phone is still connected to a Singapore gateway that has lost its link to our session service. Can we promise the phone loses access everywhere within 60 seconds?

**Candidate** — Yes, if the business will let an isolated gateway stop accepting protected requests. I would start the clock at the durable revocation commit and measure the last successful admission across every access path. If the laptop cannot reach a writer, it must show that global sign-out is pending. Clearing a browser cookie gives us no evidence about the phone.

## Minutes 0–5 · Define the promise precisely

Assume a consumer application with web and mobile clients, a trusted identity provider, three serving regions and device-specific sessions. We own the session service and resource gateways. Delegate the identity ceremony to the provider. Own the lifecycle of our application sessions, including recovery and administrative suspension.

| Action | Required behavior |
| --- | --- |
| Sign out one device | Revoke its session and refresh family. Leave unrelated devices active. |
| Recover an account | Advance the account generation. All older device sessions become unusable. |
| Read a private profile | Permit a bounded period of cached evidence. No new admission 60 seconds after revocation commits. |
| Change a recovery address | Require fresh authentication and an online session decision. Defer while authority is unavailable. |
| Public browsing | Continue independently of the session service. |

Ask about in-flight requests, background exports and live streams. An admission deadline does not cancel a database operation that has already started. If product wants a deadline on releasing sensitive data, check authorization again at delivery. A downloaded file is outside the server's control.

## Minutes 5–10 · Calculate the cost of fresh evidence

Assume 12 million signed-in sessions, 1.2 million active in a typical minute and 240,000 protected requests/s. An online session lookup for every request creates 240,000 lookups/s before retries. A five-minute access token validated only by signature could remain acceptable for nearly five minutes after revocation.

Consider an intermediate design. Issue a positive session decision valid for 45 seconds, shared within a region for the same session and account generation. If 1.2 million continuously active sessions each touch one region, steady renewal demand is about 26,667/s. If each touches two regions, plan for about 53,333/s. Independent per-process caches can multiply that again.

These are planning estimates. A million sessions all returning after a sporting event create a different peak. Spread proactive refreshes earlier, join concurrent lookups and measure distinct session-region pairs per second. Never move the original expiry later to smooth demand.

## Minutes 10–16 · Draw the trust boundaries

```mermaid
flowchart LR
    C[Web or mobile client] --> I[Identity provider]
    C --> A[Login and refresh service]
    A --> I
    A --> S[(Authoritative session shards)]
    C --> G[Regional gateway]
    G --> R[Regional decision cache]
    R --> S
    S --> O[Revocation outbox]
    O --> R
    G --> P[Protected resources]
```

Partition by account so that account recovery and device refresh can serialize on the same shard. Replicate each shard across failure domains. Use an authoritative read for every new positive decision. A stale replica that can keep renewing a revoked session destroys the bound.

| Record | Fields used in a decision |
| --- | --- |
| Account | Subject ID, authentication generation, suspension state |
| Session | Random session ID, subject, account generation at login, device label, session revision, idle and absolute expiry, revocation state |
| Refresh family | Session ID, current credential digest, rotation sequence, consumed credential history |
| Cached decision | Subject, session, generations, authority observation time, hard deadline, verdict |

The decision cache records session validity. Resource services still check tenant membership, object ownership and permitted actions. If those permissions need a tighter deadline, give them their own freshness contract.

## Minutes 16–25 · Walk through login, use and refresh

1. Start an authorization code flow with PKCE and bind the return to the initiating client session. Verify the provider response, expected issuer, client audience and nonce as applicable. Use the provider's stable issuer and subject pair as the external identity. An email address can change.
2. Create a device session at the current account generation. For browser access, keep long-lived credentials in a server-side backend and use a secure, HttpOnly session cookie with appropriate SameSite and request-forgery protections. A native client stores its refresh credential in platform-protected storage.
3. For an API access token, verify the configured token type, algorithm, trusted issuer, audience, signature and time bounds. Reject a login identity token at an API expecting an access token. See [JWT best current practices](https://www.rfc-editor.org/rfc/rfc8725.html#section-3.12).
4. Match the token to a current session decision. On a miss, read the authoritative account and session together. Bind the decision deadline to that observation, even if the network reply arrives much later. Never serve past token expiry, session expiry or the decision deadline.
5. On refresh, check the account generation and active session in the transaction that consumes the old credential and records its successor. Serialize concurrent refreshes on the client. Under a strict rotation policy, reuse of a consumed credential revokes the family and requires sign-in again. A lost response can therefore inconvenience a legitimate user. See [OAuth security guidance on refresh tokens](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14).

A refresh racing logout either commits before revocation, leaving its new credential in the revoked family, or observes revocation and fails. A disconnected region cannot mint fresh sessions from cached positive decisions.

## Minutes 25–33 · Prove the outage bound

Let the last successful authority check occur just before the revocation commits. The gateway misses every invalidation. Assume the authority and gateway clocks can each differ from real time by at most two seconds, in opposite directions.

| Contribution | Worst case in this design |
| --- | ---: |
| Decision lifetime from authoritative observation | 45 s |
| Relative clock error | 4 s |
| Additional interval before a live stream checks again | 5 s |
| Total before stream enforcement | 54 s |

New request checks happen at admission and have a 49-second upper bound. The stream calculation leaves six seconds of margin. These are explicit engineering assumptions, not protocol defaults. If clock uncertainty exceeds the budget, refuse cached positive decisions. After a paused process resumes, check the deadline before releasing buffered messages. An unbounded timer delay cannot support the stream promise.

**Interviewer** — A positive response observed at second zero arrives at second 35. Can we cache it for 45 seconds now?

**Candidate** — That would extend access to second 80 even with perfect clocks. Carry the original deadline through every tier. Record revocation and its outbox event atomically. Once a region observes revision 8 revoked, retain a revision floor that prevents a delayed revision 7 response from reopening the session. Keep that floor until older decisions cannot pass their deadlines. [Token introspection caching guidance](https://www.rfc-editor.org/rfc/rfc7662.html#section-4) explains the freshness trade-off.

## Minutes 33–39 · Change the requirement to immediate suspension

For recovery changes, route the operation through an authority that serializes the session check with acceptance of the sensitive command. A remote check followed by an independent write leaves a race. If the effect belongs to another service, decide whether acceptance or execution is the contractual boundary. Execution-time enforcement requires participation from that service.

When the authority is unavailable, return a temporary service failure for an unverifiable session. Reserve a sign-in challenge for confirmed invalid credentials. Otherwise every transient outage can trigger a fleet-wide login surge. On recovery, limit refresh concurrency and prioritize explicit revocations and account recovery over speculative cache warming.

## Minutes 39–45 · Demonstrate the guarantee

Run `python3 revocation_lab.py`. It explores opposing clock offsets and delayed positive responses. Compare expiry measured from receipt with expiry measured from the authority's observation. Then inspect the late-response case after an invalidation has arrived.

For the integration drill, isolate one region, keep a live subscription open, sign out one device and leave another signed in. Exercise the direct API, subscription, export download and refresh endpoint. Restore the link with events in reverse order. Repeat with account-wide revocation and a paused gateway.

Record revocation commit time, decision revision, last admitted request, last stream delivery and protected requests denied because evidence expired. Use opaque trace IDs. Keep credentials out of telemetry. Treat a successful admission beyond the deadline as a correctness incident even if p99 propagation is excellent.

**Closing recommendation** — Use push events for fast sign-out and expiring authority decisions for the worst case. Make the availability cost visible by reporting how many legitimate sessions lose protected access during regional isolation.
