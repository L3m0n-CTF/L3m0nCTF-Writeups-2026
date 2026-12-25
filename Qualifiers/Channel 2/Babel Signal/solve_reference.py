"""Independent reference solver for Babel_Signal.

Operates only on a downloaded artifact's contents -- no import of
generate.py, no server secret -- matching exactly what a participant does.

The path
--------
1. Only the small-exponent intercepts are attackable at all; the e=65537
   ones are unrelated traffic and are dropped first. That leaves 12 of
   the 20.
2. Among those 12, some recipients were sent the same integer with no
   per-recipient preamble. Any three of *those* can be combined by CRT
   into m**e over a modulus larger than m**e itself, at which point a
   plain integer cube root -- not a modular one -- returns m. The other
   nine cannot: six carry the same message text under a fresh preamble
   each (a different integer, so any combination containing one collapses
   to noise) and three form a second, unrelated broadcast.
3. Enumerating combinations and keeping the ones that CRT to an exact
   cube is therefore necessary but NOT sufficient: the second broadcast
   passes that test too, and decodes to a flag-shaped string. The frame's
   trailing SHA-256 tag is what separates them, and this solver checks it
   on every candidate rather than returning the first cube it finds.
"""
import hashlib
import itertools
import json
import re
import sys
import zipfile

FRAME_BYTES = 64
TAG_BYTES = 8
FLAG_RE = re.compile(rb"L3m0n\{[^}]{1,80}\}")


def _crt_combine(r1: int, n1: int, r2: int, n2: int):
    inv = pow(n1, -1, n2)
    k = ((r2 - r1) * inv) % n2
    return (r1 + k * n1) % (n1 * n2), n1 * n2


def crt(pairs):
    r, n = pairs[0]
    for r2, n2 in pairs[1:]:
        r, n = _crt_combine(r, n, r2, n2)
    return r, n


def integer_nth_root(value: int, n: int) -> int:
    """Exact floor(value ** (1/n)) for non-negative integers, via binary
    search -- avoids float precision loss at these magnitudes (and
    float(value) would simply raise OverflowError on a 3072-bit int)."""
    if value < 0:
        raise ValueError("value must be non-negative")
    if value in (0, 1):
        return value
    lo, hi = 0, 1
    while hi**n < value:
        hi *= 2
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid**n <= value:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _as_int(value) -> int:
    return int(value, 16) if isinstance(value, str) else int(value)


def frame_is_intact(payload: bytes):
    """Verify the operators' framing on a recovered payload:
    [preamble][message text][SHA256(message text)[:8]].

    Returns the message text if the tag checks out, else None.
    """
    if len(payload) != FRAME_BYTES:
        return None
    match = FLAG_RE.search(payload)
    if not match:
        return None
    # The text has to sit immediately before the tag, per the framing.
    if match.end() != FRAME_BYTES - TAG_BYTES:
        return None
    text = match.group()
    if hashlib.sha256(text).digest()[:TAG_BYTES] != payload[-TAG_BYTES:]:
        return None
    return text.decode("ascii")


def solve(artifact: dict) -> str:
    intercepts = artifact["intercepts"]

    # Step 1 -- only a small public exponent is attackable here.
    small = [s for s in intercepts if int(s["e"]) == 3]
    if len(small) < 3:
        raise ValueError("not enough small-exponent intercepts to combine")
    e = 3

    # Step 2/3 -- combine, cube-root, and verify the frame. Candidates
    # that CRT to an exact cube but fail the tag check are recorded so a
    # caller can see the trap fired rather than silently ignoring it.
    verified = []
    rejected = []
    for combo in itertools.combinations(small, e):
        pairs = [(_as_int(s["c"]), _as_int(s["n"])) for s in combo]
        combined, _modulus = crt(pairs)
        m = integer_nth_root(combined, e)
        if m**e != combined:
            continue
        payload = m.to_bytes((m.bit_length() + 7) // 8, "big")
        text = frame_is_intact(payload)
        if text is None:
            candidate = FLAG_RE.search(payload)
            rejected.append(candidate.group().decode("ascii") if candidate else None)
        elif text not in verified:
            verified.append(text)

    if not verified:
        raise ValueError(
            "no combination produced a payload with an intact frame; "
            f"rejected candidates: {rejected}"
        )
    if len(verified) > 1:
        raise ValueError(f"ambiguous: {len(verified)} payloads verified -- {verified}")
    return verified[0]


def solve_from_file(path: str) -> str:
    with open(path) as f:
        return solve(json.load(f))


def solve_from_zip(zip_path: str) -> str:
    with zipfile.ZipFile(zip_path) as z:
        return solve(json.loads(z.read("intercepts.json")))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python solve_reference.py <intercepts.json|babel_signal_*.zip>")
        sys.exit(1)
    target = sys.argv[1]
    print(solve_from_zip(target) if target.endswith(".zip") else solve_from_file(target))
