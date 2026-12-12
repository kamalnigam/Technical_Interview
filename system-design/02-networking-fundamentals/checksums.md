# Checksums and data integrity for proof of delivery

[Handbook](../README.md) · [← Load balancing](load-balancing.md) · [API fundamentals →](../03-api-fundamentals/README.md) · [Integrity exercise](integrity.py)

**Interviewer** — A courier uploads a delivery photo over HTTPS. Every multipart upload request succeeds, the object store returns an ETag and our order service marks the package delivered. A week later the buyer sees the wrong photo. Where would you look first?

> I would preserve the exact object version and the evidence used to approve the delivery. Then I would compare the digest of that version with the expected digest recorded at capture, and inspect which delivery the application bound to it. A byte-perfect upload can still be the wrong photo. I need separate evidence for content integrity, provenance and business ownership.

The case extends the [courier tracking exercise](tcp-udp.md). A newer position can supersede a missed location update. Evidence for a completed delivery needs a stable identity and a verifiable history.

## 1. Identify the boundary each check covers

| Mechanism | What is checked | What remains uncertain |
| --- | --- | --- |
| Ethernet frame check sequence | Accidental corruption of a frame on a link | Bytes may change after the receiving interface accepts the frame |
| IPv4 header checksum | IPv4 header fields, including fields modified in transit | The payload is outside this check. IPv6 omits the base-header checksum |
| TCP checksum | Transport header, data and an IP pseudo-header | An application can assemble the wrong chunks after successful delivery |
| TLS record protection | Integrity of protected records between TLS peers | A terminating gateway may subsequently transform or misroute the content |
| Per-part object checksum | Bytes of a particular part | The selected parts may have the wrong order, identity or completeness |
| Full-object SHA-256 against a trusted expectation | Equality of the assembled byte sequence with overwhelming confidence | Whether the expected bytes belong to this delivery and who supplied them |
| Authorized business transition | Relationship among tenant, courier, delivery, evidence version and allowed state | Whether the scene in the photo is genuine requires separate business controls |

Ask which bytes were processed, when the expected value was established and who can modify it. Computing a digest for the first time after a bad assembly creates a perfectly reproducible fingerprint of the wrong file.

## 2. Calculate a checksum by hand

The Internet checksum uses 16-bit one’s-complement addition. Add adjacent network-order byte pairs, fold any carry back into the low 16 bits and complement the result. An odd trailing byte gets a zero partner for the calculation. The zero is not appended to the transmitted application body. See [RFC 1071](https://www.rfc-editor.org/rfc/rfc1071.html) and the [TCP checksum definition](https://www.rfc-editor.org/rfc/rfc9293.html#section-3.1).

For the six ASCII bytes ABCDEF, the following arithmetic covers **only the example bytes**. A real TCP checksum includes additional fields.

```text
AB      0x4142
CD      0x4344
EF      0x4546
sum     0xC9CC
invert  0x3633
```

Swap the first two complete words to obtain CDABEF. The sum remains 0xC9CC because addition is commutative. This does not imply that TCP presents reordered stream data to the application. The example models a faulty multipart assembler that produced different bytes **after** transport delivered its input correctly.

**Follow-up — Why not always use a CRC?** CRCs apply polynomial arithmetic to the bit sequence. They are sensitive to ordering and useful for accidental corruption, with exact detection properties determined by the polynomial and message length. CRC-32 and CRC-32C use different polynomials. Agree on the algorithm and representation before comparing values. The exercise uses Python’s standard CRC-32. A CRC cannot establish who authorized an object. A cryptographic hash also requires a trustworthy reference. If origin authentication is required, bind the digest and relevant metadata in an authenticated record or a verifiable signature, with a defined key owner.

## 3. Reproduce a silent assembly error

Run `python3 system-design/02-networking-fundamentals/integrity.py`. The [offline exercise](integrity.py) compares the final bytes with the original six-byte reference.

| Change | Length matches | Internet checksum matches | CRC-32 matches | SHA-256 matches |
| --- | --- | --- | --- | --- |
| Same bytes with different chunk boundaries | Yes | Yes | Yes | Yes |
| One flipped bit | Yes | No | No | No |
| Final part omitted | No | No | No | No |
| First two words swapped | Yes | Yes | No | No |
| First word repeated in place of the second | Yes | No | No | No |

These are results for the supplied inputs. They do not establish universal detection rates. The verifier updates a single SHA-256 context with each chunk in order. This gives the same digest as hashing the assembled byte stream. Hashing each part separately, concatenating the digests and hashing that concatenation generally produces a different value.

**Why keep length as well as a digest?** Length can reject an incomplete transfer early, inform resource limits and aid diagnosis. Two equal-length objects can carry different content. Enforce a size limit during ingestion independently of the claimed length.

## 4. Draw a verification pipeline that survives retries

```mermaid
flowchart LR
    C[Courier device] --> M[Authorized upload manifest]
    C --> U[Numbered parts]
    U --> O[(Immutable object version)]
    M --> V[Verifier]
    O --> V
    V -->|Matches| A[Bind version to delivery]
    V -->|Mismatch| Q[Hold for investigation]
    A --> L[(Delivery ledger and outbox)]
```

1. **Define the representation.** Decide whether the contract covers the captured original or an approved derivative. If a client strips metadata or compresses an image, establish the expected digest after that intended transformation. Keep original and thumbnail identities separate.
2. **Create the manifest.** Authorize the courier for the tenant and delivery. Record an upload ID, allowed size, expected byte count, algorithm, expected digest and expiry. Do not let an ordinary retry silently replace the reference value.
3. **Upload resumable parts.** Bind part numbers, byte ranges and checksums to the upload. Retry a missing part under the same identity. Reject incompatible replacements. At finalization verify complete coverage without gaps or duplicate ranges.
4. **Freeze a version.** Resolve an immutable object identifier and read that exact version for verification. A mutable path such as “latest photo” allows a replacement between validation and later display.
5. **Compare end to end.** Use a provider-validated full-object checksum if its algorithm and representation match the contract. Otherwise stream the pinned version through the verifier. Record expected and observed values, algorithm, object version and verification time.
6. **Publish the business result.** Persist the authorized delivery transition and the associated event in one local transaction. Keep mismatched content outside the successful path. If the verifier cannot read storage, retry under a bounded policy. An unavailable verifier has not established corruption.

**Interviewer — Can the ETag replace the digest?** Treat a generic ETag as a representation validator. With Amazon S3, multipart uploads and encryption choices affect its interpretation. Check whether a returned checksum represents the full object or a composite of parts. The [S3 integrity guide](https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity-upload.html) describes these distinctions.

**What if an HTTP gateway transforms the upload?** [RFC 9530](https://www.rfc-editor.org/rfc/rfc9530.html) distinguishes Content-Digest for HTTP message content from Repr-Digest for the selected representation. A partial response can carry only a range while the representation covers the entire object. A multipart form body also contains boundaries and fields. Hashing that envelope will not yield the digest of the photo alone. Specify the byte boundary and encoding explicitly.

## 5. Estimate the cost of independent verification

Assume 120,000 photos per hour, averaging 3 MiB after client-side processing. That is roughly 33.3 photos/s and **100 MiB/s** of sustained ingestion. Reading every object again adds another 100 MiB/s of storage reads before retries. At a fourfold peak, the verifier must process 400 MiB/s.

Suppose a measured worker sustains 80 MiB/s end to end and the team wants to operate at no more than 70% of that figure. The usable rate is 56 MiB/s per worker. Eight workers cover the peak. Nine are needed to retain that capacity after losing one worker. This assumes storage, bandwidth and request quotas scale with worker count. Measure them separately.

A ten-minute pause at average load builds 60,000 MiB of backlog. Eight workers at the planning rate offer 448 MiB/s. At 100 MiB/s continuing input, catch-up takes about 172 seconds. At 400 MiB/s continuing input it takes 1,250 seconds, nearly 21 minutes. The same backlog has radically different recovery times. Track oldest pending proof age alongside byte throughput.

## 6. Defend the incident response

| Evidence | Investigation | Decision |
| --- | --- | --- |
| Part checksum mismatch | Compare upload ID, range, part number and length | Retry only the affected part if the original remains available |
| Parts match but final digest differs | Check order, missing ranges, encoding and final version | Stop publication and rebuild from verified parts |
| Full digest matches but buyer sees another image | Inspect delivery binding, authorization and thumbnail cache identity | Contain exposure, preserve evidence and correct the mapping |
| Storage read times out | Compare queue age, storage latency and retry count | Keep verification pending. Avoid a false rejection |
| Original is valid but a later read differs | Confirm the same version and compare archived evidence | Isolate the affected copy and investigate recovery options |

**Final recommendation.** Preserve the expected digest independently, verify an immutable version and authorize its binding to one delivery. A successful upload is a transport milestone. The courier needs to know when the business operation is complete. The [next chapter](../03-api-fundamentals/README.md) turns those distinct outcomes into an API contract.
