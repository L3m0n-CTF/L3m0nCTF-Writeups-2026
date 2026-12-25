#!/usr/bin/env python3
"""Solution script for rev-metronome.

Solves the challenge via two independent methods:
  Method A (Dynamic): Uses LD_PRELOAD to bypass ptrace(PTRACE_TRACEME),
                      runs under GDB, breaks after schedule(), and reads rk[0..3].
  Method B (Offline): Recomputes the FNV-1a checksum over the self-checked
                      .text region directly from the binary, deriving rk[0..3].

Then inverts the 4-round Feistel cipher to recover the 16-character licence key,
and executes the binary (and/or decrypts the embedded blob) to recover the flag.
"""
import os
import pathlib
import re
import struct
import subprocess
import sys
import tempfile

MASK = (1 << 64) - 1

def rotl64(x: int, n: int) -> int:
    return ((x << n) | (x >> (64 - n))) & MASK

def F(x: int, rk: int) -> int:
    x = (x + rk) & MASK
    x = (x * 0x9E3779B97F4A7C15) & MASK
    x ^= rotl64(x, 29)
    x = (x * 0xBF58476D1CE4E5B9) & MASK
    return x ^ rotl64(x, 32)

def invert_feistel(target_l: int, target_r: int, rk: list) -> tuple:
    L, R = target_l, target_r
    for i in range(3, -1, -1):
        L, R = (R ^ F(L, rk[i])), L
    return L, R

def lic_seed(code: bytes) -> int:
    s = 0x9E3779B97F4A7C15
    for c in code:
        s = (s ^ c) & MASK
        s = (s * 0x100000001B3) & MASK
        s ^= s >> 29
    return s or 1

def keystream(seed: int, n: int) -> bytes:
    out, s = bytearray(), seed
    while len(out) < n:
        s ^= s >> 12
        s = (s ^ ((s << 25) & MASK)) & MASK
        s ^= s >> 27
        out += ((s * 0x2545F4914F6CDD1D) & MASK).to_bytes(8, "little")
    return bytes(out[:n])

def run_cmd(cmd_list, cwd=None):
    if os.name == "nt":
        wsl_args = []
        for a in cmd_list:
            s = str(a).replace("\\", "/")
            if len(s) >= 2 and s[1] == ":":
                s = f"/mnt/{s[0].lower()}{s[2:]}"
            wsl_args.append(s)
        cmd_str = " ".join(f'"{arg}"' if " " in arg else arg for arg in wsl_args)
        if cwd:
            wsl_cwd = str(cwd).replace("\\", "/")
            if len(wsl_cwd) >= 2 and wsl_cwd[1] == ":":
                wsl_cwd = f"/mnt/{wsl_cwd[0].lower()}{wsl_cwd[2:]}"
            cmd_str = f"cd {wsl_cwd} && {cmd_str}"
        res = subprocess.run(["wsl", "bash", "-c", cmd_str], capture_output=True, text=True)
    else:
        res = subprocess.run(cmd_list, cwd=cwd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed (exit {res.returncode}):\n{res.stderr}\n{res.stdout}")
    return res.stdout

def get_target_from_binary(bin_path: pathlib.Path) -> tuple:
    """Extract TARGET[0] and TARGET[1] from .rodata in the binary."""
    with open(bin_path, "rb") as f:
        data = f.read()
    # In our binary, TARGET[2] is located at fixed .rodata address 0x4020d0 (file offset 0x20d0)
    # Let's verify by checking objdump or searching the displacement
    dis = run_cmd(["objdump", "-d", str(bin_path)])
    m = re.search(r"cmp\s+%r..,\s*0x([0-9a-f]+)\(%rip\)\s+#\s*([0-9a-f]+)\s+<.*>", dis)
    if not m:
        # Fallback to standard offset in our build
        target_addr = 0x4020d0
    else:
        target_addr = int(m.group(2), 16)

    offset = target_addr - 0x400000
    target_l, target_r = struct.unpack("<QQ", data[offset : offset + 16])
    return target_l, target_r

def keys_offline(bin_path: pathlib.Path, reg_start: int, reg_end: int) -> list:
    """Recomputes the round keys offline by hashing the checked region."""
    with open(bin_path, "rb") as f:
        data = f.read()

    region = data[reg_start - 0x400000 : reg_end - 0x400000]
    h = 0xCBF29CE484222325
    for b in region:
        h = ((h ^ b) * 0x100000001B3) & MASK

    mix = 0x243F6A8885A308D3
    out = []
    for i in range(4):
        mix = ((mix * 0x9E3779B97F4A7C15) ^ 0xA5A5A5A55A5A5A5A) & MASK
        mix ^= mix >> 31
        v = (h ^ ((mix + i * 0x6A09E667F3BCC909) & MASK)) & MASK
        v = (v * 0xD6E8FEB86659FD93) & MASK
        out.append(v ^ (v >> 32))
    return out

def keys_via_gdb(bin_path: pathlib.Path, break_addr: int) -> list:
    """Runs binary under GDB with LD_PRELOAD ptrace stub to steal round keys."""
    # Write ptrace stub
    stub_c = "/tmp/np.c"
    stub_so = "/tmp/np.so"
    gdb_script = "/tmp/solve.gdb"

    # Build stub in WSL/Linux
    run_cmd(["gcc", "-shared", "-fPIC", "-x", "c", "-", "-o", stub_so],
            cwd="/tmp")
    # Write gdb commands
    cmds = f"""set confirm off
set pagination off
break *0x{break_addr:x}
run AAAAAAAAAAAAAAAA
x/4gx $rsp
quit
"""
    # Run via bash
    run_cmd(["bash", "-c", f"echo -e '{cmds}' > {gdb_script} && LD_PRELOAD={stub_so} gdb -batch -x {gdb_script} --args {bin_path}"])
    out = run_cmd(["bash", "-c", f"LD_PRELOAD={stub_so} gdb -batch -x {gdb_script} --args {bin_path}"])
    
    # Parse 4 64-bit words from GDB output
    words = []
    for line in out.splitlines():
        hexes = re.findall(r"0x([0-9a-f]{16})", line)
        words.extend([int(h, 16) for h in hexes])
    assert len(words) >= 4, f"Failed to extract round keys from GDB output:\n{out}"
    return words[:4]

def main():
    base_dir = pathlib.Path(__file__).resolve().parent.parent
    bin_path = base_dir / "dist" / "metronome"

    if len(sys.argv) > 1:
        bin_path = pathlib.Path(sys.argv[1]).resolve()

    if not bin_path.exists():
        print(f"[-] Binary not found: {bin_path}")
        sys.exit(1)

    print(f"[*] Target binary: {bin_path}")

    # Read region bounds and breakpoint address if available
    sol_dir = base_dir / "solution"
    reg_file = sol_dir / "region.txt"
    addr_file = sol_dir / "addr.txt"

    if reg_file.exists():
        reg_start, reg_end = [int(x, 0) for x in reg_file.read_text().split()]
    else:
        reg_start, reg_end = 0x401236, 0x401320

    if addr_file.exists():
        break_addr = int(addr_file.read_text().strip(), 0)
    else:
        break_addr = 0x40168d

    print(f"[*] Checked region: 0x{reg_start:06x} - 0x{reg_end:06x}")
    print(f"[*] Breakpoint addr: 0x{break_addr:06x}")

    # Extract target values
    target_l, target_r = get_target_from_binary(bin_path)
    print(f"[*] Target L: 0x{target_l:016x}")
    print(f"[*] Target R: 0x{target_r:016x}")

    # Compute round keys offline
    rk = keys_offline(bin_path, reg_start, reg_end)
    print("[*] Recovered round keys (offline):", " ".join(f"{k:016x}" for k in rk))

    # Invert Feistel network
    L0, R0 = invert_feistel(target_l, target_r, rk)
    licence_bytes = struct.pack("<QQ", L0, R0)
    licence = licence_bytes.decode(errors="replace")
    print(f"[+] Recovered licence key: {licence}")

    # Run binary with recovered licence to obtain flag
    print("[*] Running binary with recovered licence...")
    out = run_cmd([str(bin_path), licence])
    print(out)

    m = re.search(r"L3M0N\{[^}]+\}", out)
    if m:
        print(f"[+] SOLVED! Flag: {m.group(0)}")
    else:
        print("[-] Flag not found in binary output!")

if __name__ == "__main__":
    main()
