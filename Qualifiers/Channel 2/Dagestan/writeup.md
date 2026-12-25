# Dagestan

**Category:** Reverse engineering / forensics

## Solution

### 1. Extract the loader without changing the image

The challenge image is a JPEG/ZIP polyglot. List and extract its ZIP contents to recover `__main__.py`. The JPEG comment contains a flag-shaped decoy; it is not the answer.

Keep the original image bytes. The loader reads the first 65,536 bytes of the image, hashes them with SHA-256, then generates a keystream by hashing that digest with a 4-byte big-endian counter. It XORs this stream with the encrypted `PAYLOAD` to recover the VM and its instruction data. Re-saving or stripping the image changes the key.

### 2. Decode the scripture

The VM instructions are encoded as words in a 5,103-word `SCRIPTURE`. Map each word through the 33-entry vocabulary. The 32 ordinary entries are XORed with the low five bits of the image-derived keystream; the control word `forgot` is left unchanged and resets the VM state.

### 3. Follow the VM state and rekeying

Opcode values drift with both the token position and VM state. For ordinary tokens, recover the opcode as:

```text
rotation = (2 * floor(i / 2) + 3 * floor(i / 3) + state) mod 32
opcode   = (token - rotation) mod 32
state    = (7 * state + opcode + 1) mod 32
```

`DIG` consumes the following token as a raw 5-bit digit. A `DECRYPT` operation starts the next unit and derives its key from the plaintext recovered so far; it also changes the opcode ordering and drift parameters. A trace using dummy input stops at the first failed block check and does not reveal the later units.

### 4. Recover the three flag blocks

Each VM unit checks one 16-byte block. The checks use a 12-round, 128-bit permutation, with each round combining xor-shifts, multiplication by an odd number modulo `2^128`, rotation, and modular addition.

Invert each operation in reverse order: use the modular inverse for multiplication, reverse the rotation and addition, and undo the xor-shifts. Recover the blocks sequentially:

```text
w0 = P0^-1(c0) xor IV
w1 = P1^-1(c1) xor c0
w2 = P2^-1(c2) xor c1
```

After each block, derive the next unit's SHA-256 key and decrypt that unit before continuing. Undo right- and left-xorshifts by iterating the inverse shift, undo multiplication with the modular inverse modulo `2^128`, and reverse the addition and rotation. Concatenate the recovered blocks and trim the zero padding using the VM's 39-byte length check.

## Flag

`L3m0n{41b89874dfd0e7d00b3ec0b0d3aafdbc}`
