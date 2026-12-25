# Challenge Writeup: The Oracle's Lattice v2.0

## Challenge Overview
**Category:** Crypto
**Difficulty:** Hard
**Objective:** Recover the flag from a custom LWE (Learning With Errors) cryptosystem implementation.

## The Cryptosystem
The challenge provides a simulated public oracle (`challenge.py`) that generates LWE samples in the form:
A × s + e ≡ b (mod q)

Where:
- q = 65537
- n = 256 (the dimension of the secret vector $s$, which holds the flag).
- A is a uniformly random public matrix.
- e is a small error vector (noise) with entries in [-100, 100].

Because the dimension n=256 is quite large, standard LWE attacks using lattice reduction (like LLL or BKZ algorithms) are computationally infeasible.

## The Vulnerability
The fatal flaw lies in how the error vector $e$ is generated. In a secure LWE scheme, $e$ should be sampled from a cryptographically secure discrete Gaussian distribution. 

Instead, the developers implemented a custom `XorShift32` PRNG to generate the noise. More importantly, they initialized the PRNG using a **narrow 30-bit seed** (`int.from_bytes(os.urandom(4), 'big') & 0x3FFFFFFF`).

This means there are only 2³⁰ ≈ 1.07 × 10⁹ possible seeds for the entire noise generation process!

## The Exploit Path
To solve this, we cannot attack the lattice directly. Instead, we must attack the PRNG to predict the exact error vector $e$, which reduces the problem to basic linear algebra.

### Step 1: Isolate the Noise
We are given m = 265 samples, meaning we have a matrix A of size 265 × 256 = 67840. Because m > n, the matrix A has a left nullspace. 

We can use Gaussian elimination over $GF(65537)$ to find a non-zero vector $v$ of length 265 such that:
v · A ≡ 0 (mod 65537)
If we take the dot product of $v$ with both sides of the LWE equation $A \cdot s + e \equiv b$, the secret $s$ is perfectly eliminated:
v · (A · s + e) ≡ v · b (mod 65537)
(v · A) · s + v · e ≡ v · b (mod 65537)
0 · s + v · e ≡ v · b (mod 65537)

We can compute the scalar value V_target = v · b mod 65537 from the provided `output.txt`. 

We now have an equation that depends **only** on the error vector $e$!

### Step 2: Brute-Force the Seed
Since there are only 1 billion possible seeds, we can brute-force the seed space. For every possible seed from $0$ to $2^{30}-1$:
1. Initialize the `XorShift32` generator.
2. Generate the exact sequence of 265 errors $e$.
3. Compute the dot product v · e mod 65537.
4. If it matches V_target , we have found the correct seed!

*Note: Doing 1 billion iterations of this in pure Python takes approximately 1 hour, which is too slow. Players must realize they need to write this specific brute-force loop in a fast compiled language like C, C++, or Rust, where it completes in roughly 10-15 seconds.*

### Step 3: Recover the Flag
Once the seed is recovered:
1. Re-initialize the PRNG with the correct seed.
2. Generate the exact error vector $e$ for the first 256 samples.
3. Subtract the error from the ciphertext: $b' = b - e$.
4. We are left with a simple system of linear equations: A · s ≡ b′ (mod 65537).
5. Solve for $s$ using standard Gaussian elimination over $GF(65537)$. 
6. Convert the integers in $s$ back to ASCII characters to reveal the flag: `L3m0nCTF{...}`.

## Conclusion
This challenge brilliantly combines linear algebra (left nullspace extraction) with a PRNG brute-force attack, while serving as a cautionary tale about why "post-quantum" math means nothing if the underlying random number generation is weak!

## Included Solver

- [solve.py](solve.py)
