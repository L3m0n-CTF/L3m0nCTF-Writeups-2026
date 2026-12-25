#!/usr/bin/env python3
"""
Automated solver for the fully-chained Vantage Signal puzzle.
Each lock's decoded plaintext becomes the key for the next lock --
nothing here is guessed, everything is mechanically derived from the
challenge text itself.
"""

ALPHA36 = "abcdefghijklmnopqrstuvwxyz0123456789"

def idx(c): return ALPHA36.index(c)
def chr36(i): return ALPHA36[i % 36]

GRID = ["abcdef", "ghijkl", "mnopqr", "stuvwx", "yz0123", "456789"]

FRAG1 = "13 33 31 15 42"
FRAG2 = "R8XWTT"
FRAG3 = "TKH0RG"
FRAG4 = "1f1003060d13"
FRAG5 = "TOMREE"
FRAG6 = "QC120R8LCVK"
FRAG7 = "O9LGMH3SNU0I8QHRKAMDPZMHKILP5KAX"


def decode_polybius(ct):
    out = []
    for p in ct.split():
        r, c = int(p[0]) - 1, int(p[1]) - 1
        out.append(GRID[r][c])
    return "".join(out)


def vigenere_decode(s, key):
    out, ki = [], 0
    for c in s.lower():
        if c in ALPHA36:
            out.append(chr36(idx(c) - idx(key[ki % len(key)])))
            ki += 1
        else:
            out.append(c)
    return "".join(out)


def shift_decode(s, k):
    return "".join(chr36(idx(c) - k) for c in s.lower())


def xor_decode_hex(h, key):
    kb = key.encode()
    b = bytes.fromhex(h)
    return bytes(c ^ kb[i % len(kb)] for i, c in enumerate(b)).decode()


def columnar_decode(ct, keyword):
    ct = ct.lower()
    ncols = len(keyword)
    nrows = len(ct) // ncols
    order = sorted(range(ncols), key=lambda i: keyword[i])
    cols, pos = {}, 0
    for i in order:
        cols[i] = ct[pos:pos+nrows]
        pos += nrows
    rows = []
    for r in range(nrows):
        rows.append("".join(cols[c][r] for c in range(ncols)))
    return "".join(rows).rstrip("x")


def modinv(a, m):
    t, newt, r, newr = 0, 1, m, a
    while newr != 0:
        q = r // newr
        t, newt = newt, t - q*newt
        r, newr = newr, r - q*newr
    return t + m if t < 0 else t


def affine_decode(s, a, b):
    a_inv = modinv(a, 36)
    return "".join(chr36(a_inv * (idx(c) - b)) for c in s.lower())


def main():
    key1 = decode_polybius(FRAG1)
    print(f"Lock 1 (Polybius, no key)          -> {key1}")

    key2 = vigenere_decode(FRAG2, key1)
    print(f"Lock 2 (Vigenere, key={key1!r})      -> {key2}")

    shift3 = len(key2)
    key3 = shift_decode(FRAG3, shift3)
    print(f"Lock 3 (shift={shift3}, from len(key2)) -> {key3}")

    key4 = xor_decode_hex(FRAG4, key3)
    print(f"Lock 4 (XOR, key={key3!r})            -> {key4}")

    key5 = columnar_decode(FRAG5, key4)
    print(f"Lock 5 (columnar, keyword={key4!r})   -> {key5}")

    a = shift3 - 1
    b = sum(idx(c) for c in key5) % 36
    key6 = affine_decode(FRAG6, a, b)
    print(f"Lock 6 (affine a={a}, b={b})          -> {key6}")

    flag_inner = vigenere_decode(FRAG7, key6)
    print(f"Lock 7 (Vigenere, key={key6!r}) -> {flag_inner}")

    print(f"\nFLAG: L3m0n{{{flag_inner}}}")


if __name__ == "__main__":
    main()
