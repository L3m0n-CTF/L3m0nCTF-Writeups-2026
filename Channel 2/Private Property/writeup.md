# Private Property

**Category:** Mobile / cryptography / reverse engineering

## Solution

### 1. Reconstruct the APK

Parse the supplied PNG's chunks rather than scanning for an appended ZIP. The `KeyHint` text chunk describes an image-derived key, and six same-sized `pPxA` chunks hold fragments.

Reverse the PNG row filters to reconstruct the RGB pixel bytes. Hash the `IHDR` payload followed by those raw pixels with SHA-256 to derive the key. Try candidate triples of fragments, unmask their indices, XOR-decrypt the padded data, and zlib-decompress it. The embedded APK digest identifies the valid reconstruction.

### 2. Recover the ECDSA private key

The APK contains 60 genuine ECDSA records and six decoys. The native nonce helper exposes a deterministic, low-entropy state inside each real nonce. Use the challenge's seed hint and the supplied signatures to recover the signing key offline.

Reject the decoys by checking each candidate against the genuine signature set. Confirm the recovered private key by deriving its public point and comparing it with the key embedded in the APK.

### 3. Decrypt the second stage

Hash the recovered private scalar with SHA-256 to obtain the AES key, then decrypt the AES-256-CBC stage-two data. The native library requires the `PP-STAGE2` envelope and derives the final wrapping key as:

```text
SHA256(aes_key || "PrivateProperty stage two")
```

XOR-unwrap the final value to recover the flag.

## Flag

`L3m0n{41b89874dfd0e7d00b3ec0b0d3aafdbc}`
