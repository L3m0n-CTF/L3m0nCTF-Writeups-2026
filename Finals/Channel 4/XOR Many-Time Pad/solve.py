#!/usr/bin/env python3
"""
XOR Many-Time Pad — Solve Script

Usage:  python solve.py [key_length]

Attack:
  1. Determine key length by trying candidates 4-32.
  2. For each key byte position, try all 256 candidates and score by
     chi-squared fit against expected English character frequencies.
  3. The candidate with the LOWEST chi-squared score wins.
  4. Decrypt all ciphertexts and extract the flag.

Note: With key length K and messages of length L, each key position
has approximately N * (L / K) data points (one per byte at that
position across all messages), giving reliable frequency analysis.
"""

import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CHAL_DIR = os.path.join(SCRIPT_DIR, "..", "chal")

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load_ciphertexts(path: str) -> list:
    with open(path) as f:
        return [bytes.fromhex(line.strip()) for line in f if line.strip()]


def xor_bytes(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


# Expected English character frequencies (fractions, should sum to ~1.0)
FREQ = {
    0x20: 0.183,   # space
    ord("e"): 0.127, ord("t"): 0.091, ord("a"): 0.082,
    ord("o"): 0.075, ord("i"): 0.070, ord("n"): 0.067,
    ord("s"): 0.063, ord("h"): 0.061, ord("r"): 0.060,
    ord("d"): 0.043, ord("l"): 0.040, ord("c"): 0.028,
    ord("u"): 0.028, ord("m"): 0.024, ord("w"): 0.024,
    ord("f"): 0.022, ord("g"): 0.020, ord("y"): 0.020,
    ord("p"): 0.019, ord("b"): 0.013, ord("v"): 0.010,
    ord("k"): 0.008, ord("x"): 0.002, ord("j"): 0.001,
    ord("q"): 0.001, ord("z"): 0.001,
    ord(","): 0.015, ord("."): 0.015, ord("!"): 0.005,
    ord("?"): 0.005, ord("'"): 0.005, ord("-"): 0.005,
}


def chi_squared_score(chars: list) -> float:
    """Chi-squared statistic. LOWER is better."""
    n = len(chars)
    if n == 0:
        return float("inf")

    obs = {}
    other = 0
    for c in chars:
        if c in FREQ:
            obs[c] = obs.get(c, 0) + 1
        else:
            other += 1

    chi2 = 0.0
    for char, exp_frac in FREQ.items():
        exp = exp_frac * n
        ob = obs.get(char, 0)
        if exp >= 0.5:
            chi2 += (ob - exp) ** 2 / exp

    exp_other = (1.0 - sum(FREQ.values())) * n
    if exp_other < 0.5:
        exp_other = 0.5
    chi2 += (other - exp_other) ** 2 / exp_other

    return chi2


def get_column(ciphertexts: list, key_len: int, pos: int) -> list:
    """
    Extract ALL bytes at key position `pos` from all ciphertexts.
    For each ciphertext, this includes bytes at offsets pos, pos+key_len,
    pos+2*key_len, etc.
    """
    col = []
    for ct in ciphertexts:
        for j in range(pos, len(ct), key_len):
            col.append(ct[j])
    return col


def recover_key(ciphertexts: list, kl: int) -> bytes:
    """Recover the XOR key byte by byte using chi-squared scoring."""
    key = bytearray(kl)
    for i in range(kl):
        col = get_column(ciphertexts, kl, i)
        best_score = float("inf")
        best_byte = 0
        for candidate in range(256):
            decrypted = [b ^ candidate for b in col]
            score = chi_squared_score(decrypted)
            if score < best_score:
                best_score = score
                best_byte = candidate
        key[i] = best_byte
    return bytes(key)


def main():
    ct_path = os.path.join(CHAL_DIR, "ciphertexts.txt")
    print(f"[*] Loading ciphertexts from {ct_path}")
    ciphertexts = load_ciphertexts(ct_path)
    max_len = max(len(ct) for ct in ciphertexts)
    print(f"[*] {len(ciphertexts)} ciphertexts, longest = {max_len} bytes")

    # Determine key length
    if len(sys.argv) > 1:
        best_kl = int(sys.argv[1])
        print(f"[+] Using provided key length: {best_kl}")
    else:
        print("[*] Searching for key length...")
        best_kl, best_score = 2, float("inf")
        for kl in range(4, min(max_len + 1, 40)):
            key = recover_key(ciphertexts, kl)
            total = 0.0
            count = 0
            for i in range(kl):
                col = get_column(ciphertexts, kl, i)
                decrypted = [b ^ key[i] for b in col]
                total += chi_squared_score(decrypted)
                count += 1
            avg = total / count if count else float("inf")
            if avg < best_score:
                best_score = avg
                best_kl = kl
        print(f"[+] Best key length: {best_kl} (avg chi2: {best_score:.2f})")

    # Recover key
    print("[*] Recovering key via chi-squared frequency analysis...")
    key = recover_key(ciphertexts, best_kl)
    print(f"[+] Key (hex): {key.hex()}")
    try:
        print(f"[+] Key (raw): {key.decode('ascii')}")
    except Exception:
        print(f"[+] Key (raw): {key!r}")

    # Decrypt
    print("\n[*] Decrypting all messages...\n")
    flag = None
    for i, ct in enumerate(ciphertexts):
        pt = xor_bytes(ct, key)
        pt_str = pt.decode("ascii", errors="replace")
        display = pt_str if len(pt_str) <= 130 else pt_str[:127] + "..."
        print(f"  Message {i+1}: {display}")
        if "L3m0n{" in pt_str:
            flag = pt_str

    print()
    if flag:
        fm = re.search(r"L3m0n\{[^}]+\}", flag)
        if fm:
            print(f"[+] FLAG: {fm.group(0)}")
        else:
            print(f"[+] FLAG (full): {flag}")
    else:
        print("[-] Flag not found")
        sys.exit(1)


if __name__ == "__main__":
    main()
