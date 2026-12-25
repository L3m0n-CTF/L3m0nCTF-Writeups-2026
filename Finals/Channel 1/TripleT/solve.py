#!/usr/bin/env python3
"""Reference solver for Triple T starting from yolo.jpeg."""

import os
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np

SR = 48000
CHALLENGE_DIR = Path(__file__).resolve().parent


def decode_audio(path: str) -> np.ndarray:
    """Decode audio file to float32 stereo PCM at 48 kHz."""
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-"],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.float32).reshape(-1, 2)


def write_wav(path: str, audio: np.ndarray) -> None:
    """Write float32 stereo PCM to a 16-bit WAV file."""
    pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
            path,
        ],
        input=pcm,
        check=True,
    )


def main() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        with zipfile.ZipFile(CHALLENGE_DIR / "yolo.jpeg", "r") as zf:
            zf.extract("yolo1.mpeg", tmpdir)
            zf.extract("yolo2.mpeg", tmpdir)

        y1 = decode_audio(os.path.join(tmpdir, "yolo1.mpeg"))
        y2 = decode_audio(os.path.join(tmpdir, "yolo2.mpeg"))

    n = min(len(y1), len(y2))
    mixed = 0.5 * (y1[:n] + y2[:n])
    output = CHALLENGE_DIR / "solved_mix.wav"
    write_wav(str(output), mixed)
    print(f"Extracted both tracks and wrote {output}.")
    print("Open the WAV in Sonic Visualiser and inspect 17.6-20.1 kHz.")


if __name__ == "__main__":
    main()
