# LARP

**Category:** Forensics / steganography

## Solution

### 1. Open the archive and recover the codex

The challenge archive is password-protected. Recover its password with a ZIP-aware utility and a wordlist; for example:

```sh
fcrackzip -u -D -p /usr/share/wordlists/rockyou.txt LARP.zip
```

The password is `lemonice`. Its SHA-256 digest is the 32-byte seal used throughout the challenge.

In `1.jpeg`, locate the JPEG comment segment, XOR-unmask its contents with the seal, then zlib-decompress the result. The recovered codex describes the shard formats and warns that visible `LARP_SHARD_...` strings are decoys.

### 2. Recover the eight binary shards

The first seven shards are four bytes each:

| Shard | Location and extraction | Value |
|---|---|---|
| 1 | `2.gif`: restore the logical-screen height in bytes 8-9, then read the 8x4 light/dark tile grid in the lowest 60 rows. | `7c1a4f02` |
| 2 | `3.gif`: concatenate the four one-byte comment-extension sub-blocks and unmask them with the seal. | `9b3e6d18` |
| 3 | `4.gif`: for the 32 Global Color Table entries starting at index 224, take `(R xor G xor B) & 1`. | `2f8a05c7` |
| 4 | `5.gif`: extract the four-byte payload from the Plain Text Extension and unmask it. | `e41d9b63` |
| 5 | `6.gif`: after the structural GIF trailer, skip the eight filler bytes, inflate the zlib stream, and take its first four bytes. | `5a7c2e90` |
| 6 | `7.gif`: clear the transparency flag, then read the 8x4 tile grid in the lowest 40 rows. | `c60b83f4` |
| 7 | `8.gif`: in the `GILDALCH2.0` application extension, take the first byte of each 16-byte sub-block and unmask them. | `13e5a7d9` |

For shard 6, clear bit 0 of the Graphic Control Extension flags before reading the tile grid. For the other tile grids, read light as 1 and dark as 0, row-major, most-significant bit first.

`9.gif` supplies shard 8 and the order. For frames 0-7, compute `(delay - 50) / 2` to get the one-based permutation `[5, 2, 8, 1, 6, 3, 7, 4]`. For the next 32 frames, decode each delay with `((delay - 200 - (j mod 2)) / 2) & 1`; the resulting bits, most-significant first, are shard 8: `b28f4061`.

### 3. Decrypt the vault

Concatenate the eight raw shards in permutation order and hash the result with SHA-256. In order, the shards are:

```text
5a7c2e90 9b3e6d18 b28f4061 7c1a4f02
c60b83f4 2f8a05c7 13e5a7d9 e41d9b63
```

In `1.jpeg`, locate the bytes after the JPEG end marker (`FF D9`). The vault starts with the seven-byte magic `8f 47 31 4c 44 02 00`, followed by a 16-byte IV and AES-256-CBC ciphertext. Decrypt with the derived key, remove PKCS#7 padding, and read the plaintext.

## Flag

`L3m0n{L4rp_it_til7_y0u_m4ke_it!!!}`
