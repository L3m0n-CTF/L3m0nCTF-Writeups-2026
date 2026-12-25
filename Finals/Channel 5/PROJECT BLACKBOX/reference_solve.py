#!/usr/bin/env python3
"""
PROJECT BLACKBOX - reference solver (author side)

Solves the challenge the "intended" way: closed-form algebraic inversion of the
transformation the embedded bytecode implements.

Nothing is hard-coded that a player could not recover:
  * the obfuscation keystreams and the ISA are results of reverse engineering;
  * the scrambled alphabet, the T[] table and the expected state E[] are read
    out of the ELF at run time, not baked into this script;
  * the activation key is *computed*, and the flag comes from the binary.

Usage:
    python3 reference_solve.py [path-to-blackbox]
"""

import os
import subprocess
import sys

BASE36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# ---- recovered obfuscation parameters (from bb_runtime_init) --------------
IMG_KS_A, IMG_KS_B, IMG_KS_C = 0x3D, 0xA7, 0x1F
ALPH_KS_A, ALPH_KS_B = 0x5C, 0x13

# ---- recovered VM/program parameters -------------------------------------
SEED_STATE = 0x5A
MULT = 0x1B
IDX_MUL = 0x11
STATE_ROT = 3
STATE_XOR = 0x2D
N = 12
ADDR_T, ADDR_E, DATA_BASE = 0x40, 0x4C, 0x40


def rotl8(v, n):
    n &= 7
    v &= 0xFF
    return v if not n else ((v << n) | (v >> (8 - n))) & 0xFF


def rotr8(v, n):
    n &= 7
    v &= 0xFF
    return v if not n else ((v >> n) | (v << (8 - n))) & 0xFF


def img_ks(i):
    return ((IMG_KS_A * i + IMG_KS_B) ^ rotl8(IMG_KS_C, i & 7)) & 0xFF


def alph_ks(i):
    return (ALPH_KS_A + ALPH_KS_B * i) & 0xFF


# --------------------------------------------------------------------------
# blob recovery straight out of the ELF
# --------------------------------------------------------------------------
def find_vm_image(blob):
    """Scan for the XOR-obfuscated 'BBVM' container."""
    magic = b"BBVM"
    for off in range(len(blob) - 12):
        if all((blob[off + i] ^ img_ks(i)) == magic[i] for i in range(4)):
            hdr = bytes(blob[off + i] ^ img_ks(i) for i in range(12))
            code_len = int.from_bytes(hdr[4:6], "little")
            data_len = int.from_bytes(hdr[6:8], "little")
            total = 12 + code_len + data_len
            if off + total > len(blob):
                continue
            img = bytes(blob[off + i] ^ img_ks(i) for i in range(total))
            return off, img
    raise RuntimeError("VM image not found in binary")


def find_alphabet(blob):
    """Scan for the XOR-obfuscated scrambled base-36 alphabet."""
    want = sorted(BASE36)
    for off in range(len(blob) - 36):
        cand = bytes(blob[off + i] ^ alph_ks(i) for i in range(36))
        if sorted(cand.decode("latin-1")) == want:
            return off, cand.decode("ascii")
    raise RuntimeError("alphabet not found in binary")


def parse_image(img):
    code_len = int.from_bytes(img[4:6], "little")
    data_len = int.from_bytes(img[6:8], "little")
    entry = int.from_bytes(img[8:10], "little")
    data_base = int.from_bytes(img[10:12], "little")
    code = img[12:12 + code_len]
    data = img[12 + code_len:12 + code_len + data_len]
    return {"code": code, "data": data, "entry": entry, "data_base": data_base}


# --------------------------------------------------------------------------
# the transformation, recovered from the bytecode
# --------------------------------------------------------------------------
def forward(v, T):
    state = SEED_STATE
    out = []
    for i in range(N):
        x = v[i] ^ T[i]
        x = rotl8(x, (T[i] & 7) + 1)
        x = (x * MULT) & 0xFF
        x ^= state
        x = (x + i * IDX_MUL) & 0xFF
        out.append(x)
        state = rotl8((state + x) & 0xFF, STATE_ROT) ^ STATE_XOR
    return out


def invert(E, T):
    """Closed form.  Every step is a bijection on Z_256, so this is exact."""
    inv_mult = pow(MULT, -1, 256)
    state = SEED_STATE
    v = []
    for i in range(N):
        x = (E[i] - i * IDX_MUL) & 0xFF
        x ^= state
        x = (x * inv_mult) & 0xFF
        x = rotr8(x, (T[i] & 7) + 1)
        v.append(x ^ T[i])
        state = rotl8((state + E[i]) & 0xFF, STATE_ROT) ^ STATE_XOR
    return v, inv_mult


# --------------------------------------------------------------------------
def locate_binary(argv):
    if len(argv) > 1:
        return os.path.abspath(argv[1])
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in ("blackbox",
                 os.path.join(here, "blackbox"),
                 os.path.join(here, "..", "build", "blackbox"),
                 os.path.join(here, "..", "dist", "project-blackbox", "blackbox")):
        if os.path.isfile(cand):
            return os.path.abspath(cand)
    raise SystemExit("cannot find the blackbox binary; pass its path")


def main():
    path = locate_binary(sys.argv)
    blob = open(path, "rb").read()
    print("[*] target        : %s (%d bytes)" % (path, len(blob)))

    a_off, alph = find_alphabet(blob)
    print("[*] alphabet blob : file offset 0x%04X" % a_off)
    print("[*] alphabet      : %s" % alph)

    i_off, img = find_vm_image(blob)
    prog = parse_image(img)
    print("[*] VM image blob : file offset 0x%04X (%d bytes)" % (i_off, len(img)))
    print("[*] code          : %d bytes / %d instructions, entry=0x%04X"
          % (len(prog["code"]), len(prog["code"]) // 4, prog["entry"]))

    base = prog["data_base"]
    data = prog["data"]
    T = list(data[ADDR_T - base:ADDR_T - base + N])
    E = list(data[ADDR_E - base:ADDR_E - base + N])
    print("[*] T[]           : %s" % " ".join("%02x" % b for b in T))
    print("[*] E[]           : %s" % " ".join("%02x" % b for b in E))

    v, inv_mult = invert(E, T)
    print("[*] inv(0x%02X)     : 0x%02X  (mod 256)" % (MULT, inv_mult))
    print("[*] decoded v[]   : %s" % v)

    if any(n >= len(alph) for n in v):
        raise SystemExit("[!] inversion left the alphabet - model is wrong")
    if forward(v, T) != E:
        raise SystemExit("[!] round trip failed - model is wrong")
    print("[*] round trip    : forward(v) == E  OK")

    payload = "".join(alph[n] for n in v)
    key = "BBX{%s-%s-%s}" % (payload[0:4], payload[4:8], payload[8:12])
    print("[+] activation key: %s" % key)

    print("[*] submitting to the real binary ...")
    proc = subprocess.run([path], input=key + "\n", capture_output=True,
                          text=True, timeout=30)
    out = proc.stdout

    if "Activation successful" not in out:
        print(out, end="")
        raise SystemExit("[!] binary rejected the key")

    line = next((l.strip() for l in out.splitlines()
                 if l.strip().startswith("L3m0n{")), None)
    if not line:
        print(out, end="")
        raise SystemExit("[!] no flag in output")

    print("[+] binary accepted the key (exit %d)" % proc.returncode)
    print("[+] " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
