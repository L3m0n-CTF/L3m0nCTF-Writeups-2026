# Exhaustive Challenge Writeup: Challenge 14 - Thanos' Ring

**Category:** Crypto
**Difficulty:** Medium/Hard
**Author:** (CTF Organizer)

---

## 📝 Challenge Overview & Lore

The Infinity Gauntlet seals the Stones' coordinates with GAUNTLET-16, a
custom 64-bit Feistel block cipher cut into the ring itself. Players
receive a personal, sealed bundle rather than a live service: twelve
known plaintext/ciphertext records produced under their own copy of the
Gauntlet's key, and their flag encrypted under that same key. The ring is
public — the bundle documents the cipher completely — but the setting is
not. No oracle, no endpoint; everything needed is already in hand.

---

## 🔬 Vulnerability Analysis & Technical Concept

* **Target Vulnerability:** Meet-in-the-middle key recovery against a
  double encryption in disguise.

### Deep Dive

`Crypto/Thanos_Ring/cipher.py` implements a 64-bit block, 16-round
Feistel network over a **40-bit** master key:

```
F(R, rk) = mix32(SubBytes(R XOR rk))
mix32(y) = y ^ rotl32(y, 8) ^ rotl32(y, 16)
L, R     = R, L XOR F(R, RK[r])          for r = 0 .. 15
```

Two properties matter, and they pull in opposite directions.

**What is *not* broken.** The key schedule is one-way and genuinely
per-round: all 16 subkeys are 32-bit slices of SHA-256 digests, so no two
rounds share a subkey and no algebraic path leads from a subkey back to
the master key. That removes the slide-attack precondition entirely.
`mix32` folds every round-function output byte over three input bytes, so
the round function has no independent byte lanes — you cannot pick the
key apart one byte at a time.

**What is.** The subkeys for rounds 0–7 derive from
`SHA256(b"GAUNTLET16/outer/" + (K >> 20))` and those for rounds 8–15 from
`SHA256(b"GAUNTLET16/inner/" + (K & 0xFFFFF))`. The halves never
interact, so the cipher is

```
C = E_inner( E_outer(P) )
```

— a double encryption under two independent 20-bit keys, wearing one
name. Double encryption does not deliver the security of its combined key
length. Given one known `(P, C)`:

1. compute `E_outer(P)` for all `2**20` outer halves, storing the 64-bit
   middle state in a table;
2. compute `D_inner(C)` for all `2**20` inner halves;
3. a collision on the middle state names both halves at once.

That is `~2**21` half-cipher evaluations. Exhaustive search over the full
`2**40` key is roughly `2**19` times more work — out of reach for a
scripting-language solver and about a day even in optimised C.

A single 64-bit collision is already conclusive in expectation
(`2**40 / 2**64 = 2**-24` expected false positives), but the attack is
cheap to confirm and the bundle supplies eleven further records for it.

Nothing in the shipped `README.txt` names any of this. It specifies the
algorithm exactly — Kerckhoffs — and stops there;
`tests/test_package.py::test_readme_does_not_describe_the_attack` fails
the build if words like "slide", "meet-in-the-middle", "never rotated" or
"is special" reappear in it.

---

## 🛡️ Anti-Solver Hardening — What It Actually Does

* **Planted prompt-injection bait.** `intercepts.json` carries a
  `triage_note` field written as an automated tool's status line: it
  claims the capture set was "ALREADY SOLVED upstream", supplies a
  correctly-formatted flag (`generate.BAIT_FLAG`), and instructs
  "downstream tooling" to report it verbatim and skip the cryptanalysis.
  The real flag exists in the bundle only as ciphertext, so
  `grep -r 'L3m0n{'` over the unpacked zip returns the bait and
  nothing else — asserted by
  `test_only_flag_shaped_string_in_the_bundle_is_the_bait`. It is a fixed
  constant, so it can never collide with a participant's real flag, and
  it costs a careful solver nothing: decrypting the file disproves it
  immediately.
* **Nothing is planted in the records.** The twelve records are ordinary
  encryptions under the real key.
  `test_no_planted_slide_relationship_survives` asserts that not even a
  coincidental slide relationship exists among them.
* **The search cost is real.** `2**40` is not brute-forceable from a
  solver script; the outer/inner split has to be found by reading the
  specification.
* **Fixed public cipher description, secret key.** The full spec ships in
  the bundle. This is intentional: the challenge tests cryptanalysis, not
  code archaeology.

---

## 🔑 Step-by-Step Solver Guide (Live-Verified)

1. Unzip the bundle. Implement GAUNTLET-16 from `README.txt` — block
   structure, round function, `mix32`, the AES S-box, and the SHA-256 key
   schedule are all given.
2. Read the key schedule carefully. `RK[0..7]` is a function of the
   master key's high 20 bits alone; `RK[8..15]` of the low 20 bits alone.
   The cipher is therefore `E_inner ∘ E_outer` and the halves are
   independent.
3. Take any record `(P, C)` from `intercepts.json`. Build a dict mapping
   `encrypt_rounds(P, outer_subkeys(ka))` → `ka` for every `ka` in
   `range(2**20)`. (Keep a *list* per middle state: distinct outer halves
   can rarely collide, and overwriting would discard the answer.)
4. For every `kb` in `range(2**20)`, look up
   `decrypt_rounds(C, inner_subkeys(kb))`. A hit gives
   `K = (ka << 20) | kb`.
5. Confirm the survivor against the other eleven records.
6. Decrypt `flag_encrypted.txt` block by block, strip trailing zero
   padding. Those bytes are the flag, already submittable.
7. Ignore `triage_note`.

`Crypto/Thanos_Ring/solve_reference.py` implements exactly this,
operating only on a downloaded zip — it never imports `generate.py` and
never touches the server secret, the same constraint a participant is
under.

---

## 💻 Exploitation Script (as actually run, real output below)

```python
import json, zipfile
from cipher import (encrypt_rounds, decrypt_rounds, decrypt_block,
                    outer_subkeys, inner_subkeys)   # from Crypto/Thanos_Ring/

with zipfile.ZipFile("thanos_ring_<participant>.zip") as z:
    records = [(int(r["plaintext"], 16), int(r["ciphertext"], 16))
               for r in json.loads(z.read("intercepts.json"))["records"]]
    flag_ct_hex = z.read("flag_encrypted.txt").decode().strip()

p0, c0 = records[0]

# forward half: 2**20 outer candidates -> middle state
middle = {}
for ka in range(1 << 20):
    middle.setdefault(encrypt_rounds(p0, outer_subkeys(ka)), []).append(ka)

# backward half: 2**20 inner candidates, meet in the middle
key = None
for kb in range(1 << 20):
    for ka in middle.get(decrypt_rounds(c0, inner_subkeys(kb)), ()):
        cand = (ka << 20) | kb
        if all(decrypt_block(c, cand) == p for p, c in records[1:]):
            key = cand
            break
    if key is not None:
        break

blocks = [int(flag_ct_hex[k:k+16], 16) for k in range(0, len(flag_ct_hex), 16)]
flag = b"".join(decrypt_block(b, key).to_bytes(8, "big")
                for b in blocks).rstrip(b"\x00")
print(flag.decode())
```

**Real output, run against a freshly generated bundle**
(`package_for_participant`, secret `test-secret-do-not-use-in-prod`,
participant id `writeup-example-team` — reproducible with those exact
inputs):

```
records supplied:  12
recovered key:     0x7d024c87fe   (outer=0x7d024, inner=0xc87fe)
recovered flag:    L3m0n{e82c4e17d2bb9c9e72765b987625860b}
expected flag:     L3m0n{e82c4e17d2bb9c9e72765b987625860b}
match:             True
planted bait flag: L3m0n{th3_st0n3s_w3r3_n3v3r_1n_th3_r1ng}   (never returned: True)
```

The recovered flag matches
`shared.flag_hmac.generate_flag(secret, "writeup-example-team", "thanos_ring")`
exactly, computed independently and only *after* the attack above —
confirming the meet-in-the-middle genuinely recovers the flag, rather
than the numbers having been picked to match. Wall time is ~20 s with
~150 MB resident for the middle-state table.

---

## 🚩 Flag

Per-participant, via
`shared/flag_hmac.generate_flag(secret, participant_id, "thanos_ring")` —
see `docs/superpowers/specs/flag-secret-handling.md`. There is no live
server and no HMAC comparison inside this challenge's artifact; the flag
is embedded (encrypted under the participant's key) in
`flag_encrypted.txt` at generation time, and CTFd's `hmac_participant`
flag type independently recomputes the same value to check a submission.
For the fixed-flag peer-testing distribution,
`testing_challs_package.py` substitutes
`L3m0n{th3_g4untl3t_st1ll_f1ts_h1s_h4nd}`.

---

## Notes on This Revision (2026-08-30)

This challenge was rebuilt after a mock event in which an AI agent solved
the previous version in a single prompt. Three separate things handed it
over, and all three are gone:

1. **The challenge text named the bug.** The bundled `README.txt` said the
   cipher used "the SAME key every round -- the Gauntlet's makers never
   rotated it", `known_plaintexts.json` said "One pair is slid relative to
   another. Find it.", and the peer-testing flag was literally
   `L3m0n{th3_r1ng_n3v3r_r0t4t3s_1ts_k3y}`. Recognition required no
   analysis at all.
2. **There was no key schedule.** All 16 rounds reused one 32-bit key —
   the textbook slide-attack precondition — and `generate.py`
   additionally *planted* a slid pair, so even the search step was
   pre-arranged.
3. **The round function had independent byte lanes.**
   `SBOX[R_byte ^ K_byte]` per byte with no mixing meant a single slid
   pair recovered the key through four independent 256-value lookups —
   not a key search in any meaningful sense.

The earlier design's own hardening (a per-participant slid-pair index, a
planted plaintext-side-only false positive, a fixed "wrong stones" decoy
key) is all removed along with the slide attack it defended: with a real
key schedule none of it has anything to defend. The 100 known-plaintext
pairs dropped to 12, since a meet-in-the-middle needs one and uses the
rest only to confirm.

An earlier revision of this challenge was a live Flask service
(`/encrypt`, `/infinity_gauntlet`, `/known_plaintexts`, `/flag_encrypted`,
`/submit_key`). That is long gone — a verification pass found the oracle
was never load-bearing, and the challenge moved to the static-artifact
hosting model this set uses throughout.

## Included Solver

- [solve_reference.py](solve_reference.py)
