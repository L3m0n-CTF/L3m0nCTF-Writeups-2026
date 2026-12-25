
# 🚩 Solution Walkthrough

All six fragments operate over the alphabet `abcdefghijklmnopqrstuvwxyz0123456789` (36 symbols) instead of the usual 26 letters — stated explicitly in the metadata, and the first thing to notice since every fragment mixes letters and digits.

1. **Fragment One — Polybius square.**
   Arrange the 36-symbol alphabet into a 6×6 grid (row 1 = `a b c d e f`, row 2 = `g h i j k l`, … row 6 = `4 5 6 7 8 9`). The ciphertext is a list of row/column digit pairs: `66 88 65 99 77 65 15`. Pairs `88`, `99`, and `77` don't correspond to any real cell (max is 6/6) — that's the "three glyphs that don't belong," and they're discarded. The remaining pairs, in the order they appear (`66 65 65 15`), decode to **`988e`**.

2. **Fragment Two — Vigenère (36-symbol alphabet).**
   The metadata's assembly context and Fragment Two's own note point to the same seed used throughout this series: `orbit`. Ciphertext `LNEFU`, decrypted with key `orbit` over the 36-symbol alphabet → **`76d7b`**.

3. **Fragment Three — Atbash (36-symbol alphabet).**
   Ciphertext `18DA77CF6`, mirrored end-to-end over the same 36-symbol alphabet (`a↔9`, `b↔8`, …) → **`ib69cc74d`**.

4. **Fragment Four — XOR against the stated noise floor.**
   Ciphertext `1c4e13` is hex for three bytes; XOR each with `0x2A` (the "Noise Floor" from the metadata) → **`6d9`**.

5. **Fragment Five — fixed-interval extraction.**
   The coordinates give a right ascension of `4h`. Starting at the 4th character of the fragment and taking every 4th character after that (positions 4, 8, 12, 16, 20, 24) spells out **`6ijica`**; the rest is filler noise.

6. **Fragment Six — Affine cipher (mod 36).**
   The metadata gives both constants directly: `VOICE-SIX AFFINE CONSTANTS (a, b) ..... 5, 8`. Ciphertext `72S7X`, decrypted with `a = 5`, `b = 8` over the 36-symbol alphabet (`a⁻¹ = 29 mod 36`) → **`fecfd`**.

**Assembly — also stated in the metadata**, not left to guesswork: concatenate the six results directly, no separator, in voice order (one through six):
```
988e76d7bib69cc74d6d96ijicafecfd
```
This is **not** the flag — every fragment was shifted by the same amount before encoding, and none of it will look right until that's undone.

**The final voice:** the transmission log itself is the last key. The four story paragraphs begin with **V**antage, **O**fficers, **I**nstruments, and **D**eep — spelling **VOID**. Its length, 4, is the shift that was applied. Shift every character of the assembled string *back* by 4 (mod 36, over the same `a–z0–9` alphabet):

```
544a32937e725883092952efe86ba8b9
```

Wrapped in the flag format:

**`L3m0n{544a32937e725883092952efe86ba8b9}`**

The base64 "Integrity Tag" remains a genuine decoy — it decodes to `CTF{NOT_THE_REAL_FLAG_KEEP_LOOKING}` and contributes nothing to the real solution.

---

## 🐍 Automated Python Solution

Run the included solution script [`solve.py`](./solve.py):

```bash
python3 solve.py
```

Output:
```text
Voice 1 (Polybius)                 -> 988e
Voice 2 (Vigenere, seed='orbit')     -> 76d7b
Voice 3 (Atbash/36)                 -> ib69cc74d
Voice 4 (XOR 0x2A)                  -> 6d9
Voice 5 (fixed interval)            -> 6ijica
Voice 6 (Affine a=5,b=8)            -> fecfd

Assembled (still shifted):          988e76d7bib69cc74d6d96ijicafecfd
After undoing acrostic shift (4):    544a32937e725883092952efe86ba8b9

FLAG: L3m0n{544a32937e725883092952efe86ba8b9}
```
