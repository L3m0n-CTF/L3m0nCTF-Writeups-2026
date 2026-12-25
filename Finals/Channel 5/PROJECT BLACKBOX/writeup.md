# PROJECT BLACKBOX — AUTHOR SOLUTION


All addresses below are **file/image offsets** in the shipped binary
(`sha256 efd1511c…`, 18568 bytes). It is PIE, so at run time add the load base.

---

## 1. Challenge overview

| | |
|---|---|
| Name | Project BlackBox |
| Category | Reverse Engineering |
| Difficulty | Medium-Hard |
| Activation key | `BBX{V1RT-U4LM-4CH1}` |
| Flag | `L3m0n{1a92a0fe33fa02e258c6913211cd54e7}` |

`blackbox` is a stripped x86-64 PIE that asks for an activation key. The key is
validated by a **custom 30-opcode virtual machine** whose bytecode is stored
XOR-obfuscated in `.rodata`. The bytecode runs a chained byte transformation
over the decoded key and compares the result against an expected state that is
embedded next to the bytecode. A correct key then derives the flag with a
key-seeded keystream, so the flag exists nowhere in the file.

The solve is a chain of six layers:

```
format gate -> scrambled base-36 decode -> obfuscated VM image
   -> VM dispatch loop -> bytecode transform -> expected state E[]
```

---

## 2. Initial reconnaissance

```bash
cd project-blackbox
chmod +x blackbox
file blackbox
./blackbox --help
./blackbox --version
./blackbox --diag
echo 'BBX{AAAA-AAAA-AAAA}' | ./blackbox
```

`--diag` prints product config, a CRC-32 of that config, and a telemetry ring.
It is a decoy: it never touches the key path. `endpoint=activation.blackbox.internal`
and `sig_alg=HMAC-SHA256` in the config are red herrings — the binary never
opens a socket (`strace -f -e trace=network ./blackbox` shows nothing).

The key shape is stated by `--help`:

```
reads an activation key of the form BBX{XXXX-XXXX-XXXX} on stdin
```

Confirm the shortcuts are all dead ends:

```bash
strings -a -n 4 blackbox | wc -l          # 125 strings, nothing interesting
strings -a blackbox | grep -i -E 'ctf|flag|l3m0n'
grep -a -c 'L3m0n' blackbox              # 0
objdump -s -j .rodata blackbox | less     # two high-entropy blobs, no key
```

---

## 3. ELF information

```bash
readelf -hW blackbox
readelf -SW blackbox
readelf -lW blackbox
pwn checksec blackbox        # or checksec --file=blackbox
```

```
Type: DYN (PIE)      Machine: x86-64      Entry: 0x1d00
RELRO: Full    Stack: Canary found    NX: enabled    PIE: enabled    FORTIFY: on
Symbols: .dynsym only (24 imports); fully stripped otherwise
```

Sections that matter:

| Section | Addr | Size | Why |
|---|---|---|---|
| `.text` | `0x1220` | `0x1166` | all code |
| `.rodata` | `0x3000` | `0x0624` | strings, then flag ciphertext `0x34a0`, alphabet `0x34e0`, VM image `0x3520` |
| `.data.rel.ro` | `0x4c40` | `0x0100` | **32-entry function pointer table** |
| `.bss` | `0x5020` | `0x04e8` | decoded image, decoded alphabet, telemetry |

`.data.rel.ro` holding exactly 32 relocated pointers is the giveaway:

```bash
readelf -rW blackbox | grep RELATIVE | sed -n '3,34p'
```

30 consecutive `R_X86_64_RELATIVE` entries from `0x4c40` to `0x4d28`, pointing at
`0x1df0, 0x1e00, 0x1e10, 0x1e30, …, 0x21a0` — thirty tiny functions in
ascending order, plus two NULL slots. That is a **VM opcode dispatch table**.

---

## 4. Interesting functions

`main` is found from `_start`:

```bash
objdump -d --start-address=0x1d00 --stop-address=0x1d25 blackbox
#   1d18:  lea -0xaff(%rip),%rdi        -> main = 0x1220
```

GCC inlined the whole engine into `main`, so `0x1220` contains the front end,
the start-up decoder, the key decoder and the VM loop. The handler functions
stayed separate at `0x1df0`–`0x21a0`.

Landmarks inside `0x1220`:

| Address | What |
|---|---|
| `0x1711` | `lea 0x3528(%rip),%rbp` → loads the dispatch table `0x4c40` |
| `0x1737` | `cmp $0x186a1,%r12d` → step budget 100000 |
| `0x1744` | instruction bounds check |
| `0x1761` | instruction fetch |
| `0x1784` | `cmp $0x1f,%edi` → opcode range check |
| `0x178d` | `mov 0x0(%rbp,%rdi,8),%rax` → table lookup |
| `0x17a7` | `call *%rax` → **the dispatch** |

Decoys, all reachable but irrelevant: `bb_crc32`, `bb_config_lookup`,
`bb_sha_lite` (never called), `bb_net_verify_stub`, `bb_telemetry`,
`bb_heuristic_precheck` (called on the key, result written to a volatile global
and never read again).

---

## 5. Validation routine

Reading `main` around the input handling gives:

```c
fgets(line, 128, stdin);
line[strcspn(line, "\r\n")] = 0;
bb_heuristic_precheck(line, strlen(line));      /* decoy, result discarded */
if (!format_ok(line) || !decode(line, v) || !validate(v)) puts("Invalid key.");
```

**Format gate.** `strlen == 19`, `memcmp(key,"BBX{",4)`, `key[8]=='-'`,
`key[13]=='-'`, `key[18]=='}'`. So 12 payload characters at indices
`4..7, 9..12, 14..17`.

**Decode.** Each payload character is looked up with `memchr` in a 36-byte
buffer in `.bss`, and the *index* is kept — a substitution over a scrambled
base-36 alphabet, not the ASCII value. The buffer is filled at start-up from
`.rodata:0x34e0` by

```c
g_alph[i] = alph_enc[i] ^ (0x5C + 0x13*i);
```

Decoding it by hand:

```bash
python3 -c '
b=open("blackbox","rb").read()[0x34e0:0x34e0+36]
print("".join(chr(c^((0x5C+0x13*i)&0xFF)) for i,c in enumerate(b)))'
# 5UIKJDXMNA3FRVLZOS7H14Y8QEW06CGT92PB
```

That is a permutation of `0-9A-Z`, which confirms the reading.

---

## 6. VM discovery

Start-up also decodes a second, larger blob at `.rodata:0x3520` into `.bss`:

```c
g_image[i] = image_enc[i] ^ ((0x3D*i + 0xA7) ^ rotl8(0x1F, i & 7));
```

and then checks the first four decoded bytes against `"BBVM"`. The lengths that
follow are used to slice the buffer into *code* and *data*, and the code pointer
is what the dispatch loop at `0x1744` walks. That is the moment the challenge
announces itself as a VM.

Confirm dynamically — break on the dispatch and watch it spin:

```bash
gdb -q ./blackbox
(gdb) starti
(gdb) info files                     # Entry point: 0x555555555d00
(gdb) set $base = 0x555555555d00 - 0x1d00
(gdb) break *($base + 0x17a7)
(gdb) run <<< 'BBX{AAAA-AAAA-AAAA}'
(gdb) printf "opcode=%d\n", $rdi     # first arg to the handler is the vm ptr;
(gdb) x/4xb $rcx                     # ... the fetched instruction is 4 bytes
```

---

## 7. VM architecture

Read off the handlers at `0x1df0`–`0x21a0` and the loop:

| Component | Spec |
|---|---|
| Registers | `R0..R7`, 32-bit (`uint32_t`) |
| Memory | 256 bytes, address masked `& 0xFF` (wraps) |
| Stack | 64 × 32-bit, separate from memory |
| IP | 16-bit byte offset into code |
| Flags | `ZF` (equal), `CF` (unsigned less-than) |
| Step budget | 100000 |
| Fault behaviour | unknown opcode, IP out of range, stack over/underflow → abort, verdict 0 |

Handler return codes seen at `0x17a9`: `0` continue, `1` halt, `2` fault.

**Memory map** (recovered by dumping `mem[]` after a run, see §15):

| Range | Contents |
|---|---|
| `0x00–0x0B` | the 12 decoded key symbols, written by the host before the run |
| `0x20–0x2B` | computed output |
| `0x40–0x4B` | `T[12]`, loaded from the image data section |
| `0x4C–0x57` | `E[12]`, the expected output |
| `0xF0` | verdict, `1` = accept |

---

## 8. Instruction encoding

Fixed 4 bytes, straight from `0x1761`–`0x17a4`:

```
byte 0 : opcode                     (must be < 32, else fault)
byte 1 : regs = (dst << 4) | src    (both nibbles masked & 7)
byte 2 : imm low
byte 3 : imm high                   (imm16, little-endian)
```

| Op | Mnemonic | Semantics |
|---|---|---|
| `0x00` | `HALT` | stop |
| `0x01` | `LDI Rd, imm` | `Rd = imm` |
| `0x02` | `MOV Rd, Rs` | `Rd = Rs` |
| `0x03` | `LDB Rd, [Rs+imm]` | `Rd = mem[(Rs+imm) & 0xFF]` |
| `0x04` | `STB [Rd+imm], Rs` | `mem[(Rd+imm) & 0xFF] = Rs & 0xFF` |
| `0x05` | `ADD Rd, Rs` | `Rd += Rs` |
| `0x06` | `SUB Rd, Rs` | `Rd -= Rs` |
| `0x07` | `MUL Rd, Rs` | `Rd *= Rs` |
| `0x08` | `XOR Rd, Rs` | `Rd ^= Rs` |
| `0x09` | `AND Rd, Rs` | `Rd &= Rs` |
| `0x0A` | `OR Rd, Rs` | `Rd |= Rs` |
| `0x0B` | `XORI Rd, imm` | `Rd ^= imm` |
| `0x0C` | `ADDI Rd, imm` | `Rd += imm` |
| `0x0D` | `ANDI Rd, imm` | `Rd &= imm` |
| `0x0E` | `ROTL Rd, imm` | 8-bit rotate left by `imm & 7` |
| `0x0F` | `ROTR Rd, imm` | 8-bit rotate right by `imm & 7` |
| `0x10` | `RTL Rd, Rs` | 8-bit rotate left by `Rs & 7` |
| `0x11` | `CMP Rd, Rs` | `ZF = (Rd==Rs)`, `CF = (Rd<Rs)` |
| `0x12` | `CMPI Rd, imm` | as above against `imm` |
| `0x13` | `JMP imm` | `IP = imm` |
| `0x14` | `JZ imm` | branch if `ZF` |
| `0x15` | `JNZ imm` | branch if `!ZF` |
| `0x16` | `JLT imm` | branch if `CF` |
| `0x17` | `PUSH Rd` | push |
| `0x18` | `POP Rd` | pop |
| `0x19` | `CALL imm` | push return IP, jump |
| `0x1A` | `RET` | pop into IP |
| `0x1B` | `NOT Rd` | `Rd = ~Rd` |
| `0x1C` | `TRAP` | force fail + fault |
| `0x1D` | `NOP` | nothing |

Eight of these never execute (see §10).

---

## 9. Bytecode extraction

The image is a self-describing container:

```
off  0 : "BBVM"
off  4 : u16 code_len     (224)
off  6 : u16 data_len     (24)
off  8 : u16 entry        (0)
off 10 : u16 data_base    (0x40)
off 12 : code[224]
       : data[24]         -> T[12] || E[12]
```

Locate it without knowing the offset by scanning for the magic under the
keystream:

```bash
python3 - <<'PY'
def rotl8(v,n):
    n&=7; v&=0xFF
    return v if not n else ((v<<n)|(v>>(8-n)))&0xFF
def ks(i): return ((0x3D*i+0xA7) ^ rotl8(0x1F,i&7))&0xFF
b=open("blackbox","rb").read()
for o in range(len(b)-12):
    if all((b[o+i]^ks(i))==m for i,m in enumerate(b"BBVM")):
        h=bytes(b[o+i]^ks(i) for i in range(12))
        cl=int.from_bytes(h[4:6],"little"); dl=int.from_bytes(h[6:8],"little")
        img=bytes(b[o+i]^ks(i) for i in range(12+cl+dl))
        print("offset 0x%04X code=%d data=%d entry=%d base=0x%02X"
              % (o,cl,dl,int.from_bytes(h[8:10],"little"),
                 int.from_bytes(h[10:12],"little")))
        print("code:", img[12:12+cl].hex())
        print("T:", img[12+cl:12+cl+12].hex())
        print("E:", img[12+cl+12:12+cl+24].hex())
        break
PY
```

```
offset 0x3520 code=224 data=24 entry=0 base=0x40
T: a22fa2f9baf829fdc494bdc0
E: 757b2e6b48fd92e7c0caadfe
```

---

## 10. Bytecode disassembly

`author/clean_room_solver.py` prints this (56 instructions; `--` marks
unreachable):

```
     0000: LDI   R0, 0x00          ; i = 0
     0004: LDI   R2, 0x5A          ; state = 0x5A
     0008: LDI   R7, 0x01          ; ok = 1
     000C: CMPI  R0, 0x0C          ; loop: i == 12 ?
     0010: JZ    0x0078
     0014: LDB   R1, [R0+0x00]     ; x = in[i]
     0018: LDB   R3, [R0+0x40]     ; t = T[i]
     001C: XOR   R1, R3            ; x ^= t
     0020: MOV   R4, R3
     0024: LDI   R5, 0x07
     0028: AND   R4, R5            ; r = t & 7
     002C: ADDI  R4, 0x01          ; r += 1
     0030: RTL   R1, R4            ; x = rotl8(x, r)
     0034: LDI   R5, 0x1B
     0038: MUL   R1, R5            ; x *= 0x1B
     003C: ANDI  R1, 0xFF
     0040: XOR   R1, R2            ; x ^= state
     0044: MOV   R4, R0
     0048: LDI   R5, 0x11
     004C: MUL   R4, R5            ; i * 0x11
     0050: ADD   R1, R4
     0054: ANDI  R1, 0xFF
     0058: STB   [R0+0x20], R1     ; out[i] = x
     005C: ADD   R2, R1            ; state += x
     0060: ANDI  R2, 0xFF
     0064: ROTL  R2, 0x03          ; state = rotl8(state, 3)
     0068: XORI  R2, 0x2D          ; state ^= 0x2D
     006C: ANDI  R2, 0xFF
     0070: ADDI  R0, 0x01
     0074: JMP   0x000C
     0078: CALL  0x00A4            ; compare out[] with E[]
     007C: LDI   R0, 0xF0
     0080: STB   [R0+0x00], R7     ; mem[0xF0] = ok
     0084: HALT
  -- 0088: SUB   R1, R2            ; ---- unreachable block ----
  -- 008C: OR    R3, R4
  -- 0090: ROTR  R5, 0x04
  -- 0094: NOT   R6
  -- 0098: JLT   0x0088
  -- 009C: TRAP
  -- 00A0: NOP
     00A4: PUSH  R0                ; cmp_sub:
     00A8: PUSH  R1
     00AC: LDI   R0, 0x00
     00B0: CMPI  R0, 0x0C
     00B4: JZ    0x00D4
     00B8: LDB   R1, [R0+0x20]     ; out[j]
     00BC: LDB   R3, [R0+0x4C]     ; E[j]
     00C0: CMP   R1, R3
     00C4: JZ    0x00CC
     00C8: LDI   R7, 0x00          ; mismatch -> ok = 0
     00CC: ADDI  R0, 0x01
     00D0: JMP   0x00B0
     00D4: POP   R1
     00D8: POP   R0
     00DC: RET
```

**Decoys.** The seven instructions at `0x0088`–`0x00A0` sit behind an
unconditional `HALT` and never run; they exist so that `SUB`, `OR`, `ROTR`,
`NOT`, `JLT`, `TRAP` and `NOP` appear in a disassembly. `JNZ` (`0x15`) is
implemented in the dispatcher but is not emitted anywhere. Tracing execution
rather than reading the listing is what tells you this.

---

## 11. VM semantics

Reachable code only, 437 steps for a valid key:

* Prologue seeds `state = 0x5A` and `ok = 1`.
* The loop runs 12 iterations of the transform below.
* `CALL 0x00A4` compares the 12 computed bytes with `E[]`, clearing `ok` on the
  first mismatch (it keeps going — no early exit, so no timing signal).
* `mem[0xF0] = ok` is the verdict the host reads.

---

## 12. Validation algorithm

```python
state = 0x5A
for i in range(12):
    x  = v[i] ^ T[i]
    x  = rotl8(x, (T[i] & 7) + 1)     # rotate amount comes from T, not a literal
    x  = (x * 0x1B) & 0xFF
    x ^= state                        # chaining
    x  = (x + i*0x11) & 0xFF
    out[i] = x
    state = rotl8((state + x) & 0xFF, 3) ^ 0x2D
accept = (out == E)
```

with

```
T = a2 2f a2 f9 ba f8 29 fd c4 94 bd c0
E = 75 7b 2e 6b 48 fd 92 e7 c0 ca ad fe
```

---

## 13. Reversing the transformation

Two independent routes; both are exact.

**(a) Closed form.** `state` at step `i` is a function of `out[0..i-1]` only,
and after a successful run `out == E`, so every `state` is computable from the
known `E[]` before any key byte is known. Each step is a bijection on
`Z_256`: XOR is self-inverse, `rotl8` inverts to `rotr8`, `+` inverts to `-`,
and `0x1B` is odd so it is invertible mod 256 with
`0x1B * 0x13 = 0x209 = 1 (mod 256)`.

```python
state = 0x5A
for i in range(12):
    x = (E[i] - i*0x11) & 0xFF
    x ^= state
    x = (x * 0x13) & 0xFF
    x = rotr8(x, (T[i] & 7) + 1)
    v[i] = x ^ T[i]
    state = rotl8((state + E[i]) & 0xFF, 3) ^ 0x2D
```

**(b) Oracle search, no algebra.** Because `out[i]` depends only on
`v[0..i]`, fix the prefix and try all 36 symbols at position `i` in your own
emulator until `out[i] == E[i]`. That is `12 × 36 = 432` runs and needs no
understanding of the arithmetic at all — only a working emulator. This is what
`clean_room_solver.py` does, and it also *verifies* the prefix property by
differential probing before relying on it.

Either way `v = [13, 20, 12, 31, 1, 21, 14, 7, 21, 29, 19, 20]`.

---

## 14. Recovering the activation key

Map the indices back through the scrambled alphabet
`ALPH = "5UIKJDXMNA3FRVLZOS7H14Y8QEW06CGT92PB"`:

```
13 -> V   20 -> 1   12 -> R   31 -> T
 1 -> U   21 -> 4   14 -> L    7 -> M
21 -> 4   29 -> C   19 -> H   20 -> 1
```

```
payload = V1RTU4LM4CH1
key     = BBX{V1RT-U4LM-4CH1}
```

The key is **unique**: every step of the transform is a bijection on `Z_256`, so
exactly one byte value per position produces `E[i]`, and exactly one of those
lands inside the 36-symbol alphabet. `tests/verify.py` proves this empirically by
rejecting all 420 single-symbol neighbours.

---

## 15. Running the binary

```bash
echo 'BBX{V1RT-U4LM-4CH1}' | ./blackbox
```

```
========================================
 BLACKBOX ACTIVATOR
 Product: BlackBox Secure Runtime
 Version: 4.7.2
========================================
Enter activation key: Activation successful.
Decrypting BlackBox payload...
L3m0n{1a92a0fe33fa02e258c6913211cd54e7}
```

### Watching it under gdb

The VM state struct pointer is in `%rbx` throughout the loop, and `mem[]` sits
at offset `0x120` inside it. Save as `bb.gdb` and run
`gdb -q -x bb.gdb -batch ./blackbox <<< 'BBX{V1RT-U4LM-4CH1}'`:

```gdb
set pagination off
starti
python
import re
out = gdb.execute("info files", to_string=True)
base = int(re.search(r"Entry point:\s*(0x[0-9a-f]+)", out).group(1), 16) - 0x1d00
gdb.execute("set $base = %d" % base)
end
break *($base + 0x17c9)        # just after the VM loop exits
continue
printf "steps      : %d\n", $r12
printf "input  v[] : "
x/12xb $rbx+0x120
printf "output     : "
x/12xb $rbx+0x140
printf "T[] then E[]: "
x/24xb $rbx+0x160
printf "verdict    : "
x/1xb  $rbx+0x210
```

which prints, for the correct key:

```
steps      : 437
input  v[] : 0d 14 0c 1f 01 15 0e 07 15 1d 13 14
output     : 75 7b 2e 6b 48 fd 92 e7 c0 ca ad fe
T[] then E[]: a2 2f a2 f9 ba f8 29 fd c4 94 bd c0 75 7b 2e 6b 48 fd 92 e7 c0 ca ad fe
verdict    : 01
```

This single dump hands you the whole memory map — it is the fastest route to
`T[]` and `E[]` if you would rather not carve `.rodata` by hand.

---

## 16. Recovering the flag

Second stage, reached only when `mem[0xF0] == 1`. It is keyed on the **decoded**
symbol indices `v[]`, not on the ASCII key:

```python
h = 0x811C9DC5                                  # FNV-1a over v[0..11]
for c in v:
    h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
s = h
for i in range(39):                             # ct at .rodata:0x34a0
    s = (s * 0x343FD + 0x269EC3) & 0xFFFFFFFF
    flag[i] = ct[i] ^ ((s >> 16) & 0xFF)
```

A stored FNV-1a of the plaintext (`0x91AA7411`) is checked afterwards, so a
patched binary that forces `mem[0xF0] = 1` with the wrong key prints
`payload integrity failure` rather than a plausible-looking wrong flag.

```
FLAG = L3m0n{1a92a0fe33fa02e258c6913211cd54e7}
```

---

## 17. Full solver

Two are provided:

| File | Approach |
|---|---|
| `author/reference_solve.py` | carves the blobs out of the ELF, inverts the transform in closed form, runs the binary |
| `author/clean_room_solver.py` | carves the blobs, rebuilds the VM, disassembles, discovers the memory layout by differential probing, solves by oracle search, runs the binary |

```bash
python3 author/reference_solve.py build/blackbox
python3 author/clean_room_solver.py build/blackbox
```

Minimal self-contained version:

```python
#!/usr/bin/env python3
import subprocess, sys

def rotl8(v, n):
    n &= 7; v &= 0xFF
    return v if not n else ((v << n) | (v >> (8 - n))) & 0xFF
def rotr8(v, n):
    n &= 7; v &= 0xFF
    return v if not n else ((v >> n) | (v << (8 - n))) & 0xFF

path = sys.argv[1] if len(sys.argv) > 1 else "./blackbox"
b = open(path, "rb").read()

# 1. scrambled base-36 alphabet
BASE36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
alph = next(
    s for o in range(len(b) - 36)
    for s in [bytes(b[o + i] ^ ((0x5C + 0x13 * i) & 0xFF)
                    for i in range(36)).decode("latin-1")]
    if sorted(s) == sorted(BASE36))

# 2. obfuscated BBVM image -> T[] and E[]
ks = lambda i: ((0x3D * i + 0xA7) ^ rotl8(0x1F, i & 7)) & 0xFF
o = next(o for o in range(len(b) - 12)
         if all((b[o + i] ^ ks(i)) == m for i, m in enumerate(b"BBVM")))
hdr = bytes(b[o + i] ^ ks(i) for i in range(12))
cl = int.from_bytes(hdr[4:6], "little")
img = bytes(b[o + i] ^ ks(i) for i in range(12 + cl + 24))
T = list(img[12 + cl:12 + cl + 12])
E = list(img[12 + cl + 12:12 + cl + 24])

# 3. invert the chain
state, v = 0x5A, []
for i in range(12):
    x = (E[i] - i * 0x11) & 0xFF
    x ^= state
    x = (x * pow(0x1B, -1, 256)) & 0xFF
    x = rotr8(x, (T[i] & 7) + 1)
    v.append(x ^ T[i])
    state = rotl8((state + E[i]) & 0xFF, 3) ^ 0x2D

p = "".join(alph[n] for n in v)
key = "BBX{%s-%s-%s}" % (p[0:4], p[4:8], p[8:12])
print("key:", key)
print(subprocess.run([path], input=key + "\n", capture_output=True,
                     text=True).stdout.strip().splitlines()[-1])
```

---

## Appendix — QA

```bash
make -f src/Makefile dist       # build + package
python3 tests/vm_tests.py       # 59 opcode/semantics tests, 30/30 coverage
python3 tests/fuzz.py           # 719 inputs, 0 crashes, 0 false accepts
python3 tests/verify.py         # the full 17-check acceptance gate
```

## Included Solver

- [reference_solve.py](reference_solve.py)
