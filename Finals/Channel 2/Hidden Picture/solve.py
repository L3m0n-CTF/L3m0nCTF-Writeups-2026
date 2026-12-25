#!/usr/bin/env python3
import string
import zipfile
from pathlib import Path

PNG = Path(__file__).resolve().with_name("picture.png")


def caesar(text: str, shift: int) -> str:
    out = []
    for ch in text:
        if ch in string.ascii_lowercase:
            out.append(chr((ord(ch) - ord('a') + shift) % 26 + ord('a')))
        elif ch in string.ascii_uppercase:
            out.append(chr((ord(ch) - ord('A') + shift) % 26 + ord('A')))
        else:
            out.append(ch)
    return "".join(out)


def png_width(path: str) -> int:
    import struct
    with open(path, "rb") as f:
        data = f.read(33)
    width, height = struct.unpack(">II", data[16:24])
    return width


if __name__ == "__main__":
    width = png_width(PNG)
    zf = zipfile.ZipFile(PNG)          # zipfile tolerates the PNG prefix
    note = zf.read("note.txt").decode()
    print("carved note.txt:\n", note)

    enc_line = [l for l in note.splitlines() if l.startswith("flag:")][0]
    enc = enc_line.split("flag:", 1)[1].strip()
    shift = width % 26
    print(caesar(enc, 26 - shift))
