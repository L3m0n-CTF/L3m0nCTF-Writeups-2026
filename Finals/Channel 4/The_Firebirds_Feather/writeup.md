# Write-up — The Firebird's Feather (Act V)

## 1. The decoy paths and their Seal-failing fakes
Players receive `pero.png` (an 8-bit indexed 768x512 PNG) and `pero_notes.txt`. Every common "quick stego" tool reports a convincing fake that fails the Thrice-Nine Seal (`sum(hex digits) % 27 == 0`):

1. **Notes decoy (`pero_notes.txt`)**: presents `L3m0n{3c94b649f93a9f9978fb9225f5bed505}` as "what the last keeper found" (sum = 264, `264 % 27 = 21 != 0`).
2. **PNG `tEXt` metadata (`exiftool` / `pngcheck`)**: `Comment` chunk contains `the forest is a lie; the feather sings -- TDNtMG57MmQzNzNiYmI1YzBiMmMzYWIxZmEwOTk3MWQyMzM0NX0=`, which base64-decodes to `L3m0n{2d373bbb5c0b2c3ab1fa409971d23345}` (sum = 213, `213 % 27 = 24 != 0`).
3. **Appended ZIP archive (`binwalk` / `foremost`)**: valid ZIP appended immediately after PNG `IEND` containing `readme.txt` with `L3m0n{8ff96a890c8f047e58afe287735213b7}` (sum = 248, `248 % 27 = 5 != 0`).
4. **Index-plane LSB stego**: palette entries `0..79` are 40 near-identical sky pairs (`2k`, `2k+1`). Bit 0 of the first `N = 8 * len(msg)` decompressed pixel indices encodes `THE FEATHER LIES. L3m0n{2fd44f1ea7157d6de7b7826ec2132050} -- YAGA` (sum = 224, `224 % 27 = 8 != 0`).

Exact LSB extraction snippet (for verifying the trap):
```python
def extract_lsb_bytes(pixels: bytes, n_bytes: int) -> bytes:
    out = bytearray()
    for i in range(n_bytes):
        val = 0
        for b in range(8):
            val = (val << 1) | (pixels[i * 8 + b] & 1)
        out.append(val)
    return bytes(out)
```

5. **Palette dump in raw index order**: reading the 32 marked entries in palette index order (`80..111`) and applying `(R & 0x0F) ^ 0x5` gives `L3m0n{307783ffc1895f5945e8071a325dd27f}` (sum = 231, `231 % 27 = 15 != 0`). Applying the rank rule with the palette index as the rank instead of the G-sort rank gives `L3m0n{3154c698482292b644cb427dbbf61f90}` (sum = 217, `217 % 27 = 1 != 0`). Both fail the Seal: the rank is the G-sort rank, not the palette index.

## 2. How the notes encode the three rules
`pero_notes.txt` tells the solver:
- *"Thirty-two greens wear a mark of seven in their blue."* -> filter `PLTE` for `(B & 0x0F) == 0x7` (yields 32 entries at indices `80..111`).
- *"Line them up from the palest to the deepest."* -> sort ascending by the green channel `G` (tie-break rule: `(G, B, R, palette_index)`, though all 32 `G` values are distinct).
- *"The low ember of each red, turned by five and then by its rank (the palest is rank zero), is one tooth."* -> extract nibble `(R & 0x0F) ^ 0x5 ^ (rank & 0x0F)` from each G-sorted entry.

## 3. Recovering the real flag and checking the Seal
Joining the 32 hex nibbles in ascending `G` order gives `35fc1899a52cdd1772b240c07adee57a`.
Nibble sum: `243`, and `243 % 27 == 0` (`SEAL OK`).

Final flag: `L3m0n{35fc1899a52cdd1772b240c07adee57a}`

## Solver

- [solve.py](solve.py)
