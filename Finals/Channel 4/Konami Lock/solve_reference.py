"""Independent reference solver for Konami_Lock.

Operates only on the compiled (stripped) binary's raw bytes -- no import
of generate.py, no server secret, no symbol table, and no assumption
about where the compiler placed SALT relative to BLOB.

The check is no longer a repeating-key XOR, so the old solver's trick
(derive the key from the known `L3m0n{` prefix, XOR the rest) is dead:
the keystream is fed back with every recovered plaintext byte, every
constant is derived at run time from a 16-byte salt, and each byte is
also pushed through a 256-entry permutation the program builds for
itself. What a participant does instead -- and what this reproduces -- is
read the routine out of the disassembly and reimplement it:

1. Treat every 16-byte window in the file as a candidate SALT.
2. For each, derive the seed (FNV-1a), rebuild the permutation, and run
   the sealing direction over the known `L3m0n{` prefix. That fixes
   exactly what the sealed blob's leading bytes must be.
3. Search the file for those bytes. A hit gives the blob's offset.
4. Unseal forward from there until the closing brace and check the
   result is a well-formed flag.

Only the real (salt, blob) pair survives all four steps.
"""
import re
import sys

KNOWN_PREFIX = b"L3m0n{"
SALT_LEN = 16
MASK32 = 0xFFFFFFFF
MAX_FLAG_LEN = 128

# Printable, brace-terminated, and long enough to be a real flag body --
# tight enough that an accidental collision elsewhere in the binary does
# not pass, loose enough not to assume a hex-only body.
FLAG_RE = re.compile(rb"^L3m0n\{[0-9a-f]{32}\}$")


def _derive_seed(salt: bytes) -> int:
    h = 2166136261
    for b in salt:
        h = ((h ^ b) * 16777619) & MASK32
    return h


def _build_substitution(seed: int) -> list:
    subst = list(range(256))
    x = seed | 1
    for i in range(255, 0, -1):
        x = (x * 1664525 + 1013904223) & MASK32
        j = (x >> 13) % (i + 1)
        subst[i], subst[j] = subst[j], subst[i]
    return subst


def _rotl8(value: int, n: int) -> int:
    n &= 7
    if n == 0:
        return value & 0xFF
    return ((value << n) | (value >> (8 - n))) & 0xFF


def _rotr8(value: int, n: int) -> int:
    return _rotl8(value, (8 - (n & 7)) & 7)


class _Sealer:
    """One (salt-derived) keystream, stepped one byte at a time."""

    def __init__(self, seed: int):
        self.ks = seed ^ 0xA5A5A5A5
        self.prev = seed & 0xFF
        self.i = 0

    def next_key(self) -> int:
        self.ks = (self.ks * 1103515245 + 12345) & MASK32
        return (self.ks >> 17) & 0xFF

    def advance(self, plain_byte: int) -> None:
        self.prev = plain_byte ^ ((self.i * 7 + 0x5B) & 0xFF)
        self.ks = (self.ks ^ ((plain_byte * 2654435761) & MASK32)) & MASK32
        self.i += 1


def _seal(plaintext: bytes, seed: int, subst: list) -> bytes:
    s = _Sealer(seed)
    out = bytearray()
    for p in plaintext:
        k = s.next_key()
        t = (p + s.prev) & 0xFF
        t ^= k
        t = _rotl8(t, (s.i + 3) & 7)
        out.append(subst[t])
        s.advance(p)
    return bytes(out)


def _unseal(blob: bytes, seed: int, unsubst: list) -> bytes:
    s = _Sealer(seed)
    out = bytearray()
    for b in blob:
        k = s.next_key()
        v = unsubst[b]
        v = _rotr8(v, (s.i + 3) & 7)
        v ^= k
        v = (v - s.prev) & 0xFF
        out.append(v)
        s.advance(v)
    return bytes(out)


def find_flag_in_binary(data: bytes) -> str:
    seen_seeds = set()
    for start in range(len(data) - SALT_LEN + 1):
        salt = data[start:start + SALT_LEN]
        seed = _derive_seed(salt)
        if seed in seen_seeds:
            continue
        seen_seeds.add(seed)

        subst = _build_substitution(seed)
        wanted = _seal(KNOWN_PREFIX, seed, subst)

        pos = data.find(wanted)
        while pos != -1:
            unsubst = [0] * 256
            for idx, s in enumerate(subst):
                unsubst[s] = idx
            region = data[pos:pos + MAX_FLAG_LEN]
            decoded = _unseal(region, seed, unsubst)
            end = decoded.find(b"}")
            if end != -1:
                candidate = decoded[:end + 1]
                if FLAG_RE.match(candidate):
                    return candidate.decode("ascii")
            pos = data.find(wanted, pos + 1)

    raise ValueError("no recoverable flag found in binary")


def solve_from_file(path: str) -> str:
    with open(path, "rb") as f:
        data = f.read()
    return find_flag_in_binary(data)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python solve_reference.py <konami_lock_binary>")
        sys.exit(1)
    print(solve_from_file(sys.argv[1]))
