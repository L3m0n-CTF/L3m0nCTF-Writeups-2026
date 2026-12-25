# Writeup: L3M0N License Verification v2.4

| Challenge | License Check (Intermediate) |
|---|---|
| **Category** | Reverse Engineering |
| **Difficulty** | Intermediate |
| **Platform** | Linux x86-64 |
| **Provided File** | `license` (stripped ELF 64-bit executable) |
| **License Key** | `L3M0N-R3V3-RS3M-4ST3-R026` |
| **Flag** | `L3m0n{r3v3rs3_th3_l0g1c}` |

---

## 1. Challenge Architecture & Initial Triage

When checking the binary with `file` and `checksec`:
```bash
$ file license
license: ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked, stripped

$ checksec license
    Arch:     amd64-64-little
    RELRO:    Partial RELRO
    Stack:    No canary found
    NX:       NX enabled
    PIE:      PIE enabled
```

The binary is a stripped, dynamically linked 64-bit ELF executable of ~14.5 KB.

---

## 2. Decompilation Analysis (Ghidra / IDA Pro)

Opening the binary in Ghidra and tracing from entry (`_start` $\to$ `__libc_start_main` parameter 1) leads to `main()`.

### Stage 1: Anti-Debugging
At the start of `main()`, a check function is invoked:
```c
if (ptrace(PTRACE_TRACEME, 0, 1, 0) < 0) {
    is_debugged = 1;
}
```
If a dynamic analysis tool (GDB, strace, ltrace) is attached without handling `ptrace`, `is_debugged` becomes 1. Later during state verification, a bias (`0x42`) is applied, causing valid keys to be rejected with:
`[!] Security Notice: Debugger / Tracer environment detected.`
* **Triage**: Solvers can either analyze the binary statically, patch `ptrace` in memory (`catch syscall ptrace`), or patch the conditional branch.

### Stage 2: Format & Structural Constraints
The program reads input using `fgets()` and verifies:
1. Total length must be exactly 25 characters (`strlen(input) == 25`).
2. Prefix must match `L3M0N-` (indices 0..5).
3. Delimiters must be hyphens at indices 5, 10, 15, and 20:
   `L3M0N-XXXX-XXXX-XXXX-XXXX`
4. Four 4-character blocks are extracted into a 16-byte raw buffer `payload[16]`.

### Stage 3: The Multi-Stage Transformation Pipeline
For the 16 extracted payload bytes:
1. **S-Box Substitution**:
   Each byte `payload[i]` indexes into a 256-byte static table `SBOX` in `.rodata`:
   `s1 = SBOX[payload[i]]`
2. **Bitwise Circular Rotation**:
   Rotated left by `(i % 5) + 1` bits:
   `s2 = ROL8(s1, (i % 5) + 1)`
3. **Position-Dependent Affine Offset**:
   `s3[i] = (s2 + (i * 17 + 41)) & 0xFF`
4. **CBC-Style XOR Diffusion (Chaining)**:
   ```c
   s4[0] = s3[0] ^ 0xA5;
   for (int i = 1; i < 16; i++) {
       s4[i] = s3[i] ^ s4[i - 1];
   }
   ```
5. **Permutation Transposition**:
   `final_state[i] = s4[P[i]]` using permutation array:
   `P = [7, 2, 14, 9, 3, 11, 0, 13, 5, 10, 1, 15, 4, 8, 12, 6]`

### Stage 4: Target State Verification & Dynamic Key-Derived Decryption
The resulting 16-byte `final_state` is compared against a hardcoded target array:
`expected_state = {0xCB, 0x6B, 0x0B, 0x99, 0xD6, 0x90, 0x3A, 0x81, 0xE9, 0xAC, 0xA8, 0x0D, 0x02, 0x01, 0x5E, 0x0E}`

**Anti-Patching Mechanism**:
Unlike novice challenges where the flag is XORed with a static constant, here the **entire valid license key string itself** (`L3M0N-R3V3-RS3M-4ST3-R026`) is passed as the key to an internal **RC4 stream cipher** to decrypt `encrypted_flag[24]`.
* If a solver patches the binary in GDB to jump directly into the success block with a bogus key, RC4 generates the wrong keystream and outputs garbage.
* The solver **must** analytically invert the key transformation.

---

## 3. Mathematical Inversion (Solver Logic)

Because each transformation step is bijective and invertible:
1. **Invert Permutation $P$**:
   For $i = 0..15$: $s4[P[i]] = \text{expected\_state}[i]$.
2. **Invert CBC Chaining**:
   $s3[0] = s4[0] \oplus 0\text{xA5}$  
   $s3[i] = s4[i] \oplus s4[i - 1]$ (for $i = 1..15$)
3. **Invert Affine Offset, Rotation, and S-Box**:
   $s2 = (s3[i] - (i \times 17 + 41)) \pmod{256}$  
   $s1 = \text{ROR8}(s2, (i \bmod 5) + 1)$  
   $\text{payload}[i] = \text{INV\_SBOX}[s1]$

Running this inversion recovers the 16 bytes: `R3V3RS3M4ST3R026`.
Reformatting with hyphens yields:
`L3M0N-R3V3-RS3M-4ST3-R026`

Decrypting `encrypted_flag` with RC4 using this key produces:
`L3m0n{r3v3rs3_th3_l0g1c}`

## Included Solver

- [solve.py](solve.py)
