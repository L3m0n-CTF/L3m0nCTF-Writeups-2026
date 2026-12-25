# CounterSign2 — Witness

Previous stage: [CounterSign1](../CounterSign1/writeup.md)

## Stage 2: Witness

`W`'s constructor loads `libcountersign`, then unmasks its program:
`prog = base64decode(P) XOR stream`, where stream block `i` is `SHA-256(SEAL || be32(i))`.
`verify(phrase)` returns `n(prog, phrase.getBytes("UTF-8"))`, and `n` is native.

### The library

`libcountersign.so` has no libc and one export, `JNI_OnLoad`. It XOR-decodes three strings
(key `0xA7 + 0x1F*i`): `ostrevane/witness/W`, `n`, `([B[B)Z`, and calls `RegisterNatives`.
The registered function copies both arrays to the stack (program at most 4096 bytes, input at
most 255) and runs a byte-code VM:

- State: 8 byte registers, a sticky `fail` byte.
- Fetch: `byte = prog[pc] ^ ((K0 + pc*K1) & 0xff)`, with `K0 = 0x9a` and `K1 = 0x79` read from
  the fetch routine (or brute-forced: only one key pair decodes the program cleanly to a HALT).
- Dispatch: `handler = T[byte]` through a 256-byte table in `.rodata`; unused entries trap
  (reject). Each handler has one to three opcode bytes.
- Register operands use only the low 3 bits; the high bits are noise.

| handler | operands | effect |
|---|---|---|
| HALT | | accept if `fail == 0` |
| LEN | n | `fail |= len != n` |
| LD | r, i | `r = in[i]` (0 past the end) |
| LDI | r, imm | `r = imm` |
| MOV / XOR / ADD / SUB | r, s | register ops (mod 256) |
| XORI / ADDI / MULI | r, imm | immediate ops (mod 256) |
| ROL | r, k | rotate left by `k & 7` |
| NOT | r | `r = ~r` |
| CHK | r, imm | `fail |= r ^ imm` |
| NOP2 | a, b | junk |

The VM never stops early on a failed check, so the app is no per-character oracle.

### The program

Disassembled (1430 bytes, 477 instructions, 31 of 256 opcode bytes live), the program
checks `LEN 40`, then visits the input positions in a shuffled
order. Each step, between junk instructions, computes:

```
x = in[i] ^ a;  x = rol(x, b);  x = x * m;  x = x + chain
x = x ^ rol(in[prev], c)          # every step after the first
CHK x == e;     chain = x
```

with `m` odd, so every step is a bijection of `in[i]` once earlier positions are known.
Solve in visit order: invert each step, or try all 256 values of `in[i]` against that one
`CHK`. The 40 bytes are `L3m0n{w1tn3ss_vm_c0unt3rs1gn3d_2106eae2}`; the app answers
COUNTERSIGNED.

`solve/solve_countersign.py` does all of it from the APK: cert, AES-GCM, dex string table,
unmask, table scan, rolling-key brute force, then taint-tracked brute force per check.

From the private checkout, run `python -m solve.solve_countersign out/countersign/countersign.apk` to recover both flags and cross-check the native logic on both bundled architectures.
