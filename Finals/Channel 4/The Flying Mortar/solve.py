#!/usr/bin/env python3
"""Reference solver for Act VI: The Flying Mortar (reverse/The_Flying_Mortar).

Run from phase-2/reverse/The_Flying_Mortar/ using PyBoy (pinned in source/requirements.txt).
"""
from __future__ import annotations

import re
from pathlib import Path

from pyboy import PyBoy

BOOT_TO_PLAY_FRAMES = 300


def seal_ok(flag: str) -> bool:
    m = re.fullmatch(r"L3m0n\{([0-9a-f]{32})\}", flag)
    if not m:
        return False
    return sum(int(c, 16) for c in m.group(1)) % 27 == 0


def main() -> int:
    rom_path = Path(__file__).resolve().parent / "challenge_files" / "stupa.gb"
    pb = PyBoy(str(rom_path), window="null")
    try:
        # Tick past the DMG boot logo into the running game, then press START
        pb.tick(BOOT_TO_PLAY_FRAMES)
        pb.button("start", 2)
        pb.tick(15)

        # Write all eight guarded state values (little-endian 16-bit for SCORE/SCORE_G)
        pb.memory[0xC100] = 0x0F  # SCORE lo (9999 = 0x270F)
        pb.memory[0xC101] = 0x27  # SCORE hi
        pb.memory[0xC102] = 0xAA  # SCORE_G lo (9999 ^ 0xA5A5 = 0x82AA)
        pb.memory[0xC103] = 0x82  # SCORE_G hi
        pb.memory[0xC104] = 0x07  # SIGILS (all 3 sigils)
        pb.memory[0xC105] = 0x5D  # SIGILS_G (0x07 ^ 0x5A)
        pb.memory[0xC106] = 0x2F  # ORDER_CODE (III -> II -> I)
        pb.memory[0xC107] = 0x53  # ORDER_G (0x2F ^ 0x7C)
        pb.memory[0xC108] = 0x1B  # MOON (27)
        pb.memory[0xC109] = 0x27  # MOON_G (0x1B ^ 0x3C)

        pb.tick(8)

        raw = bytes(pb.memory[0xC120:0xC148]).split(b"\x00", 1)[0]
        flag = raw.decode("ascii")
        print(flag)
        assert seal_ok(flag), f"Recovered flag failed Seal: {flag}"
        print("SEAL OK")
        return 0
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
