# Content delivery networks for a global returns launch

[Handbook](../README.md) · [← Distributed caching](distributed.md) · [Edge cache lab](cdn_lab.py) · [Pub/Sub →](../06-asynchronous-communication/README.md)

**Interviewer** — We are launching a new return policy in three languages. The public page attracts most of the traffic, but it also shows a signed-in buyer’s refund amount. The CDN pilot reports a 99.67% hit rate. Marketing wants the new policy visible worldwide within one minute. Would you launch?

> I would split the public policy from the buyer’s refund before sharing any response. Then I would test which requests are allowed to reuse the same bytes. The highest hit rate in our exercise comes from serving the wrong language to two thirds of readers. Finally, I would define whether the one-minute commitment applies to new requests, already open pages or the decision that actually authorizes a return.

## 1. Draw the boundary around the representation

A content delivery network (CDN) serves requests through geographically distributed points of presence (PoPs). DNS or network routing directs the client to an edge. The chosen edge may depend on network path, available capacity and provider policy. A nearby edge can shorten connection setup and reuse established connections upstream. An edge miss can still travel to a distant origin.

| Resource | Delivery rule | Why |
| --- | --- | --- |
| Versioned policy artwork | Public, long lifetime, new URL for changed bytes | Old and new assets can coexist during rollout |
| Current policy for one market and language | Shared, short freshness lifetime and validator | Text changes without changing the entry URL |
| Buyer’s eligibility and refund estimate | Separate authenticated endpoint, bypass shared caching, return private, no-store | Output depends on identity, purchases and current state |
| Submit return | Authoritative command service | Recheck the applicable policy and entitlement at commit |

A shell containing a buyer’s name, an order number or a personalized bootstrap object is already personalized. Loading the amount separately cannot make that shell public. Keep session data out of shared HTML, redirects and embedded state. Verify that edge rules respect the origin’s intent and test the same URL with two authorized buyers. A response marked no-store today does not erase an older shared copy. Remove any previously cached private response and investigate exposure separately.

**Which policy governs the transaction?** An order bought under an earlier policy may retain its original terms. Record the policy version and relevant effective date with the order or decision. The public page can explain current terms. The approval service resolves the applicable version independently.

## 2. Follow the first request

```mermaid
flowchart LR
    C[Browser] --> E[Edge PoP]
    E -->|Public miss| S[Regional shield]
    S -->|Shield miss| O[Policy origin]
    E -->|Personalized request bypasses shared storage| A[Authenticated returns API]
    A --> W[(Order owner)]
```

In a pull model, the first request populates a location. Pre-positioning selected launch assets can improve the first interaction, at a cost for regions that never use them. A shield is an additional shared cache between many edges and the origin. It can combine repeated misses across regions. It adds another hop on a miss and concentrates traffic. Choose placement using origin latency, request cost and failure domains. [CloudFront Origin Shield](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/origin-shield.html) is one implementation.

**What if 40 edges request six representations at once?** With a single successful fill per edge and representation, the origin could see 240 fills without a shield. One warmable shield with perfect request collapsing can reduce this to six. A cold shield without coordination can forward multiple simultaneous requests before its first response arrives. Test a synchronized launch with slow upstream responses and verify the origin can survive loss of that layer. The [distributed cache chapter](distributed.md) explains how to budget fallback traffic.

## 3. Prove the cache key is correct

For a fixed host, market, path and release, assume the only remaining differences are three languages and two content encodings. A campaign query parameter changes analytics only. Two requests may share a stored result when the selected representation and relevant response metadata are interchangeable.

Run `python3 system-design/05-caching-fundamentals/cdn_lab.py`. The [experiment](cdn_lab.py) makes two passes through 40 locations, three languages, two encodings and 50 campaign values. It compares each delivered language and encoding with the expected result.

| Key for this fixed resource | Edge misses out of 24,000 | Edge hit rate | Origin fills through one shield | Incorrect responses |
| --- | ---: | ---: | ---: | ---: |
| Encoding alone | 80 | 99.67% | 2 | 16,000 |
| Language, encoding and campaign | 12,000 | 50% | 300 | 0 |
| Language and encoding | 240 | 99% | 6 | 0 |

The first English response becomes the shared answer for Hindi and French readers. The second policy preserves correctness but fragments demand. The third removes only a dimension proven irrelevant. If campaign changes promotional terms, the third policy becomes incorrect. Revisit the contract when marketing changes how the origin renders the page.

In production, make market and language explicit in a canonical path such as `/in/hi/returns`. If negotiating language by header, ensure the edge and downstream caches select compatible variants. Use the appropriate Vary fields and verify the provider’s key configuration. Passing a header upstream while ignoring its effect on the key can mix representations. Preserve meaningful query parameters and test default locale, omitted values and alternate encodings.

The experiment assumes sequential requests, unlimited storage, no expiry and a shared shield. It counts fills, not actual bytes transferred. A few large videos can dominate bandwidth even when almost every small request hits. Measure byte hit rate and regional p95 separately.

## 4. Translate one minute into HTTP behavior

Suppose a public English policy is selected by URL and the origin varies the encoded bytes. An illustrative response for one encoding is below.

```http
Cache-Control: public, max-age=15, s-maxage=60
Vary: Accept-Encoding
ETag: "in-en-policy-42-br"
Age: 52
```

Here Age is shown on a cached response. Ignoring transit time and clock uncertainty, a shared cache has about eight fresh seconds left. For a browser using the 15-second lifetime the response is already stale. The browser can use it for the current response but should validate before reusing it for a subsequent ordinary request. Starting a new 60-second interval at each edge would violate the intended bound. See [RFC 9111 on freshness and age](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.2).

A conditional request can send `If-None-Match` with the saved validator. A 304 response permits reuse of the representation with updated metadata, saving body transfer while still consuming validation work. A changed representation needs an appropriate new validator. Distinguish no-cache, which requires successful validation before reuse, from no-store, which directs caches not to store the response. See [HTTP cache directives](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2).

**Does a 60-second shared lifetime satisfy a 60-second rollout?** Only under additional assumptions. Suppose the update commits at noon but an origin replica still returns old text at 12:00:20 as freshly validated. A 60-second edge lifetime could carry that text to 12:01:20. Allocate the minute across origin convergence, freshness, propagation and delivery uncertainty. For example, reserve 15 seconds for origin convergence and five for margin, leaving at most 40 seconds of shared freshness. Disable stale serving beyond the agreed limit. An already open page needs a separate refresh mechanism.

## 5. Release, invalidate and recover

1. **Stage immutable assets.** Upload the new version and verify it across target origins before changing the short-lived entry page. Retain the old assets while old documents can reference them.
2. **Publish the policy version.** Commit the new current-version pointer and a durable publication event together. A [Pub/Sub consumer](../06-asynchronous-communication/README.md) can invalidate known mutable variants. Do not let a delayed event restore an older pointer.
3. **Verify convergence.** Probe multiple markets and languages, comparing version, digest, cache status, age and response time. Include both warm locations and a previously untouched one. A purge request accepted by a provider is not evidence of what each browser displays.
4. **Protect the origin.** Target invalidations narrowly. Coalesce fills, cap concurrent origin requests and stagger optional prewarming. During an outage, an old decorative asset may remain acceptable. A policy past its permitted age requires an explicit unavailable state or another verified source.
5. **Reverse safely.** Publish a new release that points to the validated prior content, preserving monotonic release ordering. Recheck effective dates for orders placed during the failed release. Rolling back public text cannot undo accepted decisions.

**Launch verdict.** I would sign off after the identity and locale matrix passes, a delayed origin fits the freshness budget and a cold launch stays within origin capacity. The operational dashboard should show the oldest policy observed per market alongside latency, errors, hit rates and origin request cost.
