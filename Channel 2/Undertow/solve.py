#!/usr/bin/env python3
"""
Undertow CTF Reference Solver
Recovers rotate_keys.sh revisions from the ext4 journal, rejects the planted .bak,
and derives the key to unseal /srv/ops/vault.bin.
"""
import hashlib
import os
import re
import subprocess
import sys
import tempfile

IMG = sys.argv[1] if len(sys.argv) > 1 else "../chal/nas-srv01.img"
if not os.path.exists(IMG):
    # Try looking in chal/ relative to current directory or solution directory
    for alt in ["chal/nas-srv01.img", "nas-srv01.img", "../chal/nas-srv01.img"]:
        if os.path.exists(alt):
            IMG = alt
            break

print(f"[*] Analyzing image: {IMG}")

def run_debugfs(cmd, raw_bytes=False):
    res = subprocess.run(["debugfs", "-R", cmd, IMG],
                         capture_output=True)
    if raw_bytes:
        return res.stdout
    return res.stdout.decode("utf-8", errors="replace")

# 1. Dump live filesystem metadata and artifacts
with tempfile.TemporaryDirectory() as tmpdir:
    hn_path = os.path.join(tmpdir, "hn")
    at_path = os.path.join(tmpdir, "at")
    vb_path = os.path.join(tmpdir, "vb")
    bak_path = os.path.join(tmpdir, "bak")

    run_debugfs(f"dump /etc/hostname {hn_path}")
    run_debugfs(f"dump /srv/ops/asset_tag.txt {at_path}")
    run_debugfs(f"dump /srv/ops/vault.bin {vb_path}")
    run_debugfs(f"dump /srv/ops/rotate_keys.sh.bak {bak_path}")

    with open(hn_path, "r", encoding="utf-8", errors="ignore") as f:
        host = f.read().strip()

    with open(at_path, "r", encoding="utf-8", errors="ignore") as f:
        asset_txt = f.read()

    with open(vb_path, "rb") as f:
        vault = f.read()

    with open(bak_path, "r", encoding="utf-8", errors="ignore") as f:
        bak_txt = f.read()

m_serial = re.search(r"^Chassis-Serial:\s*(\S+)", asset_txt, re.M)
m_rack = re.search(r"^Rack-Asset:\s*(\S+)", asset_txt, re.M)

if not m_serial:
    sys.exit("[-] Could not find Chassis-Serial in asset_tag.txt")

serial = m_serial.group(1)
rack = m_rack.group(1) if m_rack else "UNKNOWN"

print(f"[*] Hostname       : {host}")
print(f"[*] Chassis-Serial : {serial}")
print(f"[*] Rack-Asset     : {rack} (decoy serial)")

# 2. Inspect the planted .bak timestamps
print("\n[*] Inspecting /srv/ops/rotate_keys.sh.bak inode timestamps:")
stat_out = run_debugfs("stat /srv/ops/rotate_keys.sh.bak")
for line in stat_out.splitlines():
    if any(k in line for k in ("ctime:", "atime:", "mtime:", "crtime:")):
        print(f"    {line.strip()}")

m_bak_salt = re.search(r'SALT="?([0-9a-f]{24})"?', bak_txt)
bak_salt = m_bak_salt.group(1) if m_bak_salt else ""
print(f"[*] Planted .bak salt : {bak_salt}")

# 3. Dump the ext4 journal (inode 8) and extract revisions
print("\n[*] Extracting journal via `debugfs -R 'logdump -acO'` and inode <8>...")
journal = run_debugfs("logdump -acO")

# Also dump raw journal inode <8> to be thorough
with tempfile.NamedTemporaryFile(delete=False) as j_tmp:
    j_tmp_path = j_tmp.name
run_debugfs(f"dump <8> {j_tmp_path}")
try:
    with open(j_tmp_path, "rb") as f:
        journal_raw = f.read().decode("latin-1", errors="replace")
except Exception:
    journal_raw = ""
finally:
    if os.path.exists(j_tmp_path):
        os.unlink(j_tmp_path)

combined_journal_text = journal + "\n" + journal_raw

# Extract candidate salts from the journal
salts_with_pos = []
for m in re.finditer(r'SALT="?([0-9a-f]{24})"?', combined_journal_text):
    salts_with_pos.append((m.start(), m.group(1)))

seen = set()
ordered_salts = []
for pos, s in salts_with_pos:
    if s not in seen:
        seen.add(s)
        ordered_salts.append(s)

print(f"[*] Discovered {len(ordered_salts)} distinct revision salts in journal:")
for idx, s in enumerate(ordered_salts, 1):
    print(f"    Revision {idx}: {s}")

# Try decryption helper (supports cryptography, pycryptodome, or openssl CLI)
def aes_cbc_decrypt(ciphertext, key_bytes, iv_bytes):
    # Try cryptography library
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        cipher = Cipher(algorithms.AES(key_bytes), modes.CBC(iv_bytes))
        decryptor = cipher.decryptor()
        plain = decryptor.update(ciphertext) + decryptor.finalize()
        pad = plain[-1]
        if 1 <= pad <= 16 and plain[-pad:] == bytes([pad]) * pad:
            return plain[:-pad]
    except ImportError:
        pass

    # Try Crypto / pycryptodome
    try:
        from Crypto.Cipher import AES
        cipher = AES.new(key_bytes, AES.MODE_CBC, iv_bytes)
        plain = cipher.decrypt(ciphertext)
        pad = plain[-1]
        if 1 <= pad <= 16 and plain[-pad:] == bytes([pad]) * pad:
            return plain[:-pad]
    except ImportError:
        pass

    # Fallback to openssl CLI
    try:
        with tempfile.NamedTemporaryFile(delete=False) as tf_in:
            tf_in.write(ciphertext)
            tf_in_name = tf_in.name
        key_hex = key_bytes.hex()
        iv_hex = iv_bytes.hex()
        proc = subprocess.run(
            ["openssl", "enc", "-d", "-aes-256-cbc", "-K", key_hex, "-iv", iv_hex, "-in", tf_in_name],
            capture_output=True
        )
        os.unlink(tf_in_name)
        if proc.returncode == 0:
            return proc.stdout
    except Exception:
        pass

    return None

def attempt_unseal(salt_candidate, test_serial):
    key_hex = hashlib.sha256(f"{host}:{test_serial}:{salt_candidate}".encode("utf-8")).hexdigest()[:64]
    iv_hex = hashlib.md5(test_serial.encode("utf-8")).hexdigest()[:32]
    key_bytes = bytes.fromhex(key_hex)
    iv_bytes = bytes.fromhex(iv_hex)
    return aes_cbc_decrypt(vault, key_bytes, iv_bytes)

# 4. Test candidates
print("\n[*] Testing candidate salts against vault.bin...")

# Test planted salt with Chassis-Serial
plain_bak = attempt_unseal(bak_salt, serial)
print(f"[*] Testing planted .bak salt ({bak_salt}): {'SUCCESS' if plain_bak else 'FAILED (wrong salt)'}")

# Test authoritative/journal candidates in reverse chronological order (newest first)
candidates = ordered_salts[::-1]
solved_flag = None

for salt in candidates:
    print(f"[*] Testing journal salt {salt}...")
    plain = attempt_unseal(salt, serial)
    if plain and b"L3M0N{" in plain:
        print(f"[+] SUCCESS! Authoritative salt: {salt}")
        flag_match = re.search(rb"L3M0N\{[^}]+\}", plain)
        if flag_match:
            solved_flag = flag_match.group(0).decode("utf-8")
            print(f"[+] Plaintext unsealed:\n{plain.decode('utf-8', errors='replace')}")
            print(f"\n[+] FLAG: {solved_flag}")
            break

if not solved_flag:
    sys.exit("[-] Could not unseal vault.bin with any salt candidate.")
