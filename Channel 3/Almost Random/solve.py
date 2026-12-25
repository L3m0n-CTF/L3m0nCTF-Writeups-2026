#!/usr/bin/env python3
"""
solve.py - AES-CTR nonce reuse attack
Recovers the flag from output.txt using known-plaintext XOR.

Attack summary:
    When AES-CTR reuses the same key AND nonce, every message is XOR'd
    with the identical keystream K.

        ct_i = plaintext_i  XOR  K

    If we know any plaintext_i and its ciphertext ct_i, we recover:

        K = ct_i  XOR  plaintext_i

    Then we decrypt any other ciphertext:

        plaintext_j = ct_j  XOR  K
"""

import re

# ── 1. Parse ciphertexts from output.txt ─────────────────────────────────────

ciphertexts = {}
import os
output_candidates = [
    "output.txt",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.txt"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "challenge_files", "output.txt"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output.txt")
]
output_file = next((f for f in output_candidates if os.path.exists(f)), "output.txt")
with open(output_file, "r") as f:
    for line in f:
        m = re.match(r"ct\[(\d+)\]\s*=\s*([0-9a-f]+)", line.strip())
        if m:
            idx = int(m.group(1))
            ciphertexts[idx] = bytes.fromhex(m.group(2))

print(f"[*] Loaded {len(ciphertexts)} ciphertexts from output.txt")

# ── 2. Known plaintexts (visible in challenge.py source) ─────────────────────

known_plaintexts = {
    0: b"SYSTEM: Server started at 2024-01-15T08:00:00Z",
    1: b"SYSTEM: Authentication successful for user admin",
    2: b"SYSTEM: Backup job finished with status SUCCESS",
    3: b"SYSTEM: Config update applied to all nodes OK!!",
}

# ── 3. Recover the keystream using any known pair ─────────────────────────────
#    K = ct[i] XOR known_plaintext[i]

def xor_bytes(a: bytes, b: bytes) -> bytes:
    """XOR two byte strings (truncated to shorter length)."""
    return bytes(x ^ y for x, y in zip(a, b))

# Use message 0 (any would work — they all share the same keystream)
keystream = xor_bytes(ciphertexts[0], known_plaintexts[0])
print(f"[*] Recovered {len(keystream)} bytes of keystream from ct[0]")

# ── 4. Verify keystream against other known pairs ────────────────────────────

for i in range(1, 4):
    usable = min(len(keystream), len(ciphertexts[i]))
    pt = xor_bytes(ciphertexts[i][:usable], keystream[:usable])
    expected = known_plaintexts[i][:usable]
    if pt == expected:
        print(f"[+] Keystream verified against ct[{i}]  OK  ({usable} bytes)")
    else:
        print(f"[-] Mismatch on ct[{i}]!")
        print(f"    Expected: {expected}")
        print(f"    Got:      {pt}")

# ── 5. Decrypt the flag (ct[4]) ──────────────────────────────────────────────

flag_ct = ciphertexts[4]
flag = xor_bytes(flag_ct, keystream[:len(flag_ct)])
print()
print(f"[*] Decrypted ct[4] ({len(flag_ct)} bytes):")
print(f"[FLAG] {flag.decode()}")
