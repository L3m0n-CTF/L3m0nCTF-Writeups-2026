# Writeup - ECU-27A (ecu-27a)

**Category: bus | Difficulty: medium | Author: Espilon - @Eun0us**

## The device

An automotive ECU that speaks **UDS (ISO 14229)** over **CAN/ISO-TP
(ISO 15765-2)**, exposed through a CAN-over-TCP gateway in candump-ASCII framing
(`ID#DATA` per line, tester `7E0`, ECU `7E8`). It implements only three
services: `0x10` (session, no-op), `0x27` (SecurityAccess) and `0x22`
(ReadDataByIdentifier). The flag is the content of DID `0xF1A0`, readable only
after a SecurityAccess level-1 unlock.

## The flaw

The vendor `SecurityAccess` derives the key from the seed by a **weak linear
transform**:

```
key = rotl32(seed XOR C, r)      # C: 32-bit constant, r: rotation 0..31
```

Such a scheme is **fully recoverable** from a few observed `(seed, key)` pairs,
without brute forcing the key: there are only 32 possible rotations to test. And
the provided bus capture (`capture-uds.log`) contains **three** legitimate
unlocks in the clear, so three `(seed, key)` pairs.

## The solution, step by step

### 1. Parse the capture and extract the pairs

Filter the Single Frames: the response `67 01 <seed>` (ECU, `7E8`) and the
request `27 02 <key>` (tester, `7E0`) that follows, confirmed by a `67 02`.

```
seed=11223344  key=3E1A4DA4
seed=DEADBEEF  key=427713D8
seed=0BADC0DE  key=41869D70
```

### 2. Reconstruct (r, C) - deterministic, no brute force

Since `key = rotl32(seed XOR C, r)`, we have `rotr32(key, r) = seed XOR C`, so
for the right rotation `r` the value `C = seed XOR rotr32(key, r)` is **the same
for every pair**. Test the 32 rotations:

```python
def rotr(v, r): r %= 32; return ((v >> r) | (v << (32 - r))) & 0xFFFFFFFF
for r in range(32):
    C = s0 ^ rotr(k0, r)
    if (s1 ^ rotr(k1, r)) == C:
        print(r, hex(C))     # -> r = 11, C = 0xA5A5F00D
```

**Two pairs are enough** to isolate `(r, C)` uniquely here; the third confirms.

### 3. Unlock the ECU live

```
-> 7E0#0227010000000000                 requestSeed
<- 7E8#066701<SEED>00                    live seed (random, os.urandom)
   key = rotl32(SEED XOR 0xA5A5F00D, 11)
-> 7E0#062702<KEY>00                     sendKey
<- 7E8#0267020000000000                  67 02 -> unlocked
```

The live seed is drawn at random on every `requestSeed`: replaying a pair from
the capture does not work (probability 2^-32). You really need the algorithm.

### 4. Read the flag (ISO-TP multi-frame)

The response `62 F1 A0 <flag>` exceeds 7 bytes: it arrives as a **First Frame**,
you must send a **Flow Control** then reassemble the **Consecutive Frames**.

```
-> 7E0#0322F1A000000000                 ReadDataByIdentifier 0xF1A0
<- 7E8#10<LL>62F1A0<...>                 First Frame
-> 7E0#3000000000000000                 Flow Control (CTS)
<- 7E8#21<...>  7E8#22<...>              Consecutive Frames
   => 62 F1 A0 <flag>  ->  L3m0n{...}
```

`solve/solve.py` automates all of it.

```
$ python3 solve/solve.py <host> 9027
[+] reconstructed algorithm: key = rotl32(seed XOR 0xa5a5f00d, 11)
[+] SecurityAccess unlocked (67 02)
[+] FLAG: L3m0n{...}
```

## Why the shortcuts do not work

- **Brute forcing the key**: 3 wrong tries -> `7F 27 36`, then an enforced delay
  (`7F 27 37`). 2^32 online is out of reach.
- **Reading the flag without unlocking**: `22 F1 A0` before unlock -> `7F 22 33`.
  The flag lives only in process memory, never in a file, a log, or the capture
  (which contains no `22 F1 A0`).
- **Replaying a capture pair**: the live seed changes on every request.
- **Unlocking from another session**: SecurityAccess state is strictly
  per-connection.
- **Another service (RCE, memory write, routine)**: not implemented, any other
  SID -> `7F <sid> 11`.

## Hardening (vendor side)

A real SecurityAccess does not use a linear transform reversible from a few
pairs: it needs a cryptographic function (AES/HMAC with a secret key that is
never transmitted), a high-entropy seed, and an anti-replay. The lesson: a single
bus capture is enough to break any algebraic seed/key scheme.

---

*Created by Espilon.*

## Included Solver

- [solve.py](solve.py)
