#!/usr/bin/env python3
"""
Automated solver for "The Vantage Signal".
Everything a solver needs -- Vigenere seed, affine constants, and the
concatenation-assembly rule -- is stated explicitly in challenge.txt's
metadata block. Nothing here is guessed.
"""

ALPHA36 = "abcdefghijklmnopqrstuvwxyz0123456789"

def idx(c): return ALPHA36.index(c)
def chr36(i): return ALPHA36[i % 36]

# ---- ciphertext as published in challenge.txt ----
FRAG1 = "66 88 65 99 77 65 15"
FRAG2 = "LNEFU"
FRAG3 = "18DA77CF6"
FRAG4 = "1c4e13"
FRAG5 = "HBR6OIGIF1CJFNOIB9MC0O2A"
FRAG6 = "72S7X"

# ---- Fragment 1: Polybius square, 6x6, rows/cols 1-6 ----
GRID = [ALPHA36[i*6:(i+1)*6] for i in range(6)]

def decode_polybius(ct):
    out = []
    for p in ct.split():
        r, c = int(p[0]) - 1, int(p[1]) - 1
        if 0 <= r < 6 and 0 <= c < 6:
            out.append(GRID[r][c])
    return "".join(out)

# ---- Fragment 2: Vigenere, seed given explicitly in metadata: "orbit" ----
def decode_vigenere36(ct, key):
    return "".join(chr36(idx(c) - idx(key[i % len(key)])) for i, c in enumerate(ct.lower()))

# ---- Fragment 3: Atbash over the 36-symbol alphabet ----
def decode_atbash36(ct):
    return "".join(chr36(35 - idx(c)) for c in ct.lower())

# ---- Fragment 4: hex bytes XOR the stated noise floor (0x2A) ----
def decode_xor_hex(ct, key=0x2A):
    return bytes(b ^ key for b in bytes.fromhex(ct)).decode()

# ---- Fragment 5: every 4th char, starting at the 4th (RA = 4h) ----
def decode_fixed_interval(ct, start=3, step=4, length=6):
    return "".join(ct[start + i*step].lower() for i in range(length))

# ---- Fragment 6: affine cipher mod 36, constants given explicitly: a=5, b=8 ----
def modinv(a, m):
    t, newt, r, newr = 0, 1, m, a
    while newr != 0:
        q = r // newr
        t, newt = newt, t - q*newt
        r, newr = newr, r - q*newr
    return t + m if t < 0 else t

def decode_affine36(ct, a, b):
    a_inv = modinv(a, 36)
    return "".join(chr36(a_inv * (idx(c) - b)) for c in ct.lower())


def main():
    w1 = decode_polybius(FRAG1)
    w2 = decode_vigenere36(FRAG2, "orbit")          # seed given in metadata
    w3 = decode_atbash36(FRAG3)
    w4 = decode_xor_hex(FRAG4, 0x2A)                # noise floor, given in metadata
    w5 = decode_fixed_interval(FRAG5)
    w6 = decode_affine36(FRAG6, 5, 8)               # constants given in metadata

    print(f"Voice 1 (Polybius)                 -> {w1}")
    print(f"Voice 2 (Vigenere, seed='orbit')     -> {w2}")
    print(f"Voice 3 (Atbash/36)                 -> {w3}")
    print(f"Voice 4 (XOR 0x2A)                  -> {w4}")
    print(f"Voice 5 (fixed interval)            -> {w5}")
    print(f"Voice 6 (Affine a=5,b=8)            -> {w6}")

    # ASSEMBLY NOTE: concatenate directly, no separator, in voice order 1-6
    shifted_concat = "".join([w1, w2, w3, w4, w5, w6])
    print(f"\nAssembled (still shifted):          {shifted_concat}")

    # Final voice: story paragraphs begin with V, O, I, D -> acrostic "VOID"
    # length 4 -> undo the global +4 shift applied to every voice.
    shift_key = len("VOID")
    true_words = [chr36(idx(c) - shift_key) if c in ALPHA36 else c for c in shifted_concat]
    flag_inner = "".join(true_words)
    print(f"After undoing acrostic shift ({shift_key}):    {flag_inner}")

    print(f"\nFLAG: L3m0n{{{flag_inner}}}")


if __name__ == "__main__":
    main()
