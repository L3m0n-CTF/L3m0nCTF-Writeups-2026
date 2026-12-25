# Sheru Bhai Ka Secret Locker

**Category:** Cryptography

## Solution

The output contains two ECDSA stages: 14 signatures for the first stage, 550 `random.random()` values, and five signatures for the second stage. The first-stage signatures use the message `SHER`. Their nonces contain a known message component and pieces of the MT19937 output, which makes the signing key and PRNG seed recoverable from the supplied data. The second stage burns an unknown number of generator words before producing its signatures.

### 1. Recover the first private key and message value

Use the known nonce structure to construct a bounded system from the first-stage signatures. A lattice reduction recovers the first private key and the known message value. Verify the candidate against the signatures before using it to recover the nonce words.

### 2. Reconstruct MT19937

With `d1` and `z1`, recover each first-stage nonce from its signature. Each nonce reveals the six `hi` words and five `lo` words used by MT19937.

Each published float exposes partial bits from consecutive MT outputs. Combine those observations with the nonce words as linear constraints over GF(2). Since MT19937's tempering and state transition are linear over GF(2), solving the combined system recovers the generator state. The nonce words are necessary; the float observations alone are insufficient.

### 3. Find the second-stage skip and key

Advance the recovered generator through the 154 nonce words and 1,100 words consumed by the 550 floats. The unknown skip is between 0 and 262,143 words.

Enumerate the skip range specified by the challenge. For each candidate, predict the second-stage nonces and derive the corresponding signing key. Keep only the candidate that verifies against all five second-stage signatures.

### 4. Assemble the flag

Convert `d1` and `d2` to 48-byte big-endian values, concatenate them in order, and remove the PKCS#7 padding to recover the flag.

## Flag

`L3m0n{T4dpan_7adpan_Tad4p_k3_Mar4_kh4de_h0_k3_Mar4!!!!!!!}`
