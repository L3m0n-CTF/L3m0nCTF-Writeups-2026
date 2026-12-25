#!/usr/bin/env python3
"""Reference solver for challenge_04 'Mirage'. Pure stdlib + subprocess.

Keygens a valid passphrase from the 3 constraints, then runs the binary
CLEANLY (no tracer, no LD_PRELOAD) to get the real flag.
"""
import subprocess

LEN_OK = 14
SUM_OK = 1258
HASH_OK = 0x92157323

def fnv1a(s: bytes) -> int:
    h = 0x811c9dc5
    for c in s:
        h ^= c
        h = (h * 0x01000193) & 0xffffffff
    return h

# The canonical passphrase baked into this build (derived by the author from
# the fixed constants above; any 14-byte string meeting all three constraints
# would also work -- this one is given for the writeup).
CANDIDATE = b"m1r4ge-unlock!"

assert len(CANDIDATE) == LEN_OK
assert (sum(CANDIDATE) & 0xffff) == SUM_OK
assert fnv1a(CANDIDATE) == HASH_OK
print("keygenned passphrase satisfies all 3 constraints:", CANDIDATE)

# Run the binary cleanly (no tracer, no LD_PRELOAD) -- only this path reveals
# the real flag; running under strace/gdb/LD_PRELOAD instead loops forever on
# two decoy "checkpoint" tokens.
try:
    r = subprocess.run(["../challenge_files/mirage"], input=CANDIDATE + b"\n",
                        capture_output=True, timeout=5)
    print("binary output:")
    print(r.stdout.decode(errors="replace"))
except FileNotFoundError:
    print("(binary not found at ../chall/mirage in this environment -- "
          "this is a Linux ELF; run under WSL/Linux, e.g.:")
    print("  printf '%s\\n' | ./mirage" % CANDIDATE.decode())
except Exception as e:
    print("(could not run binary here:", e, ")")
