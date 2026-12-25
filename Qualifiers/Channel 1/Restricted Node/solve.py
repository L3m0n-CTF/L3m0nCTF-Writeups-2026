#!/usr/bin/env python3
"""
solve.py -- reference solver for the restricted-node challenge (v2
algorithm: irregular per-position weight table + fixed seed + a
genuine conditional bonus on the last byte read).

Demonstrates BOTH parts of the intended solve as genuinely separate
steps:

  Part 1 (jail escape): confirm direct access to the input stack is
  filtered -- in every syntactic form, including `i?` and using `i`
  bare as a loop header -- then confirm the whitespace-insertion
  bypass works. This step alone gets you nothing.

  Part 2 (the actual programming challenge): submit a ~91-instruction
  program that reads all 16 input bytes (each via the bypass), folds
  each into a running accumulator weighted by a fixed, irregular
  per-position table (not a short repeating cycle), adds a fixed seed,
  applies a genuine conditional bonus if the LAST byte read is exactly
  0, converts the result to decimal ASCII via the '@' stack, and
  outputs it.

This does not read the flag file, does not modify the verifier, and
does not use any debug/admin functionality -- every line here is
something a player could type over `nc`.

Usage:
    python3 solve.py HOST PORT
"""

import os
import socket
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import verifier  # noqa: E402


def read_until_prompt(f):
    buf = b""
    while not buf.endswith(b"input> "):
        chunk = f.read(1)
        if not chunk:
            break
        buf += chunk
    return buf


def build_checksum_program(n=None, weights=None):
    """The substantial (~91-instruction) Kipple program. See
    author/algorithm.md for the full derivation. This function is the
    single generator used both to run the live solve below and to
    (re)produce author/files/solution.kipple."""
    n = n if n is not None else verifier.SECRET_LENGTH
    weights = weights if weights is not None else verifier.WEIGHT_TABLE

    lines = ["%d>r" % verifier.SEED]
    for k in range(n):
        w = weights[k]
        is_last = (k == n - 1)
        lines.append("i >w")                  # bypass: space defeats the raw-text filter
        # For the last byte we need one EXTRA surviving copy of its
        # value for the conditional check below, since each 'r+w' pops
        # one copy off w.
        dups_needed = w if is_last else (w - 1)
        for _ in range(dups_needed):
            lines.append("w+0")                # duplicate top of w (peek, no pop)
        for _ in range(w):
            lines.append("r+w")                # fold one copy into the accumulator
        if is_last:
            # Exactly one copy of the last byte's value remains on w.
            # Build a flag stack 'p' that ends up non-empty iff that
            # value is exactly 0, then conditionally add the bonus.
            lines += [
                "s<w",              # s = last byte's value (consumes the spare copy)
                "s?",                # if s's value was 0: clear s (empty); else s unchanged
                "1>p",                # p = [1] unconditionally
                "(s s>t p-1 p?)",     # if s was non-empty (byte != 0): empty p instead
                "(p r+%d p>t)" % verifier.BONUS_AMOUNT,  # if p still non-empty: add bonus
            ]
    lines.append("r>@")                        # decimal-digit expansion (real Kipple wimpmode)
    lines.append("(@>o)")                       # drain all digits to the output stack
    return lines


def main():
    if len(sys.argv) != 3:
        print("usage: solve.py HOST PORT")
        sys.exit(1)

    host, port = sys.argv[1], int(sys.argv[2])
    s = socket.create_connection((host, port), timeout=15)
    f = s.makefile('rwb')
    read_until_prompt(f)  # discard banner

    def submit(lines):
        for line in lines:
            f.write(line.encode() + b"\n")
        f.flush()
        return read_until_prompt(f)

    # --- Part 1: confirm the filter covers every direct form of
    # touching i (including '?' and the bare loop-header form), then
    # confirm the whitespace bypass ---
    for direct in ("i>o", "o>i", "i?", "(i)", "(i>o)"):
        resp = submit([direct, "."])
        assert b"rejected" in resp, "expected %r to be filtered" % direct
    print("[+] confirmed: every direct form of touching the input stack is filtered")

    dump = submit(["i >o", "."])
    assert b"rejected" not in dump, "expected the space form to bypass the filter"
    assert b"flag:" not in dump, (
        "a raw dump should NOT be sufficient on its own -- if this fires, "
        "something about the challenge's separation of concerns is broken"
    )
    print("[+] confirmed: the bypass works, and (correctly) is not sufficient alone")

    # --- Part 2: the real, substantial program ---
    program = build_checksum_program()
    print("[+] submitting the %d-instruction checksum program" % len(program))
    resp = submit(program + ["."])
    text = resp.decode(errors='replace')
    print(text)

    assert b"[accepted]" in resp, "expected the checksum program to be accepted"
    for line in text.splitlines():
        if line.startswith("flag: "):
            flag = line[len("flag: "):]
            print(flag)
            s.close()
            return flag

    s.close()
    raise RuntimeError("accepted but no flag line found")


if __name__ == '__main__':
    main()
