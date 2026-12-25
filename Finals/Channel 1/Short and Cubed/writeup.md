# Writeup -- Short and Cubed

## TL;DR

`e = 3`, message too short to wrap `mod n`, so `c` is a perfect cube.
Take the integer cube root of `c`, convert to bytes, done. No factoring
of `n`, no private key.

## Step 1 -- Read what you're given

`output.txt` has three numbers:

```
n = 19269257460402719762582669430327768972956662076719060274648644688239061877753542536989229023408554965434676841253723798837068157133825332774967849719885789149792102440938342317409683419103487816607666887333088409267796263996840080649036707857218367875214982093238242185339399417887332795466248069192836066945318053087965426968968232339470462492650208594475451752496982235407820673758648355590691160711113260544383792058504271795160093070217805372384376161117314414798938356420579453406258047213757977491610133016245997899181732739583365596984540239471581373730053881695523061486853033225678710114890991387711321953817
e = 3
c = 15319200091712108004871032842084483463515127989699305963689997410701928156648378455477341145487258098353047597950666739327193136506285834487592539166538169355845081359803753539986613408546347330626557701214142483481618203917511052897358523902005231047935146042960220648428851220581
```

This is standard RSA: `c = m^e mod n`. Normally you'd need the private
key `d` to undo this. But look at the exponent -- `e = 3`. That's a red
flag (pun intended) for unpadded RSA.

## Step 2 -- Compare the sizes

```python
>>> n.bit_length()
2048
>>> c.bit_length()
931
```

`c` is less than half the bit-length of `n`. In correctly padded RSA,
`c` is always roughly the *same* size as `n` (padding stretches the
plaintext to fill it). A ciphertext this much smaller than `n` means
something upstream skipped padding.

## Step 3 -- Work out what that implies

Encryption is `c = m^e mod n`. The `mod n` step only changes anything
if `m^e >= n`. Check:

```python
>>> c < n
True
```

Since `c < n` and `c == m^e mod n`, and modular reduction can only
*decrease* a value that's already too big, the simplest explanation
(confirmed by the challenge design) is that `m^e` was **already** less
than `n` -- so the mod operation was a no-op. That means:

```
c == m^e          (as plain integers, not "mod n")
```

If that's true, `c` must be a **perfect cube**. Recovering `m` is just
taking the integer cube root of `c` -- arithmetic, not cryptography.

## Step 4 -- Take the cube root (the trap)

Don't do this:

```python
>>> c ** (1/3)   # WRONG -- floating point
```

`c` has hundreds of digits. A Python float only holds about 15
significant digits, so `c ** (1/3)` silently returns garbage.

Instead, stay in integer arithmetic. Binary search for the exact root:

```python
def integer_cube_root(c):
    lo, hi = 0, 1
    while hi**3 <= c:
        hi <<= 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid**3 <= c:
            lo = mid
        else:
            hi = mid - 1
    return lo
```

If you have `gmpy2` installed, it's a one-liner:

```python
import gmpy2
m, exact = gmpy2.iroot(c, 3)
assert exact
```

## Step 5 -- Confirm it's exact

```python
m = integer_cube_root(c)
assert m**3 == c   # must be an EXACT cube, or this attack doesn't apply
```

If `m**3 != c`, the technique doesn't apply to your `c` -- double-check
you copied `n`, `e`, `c` correctly.

## Step 6 -- Bytes to string

`m` is just an integer -- convert it back to the original message bytes
(big-endian, the same direction `bytes_to_long` used to make it):

```python
flag_bytes = m.to_bytes((m.bit_length() + 7) // 8, 'big')
print(flag_bytes.decode())
```

## Full solve script

```python
import re

def integer_cube_root(c):
    lo, hi = 0, 1
    while hi**3 <= c:
        hi <<= 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid**3 <= c:
            lo = mid
        else:
            hi = mid - 1
    return lo

text = open('output.txt').read()
n, e, c = (int(re.search(rf'{k}\s*=\s*(\d+)', text).group(1)) for k in ('n', 'e', 'c'))

m = integer_cube_root(c)
assert m**e == c

flag = m.to_bytes((m.bit_length() + 7) // 8, 'big').decode()
print(flag)
```

Run it with `python solve.py` (already in the challenge folder), or
paste the snippet above.

## Result

```
L3m0n{8d538d2a63378e33d282a2d7ea61a399}
```

## Why this works, in one sentence

RSA is only secure when the plaintext fills most of `n` (via padding)
so `m^e` is forced to wrap `mod n`; skip padding on a short message
with a small `e`, and encryption stops being a one-way function -- it
becomes ordinary, invertible exponentiation.

## Included Solver

- [solve.py](solve.py)
