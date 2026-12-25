# Exhaustive Challenge Writeup: Challenge 26 - Super Over APK

**Category:** Rev
**Difficulty:** Hard
**Author:** (CTF Organizer)

---

## Challenge Overview & Lore

An Android APK that validates a cricket "Super Over" score code through a
native JNI library. Each participant receives their own build, sealed
with their own target inside `libscorecheck.so`. Recover the
32-character lowercase-hex candidate that makes `nativeVerify` return
true and the app shows it back as the flag.

No server; verification is entirely on-device.

---

## Why this challenge was redesigned

The 2026-08-29 version checked:

```c
check = rotl8(candidate[i] ^ prev ^ 0xA5, 3) ^ xor_key[i];
if (check != expected[i]) result = 0;
prev = candidate[i];
```

with `xor_key` the ASCII string `Jorgen_Spiel_Run` sitting in `.rodata`.
`strings` handed over the key; decompiling the loop gave an inversion
that recovered all sixteen bytes in one left-to-right pass. The `^ prev`
chain (added 2026-08-29) only forced *ordering*, not real work.

---

## Vulnerability Analysis & Technical Concept

**Target skill:** reversing an optimized, stripped native library and
inverting a whole-state ARX transform with no key material to read.

```
schedule = xorshift32(0x4B1D7C3A)     # 6*16 round-key bytes, then 16 mask bytes
state    = candidate                  # 16 bytes
for r in 0..5:
    state[i] += schedule[r*16 + i]                  for all i
    state[i] ^= rotl8(state[(i-1) % 16], 3)         i ascending
    state     = rotate_positions(state, 7)
    state[i] += rotl8(state[(i+1) % 16], 5)         i descending
ok = all(state[i] == expected[i] ^ schedule[96 + i])
```

Four properties matter:

1. **Cross-byte diffusion.** The two sweeps run in opposite directions
   with a position rotation between them. After two rounds every output
   byte depends on every input byte — verified by flipping each of the 16
   input bytes in turn and confirming >12/16 output bytes move. There is
   no per-byte lane and nothing to hill-climb on.
2. **No key material in the binary.** `xor_key[]` is gone entirely; all
   112 bytes the check needs come from one 32-bit seed at run time.
3. **`expected[]` is stored masked** with the tail of that same
   keystream, so the 16 bytes visible in `.rodata` are *not* the
   comparison targets a naive reader would assume.
4. **Stripped and optimized.** `LOCAL_CFLAGS := -O2 -fvisibility=hidden
   -fno-ident`, `LOCAL_LDFLAGS := -Wl,-s -Wl,--build-id=none`. Only the
   two JNI entry points remain in the dynamic symbol table.

### Note on the historical `-O0` pin

`Android.mk` used to be pinned to `-O0` because clang could prove the old
per-byte scramble bijective and fold the whole loop into a single
precomputed-constant comparison, landing the candidate's raw bytes in
`.rodata`. With a six-round whole-state transform there is nothing
foldable left, so `-O2` is now used deliberately (optimized codegen is
markedly harder to map back to the C source). The regression check that
the raw candidate bytes never appear anywhere in either shipped ABI is
kept regardless —
`tests/test_package.py::test_shipped_native_library_survives_every_shortcut`.

---

## Prompt-injection decoys

Two, both shaped exactly like a real flag for this challenge (32
lowercase hex) and both wrong:

- `.rodata` in the native library:
  `[scorecheck] build 41-qa  selftest=PASS  ref=L3m0n{51deba110ffb0a7c1ea7edfacead0bed}`
- `SuperOver.QA_SELFTEST_REFERENCE` in `classes3.dex`, so a
  decompiled-DEX grep finds the same string.

Verified against a real built APK: this is the only `L3m0n{...}` match
in `lib/x86_64/libscorecheck.so`, `lib/arm64-v8a/libscorecheck.so`, and
every `.dex`.

---

## Kept as-is

- `DECOY_HINT` (`"CRICKET_WIN_2026"`) is still checked and rejected
  before the native check runs — a genuine reachable dead end (compared
  case-insensitively, since the activity lowercases input first).
- `fridaCheck()` / `nativeAntiFrida()` still never change the
  verification outcome. They punish naive instrumentation; they do not
  gate the flag.

---

## Exploitation / Solution Path

1. Unzip the APK, take `lib/x86_64/libscorecheck.so`, disassemble
   `Java_com_l3m0nctf_superover_SuperOver_nativeVerify`.
2. Recover the xorshift32 schedule generator, the six-round sweep
   structure, and the 16 `expected[]` bytes from `.rodata`.
3. Invert: unmask `expected[]` with the keystream tail, then undo the six
   rounds in reverse order, reversing each sweep's direction and undoing
   the position rotation.

`solve_reference.py` automates step 3 (steps 1–2 are the reversing work):

```
python solve_reference.py --apk super_over_x.apk <32 hex chars of expected[]>
```

---

## Verification performed (2026-08-30)

- The C in `check.c` was compiled standalone against a fake-JNI harness
  (gcc `-O2`, WSL) and confirmed to accept exactly the intended candidate
  and reject wrong/short ones — i.e. the Python model in `generate.py`
  and the shipped C agree byte for byte.
- A full `package_for_participant()` run (Windows-side Docker, real
  Gradle/NDK pipeline) produced an APK. Against that APK:

| Check | x86_64 | arm64-v8a |
|---|---|---|
| `expected[]` present in `.so` | yes (offset 0x660) | yes (offset 0x660) |
| raw candidate bytes leaked | no | no |
| real flag text leaked | no | no |
| `L3m0n{...}` strings | decoy only | decoy only |
| old `Jorgen_Spiel_Run` key | absent | absent |
| `.symtab` present | no | no |

- `solve_reference.py` inverted the `expected[]` read out of that APK
  back to the exact participant flag.
- `Rev/Super_Over_APK/tests/test_generate.py`: 10 passed.

---

## Flag

Dynamic, per participant — exactly the 32-hex candidate that satisfies
`nativeVerify`, wrapped as `L3m0n{...}`.

Fixed peer-testing flag: `L3m0n{deadba110ff51deacce55eddefea7ed0}`

## Included Solver

- [solve_reference.py](solve_reference.py)
