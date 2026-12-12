"""Offline integrity exercise. Synthetic bytes, no network or uploaded files."""
from hashlib import sha256
from zlib import crc32


def internet_checksum(data):
    """RFC 1071 arithmetic over the supplied bytes only, not a TCP packet."""
    data += b"\x00" if len(data) % 2 else b""
    total = sum(int.from_bytes(data[i:i + 2], "big") for i in range(0, len(data), 2))
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    return (~total) & 0xffff


def fingerprints(data):
    return (len(data), internet_checksum(data), crc32(data), sha256(data).hexdigest())


def verify(chunks, expected_size, expected_digest):
    digest = sha256()
    size = 0
    for chunk in chunks:
        size += len(chunk)
        digest.update(chunk)
    return size == expected_size and digest.hexdigest() == expected_digest


if __name__ == "__main__":
    parts = (b"AB", b"CD", b"EF")
    data = b"".join(parts)
    expected = fingerprints(data)
    for name, chunks in [
        ("original", parts),
        ("different chunk sizes", (b"A", b"BCDEF")),
        ("flipped bit", (b"@B", b"CD", b"EF")),
        ("truncated", parts[:2]),
        ("reordered", (parts[1], parts[0], parts[2])),
        ("duplicated", (parts[0], parts[0], parts[2])),
    ]:
        values = fingerprints(b"".join(chunks))
        print(name, "matches [length, checksum, CRC32, SHA256]:",
              [x == y for x, y in zip(values, expected)],
              "accepted:", verify(chunks, expected[0], expected[3]))
