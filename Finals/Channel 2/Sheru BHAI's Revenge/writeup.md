# Author write-up

The final flag is `L3m0n{B1llion_doll4r_trilli0n_doll4r!!??}`. The file is a cross-stream puzzle: the MP4 container tells you where and how to find the encrypted video payload, while the audio track carries the AES key needed to authenticate and decrypt it.

Two brief, low-contrast notes appear in the video. They point toward the custom MP4 box and the cross-stream connection without giving away the binary layout or decoding parameters.

### On-screen hint timeline

The two overlays are small and time-limited. Pause or seek to these approximate intervals:

| Time | Hint |
|---|---|
| 00:03–00:04 | Inspect `moov/udta/ctfd` |
| 00:26–00:27 | Follow the UUID into H.264 SEI; look to stereo `L-R` audio for the key |

## 1. Identify the media and the container clue

Start with basic triage:

```sh
ffprobe -v error -show_format -show_streams challenge_files/yolo.mp4
```

The file is an MP4 with H.264 video and stereo AAC-LC audio at 48 kHz. Inspecting its box tree reveals a nonstandard `ctfd` box nested under `moov/udta`. `ctfd` contains a 39-byte, big-endian `SBH1` header. The format is `>4sB16sIIHHHHH`:

| Byte offsets | Size | Field | Value |
|---|---:|---|---|
| 0–3 | 4 | Magic | `SBH1` |
| 4 | 1 | Version | `1` |
| 5–20 | 16 | H.264 SEI UUID | `6a7dcb1f8d23415c94be382e1a6503d7` |
| 21–24 | 4 | Audio signal start sample | `96000` |
| 25–28 | 4 | Audio sample rate | `48000` Hz |
| 29–30 | 2 | Samples per bit | `4800` (100 ms) |
| 31–32 | 2 | Frequency for bit zero | `12000` Hz |
| 33–34 | 2 | Frequency for bit one | `16000` Hz |
| 35–36 | 2 | Preamble | `0xD3A5` |
| 37–38 | 2 | Key length | `256` bits |

These values describe both later stages. The signal begins at sample 96,000 (2 seconds into the audio), and consists of a 16-bit alignment preamble followed by a 256-bit key.

## 2. Extract the encrypted payload from H.264

Convert the MP4's length-prefixed H.264 samples to an Annex-B elementary stream without re-encoding:

```sh
ffmpeg -v error -i challenge_files/yolo.mp4 \
  -map 0:v:0 -c:v copy -bsf:v h264_mp4toannexb -f h264 video.h264
```

Walk the Annex-B start codes and inspect each NAL unit. The low five bits of its first byte are the NAL type; type 6 is an SEI NAL. Remove H.264 emulation-prevention bytes (`00 00 03`) from the SEI RBSP, then parse each SEI message's `payloadType` and `payloadSize` fields. These fields use repeated `0xFF` bytes when their values exceed 254. Select payload type 5 (`user_data_unregistered`) whose first 16 payload bytes match the UUID from `ctfd`.

The remaining bytes in that SEI payload are:

```text
SBH2 || 12-byte nonce || AES-256-GCM ciphertext || 16-byte authentication tag
```

The `SBH2` marker identifies the payload version. Save the nonce and the bytes after it; the ciphertext and tag are passed together to the AES-GCM decryptor.

## 3. Recover the key from the stereo audio

Decode the AAC track to interleaved, signed 16-bit PCM:

```sh
ffmpeg -v error -i challenge_files/yolo.mp4 \
  -map 0:a:0 -ac 2 -ar 48000 -f s16le audio.pcm
```

Read the samples as little-endian `int16` pairs. In each 4,800-sample slot, form the difference signal `L-R`. A bit is represented by a low-level tone in that difference: 12 kHz means zero and 16 kHz means one. For robust detection, apply a Hann window, compute the real FFT, and compare the maximum magnitude within ±100 Hz of each frequency. The stronger tone identifies the bit.

The core extraction can be implemented with NumPy as follows:

```python
import numpy as np

pcm = np.fromfile("audio.pcm", dtype="<i2").reshape(-1, 2).astype(np.float64)
start, samples_per_bit = 96000, 4800
window = np.hanning(samples_per_bit)
frequencies = np.fft.rfftfreq(samples_per_bit, d=1 / 48000)
bits = []

for slot in range(16 + 256):
    begin = start + slot * samples_per_bit
    segment = pcm[begin:begin + samples_per_bit]
    difference = segment[:, 0] - segment[:, 1]
    spectrum = np.abs(np.fft.rfft(difference * window))

    def tone_magnitude(target):
        return spectrum[np.abs(frequencies - target) <= 100].max()

    bits.append(int(tone_magnitude(16000) > tone_magnitude(12000)))

preamble = sum(bit << (15 - i) for i, bit in enumerate(bits[:16]))
assert preamble == 0xD3A5
key = bytes(
    sum(bits[i + j] << (7 - j) for j in range(8))
    for i in range(16, 16 + 256, 8)
)
```

The preamble is a framing check: if it does not equal `0xD3A5`, check the sample offset, slot duration, channel order, or whether the file was transcoded. The next 256 bits, grouped MSB-first, form the 32-byte AES key.

## 4. Authenticate and decrypt

Use the recovered key, the 12-byte nonce from the SEI, and the ciphertext-plus-tag. No additional authenticated data is used:

```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

plaintext = AESGCM(key).decrypt(nonce, ciphertext_and_tag, None)
print(plaintext.decode("utf-8"))
```

AES-GCM verifies the tag during decryption. A successful verification confirms that the key bits and the SEI payload were recovered correctly; the plaintext is the flag.

## Reference solver

The complete implementation is [solve.py](solve.py). From the package directory, run:

```sh
python3 solve.py /path/to/yolo.mp4
```

It accepts an optional media-file path and requires FFmpeg, NumPy, and Python's `cryptography` package. Only `challenge_files/yolo.mp4` is intended for distribution to players; keep this write-up, the solver, and `flag.txt` author-only.

[Published author writeup](https://github.com/sarveshvetrivel/L3m0nCTF-2026-writeups/blob/main/writeup/sherubhai-revenge.md)
