# Writeup: rev-turnstile

## Overview

The binary `turnstile` is a password-protected vault. It takes a 10-character
password, applies a chain of byte-level transformations, and compares the
result against hardcoded expected values. If the password is correct, it
decrypts and prints the embedded flag.

## Reversing the Transformation Chain

### Step 1: Identify the transformation

Disassembling the binary (in Ghidra, IDA, or radare2), we find a loop
over 10 bytes. For each byte at position `i`:

1. **XOR with a per-position constant** -- The key bytes are stored in
   `xor_keys[] = {0x41, 0x7B, 0x2C, 0x9E, 0x53, 0xD7, 0x64, 0x1A, 0x8F, 0xB2}`.

2. **Rotate left by `(2*i + 1)` bits** -- This is a circular bit shift.
   For position 0: rotate left by 1. For position 1: rotate left by 3.
   For position 2: rotate left by 5. And so on (mod 8 bits).

3. **Swap nibbles** -- The high 4 bits and low 4 bits of each byte are
   exchanged.

### Step 2: Extract expected values

The `expected[]` array contains the target values after transformation:

```
expected = [0xA2, 0xA5, 0xB8, 0xD5, 0xC6, 0x5A, 0x2C, 0x49, 0x7F, 0xC9]
```
*(Values will differ per build since the password is randomized.)*

### Step 3: Invert the chain

Since each step is invertible, we reverse them in reverse order:

1. **Swap nibbles** (self-inverse -- swap again to undo)
2. **Rotate right by `(2*i + 1)` bits** (inverse of rotate left)
3. **XOR with `xor_keys[i]`** (self-inverse -- XOR again to undo)

### Step 4: Recover the password

Applying the inverse chain to `expected[]` yields the original 10-character
password.

### Step 5: Decrypt the flag

The flag is encrypted by XORing each byte with `password[i % 10]`. Using
the recovered password, we simply XOR the encrypted bytes to get the flag.

## Tools Used

- **Ghidra / IDA Pro** -- for decompilation and identifying the transformation
- **radare2** -- for quick disassembly and cross-references
- **Python** -- for scripting the inverse transformation and decryption

## Key Insight

The entire challenge reduces to recognizing three common byte operations
(XOR, bit rotation, nibble swap) and reversing them. The difficulty lies
in reading the decompiled code and mapping assembly instructions back to
these operations.

## Flag

```text
L3m0n{tw1st3d_l1k3_a_t0p}
```

## Included Solver

- [solve.py](solve.py)
