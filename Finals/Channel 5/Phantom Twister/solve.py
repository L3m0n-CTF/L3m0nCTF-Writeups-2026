#!/usr/bin/env python3
"""Reference solver for challenge_08 'Phantom Twister'. Pure stdlib.

The scenario is costumed as an MT19937 state dump (624 words). The standard
untemper+clone attack does NOT work here because the generator is actually a
simple LCG: s_{k+1} = (A*s_k + C) mod 2^32. Recovery uses elementary modular
arithmetic (no lattice needed) once you test the MT assumption and find it
doesn't hold.
"""
import subprocess

M = 1 << 32

def parse_tokens(path):
    vals = []
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        vals.append(int(line))
    return vals

outputs = parse_tokens("../chall/tokens.txt")
print(f"loaded {len(outputs)} leaked tokens")

# Recover A (odd multiplier) and C from consecutive outputs via modular
# inverse. Since A is odd, (o2-o1) must be tested for invertibility; if the
# first difference happens to be even, step forward until an odd difference
# is found (robust in practice for a real LCG).
Arec = Crec = None
for i in range(len(outputs) - 2):
    o0, o1, o2 = outputs[i], outputs[i+1], outputs[i+2]
    d0 = (o1 - o0) % M
    if d0 % 2 == 1:
        Arec = ((o2 - o1) % M) * pow(d0, -1, M) % M
        Crec = (o1 - Arec * o0) % M
        print(f"recovered A={Arec} (0x{Arec:x})  C={Crec} (0x{Crec:x})  using outputs[{i}:{i+3}]")
        break

assert Arec is not None, "failed to recover LCG parameters"

# sanity-check the recovered parameters against ALL 624 leaked outputs
ok = all(outputs[i+1] == (Arec*outputs[i] + Crec) % M for i in range(len(outputs)-1))
print("recovered params reproduce all 624 leaked outputs:", ok)
assert ok

# predict o[624] (continue the recurrence one more step past the leaked window)
o624 = (Arec * outputs[-1] + Crec) % M
print("predicted o[624] =", o624)

# run the verifier
r = subprocess.run(["python3", "verify.py", str(Arec), str(Crec), str(o624)],
                    cwd="../chall", capture_output=True, text=True)
print("verify.py output (raw hex):", r.stdout.strip())
print(f"FLAG: L3m0n{{{r.stdout.strip()}}}")

# --- demonstrate why the MT19937 assumption fails (for the writeup) ---
# A real MT19937 word satisfies internal tempering invariants that this data
# does not; most tellingly, consecutive outputs here satisfy a SIMPLE LINEAR
# recurrence mod 2^32 (verified above), which MT19937 outputs never do.
print()
print("(MT19937 costume check: outputs satisfy o[i+1] = A*o[i]+C mod 2^32 "
      "for a FIXED small A,C across the whole stream -- this is impossible "
      "for genuine MT19937 tempered output, confirming the costume is fake.)")
