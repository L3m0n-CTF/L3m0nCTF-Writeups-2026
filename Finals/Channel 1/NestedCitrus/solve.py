
#!/usr/bin/env python3
import subprocess
import re
from pathlib import Path

RK = b"citrus-outer"
BASE = Path(__file__).resolve().parent
BIN = BASE / "nested"

def rc4(key, data):
    S = list(range(256))
    j = 0

    for i in range(256):
        j = (j + S[i] + key[i % len(key)]) & 255
        S[i], S[j] = S[j], S[i]

    i = j = 0
    out = bytearray()

    for b in data:
        i = (i + 1) & 255
        j = (j + S[i]) & 255
        S[i], S[j] = S[j], S[i]
        out.append(b ^ S[(S[i] + S[j]) & 255])

    return bytes(out)

if not BIN.is_file():
    raise SystemExit("Binary 'nested' not found beside solve.py")

raw = BIN.read_bytes()

# Locate the encrypted inner program in the binary
prefix = bytes.fromhex("79f5ce8ddc906c7571daad7a59176045")
offset = raw.find(prefix)

if offset < 0:
    raise SystemExit("Encrypted program not found in binary")

enc_prog = raw[offset:offset + 193]

if len(enc_prog) != 193:
    raise SystemExit("Could not extract complete encrypted program")

# Decrypt the inner program
inner = rc4(RK, enc_prog)

# Extract comparison targets
tgt = []
pc = 0

while pc < len(inner):
    op = inner[pc]
    pc += 1

    if op == 0x1F:
        break
    elif op in (0x10, 0x11, 0x13, 0x15):
        pass
    elif op == 0x12:
        pc += 1
    elif op == 0x14:
        tgt.append(inner[pc])
        pc += 1
    else:
        raise SystemExit(f"Unknown opcode: {op:#x}")
else:
    raise SystemExit("END opcode not found")

if len(tgt) != 24:
    raise SystemExit(f"Expected 24 targets, got {len(tgt)}")

# Recover serial sequentially
prev = 0xC3
serial = bytearray()

for i, t in enumerate(tgt):
    ch = ((t - i * 7) & 255) ^ prev
    serial.append(ch)
    prev = t

print("Recovered SERIAL:", serial.decode("ascii"))

# Verify against the actual binary
result = subprocess.run(
    [str(BIN)],
    input=serial + b"\n",
    capture_output=True,
    timeout=5
)

output = result.stdout.decode(errors="replace")
print("\nBinary output:")
print(output.strip())

match = re.search(r"L3m0n\{[0-9a-fA-F]{32}\}", output)

if result.returncode != 0 or not match:
    raise SystemExit("Binary verification failed")

print("\nFLAG:", match.group(0))
