# Almost Random — CTF Writeup

> **Category:** Cryptography
> **Difficulty:** Medium
> **Flag:** `L3m0n{n0nc3_r3us3_1s_d4ng3r0us}`

---

## Challenge Description

> You intercepted several encrypted messages from an internal system.
> The encryption algorithm appears to be secure, but something about the
> implementation may not be quite right. Recover the hidden flag.

We're given three files:

```
almost-random/
├── challenge.py    ← encryption source code
├── output.txt      ← encrypted messages
└── README.md       ← challenge description
```

---

## Step 1: Initial Recon — What Do We Have?

### Can we just run the script?

```
$ python challenge.py
```

```
FileNotFoundError: [Errno 2] No such file or directory: 'master_secret.key'
```

Nope. The script needs `master_secret.key` and `flag.txt` — we don't have either.
So we can't re-run the encryption or read the flag directly. We need to find a
weakness in the code.

### What's in output.txt?

```
=== Encrypted Message Archive ===
Algorithm: AES-256-CTR
Total messages: 5

ct[0] = 4ef5bc795e3a587039338461004e39b3333263c711cc2cfe4a63ada2467fe6c08d817dbba5882b1535c7f6e17669
ct[1] = 4ef5bc795e3a58702b23827f00526da9243265da1bc62cec4b20fcf70738ad85d08c2ae18398665c6085ecb0225e7897
ct[2] = 4ef5bc795e3a58702837957c104c39aa283131d51dc665ec5626fbb20322bf989cdf38ef85cd600f56a28f92036042
ct[3] = 4ef5bc795e3a5870293998710c5b39b5373770c711886def4e2ff6f7106bbf9f9ccd20e2d1d67c4b6084ec9e0d1230
ct[4] = 519fa21d550c0c600435c548170f6cb3740c20c02bcc38f15970eda20138b6
```

Five hex-encoded ciphertexts. AES-256-CTR mode. One of these contains the flag.

Something interesting: **ct[0] through ct[3] all start with the same bytes**
(`4ef5bc795e3a5870`). That's suspicious. In a properly encrypted system, even
similar messages should produce completely different ciphertexts.

---

## Step 2: Reading the Source Code

Let's look at `challenge.py` carefully.

### The key — can we recover it?

```python
def get_key():
    with open("master_secret.key", "r") as f:
        secret = f.read().strip()
    return hashlib.sha256(secret.encode()).digest()
```

The key is derived from a secret file we don't have. We can't brute-force a
256-bit AES key. So we need a different approach.

### The encrypt function — here's the bug

```python
def encrypt(key, plaintext):
    nonce = b'\x00\x00\x00\x00\x00\x00\x00\x00'
    cipher = AES.new(key, AES.MODE_CTR, nonce=nonce)
    return cipher.encrypt(plaintext)
```

**The nonce is hardcoded to all zeros and never changes.** This function is
called once per message, but with the same key and the same nonce every time.

In AES-CTR, the keystream is determined by `(key, nonce)`. Same key + same
nonce = **same keystream for every message**. This is a classic nonce reuse
vulnerability.

### The plaintext messages — we know them!

```python
messages = [
    b"SYSTEM: Server started at 2024-01-15T08:00:00Z",
    b"SYSTEM: Authentication successful for user admin",
    b"SYSTEM: Backup job finished with status SUCCESS",
    b"SYSTEM: Config update applied to all nodes OK!!",
]
```

These four plaintext messages are hardcoded right in the source. We know exactly
what was encrypted into `ct[0]` through `ct[3]`.

The flag is loaded from a file and added as the 5th message:

```python
with open("flag.txt", "r") as f:
    flag = f.read().strip()
messages.append(flag.encode())
```

So `ct[4]` is the encrypted flag. We have its ciphertext but not its plaintext.

---

## Step 3: Understanding the Attack

AES-CTR encrypts like this:

```
ciphertext = plaintext XOR keystream
```

Since the keystream `K` is the same for all messages:

```
ct[0] = plaintext[0] XOR K
ct[1] = plaintext[1] XOR K
ct[2] = plaintext[2] XOR K
ct[3] = plaintext[3] XOR K
ct[4] = flag         XOR K
```

We know `plaintext[0]` and we have `ct[0]`. XOR is reversible, so:

```
K = ct[0] XOR plaintext[0]
```

Once we have the keystream, we decrypt the flag:

```
flag = ct[4] XOR K
```

No key cracking needed. No brute force. Just XOR.

---

## Step 4: Writing the Solver

```python
#!/usr/bin/env python3
import re

# Parse ciphertexts from output.txt
ciphertexts = {}
with open("output.txt") as f:
    for line in f:
        m = re.match(r"ct\[(\d+)\]\s*=\s*([0-9a-f]+)", line)
        if m:
            ciphertexts[int(m.group(1))] = bytes.fromhex(m.group(2))

# Known plaintext from challenge.py (message 0)
known_plaintext = b"SYSTEM: Server started at 2024-01-15T08:00:00Z"

# Recover keystream: K = ct[0] XOR known_plaintext
keystream = bytes(a ^ b for a, b in zip(ciphertexts[0], known_plaintext))

# Decrypt the flag: flag = ct[4] XOR K
flag_ct = ciphertexts[4]
flag = bytes(a ^ b for a, b in zip(flag_ct, keystream))

print(flag.decode())
```

---

## Step 5: Running It

```
$ python solve.py
L3m0n{n0nc3_r3us3_1s_d4ng3r0us}
```

---

## Flag

```
L3m0n{n0nc3_r3us3_1s_d4ng3r0us}
```

---

## Key Takeaways

- **AES itself is not broken.** The algorithm is fine — the implementation is flawed.
- **Nonce means "number used once."** Reusing it with the same key produces the
  same keystream, which completely destroys the security of CTR mode.
- **Known-plaintext + keystream reuse = game over.** If an attacker knows any
  one plaintext and has access to all ciphertexts, they can decrypt everything.
- The first clue was that multiple ciphertexts shared the **same prefix bytes**
  — because the known plaintexts all start with `"SYSTEM: "` and are XOR'd with
  the same keystream.

## Included Solver

- [solve.py](solve.py)
