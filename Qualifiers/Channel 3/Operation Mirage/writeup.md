# CTF Writeup: Operation Mirage: The Chameleon's Vault (Hard Edition)

| Challenge | Operation Mirage: The Chameleon's Vault |
|---|---|
| **Category** | Forensics / Steganography |
| **Difficulty** | Hard / Advanced |
| **Artifact** | `classified.bin` |
| **Flag** | `L3m0n{ch4m3l30n_v4ult_h34d3r_r3p41r_4nd_p0lygl0t_m4st3ry}` |

---

## 1. Executive Summary

During an incident response investigation, counter-intelligence recovered a binary dump (`classified.bin`) from a rogue cryptographer's terminal. Automated forensic ingestion (`file`, `binwalk`, `strings`, `foremost`) failed completely:
- `strings` revealed zero passwords, zero document names, and zero flags.
- `binwalk` reported zero embedded files.
- `file` reported generic `data`.

Our investigation uncovered a seven-stage anti-forensics architecture:
1. **Corrupted File Header**: Magic bytes overwritten with `0xDEADBEEF`.
2. **Scrambled Quantization Table (DQT)**: Table ID invalidated to `0x05` and 64 luminance coefficients zeroed out, preventing any image decoder from rendering pixels.
3. **SOF0 Frame Buffer Truncation**: Vertical resolution suppressed to 360px, hiding the tactical console.
4. **Damaged Tactical QR Code**: Finder patterns on the researcher's badge corrupted by an optic sensor burn.
5. **Auxiliary Stream Encryption (APP2)**: Auxiliary secret concealed in an `APP2` marker encrypted with a byte XOR cipher (`0x5A`).
6. **XOR-Masked Polyglot Container**: An encrypted ZIP archive appended past `0xFFD9` (EOI) and obfuscated using a repeating stream cipher to evade carving tools.
7. **Key Derivation & Extraction**: Reconstructing the multi-part credentials allowed complete decryption of the exfiltrated dossier.

---

## 2. Initial Triage & File Inspection

```bash
$ file classified.bin
classified.bin: data

$ strings classified.bin | grep -i "flag"
# (No results)

$ strings classified.bin | grep -i "token"
# (No results)

$ binwalk classified.bin
# (No signatures found)
```

Inspecting the file header with `xxd`:
```bash
$ xxd classified.bin | head -n 4
00000000: de ad be ef 00 10 4a 46 49 46 00 01 01 01 00 60  ......JFIF.....`
00000010: 00 60 00 00 ff e2 00 2c 43 48 41 4d 45 4c 45 4f  .`.....,CHAMELEO
00000020: 4e 5f 43 49 50 48 45 52 3a 29 2a 69 39 2e 28 6e  N_CIPHER:)*i9.(n
```

### Forensic Deductions:
- Bytes `0x00`–`0x03` are `DE AD BE EF` (corrupted).
- Byte `0x04` begins `00 10 4A 46 49 46 00` $\to$ standard JFIF APP0 marker!
- Standard JPEG JFIF files begin with `FF D8 FF E0`.

---

## 3. Stage 1: Magic Byte Repair

We patch the first 4 bytes to `FF D8 FF E0`:
```python
with open("classified.bin", "rb") as f:
    d = bytearray(f.read())
d[0:4] = b"\xFF\xD8\xFF\xE0"
with open("step1.jpg", "wb") as f:
    f.write(d)
```

Now `file step1.jpg` reports:
`JPEG image data, JFIF standard 1.01`

However, attempting to open `step1.jpg` in standard image viewers (or Python PIL) fails:
```bash
$ python3 -c 'from PIL import Image; Image.open("step1.jpg").load()'
OSError: broken data stream when reading image file
```

---

## 4. Stage 2: Quantization Table (DQT) Forensics

Why does the image fail to decompress? Let us inspect the JPEG marker segments:
- `FF D8`: SOI
- `FF E0`: APP0 (JFIF)
- `FF E2`: APP2
- `FF DB`: **Define Quantization Table (DQT)**

```bash
$ python3 -c '
with open("step1.jpg", "rb") as f:
    d = f.read()
dqt = d.find(b"\xFF\xDB")
print(f"DQT offset: {hex(dqt)}")
print(f"DQT marker bytes: {d[dqt:dqt+10].hex()}")
'
DQT offset: 0x42
DQT marker bytes: ffdb0043050000000000
```

### Forensic Analysis of the DQT:
- Structure of `FF DB`:
  - `Marker` (2B): `FF DB`
  - `Length` (2B): `00 43` ($67$ bytes)
  - `Table Spec` (1B): High nibble is precision (0 = 8-bit), low nibble is **Table ID**.
  - Here, the byte is `0x05`! In baseline JPEG, luminance table ID **must be 0** (`0x00`).
  - Furthermore, the 64 quantization coefficients following it are completely **zeroed out** (`00 00 00...`).

According to the JPEG specification (ITU-T T.81 / ISO/IEC 10918-1, Annex K), standard luminance quantization uses the following $8\times 8$ matrix:

```python
ANNEX_K_LUM = bytes([
    16, 11, 10, 16, 24, 40, 51, 61,
    12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56,
    14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77,
    24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101,
    72, 92, 95, 98, 112, 100, 103, 99
])
```

We patch the Table ID from `0x05` to `0x00`, and overwrite the 64 zero bytes with `ANNEX_K_LUM`:
```python
with open("step1.jpg", "rb") as f:
    d = bytearray(f.read())

dqt = d.find(b"\xFF\xDB")
d[dqt+4] = 0x00
d[dqt+5:dqt+5+64] = ANNEX_K_LUM

with open("step2.jpg", "wb") as f:
    f.write(d)
```

Now `step2.jpg` decompresses and opens cleanly!

---

## 5. Stage 3: SOF0 Frame Truncation Repair

Opening `step2.jpg` shows the top half of the surveillance feed ($1280 \times 360$). Across the bottom of the feed is an amber alert:
> `[!] STATUS: OPTIC SENSOR FEED CROPPED (1280x360). ASPECT RATIO ANOMALY DETECTED.`  
> `[!] TARGET: SUB-LEVEL 04 RECONNAISSANCE GRID BUFFER REQUIRES 16:9 RECONSTRUCTION.`

In JPEG:
- `FF C0` is the **Start of Frame 0 (SOF0)** marker.
- Structure: `FF C0 [2B Length] [1B Precision] [2B Height] [2B Width] ...`
- The height is at offset $+5$. Currently it is `01 68` ($360$).
- Standard 16:9 height for 1280px width is $720$ (`0x02D0`).

We patch the height to 720:
```python
with open("step2.jpg", "rb") as f:
    d = bytearray(f.read())

sof0 = d.find(b"\xFF\xC0")
d[sof0+5:sof0+7] = (720).to_bytes(2, "big")

with open("step3_full.jpg", "wb") as f:
    f.write(d)
```

Opening `step3_full.jpg` renders the full $1280 \times 720$ surveillance console!

---

## 6. Stage 4: Damaged Tactical QR Code Reconstruction

In the newly revealed lower half:
- At the bottom-left of the console sits a **Tactical QR Code Badge**.
- However, its three corner **Finder Patterns** (the large $7\times 7$ square targets at top-left, top-right, and bottom-left) have been burned out into solid black blocks!
- Standard QR scanners fail to recognize the image.

### Reconstructing QR Finder Patterns:
Every standard QR code utilizes identical $7\times 7$ concentric square finder patterns:
1. Outer $7 \times 7$ Black Square
2. Inner $5 \times 5$ White Square
3. Core $3 \times 3$ Black Square

Using Python PIL (or an image editor), we paint back the standard pattern on the 3 damaged corners:

```python
from PIL import Image, ImageDraw

img = Image.open("step3_full.jpg").convert("RGB")
draw = ImageDraw.Draw(img)

# QR Badge origin: x=70, y=410, scale=6, quiet_zone=3
qr_x0, qr_y0 = 70, 410
scale = 6
quiet = 3

def restore_finder(r0, c0):
    fx = qr_x0 + (quiet + c0) * scale
    fy = qr_y0 + (quiet + r0) * scale
    # Outer 7x7 black
    draw.rectangle([(fx, fy), (fx + 7*scale - 1, fy + 7*scale - 1)], fill=(0, 0, 0))
    # Inner 5x5 white
    draw.rectangle([(fx + 1*scale, fy + 1*scale), (fx + 6*scale - 1, fy + 6*scale - 1)], fill=(255, 255, 255))
    # Core 3x3 black
    draw.rectangle([(fx + 2*scale, fy + 2*scale), (fx + 5*scale - 1, fy + 5*scale - 1)], fill=(0, 0, 0))

restore_finder(0, 0)   # Top-Left
restore_finder(0, 18)  # Top-Right
restore_finder(18, 0)  # Bottom-Left

img.save("repaired_badge.png")
```

Scanning `repaired_badge.png` with a QR scanner (e.g. `zbarimg` or phone camera):
```
CODENAME: MIRAGE-PHANTOM-9472
```

We have our primary credential:
`CODENAME = MIRAGE-PHANTOM-9472`

---

## 7. Stage 5: Auxiliary Stego Decryption (APP2)

The console readout states:
> `3. AUXILIARY TOKEN: Encrypted stream stored inside JPEG APP2 marker.`  
> `Decryption cipher: byte ^ 0x5A.`

We locate the `FF E2` (APP2) marker in `classified.bin`:
```python
with open("classified.bin", "rb") as f:
    d = f.read()

app2 = d.find(b"\xFF\xE2")
app2_len = int.from_bytes(d[app2+2:app2+4], "big")
payload = d[app2+4:app2+2+app2_len]

prefix = b"CHAMELEON_CIPHER:"
cipher = payload[payload.find(prefix)+len(prefix):]
aux_token = bytes([b ^ 0x5A for b in cipher]).decode()
print("Decrypted AuxToken:", aux_token)
```
**Output:**
```
Decrypted AuxToken: sp3ctr4l_sh1ft_c4m0ufl4g3
```

Following the instruction `<SCANNED_CODENAME>#<AUX_TOKEN>`:
$$\text{Vault Passphrase} = \mathbf{MIRAGE-PHANTOM-9472\#sp3ctr4l\_sh1ft\_c4m0ufl4g3}$$

---

## 8. Stage 6: Polyglot Carving & Repeating XOR De-masking

The console readout warns:
> `4. EXFILTRATION VAULT: Container appended past JPEG End-Of-Image (0xFFD9).`  
> `De-obfuscation key: Repeating XOR using <SCANNED_CODENAME>.`

In JPEG, the image data stream ends at `FF D9`.
We carve all bytes after `FF D9` and unmask them with repeating XOR:

```python
with open("classified.bin", "rb") as f:
    d = f.read()

eoi = d.rfind(b"\xFF\xD9")
masked_bytes = d[eoi+2:]

key = b"MIRAGE-PHANTOM-9472"
unmasked_zip = bytes([b ^ key[i % len(key)] for i, b in enumerate(masked_bytes)])

with open("vault.zip", "wb") as f:
    f.write(unmasked_zip)
```

Testing `vault.zip`:
```bash
$ file vault.zip
vault.zip: Zip archive data, at least v2.0 to extract
```

---

## 9. Stage 7: Vault Decryption & Flag Retrieval

We unlock `vault.zip` using our derived master passphrase:
```bash
$ unzip -P "MIRAGE-PHANTOM-9472#sp3ctr4l_sh1ft_c4m0ufl4g3" vault.zip
Archive:  vault.zip
[vault.zip] flag.txt password: 
  inflating: flag.txt                
  inflating: operation_mirage_manifest.log

$ cat flag.txt
L3m0n{ch4m3l30n_v4ult_h34d3r_r3p41r_4nd_p0lygl0t_m4st3ry}
```

Reading `operation_mirage_manifest.log`:
```
================================================================================
CLASSIFIED // OPERATION MIRAGE // COUNTER-INTELLIGENCE EXFILTRATION DOSSIER
SECURITY CLEARANCE: TOP SECRET // OMEGA-LEVEL EYES ONLY
FACILITY: NEVADA DESERT RECONNAISSANCE FACILITY - SUB-LEVEL 04 (THE VAULT)
SUBJECT: DR. A. V. VANCE (FORMER CHIEF CRYPTOGRAPHER & FORENSICS LEAD)
================================================================================
Outstanding forensic tradecraft, Analyst. The Chameleon's Vault has been breached.
================================================================================
```

---

## 10. Key Takeaways & Skills Tested

1. **JPEG Quantization Table Internals**: Diagnosing invalid table indices and missing DQT tables in the frequency domain.
2. **JPEG Start-of-Frame Geometry**: Calculating nominal frame height from aspect ratios and repairing `SOF0`.
3. **Computer Vision & Matrix Barcode Repair**: Understanding QR code module geometry and reconstructing standard $7\times 7$ alignment / finder patterns.
4. **Metadata & Application Layer Forensics**: Parsing raw application segments (`APP2`) and reversing byte-level stream ciphers.
5. **Polyglot Carving & Anti-Carving Defenses**: Overcoming XOR-masked polyglot containers that defeat automated scanners like `binwalk` and `foremost`.

## Solver

- [solve.py](solve.py)
