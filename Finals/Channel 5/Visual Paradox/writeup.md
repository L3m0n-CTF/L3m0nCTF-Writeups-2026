# Visual Paradox

**Category:** Misc / Forensics

## Player brief

During a confidential investigation, a digital forensics team recovered a mysterious QR code (`oqr2_ctf_v2.png`) from an abandoned communication channel.

Initial analysis revealed nothing suspicious. Everything appeared ordinary, and the investigators dismissed it as irrelevant.

However, an intercepted message from the sender contained a single statement:

> "The truth is not always what you see."

Handout: [oqr2_ctf_v2.png](oqr2_ctf_v2.png)

## Structural analysis

1. **Image dimensions and PNG chunks:**
   - `oqr2_ctf_v2.png` is a `1470x1470` grayscale PNG with zero trailing bytes past `IEND`.
   - Parsed PNG chunks: `IHDR` (13 B), `caBX` (5,758 B), `pHYs` (9 B), `IDAT` (9,346 B), `IEND` (0 B).
   - Dividing `1470` by `30` yields an exact `49x49` module grid: a `41x41` Version 6 QR code surrounded by a 4-module (`120` px) quiet zone on each side.

2. **Nested dual-layer QR encoding:**
   Each `30x30`-pixel module is not uniform: its outer pixel ring carries one Version 6 QR code, while a centered `12x12` square inside each module carries an independent second QR code.

   Extracting both grids separately with OpenCV:

   ```python
   import cv2

   img = cv2.imread("oqr2_ctf_v2.png", 0)
   det = cv2.QRCodeDetector()

   outer_grid = cv2.resize(img[2::30, 2::30], (490, 490), interpolation=cv2.INTER_NEAREST)
   inner_grid = cv2.resize(img[15::30, 15::30], (490, 490), interpolation=cv2.INTER_NEAREST)

   print("Outer QR:", det.detectAndDecode(outer_grid)[0])
   print("Inner QR:", det.detectAndDecode(inner_grid)[0])
   ```

   Decoded payloads observed locally:
   - **Outer layer (`2::30`):** `https://tinyurl.com/vj23ex8z`
   - **Center square layer (`15::30`):** `https://youtube.com/shorts/TBuKAzfrwWs?si=IMZh4fH_3M_q-BKI` (meme decoy)

3. **External stage gap note:**
   - The `tinyurl.com/vj23ex8z` link redirects to an external Pastebin paste containing 416 Base64 characters (312 raw bytes of ciphertext).
   - No author walkthrough, solver script, or decryption key/cipher specification for that external Pastebin payload is present in the local finals archive or CTFd export.

## Flag

Recorded in CTFd (`flags.json`):

```text
L3m0n{f4ccdd9a0b78bae35b412e7775742f73}
```
