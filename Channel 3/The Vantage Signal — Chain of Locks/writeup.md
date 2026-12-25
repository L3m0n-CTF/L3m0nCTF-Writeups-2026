# 🚩 Solution Walkthrough

All seven locks operate over the 36-symbol alphabet `abcdefghijklmnopqrstuvwxyz0123456789`.

| Lock | Cipher | Key source | Ciphertext | Plaintext (= next key) |
|---|---|---|---|---|
| 1 | Polybius square (6×6, given in the challenge) | none — fixed structure | `13 33 31 15 42` | `comet` |
| 2 | Vigenère (mod 36) | Lock 1's output | `R8XWTT` | `pulsar` |
| 3 | Uniform shift (mod 36) | shift = `len(Lock 2 output)` = 6 | `TKH0RG` | `nebula` |
| 4 | Repeating-key XOR (hex bytes) | Lock 3's output, as raw ASCII | `1f1003060d13` | `quasar` |
| 5 | Columnar transposition | keyword = Lock 4's output | `TOMREE` | `meteor` |
| 6 | Affine cipher mod 36 (`a·x+b`) | `a = (Lock 3's shift) − 1 = 5`; `b = sum of alphabet-positions of Lock 5's output mod 36 = 34` | `QC120R8LCVK` | `singularity` |
| 7 | Vigenère (mod 36) | Lock 6's output | `O9LGMH3SNU0I8QHRKAMDPZMHKILP5KAX` | `618a263bfbc00db79a556b497c1e532e` |

Wrap Lock 7's output in the flag format:

**`L3m0n{618a263bfbc00db79a556b497c1e532e}`**

**Note on this revision:** Lock 7's plaintext no longer contains underscores (the new flag body is a plain 32-character hex string), so the "underscores pass through untouched" rule from the earlier version of this lock no longer applies — Lock 7 is now a straightforward Vigenère pass over the full ciphertext with no exceptions. Locks 1 through 6, and every key derivation between them, are unchanged from the previous version.

---

## 🐍 Automated Python Solution

```bash
python3 solve_v2_chain.py
```

Output:
```text
Lock 1 (Polybius, no key)          -> comet
Lock 2 (Vigenere, key='comet')      -> pulsar
Lock 3 (shift=6, from len(key2)) -> nebula
Lock 4 (XOR, key='nebula')            -> quasar
Lock 5 (columnar, keyword='quasar')   -> meteor
Lock 6 (affine a=5, b=34)          -> singularity
Lock 7 (Vigenere, key='singularity') -> 618a263bfbc00db79a556b497c1e532e

FLAG: L3m0n{618a263bfbc00db79a556b497c1e532e}
```
