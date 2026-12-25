# Behind the Binary

**Category:** Reverse Engineering

## Challenge brief

During a digital investigation, our team recovered a mysterious executable from an abandoned workstation, along with an unusual binary data file.

According to the investigation records, the executable was designed to protect a confidential secret. It accepts an input but refuses to reveal what it is actually looking for.

Your mission is to investigate the recovered artifacts, uncover the hidden validation mechanism, and recover the secret flag.

## Recovered artifacts

Extracting the CTFd handout (`Dist.zip`) produces two files:

- `lemon_re.exe` — 64-bit Windows PE (Rust binary, 185,856 bytes)
- `data/challenge.dat` — 82-byte binary configuration/seed file

## Reverse engineering & binary layout

Inspecting `lemon_re.exe` with `objdump` / a disassembler exposes three core functions and an embedded 39-byte target buffer:

1. **Embedded target buffer (`.rdata`):**
   Located at VA `0x140021df0` (raw PE file offset `0x207f0`), length `39` bytes (`0x27`).
2. **Header fields parsed from `data/challenge.dat`:**
   - Bytes `0..4`: magic `LEMN` (`dat[0:4]`)
   - Byte `7`: round count `b1 = 0x07` (`7` rounds)
   - Byte `8`: additive constant `b2 = 0x6b`
   - Byte `9`: `salt_len = 8`
   - Bytes `10..26`: 16-byte initial state `S1 = dat[10:26]`
   - Bytes `26..42`: 16-byte permutation seed `PERM_IN = dat[26:42]`
3. **16-byte key schedule (`0x140004a50`):**
   Starting from `buf = bytearray(dat[10:26])`, the binary runs `b1 = 7` rounds over all 16 byte positions:
   ```python
   for r in range(7):
       for j in range(16):
           buf[j] = rol8(buf[j], 3) ^ ((0x6b + j + r) & 0xFF)
   ```
   This derives the 16-byte XOR key `4cfca3c45fe817e2b548ad5628dd8442`.
4. **16-byte block permutation (`0x140004c10`):**
   Initializing `arr = list(range(16))`, it performs 16 swaps:
   ```python
   for j in range(16):
       k = (perm_in[j] + 0x6b + 3 * j) & 0xF
       arr[j], arr[k] = arr[k], arr[j]
   ```
   This yields the permutation table:
   `[7, 1, 2, 10, 8, 5, 0, 6, 15, 9, 4, 14, 12, 11, 13, 3]`.
5. **Validation transform (`0x140005840`):**
   Given a 39-byte candidate input:
   - XOR byte `i` with `key[i & 15]`.
   - For each complete 16-byte block (bytes `0..15` and `16..31`), permute bytes via `out[off + j] = blk[arr[j]]` (the trailing 7 bytes `32..38` are left unpermuted).
   - Compare the 39-byte result against `.rdata` at `0x140021df0` (file offset `0x207f0`).

## Solution script

Inverting the permutation (`inv_perm`) on each full 16-byte block and XORing with `key[i & 15]` recovers the exact flag directly from `lemon_re.exe` and `data/challenge.dat`:

```python
def rol8(x, r):
    return ((x << r) | (x >> (8 - r))) & 0xFF

raw_exe = open("lemon_re.exe", "rb").read()
dat = open("data/challenge.dat", "rb").read()
target = raw_exe[0x207f0 : 0x207f0 + 39]

b1, b2 = dat[7], dat[8]
key = bytearray(dat[10:26])
for r in range(b1):
    for j in range(16):
        key[j] = rol8(key[j], 3) ^ ((b2 + j + r) & 0xFF)

perm_in = dat[26:42]
perm = list(range(16))
for j in range(16):
    k = (perm_in[j] + b2 + 3 * j) & 0xF
    perm[j], perm[k] = perm[k], perm[j]

inv_perm = [0] * 16
for j, p in enumerate(perm):
    inv_perm[p] = j

dec = bytearray(target)
for off in range(0, len(dec) - (len(dec) % 16), 16):
    blk = list(dec[off : off + 16])
    for j in range(16):
        dec[off + j] = blk[inv_perm[j]]

flag = bytes(dec[i] ^ key[i & 15] for i in range(len(dec)))
print(flag.decode())
```

## Flag

```text
L3m0n{28a08bedda1ec7f077ee38db35a49036}
```
