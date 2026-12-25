"""Independent reference solver for Super_Over_APK.

Reverses `libscorecheck.so`'s whole-state scramble. It imports nothing
from generate.py and knows no server secret -- the only input is the
16-byte `expected[]` array a participant reads out of the library's
`.rodata` after locating it in `Java_com_l3m0nctf_superover_SuperOver_nativeVerify`'s
comparison loop.

That loop is:

    schedule = xorshift32(SCHEDULE_SEED)          # 6*16 round-key bytes + 16 mask bytes
    state    = candidate
    for r in 0..5:
        state[i] += schedule[r*16 + i]                       for all i
        state[i] ^= rotl8(state[(i-1) % 16], 3)              i ascending
        state     = rotate_positions(state, 7)
        state[i] += rotl8(state[(i+1) % 16], 5)              i descending
    ok = all(state[i] == expected[i] ^ schedule[96 + i])

Nothing in the library holds a key table: every byte compared against is
produced at run time from one 32-bit seed, and `expected[]` itself is
stored masked with the tail of that same keystream. Each round is a
bijection, so the whole thing inverts -- but only over the full 16-byte
state, in reverse round order. There is no per-byte lane.

Usage:
    python solve_reference.py <32 hex chars of expected[]>
    python solve_reference.py --apk super_over_x.apk <32 hex chars of expected[]>
"""
import re
import sys
import zipfile

STATE_LEN = 16
ROUNDS = 6
SCHEDULE_LEN = ROUNDS * STATE_LEN + STATE_LEN
SCHEDULE_SEED = 0x4B1D7C3A
MASK32 = 0xFFFFFFFF


def _rotl8(value: int, n: int) -> int:
    n &= 7
    if n == 0:
        return value & 0xFF
    return ((value << n) | (value >> (8 - n))) & 0xFF


def build_schedule(n: int = SCHEDULE_LEN) -> bytes:
    x = SCHEDULE_SEED
    out = bytearray()
    for _ in range(n):
        x ^= (x << 13) & MASK32
        x &= MASK32
        x ^= x >> 17
        x ^= (x << 5) & MASK32
        x &= MASK32
        out.append((x >> 19) & 0xFF)
    return bytes(out)


def unscramble(state: bytes, schedule: bytes) -> bytes:
    """Undo the six rounds. Each sweep is reversed by walking it in the
    opposite direction, which is exactly why the sweep directions and the
    position rotation matter."""
    s = bytearray(state)
    for r in range(ROUNDS - 1, -1, -1):
        for i in range(STATE_LEN):
            s[i] = (s[i] - _rotl8(s[(i + 1) % STATE_LEN], 5)) & 0xFF
        s = bytearray(s[(i - 7) % STATE_LEN] for i in range(STATE_LEN))
        for i in range(STATE_LEN - 1, -1, -1):
            s[i] ^= _rotl8(s[(i - 1) % STATE_LEN], 3)
        k = schedule[r * STATE_LEN:(r + 1) * STATE_LEN]
        for i in range(STATE_LEN):
            s[i] = (s[i] - k[i]) & 0xFF
    return bytes(s)


def recover_candidate(expected: bytes) -> str:
    """expected[] (as stored in .rodata) -> the 32-hex candidate."""
    if len(expected) != STATE_LEN:
        raise ValueError("expected[] must be exactly 16 bytes")
    schedule = build_schedule()
    mask = schedule[ROUNDS * STATE_LEN:]
    scrambled = bytes(a ^ b for a, b in zip(expected, mask))
    return unscramble(scrambled, schedule).hex()


def native_libraries(apk_path: str) -> dict:
    """abi -> libscorecheck.so bytes, for confirming where expected[] sits."""
    out = {}
    with zipfile.ZipFile(apk_path) as z:
        for name in z.namelist():
            match = re.search(r"lib/([^/]+)/libscorecheck\.so$", name)
            if match:
                out[match.group(1)] = z.read(name)
    return out


def confirm_in_apk(apk_path: str, expected: bytes) -> dict:
    """Where the recovered array actually lives, per ABI."""
    return {abi: so.find(expected) for abi, so in native_libraries(apk_path).items()}


if __name__ == "__main__":
    args = sys.argv[1:]
    apk = None
    if args and args[0] == "--apk":
        apk = args[1]
        args = args[2:]
    if len(args) != 1:
        print(__doc__)
        sys.exit(1)

    expected_bytes = bytes.fromhex(args[0])
    candidate = recover_candidate(expected_bytes)
    if apk:
        for abi, offset in confirm_in_apk(apk, expected_bytes).items():
            status = f"offset {offset:#x}" if offset >= 0 else "NOT FOUND"
            print(f"expected[] in {abi}: {status}")
    print(f"candidate: {candidate}")
    print(f"flag:      L3m0n{{{candidate}}}")
