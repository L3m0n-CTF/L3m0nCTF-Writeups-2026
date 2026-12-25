# SpongeBob

**Category:** Forensics / reverse engineering / steganography

## Solution

### 1. Read the JPEG profile

Inspect the JPEG's ICC profile in its APP2 segment. The profile identifies the embedded WebAssembly engine and supplies the key phrase `THATSINKINGFEELING`. The WASM module describes coefficient selection, bit extraction, the payload permutation, and decryption.

### 2. Separate the decoy layer

The first 432 non-zero AC coefficients produce a decoy message. Do not treat it as the flag; record those coefficient coordinates and exclude them from the next layer.

### 3. Select and permute the payload bits

Use the luminance coefficient array. In raster order, select AC coefficients with zigzag positions 4 through 24 and absolute value at least 2, excluding the decoy coordinates. The bit value is `abs(coefficient) & 1`.

Serialize the quantization tables as bytes and hash them with 64-bit FNV-1a (offset basis `0xCBF29CE484222325`, prime `0x100000001B3`, 64-bit overflow). Use that seed with SplitMix64 and Fisher-Yates to permute the candidate list. Read the permuted bits most-significant-bit first; the first four bytes give the payload length, followed by the encrypted payload.

### 4. Decrypt the payload

Initialize SplitMix64 with the FNV-1a hash of `THATSINKINGFEELING`. XOR each ciphertext byte with the low byte of the generated value. The result is the flag payload.

## Flag

`L3m0n{f1879945124c7963f2e2b8d091df2af1}`
