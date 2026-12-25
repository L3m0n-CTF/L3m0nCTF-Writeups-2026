#!/usr/bin/env python3
"""Reference solver for Act IV: The Swan Geese (reverse/The_Swan_Geese).

Run from phase-2/reverse/The_Swan_Geese/. Standard library only (Python 3.10+).
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path


def seal_ok(flag: str) -> bool:
    m = re.fullmatch(r"L3m0n\{([0-9a-f]{32})\}", flag)
    if not m:
        return False
    return sum(int(c, 16) for c in m.group(1)) % 27 == 0


def render_vt(stream: str, rows: int = 24, cols: int = 100) -> list[str]:
    grid = [[" "] * cols for _ in range(rows)]
    r = c = 0
    i = 0
    n = len(stream)
    while i < n:
        ch = stream[i]
        if ch == "\x1b" and i + 1 < n and stream[i + 1] == "[":
            j = i + 2
            while j < n and (stream[j].isdigit() or stream[j] == ";"):
                j += 1
            if j < n:
                cmd = stream[j]
                params = stream[i + 2 : j]
                if cmd == "J" and params == "2":
                    grid = [[" "] * cols for _ in range(rows)]
                    r = c = 0
                elif cmd in "Hf":
                    p = params.split(";") if params else []
                    r = (int(p[0]) - 1) if len(p) > 0 and p[0] else 0
                    c = (int(p[1]) - 1) if len(p) > 1 and p[1] else 0
                    r = max(0, min(rows - 1, r))
                    c = max(0, min(cols - 1, c))
                i = j + 1
                continue
        if ch == "\r":
            c = 0
        elif ch == "\n":
            r = min(rows - 1, r + 1)
            c = 0
        elif ch.isprintable():
            if 0 <= r < rows and 0 <= c < cols:
                grid[r][c] = ch
                c = min(cols - 1, c + 1)
        i += 1
    return ["".join(line).rstrip() for line in grid]


def invert_board(board_hex: str) -> str:
    sbox = [int(c, 16) for c in board_hex]
    inv_sbox = {v: k for k, v in enumerate(sbox)}
    p_arr = [(i * 13 + 7) % 32 for i in range(32)]
    k_arr = [(i * 3 + 1) % 16 for i in range(32)]
    target = [int(c, 16) for c in "37a268573adb9bd431db9ffd73b32869"]

    inp = [0] * 32
    for i in range(32):
        j = p_arr[i]
        pre = inv_sbox[target[i]]
        inp[j] = (pre - k_arr[i]) & 0xF
    return "".join(f"{x:x}" for x in inp)


def main() -> int:
    ap = argparse.ArgumentParser(description="Reference solver for The Swan Geese")
    ap.add_argument("--capture", type=Path, help="Optional saved raw ANSI capture file")
    args = ap.parse_args()

    # Reverse-engineered runtime S-box formula: sbox[i] = ((i * 7) & 0xF) ^ 0x5
    sbox_hex = "".join(f"{(((i * 7) & 0xF) ^ 0x5):x}" for i in range(16))

    if args.capture:
        raw = args.capture.read_text(encoding="utf-8", errors="replace")
        raw_matches = re.findall(r"BOARD:\s*([0-9a-f]{16})", raw)
        wire_hex = raw_matches[0] if raw_matches else "(not found)"
        screen = "\n".join(render_vt(raw))
        scr_matches = re.findall(r"BOARD:\s*([0-9a-f]{16})", screen)
        if not scr_matches:
            raise RuntimeError("Could not find rendered BOARD in capture")
        sbox_hex = scr_matches[0]
        print(f"Raw wire board     : {wire_hex}")
        print(f"Rendered screen board: {sbox_hex}")

    payload = invert_board(sbox_hex)
    flag = f"L3m0n{{{payload}}}"
    assert seal_ok(flag), f"Recovered flag failed Seal: {flag}"
    print(flag)
    print("SEAL OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
