# AUTHOR_SOLUTION.md — CROOKED CROWN


Written for the author six months from now, who has forgotten everything.

---

## 1. Challenge overview

| | |
|---|---|
| Name | CROOKED CROWN |
| Number | 12 |
| Category | Cryptography |
| Technique | Wiener's attack — continued fractions against a small RSA private exponent |
| Difficulty | Medium / Hard |
| Player files | `output.txt` (n, e, c) and `chall.md` |
| Flag | `L3m0n{06c7963f81c3c1fdd8be524c0aa3d0cb}` |

The player gets a 2048-bit RSA public key and one ciphertext. The private
exponent is 509 bits — far below `n^(1/4)/3` — so the key falls to the
continued-fraction attack. Nothing else about the instance is weak.

**One-line reminder:** *`e` is huge, which means `d` is tiny, which means
`k/d` is a convergent of `e/n`.*

---

## 2. RSA construction

Built by `generator/generate.py`, deterministically, from
seed `0x43524f574e303132` (ASCII `CROWN012`).

```
p, q   independent random 1024-bit primes, top two bits forced
n      = p * q                              (exactly 2048 bits)
phi    = (p-1)(q-1)
d      random odd value in [0.080, 0.120] * n^(1/4), gcd(d, phi) = 1
e      = d^(-1) mod phi                     (2048 bits, as a consequence)
m      = the CTF-VAULT record as a big-endian integer
c      = m^e mod n
```

The order matters: **`d` is chosen first and `e` is derived.** That is the
entire vulnerability, and it is why `e` comes out enormous.

Forcing the top two bits of each prime does three jobs at once: it pins
`n` to exactly 2048 bits, it keeps `q < p < 2q` (a precondition of Wiener's
theorem), and it keeps `|p−q|` at 1018 bits so Fermat's method is useless.

Measured: `d/n^(1/4) = 0.09717211`, i.e. **3.43x below** the Wiener bound.

---

## 3. Why the key is vulnerable

For any RSA key, `e*d ≡ 1 (mod phi)` gives an integer `k` with

```
e*d - 1 = k*phi
```

Divide by `d*phi` and substitute `phi ≈ n` (they differ by `p+q-1`, about
`sqrt(n)`, which is nothing next to `n`):

```
| e/n - k/d |  <  3/(d * n^(1/4))
```

When `d < n^(1/4)/3` that bound is tighter than `1/(2d^2)`, and Legendre's
theorem then *guarantees* `k/d` is a convergent of the continued fraction
of `e/n`. There are only ~1235 convergents here, so we just try them all.

Full derivation in `docs/MATH.md`.

---

## 4. Detecting the small-`d` condition

The player has no direct view of `d`. What they can see:

```
n : 2048 bits
e : 2048 bits   <-- the tell
c : 2043 bits
```

A normal RSA key has `e = 65537` (17 bits). An `e` nearly the size of `n`
only arises when someone inverted a small `d`. That single observation is
the recognition step the whole challenge is built around, and it is
available before any computation.

---

## 5. Continued fractions

The expansion of `e/n` is just the Euclidean algorithm, collecting
quotients:

```python
def cf(a, b):
    while b:
        yield a // b
        a, b = b, a % b
```

For this instance: **1235 partial quotients**.

It must be `e/n`. `e/phi` would be exact, but `phi` is the unknown — the
trick is that `n` is close enough to stand in for it.

---

## 6. Generating convergents

```
h_i = a_i * h_{i-1} + h_{i-2}      h_{-1} = 1,  h_{-2} = 0
k_i = a_i * k_{i-1} + k_{i-2}      k_{-1} = 0,  k_{-2} = 1
```

`h_i` is the candidate `k`; `k_i` is the candidate `d`.

**The seeds are the trap.** Swap them and you silently expand `n/e`, the
loop runs to completion, and nothing is ever found. There is no error
message. See §14.

---

## 7. Recovering `phi(n)`

For each convergent `(k, d)`:

- skip if `k == 0` or `d == 0` (the first convergent is degenerate);
- skip if `(e*d - 1) % k != 0` — `phi` must be an integer;
- `phi = (e*d - 1) // k`;
- skip if `phi <= 0` or `phi >= n`.

---

## 8. Recovering `p` and `q`

`phi = n - (p+q) + 1`, so `s = p + q = n - phi + 1`, and `p, q` are the
roots of `x^2 - s*x + n = 0`:

```
D = s*s - 4*n
```

- skip if `D < 0`;
- skip if `isqrt(D)**2 != D` (must be a perfect square);
- skip if `(s + isqrt(D))` is odd (roots must be integers);
- `p = (s + isqrt(D)) // 2`, `q = (s - isqrt(D)) // 2`;
- confirm `p * q == n`.

**Use `math.isqrt`, never `math.sqrt`.** A float carries 53 bits against a
2048-bit integer; the perfect-square test becomes meaningless noise.

On this instance the correct convergent is accepted at **index 315** (the
316th, 0-based) with **zero earlier false acceptances** — confirmed by
`tools/show_convergents.py`.

---

## 9. Recovering `d`

There is nothing extra to do: the denominator of the surviving convergent
*is* `d`. Confirm it with `(e*d) % phi == 1`. Recovered value is 509 bits.

---

## 10. Decrypting `c`

```python
m  = pow(c, d, n)
pt = m.to_bytes((m.bit_length() + 7) // 8, "big")
```

---

## 11. Parsing the plaintext

```
CTF-VAULT/1.0
ID: CROOKED-CROWN-012
NOTE: a crown cut too short still fits the head that shaped it.
PAYLOAD-B64: TDNtMG57MDZjNzk2M2Y4MWMzYzFmZGQ4YmU1MjRjMGFhM2QwY2J9
CHECK: 24c10c070552a76f
END
```

194 bytes. `CHECK` is the first 16 hex characters of `sha256(flag)`.

---

## 12. Recovering the flag

```python
flag = base64.b64decode(payload).decode()
assert hashlib.sha256(flag.encode()).hexdigest()[:16] == check
```

```
L3m0n{06c7963f81c3c1fdd8be524c0aa3d0cb}
```

---

## 13. Complete solve code

Standard library only. This is the whole attack:

```python
import base64, hashlib, math, re, sys

blob = open(sys.argv[1] if len(sys.argv) > 1 else "output.txt").read()
n, e, c = (int(re.search(r"^\s*%s\s*=\s*(\d+)\s*$" % k, blob, re.M).group(1))
           for k in "nec")

def convergents(a, b):
    """Yield (numerator, denominator) of every convergent of a/b."""
    h2, h1, k2, k1 = 0, 1, 1, 0
    while b:
        q = a // b
        a, b = b, a % b
        h2, h1 = h1, q * h1 + h2
        k2, k1 = k1, q * k1 + k2
        yield h1, k1

for k, d in convergents(e, n):
    if k == 0 or d == 0 or (e * d - 1) % k:
        continue
    phi = (e * d - 1) // k
    if not 0 < phi < n:
        continue
    s = n - phi + 1                 # s = p + q
    disc = s * s - 4 * n            # roots of x^2 - s*x + n
    if disc < 0:
        continue
    r = math.isqrt(disc)
    if r * r != disc or (s + r) % 2:
        continue
    p, q = (s + r) // 2, (s - r) // 2
    if p * q != n:
        continue

    m = pow(c, d, n)
    pt = m.to_bytes((m.bit_length() + 7) // 8, "big")
    payload = re.search(rb"PAYLOAD-B64:\s*([A-Za-z0-9+/=]+)", pt).group(1)
    flag = base64.b64decode(payload).decode()
    check = re.search(rb"CHECK:\s*([0-9a-f]+)", pt).group(1).decode()
    assert hashlib.sha256(flag.encode()).hexdigest()[:16] == check
    print(flag)
    break
else:
    print("no convergent worked")
```

Runs in about 0.1 s.

---

## 14. Common mistakes

Ranked by how often they are expected to bite:

1. **Convergent recurrence seeds swapped.** Must be
   `h_{-1}=1, h_{-2}=0, k_{-1}=0, k_{-2}=1`. Getting them backwards
   computes the convergents of `n/e`; the loop completes and finds nothing,
   with no diagnostic at all.

   > This is not hypothetical. The first draft of
   > `author/reference_solve.py` had exactly this bug — it initialised
   > `num_prev, num = 1, 0` and `den_prev, den = 0, 1` — and reported
   > *"no convergent of e/n yielded a valid factorisation"* on a key that
   > is definitely vulnerable. The clean-room solver, written separately
   > with the correct seeds, solved the same file. Fixed and re-verified;
   > this is why the challenge ships with three independent
   > implementations that must agree.

2. **`math.sqrt` instead of `math.isqrt`.** Floating point destroys the
   perfect-square test at 2048 bits.

3. **Expanding `e/phi` instead of `e/n`.** `phi` is the unknown. Using `n`
   as a stand-in is the entire trick.

4. **Forgetting `k == 0` / `d == 0`.** The first convergent is degenerate
   and causes a `ZeroDivisionError` if not skipped.

5. **Assuming `phi = n - p - q + 1` needs `p, q` first.** It is the other
   way round: `phi` gives you `s = p + q`, and the quadratic gives you the
   primes.

6. **Stopping at the first convergent where `k` divides `e*d - 1`.** That
   is necessary but not sufficient — the discriminant and `p*q == n` checks
   are what actually confirm the hit.

7. **Trying to factor `n` first.** 2048-bit balanced semiprime. It will not
   finish. `chall.md` says so, and players still try.

---

## 15. Why factoring is unnecessary

The attack never factors `n` in the usual sense — it *derives* the
factorisation from `phi`, which it gets from the convergent. `p` and `q`
fall out of a quadratic in one step.

And factoring is not merely unnecessary, it is unavailable: `|p−q|` is
1018 bits (Fermat needs under ~512), `p/q = 1.014` (balanced), no factor
below 200000, bounded Pollard rho and p−1 both fail, and GNFS on 2048 bits
is beyond any CTF participant. Measurements in `docs/UNINTENDED_SOLVES.md` §6.

---

## 16. Why brute force is unnecessary

`d` is 509 bits — about 10^153 candidates, roughly 5.3 × 10^136 years at
10^9 guesses per second. But no search is needed at all: the convergent
list has only **1235** entries and the answer is at index 315. The attack
inspects 316 candidates, total.

That contrast is the lesson of the challenge. The key is not weak because
the numbers are small; it is weak because the *structure* leaks. A 509-bit
secret that satisfies an unusually tight rational approximation is found by
inspecting a few hundred candidates.

---

## 17. Regenerating / rerolling

```bash
python generator/generate.py --flag "L3m0n{new_flag_here}"
python tools/build.py
```

Full procedure, including how to re-freeze hashes, is in `README_AUTHOR.md`.

## Included Solver

- [reference_solve.py](reference_solve.py)
