# Writeup: ReMorse

## Overview
- **Title:** ReMorse
- **Category:** Forensics
- **Difficulty:** Medium (estimated)
- **Flag:** `L3m0n{70850c43ec83827caeab641a8739daf5}`

---

## Challenge Description
The challenge provides a video file named `ReMorse.mp4`. The video presents historical naval ship maneuvers over which an old-film visual effect (grain, dust, vertical scratches, and luminance flickering) has been applied.

---

## 1. Initial Inspection & Challenge Clues
- **File Name:** `ReMorse.mp4` serves as the initial hint pointing toward Morse code.
- **Visual Signal:** The video flickers with rapid brightness pulses characteristic of timed optical Morse code.
- **The Pillarbox Border Trick:**
  - The underlying naval ship footage (`Fletcher-class_Friday.mp4`) has a standard 4:3 aspect ratio (`640x480`).
  - The challenge video canvas is 16:9 (`1920x1080`), resulting in vertical black pillarbox bars on the left and right sides.
  - Because the synthetic Morse overlay was rendered across the entire 16:9 canvas, the light pulses bleed onto these solid black borders.
  - While taking the mean brightness of the full frame causes significant interference from the moving ship footage, cropping and sampling only the left 5% border (`left_border = gray[int(h*0.1):int(h*0.9), :int(w*0.05)]`) provides a clean signal with virtually zero noise.

---

## 2. Signal Extraction & Demodulation
1. **Luminance Extraction:**
   Using OpenCV, each video frame is converted to grayscale, the left 5% border is isolated (with 10% margins top and bottom to avoid edge artifacts), and the mean luminance is calculated.

2. **Dynamic Thresholding:**
   A dynamic threshold is calculated halfway between the median and maximum brightness:
   `threshold = (median + max) / 2.0`
   Frames with mean brightness above this threshold are classified as ON (`1`); others as OFF (`0`).

3. **Run-Length Encoding (RLE):**
   The binary signal is compressed using run-length encoding into consecutive `(state, length)` blocks.

4. **Timing & Morse Decoding:**
   At 30 FPS with 1 Morse unit equal to 3 frames:
   - 1 to 5 consecutive ON frames: Dot (`.`) [nominal 3 frames]
   - 6 to 13 consecutive ON frames: Dash (`-`) [nominal 9 frames]
   - Greater than 5 consecutive OFF frames: Inter-letter gap [nominal >9 frames]

   Decoding the reconstructed Morse symbols produces the 32-character hexadecimal string:
   `70850C43EC83827CAEAB641A8739DAF5`

---

## 3. Flag Submission
Wrapping the recovered hexadecimal key into the standard CTF format gives:
`L3m0n{70850c43ec83827caeab641a8739daf5}`

[Published author writeup](https://github.com/shah2006suhail/L3m0nCTF2026_Fuer-Elysia_Writeups/blob/main/ReMorse.md)

## Solver

- [solver.py](solver.py)
