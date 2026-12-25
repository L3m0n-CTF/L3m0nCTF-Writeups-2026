# Write-up: Opening Memory

## Overview
`Opening_Memory.gif` is a multi-stage forensics and steganography challenge combining:
1. **Trailing Archive Appended After EOF:** A ZIP archive concatenated directly after the GIF `0x3B` trailer byte.
2. **PNG Red-Channel LSB Steganography:** A null-terminated ASCII string hidden in the Least Significant Bit of the Red channel (`R`) in row-major order.
3. **Caesar Cipher (`+3`):** A shift cipher hinted by the extracted image (*Lunar Vow: Crimson Love* equipped with the Caesar stigmata set).
4. **GIF89a Comment Metadata + RC4 Encryption:** An RC4-encrypted Base64 payload stored in the GIF's comment extension (`0x21 0xFE`).

## Step-by-Step Solution

### 1. Extract the Appended ZIP Archive
Inspecting `Opening_Memory.gif` with `binwalk`, `strings`, or `unzip` / `tar` reveals a ZIP archive appended immediately after the GIF's `0x3B` EOF marker:
```bash
unzip Opening_Memory.gif
```
This extracts `Lunar_Vow_Crimson_Love.png`.

### 2. Extract the PNG Red-Channel LSB Payload
Reading the least significant bit of the Red channel (`b1,r,lsb,xy`) across the top row of `Lunar_Vow_Crimson_Love.png` up to the `0x00` null terminator yields:
```text
Vhfrqg_Iodph-Fkdvhu
```
Using `zsteg`:
```bash
zsteg -E "b1,r,lsb,xy" Lunar_Vow_Crimson_Love.png | strings -n 10
```

### 3. Reverse the Caesar Cipher
The extracted image depicts Theresa Apocalypse (*Lunar Vow: Crimson Love*) wearing the **Caesar** stigmata set. Reversing a `+3` Caesar shift (`ROT-23`) on `Vhfrqg_Iodph-Fkdvhu` gives the passphrase:
```text
Second_Flame-Chaser
```

### 4. Decrypt the Flag from GIF Comment Metadata
Reading the GIF89a Comment Extension (`0x21 0xFE`) from `Opening_Memory.gif` (e.g., via `exiftool -Comment Opening_Memory.gif` or `strings`) reveals:
```text
Algorithm: RC4 (Base64) | Data: PyX2+7GN5wr45Bk2EX4GQjCaQHqYyIshOOUSHQh9Cw==
```
Base64-decoding `PyX2+7GN5wr45Bk2EX4GQjCaQHqYyIshOOUSHQh9Cw==` and decrypting with RC4 using the key `Second_Flame-Chaser` yields the flag:
```text
L3m0n{3lysi4_My_TruE_H3rrsch3r}
```

## Solver Script
Run `python step3_solve_verify.py` in the same directory as `Opening_Memory.gif` to automate all four stages.

[Published author writeup](https://github.com/shah2006suhail/L3m0nCTF2026_Fuer-Elysia_Writeups/blob/main/Opening%20Memory.md)
