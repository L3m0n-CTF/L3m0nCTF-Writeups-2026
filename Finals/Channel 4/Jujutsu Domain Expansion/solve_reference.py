"""Independent reference solver for Jujutsu_Domain_Expansion.

Takes only `program.jujutsu` (and the opcode table a participant recovers
from the stripped `cursedvm` binary -- reproduced here in OPCODE_TABLE)
and returns the candidate that makes the VM print
"Verification succeeded."

It deliberately does *not* import generate.py, does not know the server
secret, and does not assume any particular round structure. The method is
the general one: the emitted program is straight-line and every step it
performs on the 16-byte scratch state is individually reversible, so the
solver decodes the instruction stream into a list of state updates, reads
the target state off the trailing comparison, and replays the updates
backwards.

    python solve_reference.py program.jujutsu
"""
import struct
import sys

MASK32 = 0xFFFFFFFF
MAGIC = b"JJK2"
STATE_LEN = 16

# Recovered from cursedvm's dispatch switch.
OPCODE_TABLE = {
    0x3A: ("NOP", 0),
    0x7C: ("PUSH8", 1),
    0x1E: ("PUSHIN", 2),
    0x45: ("POP", 0),
    0xB2: ("DUP", 0),
    0x63: ("ADD", 0),
    0x91: ("XOR", 0),
    0x2D: ("ROL", 1),
    0xC4: ("CEQ", 0),
    0x58: ("JZ", 2),
    0xE7: ("JMP", 2),
    0x0A: ("LDLEN", 0),
    0xF3: ("LDIDX", 0),
    0x86: ("INCIDX", 0),
    0x4F: ("CMPIDX", 2),
    0xD9: ("FAIL", 0),
    0x71: ("WIN", 0),
    0xAB: ("AND", 0),
    0x37: ("LDACC", 0),
    0x6E: ("STACC", 0),
    0x52: ("LDM", 1),
    0xBD: ("STM", 1),
}


def _rotl8(x: int, n: int) -> int:
    n &= 7
    if n == 0:
        return x & 0xFF
    return ((x << n) | (x >> (8 - n))) & 0xFF


def unveil(veiled: bytes, nonce: int) -> bytes:
    """Undo the container's keystream -- mirrors cursedvm's loader."""
    x = (nonce ^ 0x5BF03635) & MASK32
    if x == 0:
        x = 0x1D872B41
    out = bytearray()
    for byte in veiled:
        x ^= (x << 13) & MASK32
        x &= MASK32
        x ^= x >> 17
        x ^= (x << 5) & MASK32
        x &= MASK32
        out.append(byte ^ ((x >> 11) & 0xFF))
    return bytes(out)


def load_code(program: bytes) -> bytes:
    if program[:4] != MAGIC:
        raise ValueError("not a JJK2 container")
    code_len = struct.unpack("<H", program[4:6])[0]
    nonce = struct.unpack("<I", program[6:10])[0]
    return unveil(program[10:10 + code_len], nonce)


def decode(code: bytes) -> list:
    out = []
    pc = 0
    while pc < len(code):
        op = code[pc]
        if op not in OPCODE_TABLE:
            raise ValueError(f"illegal opcode 0x{op:02x} at {pc}")
        name, size = OPCODE_TABLE[op]
        if size == 0:
            operand = None
        elif size == 1:
            operand = code[pc + 1]
        else:
            operand = struct.unpack("<H", code[pc + 1:pc + 3])[0]
        out.append((name, operand))
        pc += 1 + size
    return out


def _matches(instrs, i, shape):
    if i + len(shape) > len(instrs):
        return False
    return all(instrs[i + k][0] == name for k, name in enumerate(shape))


def parse(instrs: list):
    """-> (list of reversible state updates, expected final state)."""
    updates = []
    expected = [None] * STATE_LEN
    i = 0
    while i < len(instrs):
        name = instrs[i][0]
        if name == "WIN":
            break
        if _matches(instrs, i, ("PUSHIN", "STM")):
            # loading input[k] into mem[k]; nothing to invert, but it tells
            # us which memory cells hold the candidate.
            updates.append(("load", instrs[i][1], instrs[i + 1][1]))
            i += 2
            continue
        if _matches(instrs, i, ("LDM", "PUSH8", "ADD", "STM")):
            dst, const = instrs[i][1], instrs[i + 1][1]
            assert instrs[i + 3][1] == dst
            updates.append(("addc", dst, const))
            i += 4
            continue
        if _matches(instrs, i, ("LDM", "LDM", "ROL", "XOR", "STM")):
            dst, src, amt = instrs[i][1], instrs[i + 1][1], instrs[i + 2][1]
            assert instrs[i + 4][1] == dst
            updates.append(("xorrot", dst, src, amt))
            i += 5
            continue
        if _matches(instrs, i, ("LDM", "LDM", "ROL", "ADD", "STM")):
            dst, src, amt = instrs[i][1], instrs[i + 1][1], instrs[i + 2][1]
            assert instrs[i + 4][1] == dst
            updates.append(("addrot", dst, src, amt))
            i += 5
            continue
        if _matches(instrs, i, ("LDM", "PUSH8", "CEQ", "JZ")):
            expected[instrs[i][1]] = instrs[i + 1][1]
            i += 4
            continue
        # prologue (LDLEN / PUSH8 / CEQ / JZ) and anything else with no
        # effect on the state we are inverting
        i += 1
    if any(e is None for e in expected):
        raise ValueError("could not recover the full expected state")
    return updates, bytes(expected)


def invert(updates: list, expected: bytes) -> bytes:
    """Replay the straight-line update list backwards.

    Each update only ever writes one cell and reads (at most) one other,
    so at the moment an update is undone every cell it read still holds
    exactly the value the forward pass saw.
    """
    mem = bytearray(256)
    mem[:STATE_LEN] = expected
    load_map = {}
    for update in reversed(updates):
        kind = update[0]
        if kind == "addc":
            _, dst, const = update
            mem[dst] = (mem[dst] - const) & 0xFF
        elif kind == "xorrot":
            _, dst, src, amt = update
            mem[dst] ^= _rotl8(mem[src], amt)
        elif kind == "addrot":
            _, dst, src, amt = update
            mem[dst] = (mem[dst] - _rotl8(mem[src], amt)) & 0xFF
        elif kind == "load":
            _, input_index, cell = update
            load_map[input_index] = cell
    return bytes(mem[load_map[i]] for i in sorted(load_map))


def solve(program: bytes) -> str:
    updates, expected = parse(decode(load_code(program)))
    return invert(updates, expected).hex()


def solve_from_file(path: str) -> str:
    with open(path, "rb") as f:
        return solve(f.read())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python solve_reference.py <program.jujutsu>")
        sys.exit(1)
    candidate = solve_from_file(sys.argv[1])
    print(f"candidate: {candidate}")
    print(f"flag:      L3m0n{{{candidate}}}")
