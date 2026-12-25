# Challenge Writeup: Abyssal Vault

## Challenge Overview
**Category:** Steganography
**Difficulty:** Medium / Hard
**Flag:** `L3m0n{66f6bbb004911616569de0720c5f463b}`

Players are given:
- `challenge.png` — a grayscale image hiding the flag.
- `description.txt` — contains the hint "2, 3, 3, 4, 5, 6".

---

## The Technique: Pixel Value Differencing (PVD)

Pixel Value Differencing (PVD) hides data in the **difference between two adjacent pixel values**.
The core concept relies on human vision:
- **Small difference** (smooth area) → hides **fewer bits**.
- **Large difference** (sharp edge)  → hides **more bits**.

In standard PVD, the absolute difference `d` between two horizontally adjacent pixels is categorized into 6 ranges:
- Range 1: 0 to 7
- Range 2: 8 to 15
- Range 3: 16 to 31
- Range 4: 32 to 63
- Range 5: 64 to 127
- Range 6: 128 to 255

Normally, the number of bits embedded per range is calculated via n=log2​(width), which results in: `3, 3, 4, 5, 6, 7` bits respectively.

### The Twist
The hint explicitly provides the sequence **`2, 3, 3, 4, 5, 6`**.
This means the embedding script was modified to store exactly those bit capacities per range, completely breaking standard PVD extraction tools (which will attempt to extract `3,3,4,5,6,7`).

Because no extraction tool handles these custom bit capacities out-of-the-box, players are forced to write their own PVD extractor.

---

## The Solution Script

A player must write a script to iterate over horizontal pixel pairs in grayscale, calculate the difference, map it to the corresponding range, and extract the specified number of bits.

```python
from PIL import Image

def get_range_and_bits(diff):
    diff = abs(diff)
    if diff <= 7:   return 0, 7, 2     # Custom: 2 bits instead of 3
    if diff <= 15:  return 8, 15, 3
    if diff <= 31:  return 16, 31, 3   # Custom: 3 bits instead of 4
    if diff <= 63:  return 32, 63, 4   # Custom: 4 bits instead of 5
    if diff <= 127: return 64, 127, 5  # Custom: 5 bits instead of 6
    return 128, 255, 6                 # Custom: 6 bits instead of 7

img = Image.open('challenge.png').convert('L')
pixels = img.load()
W, H = img.size

bits = []
for y in range(H):
    for x in range(0, W - 1, 2):
        p1 = pixels[x, y]
        p2 = pixels[x+1, y]
        diff = abs(p1 - p2)
        
        l, u, n = get_range_and_bits(diff)
        
        # Recover embedded value
        val = diff - l
        
        # Extract bits
        for k in range(n - 1, -1, -1):
            bits.append((val >> k) & 1)
        
        if len(bits) > 800: break
    if len(bits) > 800: break

# Convert bit stream to bytes
bytes_arr = []
for i in range(0, len(bits)-7, 8):
    b = 0
    for j in range(8):
        b = (b << 1) | bits[i+j]
    bytes_arr.append(b)

flag = bytes(bytes_arr).split(b'\x00')[0]
print(flag.decode())
# Output: L3m0n{66f6bbb004911616569de0720c5f463b}
```

## Conclusion
This challenge tests fundamental understanding over tool dependence. A player who attempts to blindly throw `stegolsb`, `zsteg`, or generic PVD tools at the image will get garbage output. Only by understanding the underlying math of Pixel Value Differencing and applying the hint can they extract the flag.

## Solver

- [solve.py](solve.py)
