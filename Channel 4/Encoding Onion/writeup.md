# Encoding Onion — Official Solution & Writeup

**Challenge Name:** Encoding Onion  
**Category:** OSINT + Crypto / Encoding  
**Difficulty:** Medium  
**Flag:** `L3m0n{48a9a1aba8987b4b62fb026b85f73ec1}`

---

## 1. Challenge Summary

Players are provided with a brief (`chall.md`) and a multi-megabyte ciphertext file (`output.txt`). The scenario describes junior engineer Devon Vance who claimed to have built an unbreakable 100-layer encoding pipeline, mentioning that he committed the build specifications to his public GitHub account.

Solving requires:
1. **OSINT:** Locate Devon Vance's public GitHub profile (`@devon-vance-sec`) and find repository `encoding-onion-pipeline` to retrieve `pipeline_spec.txt`.
2. **Crypto / Encoding:** Understand that the listed 100 stages represent the sequential **forward** generation order. Reversing the list and applying the inverse decoders peels all 100 layers and reveals the original flag.

---

## 2. Stage 1: OSINT Investigation

1. Review `chall.md`:
   * Engineer name: **Devon Vance**
   * Online handle: **`devon-vance-sec`**
   * Project name: **`encoding-onion-pipeline`**
   * Clue: *"I committed the full multi-stage build specification for my `encoding-onion-pipeline` project to my public GitHub account"*

2. Search GitHub for the user or repository:
   * Profile: `https://github.com/devon-vance-sec`
   * Repository: `https://github.com/devon-vance-sec/encoding-onion-pipeline`

3. Inside the repository:
   * `README.md` references `pipeline_spec.txt` as the production build configuration.
   * `pipeline_spec.txt` contains the exact ordered list of the 100 encoding filters:
     ```text
     01. ROT13
     02. ROT47
     ...
     100. ROT13
     ```

---

## 3. Stage 2: Reverse-Decoding the Pipeline

### Concept

During generation, text passed forward through Stage 01 to Stage 100:
$$\text{Flag} \xrightarrow{\text{Stage 01}} C_1 \xrightarrow{\text{Stage 02}} \dots \xrightarrow{\text{Stage 100}} \text{output.txt}$$

To decrypt, the player must apply the inverse operations in **reverse order**:
$$\text{output.txt} \xrightarrow{\text{Inverse Stage 100}} C_{99} \xrightarrow{\text{Inverse Stage 99}} \dots \xrightarrow{\text{Inverse Stage 01}} \text{Flag}$$

### Codec Inverses
* **ROT13 & ROT47:** Both are involutions (self-inverses). Applying them again inverts the operation.
* **Base16 / Hex:** Inverted by Base16 decode.
* **Base32 / Base32hex:** Inverted by RFC 4648 Base32 or extended-hex Base32 decode.
* **Base64 / Base64url:** Inverted by standard or URL-safe Base64 decode.
* **Ascii85 / Base85:** Inverted by `base64.a85decode` and `base64.b85decode`.

---

## 4. Complete Player Solve Script

```python
#!/usr/bin/env python3
import base64
import re
import sys

# Decoders
DECODERS = {
    "rot13": lambda b: b.translate(bytes(((c - 65 + 13) % 26 + 65) if 65 <= c <= 90 else ((c - 97 + 13) % 26 + 97) if 97 <= c <= 122 else c for c in range(256))),
    "rot47": lambda b: b.translate(bytes((33 + (c - 33 + 47) % 94) if 33 <= c <= 126 else c for c in range(256))),
    "base16": lambda b: base64.b16decode(b.upper()),
    "base32": base64.b32decode,
    "base32hex": base64.b32hexdecode,
    "base64": base64.b64decode,
    "base64url": base64.urlsafe_b64decode,
    "ascii85": base64.a85decode,
    "base85": base64.b85decode,
}

# 1. Parse transformation order from downloaded pipeline_spec.txt
chain = []
with open("pipeline_spec.txt", "r") as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^\d+[\.\:\-\)]?\s*(.+)$", line)
        name = (m.group(1) if m else line).lower().replace("-", "").replace("_", "").replace(" ", "")
        chain.append(name)

print(f"Loaded {len(chain)} pipeline transformations.")

# 2. Reverse the order
reverse_chain = list(reversed(chain))

# 3. Apply inverses layer by layer
data = open("output.txt", "rb").read().strip()
for i, step in enumerate(reverse_chain, 1):
    data = DECODERS[step](data)

print("Recovered Flag:", data.decode())
```

### Execution Output:
```text
Loaded 100 pipeline transformations.
Recovered Flag: L3m0n{48a9a1aba8987b4b62fb026b85f73ec1}
```

Run [decode_with_order.py](decode_with_order.py) with `python decode_with_order.py output.txt transformation_order.txt`. Both inputs are bundled.
