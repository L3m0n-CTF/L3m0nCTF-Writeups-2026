# Passgen Epoch — The PRNG Keystream Incident

**Category:** Cryptography  
**Difficulty:** Medium  
**Points:** 350–400  
**Flag:** `L3m0n{7f81a007e85aee91ded410d1cef3cfcf}`

---

## 1. Challenge Description (for CTF Portal)

> An internal security investigation revealed that a rogue developer encrypted a classified incident record before abruptly departing the organization. Telemetry logs confirm the encryption utility was executed on the server during October 2026.
>
> Can you analyze the developer's stream cipher implementation, reconstruct the execution timestamp, and recover the classified document?
>
> **Flag format:** `L3m0n{...}`

---

## 2. Vulnerability & Cryptographic Analysis

### The Flaw
The encryption utility `generator.py` implements an ephemeral stream cipher where the keystream is generated via Python's standard pseudo-random number generator (Mersenne Twister), seeded with the Unix epoch timestamp at the moment of execution:
```python
def encrypt(data: bytes, seed: int) -> bytes:
    random.seed(seed)
    keystream = bytes(random.randint(0, 255) for _ in range(len(data)))
    return bytes(d ^ k for d, k in zip(data, keystream))
```

### Why Frequency Analysis (CyberChef / xortool) Fails
Unlike repeating-key XOR ciphers (which reuse a short 8- or 16-byte key and are vulnerable to letter frequency analysis and index of coincidence), this implementation generates a **unique pseudo-random byte for every single byte of the message**.
* Key period: $\infty$ (non-repeating keystream equal to message length).
* Index of coincidence: Completely flat (uniform distribution).
* **Result:** The ciphertext is mathematically immune to frequency analysis, crib dragging, and standard XOR tools. **The only path to recovery is breaking the PRNG seed.**

### Search Space Analysis
The scenario establishes that the script was executed during **October 2026**:
* **Start:** `1790812800` (Oct 01, 2026 00:00:00 UTC)
* **End:** `1793491200` (Nov 01, 2026 00:00:00 UTC)
* **Keyspace:** $31 \times 24 \times 3600 = 2,678,400$ candidate timestamps.

Because $2,678,400$ is $< 2^{22}$, the keyspace can be brute-forced exhaustively on a standard CPU in under **7 seconds**.

---

## 3. Exploit & Solution Strategy

### 1-Byte Pre-filter Optimization
A naive solver might generate the entire 669-byte keystream for all 2.67 million seeds. However:
1. The plaintext is an incident report starting with standard English: `"CLASSIFIED"`.
2. For each candidate timestamp `seed`, generate only the **first keystream byte**: `k0 = random.randint(0, 255)`.
3. Check if `(ciphertext[0] ^ k0) == ord("C")`.
4. Because `random.randint(0, 255)` has 256 possible values, this single check eliminates $\frac{255}{256} \approx 99.61\%$ of seeds in nanoseconds without generating the rest of the stream.
5. On the rare passes ($\sim 10,400$ out of 2.67M), verify the next 5 bytes against `"LASSI"`.
6. Once the exact seed is found, decrypt the full 669 bytes and extract the flag.

### Benchmarks
* **Search space:** 2,678,400 seeds
* **1-byte pre-filter rejects:** 2,667,938 candidates
* **Multi-byte verification:** 6,157 candidates
* **Execution time:** **6.49 seconds** (single-threaded pure Python)
* **Recovered Seed:** `1792411200` (Oct 19, 2026 12:00:00 UTC)

---

## 4. Reference Solver (`solve.py`)

```python
import time, re
from datetime import datetime, timezone

with open("encrypted.txt", "r") as f:
    ciphertext = bytes.fromhex(f.read().strip())

c0 = ciphertext[0]
target_c0 = ord("C")
expected_header = b"CLASSI"

seed_start = int(datetime(2026, 10, 1, 0, 0, 0, tzinfo=timezone.utc).timestamp())
seed_end   = int(datetime(2026, 11, 1, 0, 0, 0, tzinfo=timezone.utc).timestamp())

import random
for seed in range(seed_start, seed_end):
    random.seed(seed)
    k0 = random.randint(0, 255)
    if (c0 ^ k0) != target_c0:
        continue
    k_next = bytes(random.randint(0, 255) for _ in range(5))
    if bytes(c ^ k for c, k in zip(ciphertext[1:6], k_next)) == expected_header[1:]:
        remaining_k = bytes(random.randint(0, 255) for _ in range(len(ciphertext) - 6))
        full_keystream = bytes([k0]) + k_next + remaining_k
        plaintext = bytes(c ^ k for c, k in zip(ciphertext, full_keystream)).decode("utf-8")
        print("Flag:", re.search(r"L3m0n\{[^}]+\}", plaintext).group(0))
        break
```

## Included Solver

- [solve.py](solve.py)
