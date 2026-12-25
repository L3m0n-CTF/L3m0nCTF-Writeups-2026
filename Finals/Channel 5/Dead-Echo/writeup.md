# Dead-Echo — Digital Forensics Write-up

**Category:** Digital Forensics  
**Challenge Type:** Memory Forensics & Network Traffic Analysis  
**Tools Used:** Volatility 3, Linux terminal, `grep`, `xxd`, `tshark`, Python 3  
**Flag Format:** `L3m0n{...}`

## 1. Challenge Overview

The Dead-Echo challenge involves investigating a Linux memory image and a network packet capture.

The scenario describes a suspicious Python telemetry process transmitting encrypted data through ICMP packets. The objective is to identify the process, recover its runtime password from memory, decrypt the captured network traffic, and reconstruct the original flag.

## 2. Memory Forensics — Identifying the Suspicious Process

We started by examining the Linux memory image using Volatility 3.

```bash
vol -s /home/shiv/.local/share/volatility3/symbols -f memory.raw linux.pslist > pslist.txt
```

We filtered the process list:

```bash
grep -iE 'telemetry|python' pslist.txt
```

The suspicious process was identified:

- **PID:** 4657
- **Process:** python

Next, we examined its parent-child relationship:

```bash
vol -s /home/shiv/.local/share/volatility3/symbols -f memory.raw linux.pstree > pstree.txt
```

```bash
grep -B 5 -A 5 '4657' pstree.txt
```

The output showed:

bash (3354)
 └── sudo (4655)
      └── sudo (4656)
           └── python (4657)

This showed that the Python process was launched through elevated "sudo" processes.

We then examined its command line:

```bash
vol -s /home/shiv/.local/share/volatility3/symbols -f memory.raw linux.psaux > psaux.txt
```

```bash
grep '4657' psaux.txt
```

The output revealed the suspicious script:

```text
./venv/bin/python -u src/telemetry_sync.py
```

This confirmed that PID 4657 was the telemetry sender.

## 3. Recovering the Runtime Password

We examined the memory mappings of PID 4657:

```bash
vol -s /home/shiv/.local/share/volatility3/symbols -f memory.raw linux.proc.Maps --pid 4657 > pid4657-maps.txt
```

Next, we dumped its mapped memory regions:

```bash
mkdir -p ~/dead-echo-dump
```

```bash
vol -s /home/shiv/.local/share/volatility3/symbols -f memory.raw -o /home/shiv/dead-echo-dump linux.proc.Maps --pid 4657 --dump
```

The dump contained 330 files, occupying approximately 336 MB.

We searched the extracted process memory for 48-character hexadecimal strings:

```bash
grep -aRohE '[[:xdigit:]]{48}' ~/dead-echo-dump/ | sort -u
```

After identifying the candidate values, we located their memory regions and inspected the relevant bytes using `xxd`.

The recovered value was:

```text
776511bba4b8b93e7df5768afbfc1a45f942b7735d913211
```

It was a standalone 48-character hexadecimal string inside a read-write anonymous memory mapping belonging to PID 4657.

## 4. Deriving the AES-256 Key

The challenge uses SHA-256 to derive the AES encryption key from the recovered password.

We calculated the key using Python:

```python
import hashlib

password = b"776511bba4b8b93e7df5768afbfc1a45f942b7735d913211"

key = hashlib.sha256(password).digest()

print(key.hex())
```

The resulting AES-256 key was:

```text
cc83dff21c66bb0539a0256d3f7f7e74633f224dce0f25e227ffbfcfd7b980ea
```

## 5. Network Traffic Analysis

With the encryption key recovered, we moved to the packet capture.

We filtered outgoing ICMP Echo Requests:

```bash
tshark -r traffic.pcap -Y "icmp.type == 8" -T fields -e frame.number -e ip.src -e ip.dst -e data.data
```

We identified six outgoing ICMP requests:

- Source IP: `192.168.56.109`
- Destination IP: `192.168.56.102`
- Session marker: `DEADECHO|V3A1|`

The packet payloads were hexadecimal-encoded.

We converted them into readable text:

```bash
tshark -r traffic.pcap -Y "icmp.type == 8" -T fields -e data.data | while read hex; do echo "$hex" | xxd -r -p; echo; done
```

This revealed six Base64-encoded encrypted fragments.

## 6. Extracting IV and Ciphertext

Each Base64 payload was decoded.

The resulting binary structure contained:

- First 16 bytes: Initialization Vector (IV)
- Remaining bytes: AES ciphertext

The encryption scheme used was AES-256-CBC with PKCS#7 padding.

We verified the structure of all six fragments before attempting decryption.

## 7. Decrypting the Fragments

Using the recovered AES key, we decrypted each fragment independently with Python's `cryptography` library.

The decryption process involved:

1. Base64 decoding each payload.
2. Separating the IV and ciphertext.
3. Decrypting using AES-256-CBC.
4. Removing PKCS#7 padding.
5. Printing the resulting plaintext.

The decrypted fragments were:

```text
Fragment 1: connection established
Fragment 2: session=V3A1
Fragment 3: fragment=L3m0n{063c
Fragment 4: fragment=639f539195511519
Fragment 5: fragment=dd13bdd6818b}
Fragment 6: communication complete
```

The actual flag was distributed across fragments 3, 4 and 5.

## 8. Flag Reconstruction

We extracted the three flag fragments and concatenated them in their original packet order.

```python
flag = (
    "L3m0n{063c"
    + "639f539195511519"
    + "dd13bdd6818b}"
)

print(flag)
```

### Final Flag

```text
L3m0n{063c639f539195511519dd13bdd6818b}
```

## Included Solver

- [solve.py](solve.py)
