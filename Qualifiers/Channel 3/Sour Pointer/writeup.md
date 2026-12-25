# Sour Pointer

**Difficulty:** Easy
**Category:** pwn

## Description

A lemonade stand inventory system lets you check stock levels by index.
Simple enough -- what could go wrong with a number?

```
nc <HOST> <PORT>
```

## Files given to players (`dist/`)

- `vuln` - the challenge binary
- `vuln.c` - source (given since this is an Easy challenge; remove
  from `dist/` if you'd rather players work from the binary alone)

**The shipped source is deliberately obfuscated** (see "Obfuscation"
below) - variable/struct/function names are stripped of any meaning
and every comment that used to spell out the bug is gone. The
vulnerability itself is unchanged; a player has to actually trace the
control flow and reason about struct layout instead of reading a
comment that says "BUG: ...".

## Organizer files (`organizer/`)

- `vuln.c`, `Makefile` - build the challenge (this is the same,
  obfuscated source that ships to players in `dist/` - there is only
  one version of this file)
- `vuln`, `vuln_test` - prebuilt release binary and an
  ASan+UBSan debug build used for local verification (see below)
- `flag.txt` - configured real flag
- `Dockerfile`, `docker-compose.yml` - socat-wrapped deployment on port 5000
- `solve.py` - reference solve script (pwntools) - comments in this
  file explain the bug in plain English since it's organizer-only
  tooling, never shown to players

## Vulnerability

The real (unobfuscated) shape of the bug, for organizer reference:

```c
struct Inventory {
    int is_admin;
    int stock[10];
};
struct Inventory inv;
```

`stock[-1]` aliases `is_admin` because C guarantees struct members are
laid out contiguously in declaration order. The "Set stock level" menu
option checks `idx >= SIZE` but never checks `idx < 0`, so:

```
2          # Set stock level
-1         # Index (negative, unchecked!)
1          # New value -> writes into is_admin
3          # Admin panel -> now unlocked, prints the flag
```

## Obfuscation (what changed in the shipped source)

The struct became `struct blob_t { int a; int b[N]; };` with a bare
`struct blob_t g;` global - no name hints that `a` is an admin flag or
that `b` is the array a player will index into. Every function got a
similarly bland name (`setup`, `reveal`, `banner`, `rd`, `chk`), and
the bounds check itself:
```c
static int chk(long v) { return v < N; }
```
gives no hint via its name that it's incomplete (only checks the
upper bound). The `if/else if` chain in `main()` became a `switch`
with a `goto done;` exit path, which changes the shape of the control
flow enough that a skim-read doesn't map as cleanly onto "menu option
1/2/3/4" as the original did. Every comment that named the bug
directly (`/* BUG: only an upper bound is checked... */`, the paragraph
explaining `stock[-1] == is_admin`) is gone entirely - a player has to
independently know that C struct members are laid out in declaration
order and connect that to the missing lower-bound check themselves.

**None of this changes the actual behavior, protections, or exploit** -
it is source-readability obfuscation only, aimed at a player skimming
`dist/vuln.c` for a quick answer rather than actually reasoning about
the code. `solve.py`'s exploit payload (`2`, `-1`, `1`, `3`) is
unchanged.

## Verification performed

- Compiled cleanly with `gcc -no-pie -fno-stack-protector -Wall` (no
  warnings) - confirmed against the actual obfuscated source, not just
  the original.
- Built the real Docker image (`docker compose up --build`) and
  confirmed baseline: admin panel denies access before the exploit.
- Ran `solve.py` against the binary served over a real TCP socket via
  the actual deployed container (`socat TCP-LISTEN:...,fork
  EXEC:./vuln,pty,...`, the same invocation the Dockerfile uses) -
  flag recovered.
- Confirmed normal (in-bounds) read and write still work correctly
  (read an index, write a value, read it back, get the same value) and
  that an upper-bound-violating index (`10`) is still correctly
  rejected with "Out of range." - the obfuscation didn't change
  legitimate behavior.
- Rebuilt `vuln_test` (an ASan+UBSan instrumented debug build) from the
  obfuscated source and ran the exploit sequence through it: UBSan
  correctly flags the negative index as undefined behavior at the
  language level (`index -1 out of bounds for type 'int [10]'`) but the
  program continues and the exploit still succeeds end-to-end exactly
  as before - this is expected and matches the pre-obfuscation
  behavior; it's inherent to the technique, not a regression.
- `dist/vuln` was copied byte-for-byte from the actual built container
  image (not recompiled separately), so what players receive is
  exactly what's deployed.

## Before deploying

1. Confirm `organizer/flag.txt` contains the intended real flag.
2. `docker compose up --build` and smoke-test with `nc` + `solve.py`.
3. If you ever edit `organizer/vuln.c` again, re-copy it to
   `dist/vuln.c` and re-extract `dist/vuln` from the built container
   (`docker cp <container>:/home/ctf/vuln dist/vuln`) so the two stay
   in sync, and re-check that no comment or identifier accidentally
   reintroduces a hint like "admin" next to the array, or the word
   "bug"/"vuln" describing what's wrong.

## Included Solver

- [solve.py](solve.py)
