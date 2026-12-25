"""Reference solver: recovers the flag from a participant's downloaded
zip alone. Does not import generate.py and never touches the server
secret -- this is exactly what a participant does.

The attack
----------
GAUNTLET-16's round keys for rounds 0..7 come from a SHA-256 digest of
the master key's high 20 bits, and the round keys for rounds 8..15 from a
digest of the low 20 bits. Neither half influences the other's rounds, so
the cipher is a double encryption wearing one name:

    C = E_inner( E_outer(P) )

and it falls to the standard meet-in-the-middle: encrypt a known
plaintext forward through the first eight rounds under all 2**20 outer
halves, decrypt the matching ciphertext backward through the last eight
rounds under all 2**20 inner halves, and look for a collision on the
64-bit middle state. That is ~2**21 half-cipher evaluations instead of
the ~2**40 an exhaustive key search would need.

A single 64-bit collision already pins the key down (2**40 candidate keys
against a 2**64 match target leaves an expected 2**-24 false positives),
but this solver still confirms every surviving candidate against all the
remaining records before using it -- a matched middle state is evidence,
not proof.

Cost, measured: ~10 s per direction and ~150 MB of resident memory for
the middle-state table, in CPython on a laptop.
"""
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cipher import (  # noqa: E402
    HALF_KEY_BITS,
    HALF_KEY_SPACE,
    decrypt_block,
    decrypt_rounds,
    encrypt_block,
    encrypt_rounds,
    inner_subkeys,
    outer_subkeys,
)

FLAG_RE = re.compile(r"L3m0n\{[^}]{1,80}\}")


def meet_in_the_middle(known_p: int, known_c: int):
    """Return every 40-bit key mapping known_p to known_c under the full
    16 rounds, found via a middle-state collision."""
    middle = {}
    for ka in range(HALF_KEY_SPACE):
        state = encrypt_rounds(known_p, outer_subkeys(ka))
        # Distinct outer halves can (rarely) drive the same plaintext to
        # the same middle state; keep every one of them rather than
        # letting a later write silently discard the right answer.
        middle.setdefault(state, []).append(ka)

    candidates = []
    for kb in range(HALF_KEY_SPACE):
        state = decrypt_rounds(known_c, inner_subkeys(kb))
        for ka in middle.get(state, ()):
            candidates.append((ka << HALF_KEY_BITS) | kb)
    return candidates


def recover_key(records):
    """records: list of (plaintext, ciphertext) integer pairs, all under
    the same key. Uses the first as the meet-in-the-middle target and the
    rest to discard false positives."""
    if not records:
        raise ValueError("need at least one known-plaintext record")

    p0, c0 = records[0]
    candidates = meet_in_the_middle(p0, c0)
    if not candidates:
        raise ValueError("no key produced the known ciphertext")

    confirmed = [
        key
        for key in candidates
        if all(encrypt_block(p, key) == c for p, c in records[1:])
    ]
    if len(confirmed) != 1:
        raise ValueError(
            f"expected exactly one key to survive confirmation, got {len(confirmed)}"
        )
    return confirmed[0]


def _decrypt_flag(flag_hex: str, key: int) -> str:
    blocks = [
        int(flag_hex[i : i + 16], 16) for i in range(0, len(flag_hex), 16)
    ]
    raw = b"".join(decrypt_block(b, key).to_bytes(8, "big") for b in blocks)
    return raw.rstrip(b"\x00").decode()


def solve_from_zip(zip_path: str) -> str:
    with zipfile.ZipFile(zip_path) as z:
        intercepts = json.loads(z.read("intercepts.json"))
        flag_hex = z.read("flag_encrypted.txt").decode().strip()

    records = [
        (int(r["plaintext"], 16), int(r["ciphertext"], 16))
        for r in intercepts["records"]
    ]
    key = recover_key(records)
    flag = _decrypt_flag(flag_hex, key)

    if not FLAG_RE.fullmatch(flag):
        raise ValueError(f"decrypted plaintext is not flag-shaped: {flag!r}")
    return flag


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python solve_reference.py <thanos_ring_*.zip>")
        sys.exit(1)
    print(solve_from_zip(sys.argv[1]))
