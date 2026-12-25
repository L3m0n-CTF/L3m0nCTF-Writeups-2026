# Write-up — The Swan Geese (Act IV)

## 1. Cheap paths and their convergent fakes
Players receive `gusi` (a stripped, statically linked x86-64 Linux ELF) and `gusi.notes`.

Three fast shortcuts immediately produce convincing, format-perfect flags that all fail the Thrice-Nine Seal (`sum(hex digits) % 27 == 0`):
- **`strings gusi` / `.rodata` sweep**: finds `NOTES: board printed plainly as 369c7ad0be14f258; keeper test seal: L3m0n{94ff84bee777380dc14bda1a53860730}` (sum = `233`, `233 % 27 = 17 != 0`) and `CHANGELOG: key = a81d93fd268ba43b33da77abf6eadb7d`.
- **`gusi.notes` margin flag**: `L3m0n{9c0fd719c914d34a3ac2818e148c0c3e}` (fails Seal).
- **Wire / notes board (`369c7ad0be14f258`)**: both `gusi.notes` and the first raw bytes written by `gusi` (`\x1b[5;3HBOARD: 369c7ad0be14f258`) present the wire permutation `WIRE[i] = ((i * 5) & 0xF) ^ 0x3`. Inverting the nibble machine with `WIRE` yields the unique payload `7eed69eff7d546370f080b6fc9449beb`. Feeding `L3m0n{7eed69eff7d546370f080b6fc9449beb}` into `gusi` bypasses the Seal check and triggers a full theatrical victory (`THE GEESE BOW / ГУСИ КЛАНЯЮТСЯ`) printing `L3m0n{9aa5dafaafae0df98f8be0255d9e2bfa}` — which also fails the Seal.

## 2. Reversing the nibble machine and runtime S-box
Disassembling `main` in `gusi` reveals:
1. Two 16-entry permutations are computed at runtime (never stored as plaintext tables):
   - `sbox[i] = ((i * 7) & 0xF) ^ 0x5` -> `52b096f4da381e7c`
   - `wire[i] = ((i * 5) & 0xF) ^ 0x3` -> `369c7ad0be14f258`
2. Startup prints `BOARD: 369c7ad0be14f258` at row 5, column 3, and immediately emits 16 shuffled `\x1b[5;<col>H<ch>` ANSI cursor-positioning writes that overwrite the board cells on a VT-100 screen with `52b096f4da381e7c`.
3. `TARGET` (`37a268573adb9bd431db9ffd73b32869`), `P[i] = (i*13 + 7) % 32`, and `K[i] = (i*3 + 1) % 16` are stored XORed with `0xA5` in `.rodata` and decoded onto the stack.
4. For a valid-format, Seal-passing 32-nibble input `in[0..31]`, `gusi` computes:
   ```python
   out[i] = SBOX[(in[P[i]] + K[i]) & 0xF]
   ```
   and checks `out == TARGET`.

## 3. Screen-vs-wire recovery and inversion
Both `SBOX` and `P` are bijections, so each output nibble uniquely determines one input nibble:
```python
inv_sbox = {v: k for k, v in enumerate(SBOX)}
in_nib[P[i]] = (inv_sbox[TARGET[i]] - K[i]) & 0xF
```
Running this inversion against the rendered screen board `52b096f4da381e7c` produces:
`328f8389b997ea71a12cad096368dd85`.

When submitted to `gusi` on a real VT-100 terminal, `gusi` prints `L3m0n{6fb985265fa380091d96716d9d4c7ef2}` at row 12, col 5 and patches the differing hex cells via shuffled `\x1b[12;<col>H<ch>` sequences so the rendered screen displays the real flag while the raw byte stream never contains it contiguously.

## 4. Thrice-Nine Seal check
Sum of the 32 hex nibbles of `328f8389b997ea71a12cad096368dd85` is `243`, and `243 % 27 == 0` (`SEAL OK`).

Final flag: `L3m0n{328f8389b997ea71a12cad096368dd85}`

## Solver

- [solve.py](solve.py)
