#!/usr/bin/env python3
"""
Reference solver for emulaSON.
VM Re-hosting solver: replicates the seed state, dynamic opcode dispatch, and
state mutation, inverts the 4-round Feistel seasoning network, and performs
a linear byte-by-byte recovery of the 32 flag characters against TARGET[].
"""
import os
import sys

IN_LEN = 32
SEED = [0x53, 0x4F, 0x4E, 0x11, 0x22, 0x33, 0x44, 0x55]
TARGET = [
    0x58, 0xF2, 0x06, 0x34, 0x91, 0x1F, 0x20, 0x4B,
    0xBA, 0xF8, 0x14, 0x9A, 0x18, 0xFF, 0xD5, 0xBF,
    0x16, 0xA0, 0xEE, 0xC8, 0x2C, 0x3D, 0x54, 0x98,
    0x29, 0xEE, 0xF3, 0x4C, 0x63, 0x1E, 0xC3, 0x15
]


def rol8(v, n):
    n &= 7
    return ((v << n) | (v >> (8 - n))) & 0xFF


def ror8(v, n):
    n &= 7
    return ((v >> n) | (v << (8 - n))) & 0xFF


def load_tape():
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'son_tape.h'),
        'son_tape.h',
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'son_tape.h'),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'emulaSON', 'son_tape.h'),
    ]
    tape_path = None
    for cand in candidates:
        if os.path.exists(cand):
            tape_path = cand
            break
    if not tape_path:
        raise FileNotFoundError("Could not find son_tape.h")

    tape = []
    with open(tape_path) as f:
        for line in f:
            line = line.strip()
            if line.startswith('{0x'):
                vals = line.strip('{},').split(',')
                op, a, b, c = [int(v.strip(), 16) for v in vals]
                tape.append((op, a, b, c))
    return tape


TAPE = load_tape()


def vm_run(IN):
    S = list(SEED)
    R = [0] * 8
    OUT = [0] * IN_LEN
    pc = 0
    halted = False
    corrupt = False
    while not halted and pc < len(TAPE):
        op, a, b, c = TAPE[pc]
        idx1 = op & 7
        real_op = (op ^ S[idx1] ^ (pc & 0xFF)) & 0x1F

        if real_op == 0:   R[a & 7] = IN[b % IN_LEN]
        elif real_op == 1: OUT[a % IN_LEN] = R[b & 7]
        elif real_op == 2: R[a & 7] ^= R[b & 7]
        elif real_op == 3: R[a & 7] = (R[a & 7] + R[b & 7]) & 0xFF
        elif real_op == 4: R[a & 7] = (R[a & 7] - R[b & 7]) & 0xFF
        elif real_op == 5: R[a & 7] = rol8(R[a & 7], c)
        elif real_op == 6: R[a & 7] = ror8(R[a & 7], c)
        elif real_op == 7: R[a & 7], R[b & 7] = R[b & 7], R[a & 7]
        elif real_op == 8: R[a & 7] ^= c
        elif real_op == 9: R[a & 7] = (R[a & 7] + c) & 0xFF
        elif real_op == 10: R[a & 7] = R[b & 7]
        elif real_op == 11: R[a & 7] = 1 if R[a & 7] == R[b & 7] else 0
        elif real_op == 12: R[a & 7] = (R[a & 7] + 1) & 0xFF
        elif real_op == 13: R[a & 7] = (R[a & 7] - 1) & 0xFF
        elif real_op == 14: R[a & 7] &= c
        elif real_op == 15: halted = True
        elif real_op == 16: pass
        else:
            corrupt = not corrupt
            S[0] ^= 0xFF

        if real_op != 15:
            idx2 = (idx1 + 1) & 7
            S[idx2] ^= (real_op + a) & 0xFF
            S[(idx1 + 3) & 7] = (S[(idx1 + 3) & 7] + b) & 0xFF
        pc += 1

    return OUT, corrupt


def seasoning(out):
    half = IN_LEN // 2
    L, R = list(out[:half]), list(out[half:])
    key = [ord('S'), ord('O'), ord('N')]
    for r in range(4):
        F = [0] * half
        for j in range(half):
            rot = (r + j) % 7 + 1
            F[j] = rol8(R[j], rot) ^ key[(j + r) % 3]
        newR = [L[j] ^ F[j] for j in range(half)]
        L, R = R, newR
    return L + R


def unseason(final):
    """Invert the 4-round Feistel network to recover OUT[] from TARGET[]."""
    half = IN_LEN // 2
    L, R = list(final[:half]), list(final[half:])
    key = [ord('S'), ord('O'), ord('N')]
    for r in reversed(range(4)):
        prevR = L
        F = [0] * half
        for j in range(half):
            rot = (r + j) % 7 + 1
            F[j] = rol8(prevR[j], rot) ^ key[(j + r) % 3]
        prevL = [R[j] ^ F[j] for j in range(half)]
        L, R = prevL, prevR
    return L + R


if __name__ == '__main__':
    # 1. Invert seasoning to recover the VM's raw OUT[] target
    out_target = unseason(TARGET)
    print("recovered OUT[] target:", [hex(x) for x in out_target])

    # 2. Linear byte-by-byte search across printable ASCII (32..126)
    known_in = [0] * IN_LEN
    for i in range(IN_LEN):
        found = False
        for guess in range(32, 127):
            known_in[i] = guess
            out, corrupt = vm_run(known_in)
            if not corrupt and out[i] == out_target[i]:
                found = True
                break
        if not found:
            print(f"byte {i}: no match in printable range, search failed")
            sys.exit(1)
        print(f"byte {i}: 0x{guess:02X} ({chr(guess)!r})")

    recovered = bytes(known_in).decode('ascii', errors='replace')
    full_flag = f"L3m0n{{{recovered}}}"
    print("\nrecovered flag body:", recovered)
    print(f"full flag: {full_flag}")

    # 3. Sanity check
    out, corrupt = vm_run(known_in)
    assert not corrupt, "VM corrupted during test"
    assert seasoning(out) == TARGET, "mismatch -- solver logic diverges from VM"
    print("\nVERIFIED: solver output matches TARGET exactly.")
