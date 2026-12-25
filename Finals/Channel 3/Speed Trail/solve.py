#!/usr/bin/env python3
"""
Automated solver for 'Speed Trial (Static Edition)'.

Reads dist/speed_trial.zip (or an extracted challenges.txt path passed on CLI),
sequentially decodes all 1000 chained rounds (b64, hex, xor, rot, rev), verifies
the HMAC-SHA256 tag, and recovers the flag.

Usage: python3 solve.py [path/to/speed_trial.zip_or_challenges.txt]
"""
import base64
import hashlib
import hmac
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROUND_RE = re.compile(
    r"^ROUND (\d+)/(\d+) recipe=(\S+?)(?: key=0x([0-9a-f]{2}))?(?: shift=(\d+))?"
    r" ciphertext=(\S+)$"
)
LOCKED_RE = re.compile(r"^LOCKED (\d+)/(\d+) ([0-9a-f]+)$")
INITIAL_STATE = hashlib.sha256(b"L3mOn_Speed_Trial_v2").digest()


def decode_recipe(recipe: str, cipher: str, key_hex: str, shift: str) -> str:
    if recipe == "b64":
        return base64.b64decode(cipher).decode()
    if recipe == "hex":
        return bytes.fromhex(cipher).decode()
    if recipe == "xor":
        key = int(key_hex, 16)
        return bytes(b ^ key for b in bytes.fromhex(cipher)).decode()
    if recipe == "rot":
        s = int(shift)
        return "".join(chr((ord(c) - 97 - s) % 26 + 97) for c in cipher)
    if recipe == "rev":
        return cipher[::-1]
    raise ValueError(f"unknown recipe {recipe}")


def xor_bytes(data: bytes, mask: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(data, mask))


def advance_state(state: bytes, round_num: int, plain: str) -> bytes:
    return hashlib.sha256(state + f"|{round_num}|{plain}".encode()).digest()


def round_mask(state: bytes, next_round: int, length: int) -> bytes:
    return hashlib.shake_256(
        b"round|" + next_round.to_bytes(4, "big") + state
    ).digest(length)


def load_challenge_lines(target: Path) -> list[str]:
    if target.suffix == ".zip":
        with zipfile.ZipFile(target, "r") as zf:
            raw = zf.read("challenges.txt").decode("utf-8")
    else:
        raw = target.read_text(encoding="utf-8")
    return [line.strip() for line in raw.splitlines() if line.strip() and not line.startswith("#")]


def solve(target: Path) -> str:
    lines = load_challenge_lines(target)
    state = INITIAL_STATE
    recipe_counts: Counter[str] = Counter()

    round_lines = lines[:-2]
    enc_line = lines[-2]
    tag_line = lines[-1]

    assert enc_line.startswith("FLAG_ENC="), f"unexpected line: {enc_line}"
    assert tag_line.startswith("FLAG_TAG="), f"unexpected line: {tag_line}"
    flag_enc = bytes.fromhex(enc_line.split("=", 1)[1])
    flag_tag = bytes.fromhex(tag_line.split("=", 1)[1])

    total = len(round_lines)
    for expected_idx, line in enumerate(round_lines, start=1):
        if expected_idx == 1:
            round_text = line
        else:
            lm = LOCKED_RE.match(line)
            if not lm:
                raise ValueError(f"Malformed locked round at {expected_idx}: {line}")
            rnum, rtotal, ct_hex = lm.groups()
            assert int(rnum) == expected_idx and int(rtotal) == total
            ct = bytes.fromhex(ct_hex)
            round_text = xor_bytes(ct, round_mask(state, expected_idx, len(ct))).decode()

        rm = ROUND_RE.match(round_text)
        if not rm:
            raise ValueError(f"Failed to decrypt/parse round {expected_idx}: {round_text!r}")

        rnum, rtotal, recipe, key_hex, shift, cipher = rm.groups()
        assert int(rnum) == expected_idx and int(rtotal) == total

        plain = decode_recipe(recipe, cipher, key_hex, shift)
        recipe_counts[recipe] += 1
        state = advance_state(state, expected_idx, plain)

    flag_key = hashlib.sha256(b"flag-key|" + state).digest()
    expected_tag = hmac.new(flag_key, flag_enc, hashlib.sha256).digest()
    if not hmac.compare_digest(expected_tag, flag_tag):
        raise ValueError("Flag HMAC verification failed!")

    flag_mask = hashlib.shake_256(b"flag-stream|" + flag_key).digest(len(flag_enc))
    flag = xor_bytes(flag_enc, flag_mask).decode()

    print(f"Solved {total} chained rounds: {dict(sorted(recipe_counts.items()))}")
    print(f"Flag: {flag}")
    return flag


def main() -> None:
    default_zip = Path(__file__).resolve().parent / "dist" / "speed_trial.zip"
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else default_zip
    solve(target)


if __name__ == "__main__":
    main()
