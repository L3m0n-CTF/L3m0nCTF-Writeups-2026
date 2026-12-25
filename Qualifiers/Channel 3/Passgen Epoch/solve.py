#!/usr/bin/env python3
"""
Reference Solution for 'Passgen Epoch' (PRNG Stream Cipher Variant)
==================================================================

Strategy:
  1. The scenario lore specifies the execution window: October 2026.
     - Oct 01 2026 00:00:00 UTC = 1790812800
     - Nov 01 2026 00:00:00 UTC = 1793491200
     - Total search space: 2,678,400 seeds.
  2. The plaintext begins with known English text ("CLASSIFIED").
  3. Pre-filter optimization:
     - For each candidate timestamp seed, check if the first keystream byte
       decrypts the first ciphertext byte to 'C' (ord 67).
     - Because random.randint(0, 255) generates 256 values, this 1-byte check
       rejects 255/256 (~99.6%) of seeds in nanoseconds.
  4. On the rare passes (1/256), verify the next 5 bytes ("LASSI").
  5. Decrypt full message and extract flag.
"""

import time
import re
import sys
from datetime import datetime, timezone

def solve():
    start = time.perf_counter()

    import os
    target_file = "encrypted.txt"
    if not os.path.exists(target_file):
        alt = os.path.join(os.path.dirname(__file__), "../challenge_files/encrypted.txt")
        if os.path.exists(alt):
            target_file = alt

    with open(target_file, "r") as f:
        ciphertext = bytes.fromhex(f.read().strip())

    c0 = ciphertext[0]
    target_c0 = ord("C")  # 'C' from "CLASSIFIED"
    expected_header = b"CLASSI"

    # Time bounds for October 2026 (UTC)
    seed_start = int(datetime(2026, 10, 1, 0, 0, 0, tzinfo=timezone.utc).timestamp())
    seed_end   = int(datetime(2026, 11, 1, 0, 0, 0, tzinfo=timezone.utc).timestamp())
    total_seeds = seed_end - seed_start

    print(f"[+] Loaded ciphertext: {len(ciphertext)} bytes")
    print(f"[+] Search range: {seed_start} to {seed_end} ({total_seeds:,} seconds in Oct 2026)")
    print(f"[*] Scanning seeds ...\n")

    import random

    found_seed = None
    found_plaintext = None
    full_checks = 0

    for seed in range(seed_start, seed_end):
        random.seed(seed)
        k0 = random.randint(0, 255)
        if (c0 ^ k0) != target_c0:
            continue

        full_checks += 1
        # Check next 5 bytes
        k_next = bytes(random.randint(0, 255) for _ in range(5))
        if bytes(c ^ k for c, k in zip(ciphertext[1:6], k_next)) == expected_header[1:]:
            # Exact seed confirmed!
            found_seed = seed
            remaining_k = bytes(random.randint(0, 255) for _ in range(len(ciphertext) - 6))
            full_keystream = bytes([k0]) + k_next + remaining_k
            found_plaintext = bytes(c ^ k for c, k in zip(ciphertext, full_keystream)).decode("utf-8")
            break

    elapsed = time.perf_counter() - start

    if found_seed:
        dt = datetime.fromtimestamp(found_seed, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        flag_match = re.search(r"L3m0n\{[^}]+\}", found_plaintext)
        print(f"[+] Seed found: {found_seed} ({dt})")
        print(f"[+] Search elapsed: {elapsed:.2f}s ({full_checks} multi-byte checks)")
        print(f"\n[+] Decrypted Content:\n")
        print(found_plaintext.strip())
        print(f"\n{'='*55}")
        print(f"  FLAG: {flag_match.group(0) if flag_match else 'Not found'}")
        print(f"{'='*55}")
    else:
        print("[-] Seed not found within range.")

if __name__ == "__main__":
    solve()
