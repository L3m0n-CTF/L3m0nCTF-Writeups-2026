# THE UNSEEN LAYER

**Category:** Forensics

## Provenance note

The Qualifiers Channel 3 board lists `THE UNSEEN LAYER`, with no matching file named `THE UNSEEN LAYER` found in the local challenge packages.

## Inferred match: `lsb_chall` (*Hidden in Plain Sight*)

By cross-referencing the Channel 3 Forensics schedule in `plan.txt` (`lemonleak`, `lsb_chall(mohneesh)`, `AbyssalVau`, `opmirage`), every other Channel 3 Forensics challenge already maps directly to an entry (`The Lemon Grove Leak`, `Abyssal Vault`, `Operation Mirage`), leaving **`Mohneesh/stegno/lsb_chall`** (*HIDDEN IN PLAIN SIGHT*) as the inferred source challenge for `THE UNSEEN LAYER` (not directly verified against a Quals CTFd database export).

### Walkthrough (from `Mohneesh/stegno/lsb_chall/solution/writeup.txt`)

1. The handout `output_stego.png` is a `667x667` 8-bit RGBA PNG (`file output_stego.png`). `strings`, `exiftool`, and RGB channels carry nothing unusual.
2. Inspecting unique alpha channel values shows `A in {253, 254, 255}` instead of uniform opaque `255`:
   - `60` pixels with alpha `253` (`LSB = 1`)
   - `68` pixels with alpha `254` (`LSB = 0`)
   - `128` marked pixels total (= 128 bits = 32 hex characters).
3. Reading `alpha & 1` across the pixels where `alpha != 255` in row-major order yields 128 bits (`8a846531e10148cb34538ef467e7ea78`):

```python
from PIL import Image
import numpy as np

a = np.array(Image.open("output_stego.png").convert("RGBA"))
alpha = a[..., 3]
marked = np.argwhere(alpha != 255)
bits = "".join(str(int(alpha[y, x]) & 1) for y, x in marked)
hexval = format(int(bits, 2), "032x")
print(f"L3m0n{{{hexval}}}")
```

### Flag (`lsb_chall`, inferred match)

```text
L3m0n{8a846531e10148cb34538ef467e7ea78}
```
