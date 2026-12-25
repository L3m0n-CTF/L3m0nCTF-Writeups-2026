#!/usr/bin/env python3
"""
Solver for Crypto_RSA_L3M0N
  1. e=3 with no wraparound  -> integer cube root of c1 leaks p1 >> 120
  2. key "#####" is 5 bytes  -> handout name Crypto_RSA_L3M0N gives KEY = b"L3M0N"
  3. XOR is byte-wise from the front -> known top bytes of p1 give known top bytes of p2
  4. Coppersmith (Howgrave-Graham) recovers the 120 unknown low bits of p2 | n2
  5. factor n2, decrypt c2

Needs: gmpy2 + sympy. Uses fpylll for LLL if installed, else a built-in exact LLL (~30 s).
Usage: python3 solve_writeup.py rsa1.txt rsa2.txt
"""
import sys
import gmpy2
from gmpy2 import mpz, mpq
from sympy import Poly, symbols, factor_list

KEY = b"L3M0N"
LEAK_SHIFT = 120


def load(path):
    vals = {}
    for line in open(path):
        if "=" in line:
            k, v = line.split("=", 1)
            vals[k.strip()] = int(v)
    return vals


def to_bytes(x):
    return int(x).to_bytes((int(x).bit_length() + 7) // 8, "big")


# ---------------- LLL ----------------
def lll_fpylll(rows):
    from fpylll import IntegerMatrix, LLL
    M = IntegerMatrix.from_matrix(rows)
    LLL.reduction(M)
    return [[int(M[i, j]) for j in range(M.ncols)] for i in range(M.nrows)]


def lll_exact(rows, delta=mpq(99, 100)):
    b = [[mpz(v) for v in r] for r in rows]
    n = len(b)
    dot = lambda u, v: sum(x * y for x, y in zip(u, v))
    mu = [[mpq(0)] * n for _ in range(n)]
    B = [mpq(0)] * n
    bs = []
    for i in range(n):
        v = [mpq(x) for x in b[i]]
        for j in range(i):
            mu[i][j] = mpq(dot(b[i], bs[j])) / B[j]
            v = [x - mu[i][j] * y for x, y in zip(v, bs[j])]
        bs.append(v)
        B[i] = dot(v, v)

    def size_reduce(k, l):
        r = mu[k][l]
        if 2 * abs(r) > 1:
            q = (2 * r.numerator + r.denominator) // (2 * r.denominator)
            b[k] = [x - q * y for x, y in zip(b[k], b[l])]
            for j in range(l):
                mu[k][j] -= q * mu[l][j]
            mu[k][l] -= q

    k = 1
    while k < n:
        size_reduce(k, k - 1)
        if B[k] < (delta - mu[k][k - 1] ** 2) * B[k - 1]:
            m = mu[k][k - 1]
            Bn = B[k] + m * m * B[k - 1]
            b[k], b[k - 1] = b[k - 1], b[k]
            for j in range(k - 1):
                mu[k][j], mu[k - 1][j] = mu[k - 1][j], mu[k][j]
            mu[k][k - 1] = m * B[k - 1] / Bn
            B[k] = B[k - 1] * B[k] / Bn
            B[k - 1] = Bn
            for i in range(k + 1, n):
                t = mu[i][k]
                mu[i][k] = mu[i][k - 1] - m * t
                mu[i][k - 1] = t + mu[k][k - 1] * mu[i][k]
            k = max(1, k - 1)
        else:
            for l in range(k - 2, -1, -1):
                size_reduce(k, l)
            k += 1
    return [[int(v) for v in r] for r in b]


def lll(rows):
    try:
        return lll_fpylll(rows)
    except ImportError:
        print("[*] fpylll not found, using built-in exact LLL (slower)")
        return lll_exact(rows)


# ---------------- Coppersmith ----------------
def pmul(a, b):
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            r[i + j] += x * y
    return r


def ppow(a, e):
    r = [1]
    for _ in range(e):
        r = pmul(r, a)
    return r


def small_root_known_msb(high, N, X, m=5, t=6):
    """find x < X with (high + x) | N, where the factor is ~N^0.44"""
    f = [high, 1]                                   # f(x) = high + x
    shifts = [[c * N ** (m - i) for c in ppow(f, i)] for i in range(m)]
    fm = ppow(f, m)
    shifts += [[0] * j + fm for j in range(t)]      # x^j * f^m
    dim = len(shifts)
    rows = [[(g[c] if c < len(g) else 0) * X ** c for c in range(dim)] for g in shifts]
    x = symbols("x")
    for row in lll(rows):
        coeffs = [row[c] // X ** c for c in range(dim)]
        if not any(coeffs):
            continue
        for fac, _ in factor_list(Poly(coeffs[::-1], x).as_expr())[1]:
            fp = Poly(fac, x)
            if fp.degree() != 1:
                continue
            a1, a0 = (int(c) for c in fp.all_coeffs())
            if a0 % a1 == 0:
                x0 = -a0 // a1
                if 0 <= x0 < X and N % (high + x0) == 0:
                    return x0
    return None


def main(f1, f2):
    r1, r2 = load(f1), load(f2)

    # 1) cube root
    m, exact = gmpy2.iroot(mpz(r1["c1"]), r1["e1"])
    assert exact, "c1 is not a perfect cube, wraparound?"
    msg = to_bytes(m)
    print("[+] RSA1 plaintext:", msg[:40], b"...")
    p1_high = int(msg.split(b":", 1)[1])

    # 2+3) XOR the leaked top bytes of p1 with the key -> top bits of p2
    hb = to_bytes(p1_high)
    p2_high = int.from_bytes(bytes(c ^ KEY[i % len(KEY)] for i, c in enumerate(hb)), "big")
    high = p2_high << LEAK_SHIFT
    print(f"[+] known top {p2_high.bit_length()} bits of p2, {LEAK_SHIFT} bits missing")

    # 4) Coppersmith
    n2 = r2["n2"]
    x0 = small_root_known_msb(high, n2, 1 << LEAK_SHIFT)
    assert x0 is not None, "no small root, wrong key?"
    p2 = high + x0
    q2 = n2 // p2
    assert p2 * q2 == n2
    print("[+] factored n2")

    # 5) decrypt
    d = pow(r2["e2"], -1, (p2 - 1) * (q2 - 1))
    print("[+] flag:", to_bytes(pow(r2["c2"], d, n2)).decode())


if __name__ == "__main__":
    main(*(sys.argv[1:3] if len(sys.argv) >= 3 else ("rsa1.txt", "rsa2.txt")))