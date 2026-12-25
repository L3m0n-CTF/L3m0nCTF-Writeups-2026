#!/usr/bin/env python3
"""
CROOKED CROWN - reference solver.

Performs the intended attack against the published RSA parameters:

    output.txt  ->  n, e, c
    continued fraction expansion of e/n
    convergents k/d
    for each convergent: phi = (e*d - 1) / k
    x^2 - (n - phi + 1)x + n = 0  ->  p, q
    m = c^d mod n  ->  structured plaintext  ->  flag

Nothing is hardcoded: d, p, q, phi and the flag are all derived from
(n, e, c) at run time.  Pure Python standard library, integer arithmetic
only - no floating point is used anywhere in the attack.

Usage:
    python reference_solve.py [path/to/output.txt] [-v]
"""

import argparse
import base64
import hashlib
import math
import os
import re
import sys


class SolveError(Exception):
    """Raised when the challenge data is unusable or the attack fails."""


# --------------------------------------------------------------------------
# Input parsing (defensive: the file may be malformed)
# --------------------------------------------------------------------------

def parse_output(path):
    """Extract n, e, c from the published archive page."""
    if not os.path.isfile(path):
        raise SolveError("no such file: %s" % path)
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        raise SolveError("cannot read %s: %s" % (path, exc))

    if not text.strip():
        raise SolveError("%s is empty" % path)

    values = {}
    for key in ("n", "e", "c"):
        match = re.search(r"^\s*%s\s*=\s*([0-9]+)\s*$" % key, text, re.MULTILINE)
        if match is None:
            raise SolveError("could not find an integer assignment for '%s'" % key)
        try:
            values[key] = int(match.group(1))
        except ValueError:
            raise SolveError("value of '%s' is not a valid integer" % key)

    n, e, c = values["n"], values["e"], values["c"]
    if n <= 0:
        raise SolveError("n must be positive")
    if e <= 0:
        raise SolveError("e must be positive")
    if c < 0:
        raise SolveError("c must be non-negative")
    if n < 4:
        raise SolveError("n is far too small to be an RSA modulus")
    if c >= n:
        raise SolveError("c >= n: the ciphertext is not reduced modulo n")
    if e >= n:
        raise SolveError("e >= n: e is not a valid public exponent for this modulus")
    return n, e, c


# --------------------------------------------------------------------------
# Continued fractions (pure integer arithmetic)
# --------------------------------------------------------------------------

def continued_fraction(a, b):
    """Partial quotients of a/b via the Euclidean algorithm."""
    if b == 0:
        raise SolveError("continued fraction with a zero denominator")
    terms = []
    while b:
        terms.append(a // b)
        a, b = b, a % b
    return terms


def convergents(terms):
    """Yield (numerator, denominator) for each convergent of the expansion."""
    # Standard recurrence seeds: h_{-2}=0, h_{-1}=1, k_{-2}=1, k_{-1}=0.
    num_prev, num = 0, 1
    den_prev, den = 1, 0
    for term in terms:
        num, num_prev = term * num + num_prev, num
        den, den_prev = term * den + den_prev, den
        yield num, den


# --------------------------------------------------------------------------
# The attack
# --------------------------------------------------------------------------

def recover_private_key(n, e, verbose=False):
    """Recover (d, p, q, phi) from the public parameters alone.

    For a valid RSA key,  e*d - 1 = k*phi(n)  for some integer k, so

        e/phi = k/d   exactly, and   e/n ~= k/d

    because phi(n) is very close to n.  When d is small, k/d is such an
    unusually good rational approximation to e/n that it must appear among
    the convergents of the continued fraction expansion of e/n.  So we walk
    the convergents and test each one.
    """
    terms = continued_fraction(e, n)
    if verbose:
        print("[*] continued fraction of e/n has %d partial quotients" % len(terms))

    for index, (k, d) in enumerate(convergents(terms)):
        # A usable convergent needs a non-zero numerator and denominator.
        if k == 0 or d == 0:
            continue
        # e*d - 1 must be an exact multiple of k, otherwise phi is not integral.
        if (e * d - 1) % k:
            continue
        phi = (e * d - 1) // k
        # phi(n) is positive and strictly smaller than n.
        if phi <= 0 or phi >= n:
            continue
        # p and q are the roots of  x^2 - s*x + n = 0  with s = p + q.
        s = n - phi + 1
        if s <= 0:
            continue
        disc = s * s - 4 * n
        if disc < 0:
            continue
        root = math.isqrt(disc)
        if root * root != disc:          # discriminant must be a perfect square
            continue
        if (s + root) % 2:               # roots must be integers
            continue
        p = (s + root) // 2
        q = (s - root) // 2
        if p <= 1 or q <= 1 or p * q != n:
            continue
        if verbose:
            print("[+] candidate accepted at convergent #%d" % index)
            print("[+] k has %d bits, d has %d bits" % (k.bit_length(), d.bit_length()))
        return d, p, q, phi

    raise SolveError(
        "no convergent of e/n yielded a valid factorisation - the private "
        "exponent is probably not small enough for this attack"
    )


# --------------------------------------------------------------------------
# Decryption and flag extraction
# --------------------------------------------------------------------------

def decrypt(c, d, n):
    m = pow(c, d, n)
    if m == 0:
        raise SolveError("decryption produced a zero plaintext")
    return m.to_bytes((m.bit_length() + 7) // 8, "big")


def extract_flag(plaintext):
    """Parse the CTF-VAULT record and return (flag, checksum_ok)."""
    if b"CTF-VAULT" not in plaintext:
        raise SolveError("decrypted data is not a CTF-VAULT record")

    payload = re.search(rb"PAYLOAD-B64:\s*([A-Za-z0-9+/=]+)", plaintext)
    if payload is None:
        raise SolveError("no PAYLOAD-B64 field in the record")
    try:
        flag = base64.b64decode(payload.group(1), validate=True).decode("ascii")
    except Exception as exc:
        raise SolveError("PAYLOAD-B64 does not decode: %s" % exc)

    check = re.search(rb"CHECK:\s*([0-9a-fA-F]+)", plaintext)
    checksum_ok = False
    if check is not None:
        want = check.group(1).decode().lower()
        got = hashlib.sha256(flag.encode()).hexdigest()[:len(want)]
        checksum_ok = (want == got)

    if not re.fullmatch(r"L3m0n\{[0-9a-f]{32}\}", flag):
        raise SolveError("recovered payload is not a well-formed flag")
    return flag, checksum_ok


# --------------------------------------------------------------------------

def solve(path, verbose=False):
    n, e, c = parse_output(path)
    if verbose:
        print("[*] n : %d bits" % n.bit_length())
        print("[*] e : %d bits" % e.bit_length())
        print("[*] c : %d bits" % c.bit_length())

    d, p, q, phi = recover_private_key(n, e, verbose=verbose)

    # Independent verification of the recovered key material.
    if p * q != n:
        raise SolveError("recovered p*q != n")
    if phi != (p - 1) * (q - 1):
        raise SolveError("recovered phi != (p-1)(q-1)")
    if (e * d) % phi != 1:
        raise SolveError("recovered d is not the inverse of e modulo phi")

    plaintext = decrypt(c, d, n)
    flag, checksum_ok = extract_flag(plaintext)

    return {
        "n": n, "e": e, "c": c,
        "d": d, "p": p, "q": q, "phi": phi,
        "plaintext": plaintext,
        "flag": flag,
        "checksum_ok": checksum_ok,
    }


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    default = os.path.join(os.path.dirname(here), "challenge", "output.txt")

    ap = argparse.ArgumentParser(description="CROOKED CROWN reference solver")
    ap.add_argument("output", nargs="?", default=default,
                    help="path to output.txt (default: ../challenge/output.txt)")
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--quiet", action="store_true",
                    help="print only the flag")
    args = ap.parse_args(argv)

    try:
        result = solve(args.output, verbose=args.verbose)
    except SolveError as exc:
        print("SOLVE FAILED: %s" % exc, file=sys.stderr)
        return 1

    if args.quiet:
        print(result["flag"])
        return 0

    print("=" * 62)
    print("CROOKED CROWN - reference solve")
    print("=" * 62)
    print("recovered d      : %d bits" % result["d"].bit_length())
    print("recovered p      : %d bits" % result["p"].bit_length())
    print("recovered q      : %d bits" % result["q"].bit_length())
    print("p*q == n         : %s" % (result["p"] * result["q"] == result["n"]))
    print("e*d == 1 mod phi : %s" % ((result["e"] * result["d"]) % result["phi"] == 1))
    print("-" * 62)
    print(result["plaintext"].decode("ascii", "replace").rstrip())
    print("-" * 62)
    print("checksum verified: %s" % result["checksum_ok"])
    print("FLAG: %s" % result["flag"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
