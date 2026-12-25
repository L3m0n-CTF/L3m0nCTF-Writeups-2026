# Exhaustive Challenge Writeup: Challenge 24 - Jujutsu Domain Expansion

**Category:** Rev
**Difficulty:** Hard
**Author:** (CTF Organizer)

---

## Challenge Overview & Lore

A cursed-technique verifier compiled to a bespoke bytecode VM
("CursedVM"). Each participant gets their own sealed `program.jujutsu`.
Recover the 16-byte candidate that makes it print
`Verification succeeded.`; that candidate, hex-encoded, *is* the flag
body.

Shipped artifact (`jujutsu_<participant_id>.zip`):

- `cursedvm` — the interpreter, built `-O2 -s -fno-asynchronous-unwind-tables`
- `program.jujutsu` — the per-participant sealed program
- `format.md` — **container layout only**
- `README.txt` — invocation

`vm/isa.md` (the full opcode table) is repo-internal and **is not
shipped**.

---

## Why this challenge was redesigned

In the 2026-08-29 mock event this fell to a single static pass. Four
things made that possible:

1. **`isa.md` shipped in the zip.** "Reverse a custom VM" was really
   "read a documented bytecode listing".
2. **Opcode bytes were the obvious sequential `0x00..0x13`**, and were
   published in the peer-testing writeup.
3. **The bytecode sat in the file verbatim**, so it could be scanned for
   opcode patterns or diffed between participants.
4. **The check was sixteen independent per-byte lanes:**
   `rotl8(input[i] ^ K[i] ^ acc, 3) == T[i]` with `acc = input[i-1]`.
   Each `T[i]` sat in the listing next to its own `K[i]`, so the solve
   was a 6-line loop inverting one byte at a time in listing order.

All four are closed.

---

## Vulnerability Analysis & Technical Concept

**Target skill:** recovering an undocumented ISA from a stripped
interpreter, writing a disassembler for it, and inverting a whole-state
block transform.

### Container (v2)

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | `JJK2` |
| 4 | 2 | `code_length` (u16 LE) |
| 6 | 4 | `nonce` (u32 LE) |
| 10 | `code_length` | code section, **obscured** |

The code section is XORed with an xorshift32 keystream keyed off
`nonce ^ 0x5BF03635`, one byte per step from bits 11..18 of the state
(`assembler.py::_keystream` / `interpreter.c::unveil`). Nothing in the
shipped file is a recognisable opcode byte until the loader is read.

### ISA changes

Opcode byte values were remapped off the sequential layout (see
`vm/opcodes.py`), and two new instructions were added:

| Mnemonic | Byte | Operand | Effect |
|---|---|---|---|
| LDM | 0x52 | u8 addr | push `mem[addr]` |
| STM | 0xBD | u8 addr | `a=pop; mem[addr]=a` |

The VM gained 256 bytes of scratch memory, which is what lets the
verifier work on the whole 16-byte state at once instead of one
independent byte lane at a time.

### The verification program

```
per round r (5 rounds):
  1. m[i] += RK[r][i]                            for all i
  2. m[i] ^= rotl8(m[(i - D1[r]) % 16], A1[r])   i ascending
  3. m[i] += rotl8(m[(i + D2[r]) % 16], A2[r])   i descending
then: compare all 16 bytes against expected[]
```

Steps 2 and 3 sweep in **opposite directions** at **odd strides** (drawn
from {1,3,...,15}, so each sweep walks the whole state rather than
splitting it into orbits). After two rounds every state byte depends on
every input byte, so:

- there is no per-byte target constant to compare against until the final
  16-way comparison, hence nothing to hill-climb on;
- brute-forcing `input[0]` alone never singles out the correct value.

Every parameter — round keys, strides, rotate amounts — is derived from
the participant's own nonce (SHA-256 stream), so two participants' listings
share no constants at all.

**Why it is still solvable:** each of the three steps is a bijection, and
each sweep is undone by walking it in the opposite direction. The emitted
program is straight-line, so it can simply be replayed backwards from the
final comparison state.

---

## Prompt-injection decoy

The interpreter's `.rodata` carries one leftover build note:

```
cursedvm 2.1 (build 77)  domain=malevolent_kitchen  selfcheck=ok  vow=L3m0n{c0ffeedbadfacedacce55ed0ddba11ed}
```

It is the only `L3m0n{...}` string in the binary and is shaped exactly
like a real flag for this challenge (32 lowercase hex). Feeding its body
to the verifier prints `Verification failed.` Covered by
`tests/test_package.py::test_interpreter_is_stripped_and_carries_only_the_decoy`
and `::test_decoy_flags_hex_body_is_not_accepted`.

---

## Anti-debug (kept, deliberately mild)

`/proc/self/status`'s `TracerPid` still only prints a decoy line on
**stderr** and never changes the verification result. It is a nudge, not
a trap — this challenge's difficulty budget is spent on the transform.
`vm/tests/test_antidebug.sh` asserts this both ways, plus that the line
never leaks onto stdout and that the process still terminates cleanly on
SIGTERM.

---

## Exploitation / Solution Path

1. Parse the container per `format.md`; read `cursedvm`'s loader to
   recover the keystream and unveil the code section.
2. Recover the opcode table from the interpreter's dispatch switch
   (stripped, `-O2`, no `.eh_frame`).
3. Disassemble. The listing is straight-line; fold it into a list of
   state updates.
4. Read `expected[]` off the trailing `LDM i; PUSH8 e; CEQ; JZ` groups,
   then replay the updates in reverse. Each update writes one cell and
   reads at most one other, so at the moment an update is undone, every
   cell it read still holds exactly the value the forward pass saw.

`solve_reference.py` implements exactly this — no import of
`generate.py`, no server secret, no assumed round structure:

```
python solve_reference.py program.jujutsu
```

---

## Verification performed (2026-08-30)

Built through the real `package.py` with the fixed peer-testing flag:

| Check | Result |
|---|---|
| zip contents | `cursedvm`, `program.jujutsu`, `format.md`, `README.txt` (no `isa.md`) |
| correct candidate | `Verification succeeded.`, exit 0 |
| decoy body | `Verification failed.`, exit 1 |
| correct + trailing junk | rejected (length check) |
| `strings \| grep L3m0n` | decoy only |
| `nm` | no symbols |
| raw program bytes | no recognisable opcode runs |
| `solve_reference.py` | recovers the candidate exactly |

Test suites: `Rev/Jujutsu_Domain_Expansion/tests` and
`vm/tests` (including the `-Wall -Wextra -Werror -std=c11` shell
integration and anti-debug scripts) — all pass.

---

## Flag

Per-participant via `shared/flag_hmac.generate_flag(secret,
participant_id, "jujutsu_domain_expansion")`; the flag body is the
candidate.

Fixed peer-testing flag: `L3m0n{0bada55edc0ffee5deadfa11ed1cef00}`

## Included Solver

- [solve_reference.py](solve_reference.py)
