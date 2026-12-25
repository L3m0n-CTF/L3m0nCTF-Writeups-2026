HEPTAPOD — L3m0nCTF 2026
Category: Cryptography

OVERVIEW

The challenge provides a collection of four-symbol images, a large directed mapping list, and a ciphertext JSON file. The objective is to recognize the custom digit system used in the images, identify which images form the intended path through the mapping data, recover the 32-digit secret, and use that secret with the cryptographic key derivation and AES-GCM parameters encoded in the ciphertext artifact to decrypt the flag.

This walkthrough describes the intended chain of reasoning and the final cryptographic construction.

1. IDENTIFY THE NUMERAL SYSTEM

Each image contains four glyphs. The glyphs are not ordinary Arabic numerals, but the set is consistent across the image collection. Compare the shapes and identify the ten glyphs representing digits 0 through 9. The system is custom-designed and structurally inspired by angular numeral forms; it should not be assumed to be a standard numeral font.

The intended digit shapes are:

  0 — filled dot
  1 — diagonal slash
  2 — X
  3 — X with a vertical stroke
  4 — X with vertical and horizontal strokes
  5 — dot with crescent
  6 — diagonal with crescent
  7 — X with crescent
  8 — X with vertical and crescent
  9 — X with vertical, horizontal and crescent

The crescent and stroke combinations distinguish the higher digits. Once the ten glyphs have been identified, transcribe each image as a four-digit value. Do not assume that the image filenames encode the digits or their order; the filenames are identifiers, not plaintext.

2. USE THE MAPPING FILE TO RECONSTRUCT THE IMAGE ORDER

The mapping file contains entries in the form:

  node_<identifier> -> node_<identifier>

Treat these entries as directed edges in a graph. The image collection contains nodes of interest, but the mapping database also includes decoy edges. A node can therefore have several candidate incoming or outgoing relationships; a single lookup is not sufficient to establish the intended sequence.

The organizer image-to-node correspondence and the intended path are:

  img_ad9d222e.png -> node_901ef12adb360acb
  img_2230b572.png -> node_d71ca949c1d79156
  img_fd0b6206.png -> node_7116cb7d802fec24
  img_56474b4b.png -> node_f425e95a12838502
  img_56f4339d.png -> node_b5df2006d1e2e02f
  img_4e64853d.png -> node_de94a736df53d067
  img_9b6738e1.png -> node_b3d102f5c39f8e47
  img_16295845.png -> node_0d32b0745e7bb16d

The intended directed chain is:

  node_901ef12adb360acb -> node_d71ca949c1d79156
  node_d71ca949c1d79156 -> node_7116cb7d802fec24
  node_7116cb7d802fec24 -> node_f425e95a12838502
  node_f425e95a12838502 -> node_b5df2006d1e2e02f
  node_b5df2006d1e2e02f -> node_de94a736df53d067
  node_de94a736df53d067 -> node_b3d102f5c39f8e47
  node_b3d102f5c39f8e47 -> node_0d32b0745e7bb16d

The final node is the terminal point of the intended chain. The path consists of eight image nodes and seven connecting edges. The mapping file also contains distractor relationships, so the intended chain must be distinguished from incidental edges rather than selected by a simple search for one node.

3. TRANSCRIBE THE IMAGE VALUES IN PATH ORDER

Read the four glyphs in each of the eight images, using the mapping chain above to establish their order. The transcribed values, in order, are:

  7349
  8274
  0344
  6707
  8139
  1221
  4816
  2188

Concatenate the groups without separators. Leading zeroes in a group are significant and must be preserved:

  73498274034467078139122148162188

This is the recovered 32-digit secret. It is not yet the AES key: the challenge applies a key-derivation construction before encryption.

4. INSPECT THE CIPHERTEXT ARTIFACT

The ciphertext JSON uses compact field names. Their values are Base64-encoded byte strings:

  a — salt
  b — nonce / IV
  c — ciphertext (without the authentication tag)
  d — authentication tag
  e — additional authenticated data (AAD)

The artifact used in the verified solve was:

{
    "v": 1,
    "a": "evxraJXQGMSHVzP4/kvHeg==",
    "b": "Mao7S7dr/Hsk6jW/",
    "c": "iOdw5ZXpV8azbrxY3gsX8TRucGaUZSqC2X6svk0xq6x0EMnQH54b",
    "d": "o0FQ+eXFBgCuX93pogiYWw==",
    "e": "SEVQVEFQT0Q6OkFSUklWQUw6OlRSQU5TTUlTU0lPTjo6VjE="
}

Base64 is an encoding, not encryption. Decode the fields to obtain their bytes. The nonce is 12 bytes, the salt is 16 bytes, and the tag is 16 bytes (128 bits). The AAD decodes to the fixed challenge string used to bind the ciphertext to this context.

5. DERIVE THE AES KEY

The recovered 32-digit sequence is used as input to a two-stage derivation:

  a. Compute SHA-256 over the domain-separated byte string:

       HEPTAPOD|<32-digit-secret>|ARRIVAL

     where the secret is encoded as ASCII digits.

  b. Use the resulting 32-byte digest as the PBKDF2 password/input, with
     the supplied salt, PBKDF2-HMAC-SHA256, 100,000 iterations, and a
     32-byte output key.

In Python terms, the derivation is:

  prehash = SHA256(b"HEPTAPOD|" + secret_ascii + b"|ARRIVAL")
  key = PBKDF2-HMAC-SHA256(prehash, salt, 100000, dklen=32)

This means that entering the 32-digit sequence directly as an AES key in a generic AES tool will not work. It is the input to the derivation, not the final key. Likewise, the AAD and authentication tag must be handled correctly by the AES-GCM implementation.

6. DECRYPT AES-256-GCM

AES-GCM is an authenticated-encryption mode. Decryption requires the derived key, nonce, ciphertext, tag, and the same AAD used during encryption. Authentication succeeds only when the inputs are consistent. The ciphertext and tag can be concatenated for libraries that accept the GCM combined representation.

The following standalone Python script reproduces the decryption. It requires the Python cryptography package. Save the JSON artifact as ciphertext.json beside the script and run it with Python 3.

  import base64
  import hashlib
  import json
  from cryptography.hazmat.primitives.ciphers.aead import AESGCM

  ITERATIONS = 100_000

  def derive_key(secret, salt):
      if len(secret) != 32 or not secret.isascii() or not secret.isdigit():
          raise ValueError("Secret must be exactly 32 ASCII digits")
      prehash = hashlib.sha256(
          b"HEPTAPOD|" + secret.encode("ascii") + b"|ARRIVAL"
      ).digest()
      return hashlib.pbkdf2_hmac(
          "sha256", prehash, salt, ITERATIONS, dklen=32
      )

  with open("ciphertext.json", "r", encoding="utf-8") as f:
      data = json.load(f)

  salt = base64.b64decode(data["a"])
  nonce = base64.b64decode(data["b"])
  ciphertext = base64.b64decode(data["c"])
  tag = base64.b64decode(data["d"])
  aad = base64.b64decode(data["e"])

  secret = "73498274034467078139122148162188"
  key = derive_key(secret, salt)
  plaintext = AESGCM(key).decrypt(nonce, ciphertext + tag, aad)
  print(plaintext.decode())

The important implementation details are that the SHA-256 domain-separation string is exact, PBKDF2 uses SHA-256 and 100,000 iterations, the key length is 32 bytes, the nonce is the decoded field b, and the decoded field e is supplied as AAD. The tag is appended to the ciphertext for the AESGCM API used above.

7. FLAG RETRIEVAL AND VERIFICATION

Successful AES-GCM decryption and authentication returns the flag plaintext:

  L3m0n{802fdff4f3558c94a7cc5828094b4286}

The flag was previously verified against the intended local encryption/decryption construction in this challenge context. The verification is cryptographic (the AES-GCM authentication check succeeds and the plaintext is returned); this writeup does not claim that a separate live deployment was contacted during this verification.

FINAL FLAG

  L3m0n{802fdff4f3558c94a7cc5828094b4286}

## Solver

- [decrypt.py](decrypt.py)
