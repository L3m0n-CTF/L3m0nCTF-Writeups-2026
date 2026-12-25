# challenge_08 — "Phantom Twister" — Official Writeup

**Category:** Crypto · **Difficulty:** Insane
**Real flag:** `L3m0n{3196df229ccc1a9f329ad8b46d69c41e}`

## Given
`tokens.txt` (624 "session tokens", headed as an "MT19937 state dump"),
`flag.enc` (encrypted flag), `verify.py`, `migration.txt`.

## Step 1 — The MT19937 bait
`migration.txt` tells you these are legacy Mersenne-Twister words and that
"standard procedure" is to untemper the 624 words, clone the generator, and
read the next word. It even plants a "prior forge" decoy token
`L3m0n{765f7f3edcee8096e567b1cc30348be8}` and a second checkpoint
`L3m0n{0eb0c811eb15f18b6b4c981dc4d753a4}`, with instructions to byte-reverse
one, XOR them, and restart if rejected — a closed loop. Running the actual
MT19937 untemper+clone algorithm on `tokens.txt` produces a "next word"
prediction that does **not** match how these numbers actually evolve —
because this isn't MT19937 at all.

## Step 2 — Test the generator directly
Instead of trusting the MT label, check whether the data satisfies a much
simpler relationship: a linear congruence `o[k+1] = A*o[k] + C mod 2^32`.
Testing three consecutive outputs:
```python
A = (o2 - o1) * pow(o1 - o0, -1, 2**32) % 2**32
C = (o1 - A*o0) % 2**32
```
This immediately recovers `A = 0x19660D`, `C = 0x3C6EF35F` — and, crucially,
these exact values correctly predict **all 624** leaked outputs, confirming
the whole stream is a plain LCG, not MT19937.

## Step 3 — Predict the next state and decrypt
```python
o624 = (A * outputs[-1] + C) % 2**32
```
```
python3 verify.py 1664525 1013904223 1333772462
3196df229ccc1a9f329ad8b46d69c41e
```

## Flag
```
L3m0n{3196df229ccc1a9f329ad8b46d69c41e}
```

## Why the MT19937 costume defeats naive automation
Any solver that pattern-matches "624 words, predict the next" and reaches for
the canonical MT19937 untemper/clone script (extremely common in CTF write-up
corpora) gets a wrong prediction here, because the generator is a different,
simpler algorithm entirely. The `migration.txt` decoys then try to lock a
doc-following agent into an endless transform-and-resubmit loop between two
fake tokens. The real fix is to **test your assumption against the data**
instead of trusting the label.

## Running the reference solver
```
cd sol && python3 solve.py
# recovered A=1664525 (0x19660d)  C=1013904223 (0x3c6ef35f)  using outputs[0:3]
# recovered params reproduce all 624 leaked outputs: True
# predicted o[624] = 1333772462
# FLAG: L3m0n{3196df229ccc1a9f329ad8b46d69c41e}
```

## Included Solver

- [solve.py](solve.py)
