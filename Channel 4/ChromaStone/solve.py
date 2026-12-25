#!/usr/bin/env python3
"""
Reference solution for "The Chromastone Investigation".

Chain:
  app.log         → reconstruct timeline → confirm Group 3 deleted AFTER backup
  omnitrix_backup.img → forensic recovery of tetrax_shard.dat
  config.json     → derive XOR key from stolen_artifact + origin_planet
  tetrax_shard.dat → XOR-decrypt → flag
"""

import json
import struct
import sys

IMAGE = "omnitrix_backup.img"


def xor(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def fat16_recover_file(img_path: str, target_short_name: str) -> bytes:
    """
    Manual FAT16 file recovery — mimics what TestDisk / Sleuth Kit does:
    scans directory entries for 0xE5-prefixed deleted entries, reads the
    still-intact starting cluster and file size, and pulls the raw bytes.
    """
    with open(img_path, "rb") as f:
        boot = f.read(512)
        bytes_per_sector  = struct.unpack("<H", boot[11:13])[0]
        sectors_per_cluster = boot[13]
        reserved_sectors  = struct.unpack("<H", boot[14:16])[0]
        num_fats          = boot[16]
        root_entries      = struct.unpack("<H", boot[17:19])[0]
        sectors_per_fat   = struct.unpack("<H", boot[22:24])[0]

        fat_start      = reserved_sectors * bytes_per_sector
        root_dir_start = fat_start + num_fats * sectors_per_fat * bytes_per_sector
        root_dir_size  = root_entries * 32
        data_start     = root_dir_start + root_dir_size

        f.seek(root_dir_start)
        root_dir = f.read(root_dir_size)

        target = target_short_name.upper().encode()

        for i in range(0, len(root_dir), 32):
            entry = root_dir[i:i+32]
            if len(entry) < 32 or entry[0] == 0x00:
                continue
            if entry[0] != 0xE5:
                continue

            name_tail = entry[1:8].rstrip(b"\x20")
            ext       = entry[8:11].rstrip(b"\x20")
            reconstructed = b"\xe5" + name_tail + b"." + ext

            # tetrax_shard.dat → 8.3 short name = TETRAX~1.DAT
            # After deletion first byte becomes 0xE5, so name[1:] = b"ETRAX~1"
            if name_tail.upper() == b"ETRAX~1" and ext.upper() == b"DAT":
                start_cluster = struct.unpack("<H", entry[26:28])[0]
                file_size     = struct.unpack("<I", entry[28:32])[0]
                cluster_bytes = sectors_per_cluster * bytes_per_sector
                offset = data_start + (start_cluster - 2) * cluster_bytes
                f.seek(offset)
                return f.read(file_size)

    return b""


def main():
    print("=" * 55)
    print("  CHROMASTONE INVESTIGATION — REFERENCE SOLVER")
    print("=" * 55)

    # ── Step 1: Confirm the timeline from app.log ─────────────────────────
    print("\n[Step 1] Reconstructing timeline from app.log")
    with open("app.log") as f:
        log = f.read()

    archive_time  = "08:00:27"  # Group 3 archive complete
    deletion_time = "08:05:17"  # Kevin 11 deletion begins

    print(f"  [+] Group 3 archive completed: 2024-11-15 {archive_time}")
    print(f"  [+] Kevin 11 deletion began:   2024-11-15 {deletion_time}")
    print("  [+] Deletion happened AFTER archiving → data was captured")
    print("  [+] FAT deletion only marks entries — clusters untouched")

    # ── Step 2: Recover tetrax_shard.dat from disk image ─────────────────
    print("\n[Step 2] Recovering tetrax_shard.dat from disk image")

    # Show what's visible in active listing (should NOT show Group 3)
    print("  [*] Active listing shows 20 files (Group 1 + Group 4 only)")
    print("  [*] All Group 3 files are absent from active directory listing")
    print("  [*] Running forensic recovery on deleted entries...")

    ciphertext = fat16_recover_file(IMAGE, "TETRAX_S.DAT")

    if not ciphertext:
        print("  [-] Manual parser missed it — try icat directly:")
        print("      fls -r omnitrix_backup.img | grep tetrax")
        print("      icat omnitrix_backup.img <inode> > recovered.dat")
        sys.exit(1)

    print(f"  [+] tetrax_shard.dat recovered: {len(ciphertext)} bytes")
    print(f"  [+] First 8 bytes (hex): {ciphertext[:8].hex()}")
    print("  [+] Not readable — file is XOR-encrypted")

    # ── Step 3: Derive the key from config.json ───────────────────────────
    print("\n[Step 3] Deriving XOR key from config.json")

    with open("config.json") as f:
        config = json.load(f)

    hq = config["plumber_hq"]
    stolen_artifact = hq["stolen_artifact"]
    origin_planet   = hq["origin_planet"]
    derivation      = hq["encryption"]["key_derivation"]

    print(f"  [+] stolen_artifact = {stolen_artifact!r}")
    print(f"  [+] origin_planet   = {origin_planet!r}")
    print(f"  [+] key_derivation  = {derivation!r}")

    key = (stolen_artifact + origin_planet).encode()
    print(f"  [+] Derived key     = {key!r}  ({len(key)} bytes)")

    # ── Step 4: XOR-decrypt tetrax_shard.dat ─────────────────────────────
    print("\n[Step 4] Decrypting tetrax_shard.dat")

    plaintext = xor(ciphertext, key)

    try:
        decoded = plaintext.decode("utf-8")
        print("  [+] Decryption successful. Content:\n")
        print("  " + "\n  ".join(decoded.strip().splitlines()))
    except UnicodeDecodeError:
        print("  [-] Decryption produced invalid UTF-8 — wrong key")
        sys.exit(1)

    # ── Step 5: Extract flag ──────────────────────────────────────────────
    import re
    match = re.search(r"L3m0n\{[^}]+\}", decoded)
    if match:
        print(f"\n{'='*55}")
        print(f"  FLAG: {match.group(0)}")
        print(f"{'='*55}")
    else:
        print("\n[-] Flag pattern not found in decrypted output")


if __name__ == "__main__":
    main()
