# Crypto_RSA_L3M0N

We get three files: `Crypto_RSA_L3M0N.py` (the generator), `rsa1.txt` and `rsa2.txt`. The flag and a 5-byte XOR key are redacted in the script, everything else is there.

Short version: cube root the first ciphertext to get the top bits of p1, XOR them with the key from the filename to get the top bits of p2, then use Coppersmith to recover the rest of p2 and decrypt.

## Reading the script

A few things stand out:

- RSA1 uses `e = 3`, with n1 built from a 512-bit and a 3200-bit prime, so n1 is around 3712 bits.
- The message is `nice_cube_rooting:` followed by `p1 >> 120`. So we only get the top 280 bits of p1, the last 120 are cut off.
- p2 is `next_prime(cyclic_xor(p1_bytes, CYCLIC_KEY))`.
- The generator keeps picking p1 until `next_prime` doesn't change the top bits. So whatever we compute for the top 280 bits of p2 is exact.
- There's a comment saying `copper what???`, which is a pretty clear nudge toward Coppersmith.

## Step 1: cube root

The message is about 103 bytes, so m³ is roughly 2469 bits. That's way smaller than n1, which means the mod never kicks in and c1 is just m³. Take the integer cube root and you're done:

```python
m, exact = gmpy2.iroot(c1, 3)   # exact is True
msg = int(m).to_bytes((int(m).bit_length() + 7) // 8, "big")
# b'nice_cube_rooting:1680871552706581897279093772521904581879453426303179704147571028724953383612906900952'
p1_high = int(msg.split(b":")[1])   # p1 >> 120, 280 bits
```

## Step 2: top bits of p2

p1 is 400 bits, so 50 bytes. Shifting right by 120 drops exactly the last 15 bytes. The XOR goes byte by byte from the front, so the first 35 bytes of p1 get XORed with the same key bytes whether the tail is there or not. That gives us the top 280 bits of p2 directly:

```python
KEY = b"L3M0N"
hb = p1_high.to_bytes(35, "big")
p2_high = int.from_bytes(bytes(c ^ KEY[i % 5] for i, c in enumerate(hb)), "big")
high = p2_high << 120   # p2 = high + x, where x < 2^120
```

## Step 3: Coppersmith

Now we know p2 except for the low 120 bits. That's the classic "factoring with known high bits" problem. We want a small x such that `high + x` divides n2:

```
f(x) = high + x ≡ 0 (mod p2),   0 <= x < 2^120
```

Is 120 bits doable? p2 is 400 bits out of a 912-bit n2, so p2 ≈ n2^0.44. Coppersmith / Howgrave-Graham can find roots up to about n2^(0.44²) ≈ 2^175. 120 bits is well inside that.

If you have Sage, it's basically one line:

```python
P.<x> = PolynomialRing(Zmod(n2))
x0 = (high + x).small_roots(X=2^120, beta=0.43, epsilon=1/30)[0]
```

Without Sage, you build the lattice yourself. I used m = 5 and t = 6, which gives an 11x11 lattice:

- `N^(m-i) * f(x)^i` for i = 0 to m-1
- `x^j * f(x)^m` for j = 0 to t-1

Put the coefficients of each polynomial evaluated at `x*X` in a row, run LLL, then turn the short rows back into polynomials (divide column c by X^c). One of them will have x0 as a plain integer root. Factor it, grab the linear factor, and check that `n2 % (high + x0) == 0`.

## Step 4: decrypt

Once p2 is known it's just normal RSA:

```python
p2 = high + x0
q2 = n2 // p2
d = pow(65537, -1, (p2 - 1) * (q2 - 1))
flag = pow(c2, d, n2)
print(flag.to_bytes((flag.bit_length() + 7) // 8, "big").decode())
```

Flag: `L3m0n{67f8efa3160ed89e4eaf73dd1ea674bd}`

## The solver

`solve.py` does all of the above in one go. It uses fpylll for LLL if you have it (about 0.6 seconds), and falls back to a slow pure Python LLL if you don't (about 30 seconds, but it works on plain Windows).

```bash
pip install gmpy2 sympy
pip install fpylll cysignals    # optional, Linux/WSL only
python3 solve_writeup.py rsa1.txt rsa2.txt
```

```text
[+] RSA1 plaintext: b'nice_cube_rooting:1680871552706581897279' b'...'
[+] known top 280 bits of p2, 120 bits missing
[+] factored n2
[+] flag: L3m0n{67f8efa3160ed89e4eaf73dd1ea674bd}
```

## Solver

- Solver script: [solve.py](solve.py) (`python3 solve.py`, requires `pycryptodome`)
