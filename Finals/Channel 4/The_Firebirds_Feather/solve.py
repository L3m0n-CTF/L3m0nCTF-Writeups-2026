#!/usr/bin/env python3
"""Reference solver for Act V: The Firebird's Feather (misc/The_Firebirds_Feather).

Run from phase-2/misc/The_Firebirds_Feather/. Python 3.10+ standard library only.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path


def seal_ok(flag: str) -> bool:
    m = re.fullmatch(r"L3m0n\{([0-9a-f]{32})\}", flag)
    if not m:
        return False
    return sum(int(c, 16) for c in m.group(1)) % 27 == 0


def read_plte(png_bytes: bytes) -> list[tuple[int, int, int]]:
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n", "Not a PNG file"
    pos = 8
    while pos + 8 <= len(png_bytes):
        length, ctype = struct.unpack(">I4s", png_bytes[pos : pos + 8])
        pos += 8
        cdata = png_bytes[pos : pos + length]
        pos += length + 4
        if ctype == b"PLTE":
            assert length % 3 == 0
            return [tuple(cdata[i : i + 3]) for i in range(0, length, 3)]
        if ctype == b"IEND":
            break
    raise RuntimeError("PLTE chunk not found")


def main() -> int:
    png_path = Path(__file__).resolve().parent / "challenge_files" / "pero.png"
    palette = read_plte(png_path.read_bytes())

    # Rule 1: "Thirty-two greens wear a mark of seven in their blue."
    marked = [
        (idx, r, g, b)
        for idx, (r, g, b) in enumerate(palette)
        if (b & 0x0F) == 0x7
    ]
    assert len(marked) == 32, f"Expected 32 marked entries, got {len(marked)}"

    # Rule 2: "Line them up from the palest to the deepest." (G ascending; tie-break (G, B, R, idx))
    marked_sorted = sorted(marked, key=lambda item: (item[2], item[3], item[1], item[0]))

    # Rule 3: "The low ember of each red, turned by five and then by its rank
    # (the palest is rank zero), is one tooth."
    print("Rank | Index |   RGB (hex)   |  G  | (R&0xF)^5^rank")
    print("-----+-------+---------------+-----+----------------")
    nibbles: list[int] = []
    for rank, (idx, r, g, b) in enumerate(marked_sorted):
        nib = (r & 0x0F) ^ 0x5 ^ (rank & 0x0F)
        nibbles.append(nib)
        print(f"{rank:4d} | {idx:5d} | #{r:02x}{g:02x}{b:02x}       | {g:3d} |          {nib:x}")

    payload = "".join(f"{n:x}" for n in nibbles)
    flag = f"L3m0n{{{payload}}}"
    assert seal_ok(flag), f"Recovered flag failed Thrice-Nine Seal: {flag}"
    print(f"\n{flag}")
    print("SEAL OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
