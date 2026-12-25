from pathlib import Path
from PIL import Image

def get_range_and_bits(diff):
    diff = abs(diff)
    if diff <= 7: return 0, 7, 2
    if diff <= 15: return 8, 15, 3
    if diff <= 31: return 16, 31, 3
    if diff <= 63: return 32, 63, 4
    if diff <= 127: return 64, 127, 5
    return 128, 255, 6

img = Image.open(Path(__file__).with_name("challenge.png")).convert("L")
pixels = img.load()
W, H = img.size

bits = []
for y in range(H):
    for x in range(0, W - 1, 2):
        p1 = pixels[x, y]
        p2 = pixels[x+1, y]
        diff = abs(p1 - p2)
        l, u, n = get_range_and_bits(diff)
        val = diff - l
        for k in range(n - 1, -1, -1):
            bits.append((val >> k) & 1)
        if len(bits) > 800: break
    if len(bits) > 800: break

bytes_arr = []
for i in range(0, len(bits)-7, 8):
    b = 0
    for j in range(8):
        b = (b << 1) | bits[i+j]
    bytes_arr.append(b)

print(bytes(bytes_arr).split(b'\\x00')[0])
