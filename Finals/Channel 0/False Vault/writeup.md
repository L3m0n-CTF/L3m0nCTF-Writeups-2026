# Writeup - False Vault (false-vault)

**Category: `firmware` | Difficulty: `easy` | Flag: `L3m0n{...}`**

## Context
The player receives `firmware.bin`, an over-the-air (OTA) update image for an ESP
gateway, **unsigned**, plus a brief. Nothing else: no format documentation, no
service to contact. Everything is solved offline, on the single file.

## The flaw
The image starts with a **self-describing proprietary header** (magic, offsets,
lengths) that carries, **in the clear**, the **XOR key** used to "obfuscate" a
configuration section appended at the end of the image. This section holds the
secret as `recovery_blob=<base64(flag)>`.

The XOR obfuscation is **not** an access control: the key travels with the data.
An update image that embeds the decryption key for its own "protected" section
protects nothing. And because the image is on top of that **unsigned**, nothing
authenticates or hides the content.

## Header format (40 bytes, little-endian)

| Off | Type | Field | Role |
|----|------|-------|------|
| 0  | `4s` | `magic` | `ESPU` |
| 4  | `<H` | `version` | `0x0001` |
| 6  | `<H` | `header_len` | `40` (to **read**, not assume) |
| 8  | `<I` | `img_len` | total size |
| 12 | `<I` | `fw_off` | firmware body offset |
| 16 | `<I` | `fw_len` | firmware body length |
| 20 | `<I` | `cfg_off` | config section offset |
| 24 | `<I` | `cfg_len` | config section length (XORed) |
| 28 | `<B` | `key_len` | `3` |
| 29 | `8s` | `xor_key` | **XOR KEY IN THE CLEAR** |
| 37 | `<B` | `flags` | bit0 = signed; `0` => **unsigned** |
| 38 | `<H` | `cfg_crc16` | CRC-16 of the XORed config |

## Solution chain
1. Spot the magic `ESPU` -> proprietary OTA image.
2. Parse the header, read `header_len`, `cfg_off`, `cfg_len`, `key_len` and above
   all **`xor_key`** at offsets `29..29+key_len`.
3. Carve the config: `data[cfg_off : cfg_off+cfg_len]`.
4. De-XOR: `plain[i] = cfg[i] ^ key[i % key_len]`.
5. Read the `key=value` text, isolate `recovery_blob=`.
6. base64-decode the value -> `L3m0n{...}`.

## Why a plain `strings` is not enough
The config is **base64 THEN XORed** (a 3-byte non-zero key, repeated): after XOR
the bytes are non-ASCII, `strings`/`grep 'L3m0n{'` return nothing, and there is
no readable base64 run. A naive single-byte XOR brute force also fails because
the key is 3 bytes long - which pushes you to make the intended move: read the
header, where the key is written in the clear. A single `L3m0n{` exists in the
whole challenge, reachable only through XOR + base64.

## The exploit
[solve.py](solve.py) (Python 3 stdlib: `struct`, `base64`) re-parses the header, reads the
key, de-XORs, decodes `recovery_blob`, and prints the flag. About 15 useful
lines.

```
python solve.py firmware.bin
```

## Hardening (the lesson)
An OTA image must be **signed** (an asymmetric signature verified by the
bootloader) and, if its content is sensitive, **encrypted with a key that does
not travel inside the image** (derived from a device secret / eFuse, never
serialized next to the data). XOR with an embedded key is obfuscation, not
encryption: the key and the data together = no protection.

---

*Challenge by Espilon.*
