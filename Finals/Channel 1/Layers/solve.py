#!/usr/bin/env python3
import base64
from pathlib import Path

KEY = b"L3M0N"


def xor_repeating(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def decode(cipher: str) -> bytes:
    step2 = cipher[::-1]                 # undo reverse
    step1 = base64.b64decode(step2)      # undo base64
    return xor_repeating(step1, KEY)     # undo xor (xor is its own inverse)


if __name__ == "__main__":
    output = Path(__file__).resolve().parent / "dist" / "output.txt"
    cipher = output.read_text(encoding="utf-8").strip()
    print(decode(cipher).decode())
