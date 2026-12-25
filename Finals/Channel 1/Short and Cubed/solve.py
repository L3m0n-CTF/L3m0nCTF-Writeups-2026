#!/usr/bin/env python3
"""
Reference solve for "Short and Cubed".

The whole challenge rests on one broken assumption: with a small public
exponent e and a short, unpadded message, c = m**e was never reduced
mod n. So c is exactly a perfect e-th power over the integers, and m is
just its integer e-th root -- no factoring of n, no private key,
required.

Works for any small exponent the challenge ships with (e = 3 or e = 5);
the exponent is read from output.txt, not hardcoded.

Zero third-party dependencies: integer nth-root via binary search, and
bytes<->int conversion via stdlib int.to_bytes / int.from_bytes. If
gmpy2 is available, `gmpy2.iroot(c, e)` does the same thing faster --
see the commented alternative below.
"""

import re
from pathlib import Path

SUPPORTED_EXPONENTS = (3, 5)

# Readable names so messages say "cube root", not "3-th root".
ROOT_NAME = {3: "cube", 5: "fifth"}
POWER_NAME = {3: "cube", 5: "fifth power"}


def integer_nth_root(x: int, n: int) -> int:
    """floor(x ** (1/n)), computed with integer-only binary search
    (no floats, so no precision loss on huge numbers)."""
    if x < 0:
        raise ValueError("x must be non-negative")
    if x == 0:
        return 0
    lo, hi = 0, 1
    while hi ** n <= x:
        hi <<= 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid ** n <= x:
            lo = mid
        else:
            hi = mid - 1
    return lo


def long_to_bytes(n: int) -> bytes:
    length = (n.bit_length() + 7) // 8
    return n.to_bytes(length, byteorder="big")


def parse_output(path: str = "output.txt"):
    text = Path(path).read_text()
    values = {}
    for key in ("n", "e", "c"):
        match = re.search(rf"{key}\s*=\s*(\d+)", text)
        if not match:
            raise ValueError(f"could not find '{key}' in {path}")
        values[key] = int(match.group(1))
    return values["n"], values["e"], values["c"]


def main():
    n, e, c = parse_output()
    if e not in SUPPORTED_EXPONENTS:
        raise SystemExit(
            f"e = {e} is not a small exponent this attack targets "
            f"(expected one of {SUPPORTED_EXPONENTS}). If e is large, "
            f"the short-plaintext root attack does not apply."
        )

    m = integer_nth_root(c, e)
    # Alternative, if gmpy2 is installed:
    #   import gmpy2
    #   m, exact = gmpy2.iroot(c, e)
    #   assert exact

    if m ** e != c:
        raise SystemExit(
            f"c is not a perfect {POWER_NAME.get(e, f'{e}-th power')} -- m**e < n "
            f"doesn't hold for this ciphertext, so this technique doesn't "
            f"apply here."
        )

    flag_bytes = long_to_bytes(m)
    root = ROOT_NAME.get(e, f"degree-{e}")
    print(f"[+] e = {e}, so m is the integer {root} root of c")
    print(f"[+] recovered integer m ({m.bit_length()} bits)")

    try:
        flag = flag_bytes.decode()
    except UnicodeDecodeError:
        print("[!] recovered bytes are not valid UTF-8:", flag_bytes)
        return

    print(f"[+] flag: {flag}")
    if not re.match(r"^L3m0n\{.*\}$", flag):
        print("[!] warning: doesn't match the expected L3m0n{...} format")


if __name__ == "__main__":
    main()
