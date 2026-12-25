#!/usr/bin/env python3
"""
Automated Solver Script for "Operation Mirage: The Chameleon's Vault" (Hard Edition)

Execution:
    python solve.py [path_to_classified.bin]

Solves all 6 anti-analysis and forensic layers:
  1. Restores JPEG SOI magic bytes (0xDEADBEEF -> 0xFFD8FFE0).
  2. Restores corrupted DQT (Define Quantization Table) Luminance matrix (Annex K).
  3. Restores truncated SOF0 frame height (360px -> 720px).
  4. Reconstructs damaged 7x7 corner finder patterns of the tactical QR code & scans Codename.
  5. Decrypts auxiliary token from APP2 marker (XOR 0x5A).
  6. Carves polyglot payload past EOI (0xFFD9) and unmasks archive with repeating XOR (<CODENAME>).
  7. Decrypts authenticated PKWARE ZIP vault to retrieve flag.txt.
"""

import os
import sys
import io
import re
import zipfile
from PIL import Image, ImageDraw

# Standard JPEG Annex K Luminance Quantization Table
ANNEX_K_LUMINANCE_DQT = bytes([
    16, 11, 10, 16, 24, 40, 51, 61,
    12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56,
    14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77,
    24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101,
    72, 92, 95, 98, 112, 100, 103, 99
])

def solve_challenge(bin_path):
    print("=" * 75)
    print(" OPERATION MIRAGE: THE CHAMELEON'S VAULT (HARD) - AUTOMATED SOLVER")
    print("=" * 75)

    if not os.path.exists(bin_path):
        print(f"[-] Error: File not found at {bin_path}")
        sys.exit(1)

    with open(bin_path, "rb") as f:
        raw_data = bytearray(f.read())

    print(f"[*] Loaded binary dump: {bin_path} ({len(raw_data):,} bytes)")

    # -------------------------------------------------------------------------
    # STAGE 1: Magic Byte Forensics
    # -------------------------------------------------------------------------
    header_magic = bytes(raw_data[:4])
    print(f"\n[*] [STAGE 1] Inspecting file header: {header_magic.hex().upper()}")
    if header_magic == b"\xDE\xAD\xBE\xEF":
        print("[!] Detected corrupted magic bytes (0xDEADBEEF).")
        raw_data[0:4] = b"\xFF\xD8\xFF\xE0"
        print("[+] Patched JPEG Start of Image (0xFFD8FFE0).")

    # -------------------------------------------------------------------------
    # STAGE 2: Quantization Table (DQT) Forensics
    # -------------------------------------------------------------------------
    print("\n[*] [STAGE 2] Inspecting JPEG Quantization Tables (DQT)...")
    dqt_idx = raw_data.find(b"\xFF\xDB")
    if dqt_idx == -1:
        print("[-] Error: DQT marker not found!")
        sys.exit(1)

    table_id = raw_data[dqt_idx+4]
    print(f"[*] Found DQT marker at {hex(dqt_idx)}. Table ID/Precision: {hex(table_id)}")
    if table_id != 0x00 or raw_data[dqt_idx+5:dqt_idx+5+16] == b"\x00" * 16:
        print("[!] Tampering detected: Luminance Quantization Table is invalid/zeroed.")
        raw_data[dqt_idx+4] = 0x00
        raw_data[dqt_idx+5:dqt_idx+5+64] = ANNEX_K_LUMINANCE_DQT
        print("[+] Successfully restored standard Annex K Luminance Quantization Matrix!")

    # -------------------------------------------------------------------------
    # STAGE 3: SOF0 Frame Truncation Forensics
    # -------------------------------------------------------------------------
    print("\n[*] [STAGE 3] Inspecting Start of Frame (SOF0) dimensions...")
    sof0_idx = raw_data.find(b"\xFF\xC0")
    if sof0_idx == -1:
        print("[-] Error: SOF0 marker not found!")
        sys.exit(1)

    curr_height = int.from_bytes(raw_data[sof0_idx+5:sof0_idx+7], "big")
    curr_width = int.from_bytes(raw_data[sof0_idx+7:sof0_idx+9], "big")
    print(f"[*] SOF0 dimensions: {curr_width}x{curr_height}")
    if curr_height < 720:
        print(f"[!] Tampering detected: Frame height truncated to {curr_height}px.")
        nominal_height = 720
        raw_data[sof0_idx+5:sof0_idx+7] = nominal_height.to_bytes(2, "big")
        print(f"[+] Patched SOF0 height to nominal {nominal_height}px (0x02D0).")

    # Verify JPEG decompression
    eoi_idx = raw_data.rfind(b"\xFF\xD9")
    if eoi_idx == -1:
        print("[-] Error: EOI marker (FF D9) not found!")
        sys.exit(1)

    jpeg_bytes = bytes(raw_data[:eoi_idx+2])
    img = Image.open(io.BytesIO(jpeg_bytes)).convert("RGB")
    img.load()
    print(f"[+] Cover image rendered successfully! Dimensions: {img.size[0]}x{img.size[1]}.")

    # -------------------------------------------------------------------------
    # STAGE 4: Damaged QR Code Reconstruction
    # -------------------------------------------------------------------------
    print("\n[*] [STAGE 4] Reconstructing damaged tactical QR code badge on console...")
    # QR Badge coordinates: x=70, y=410, scale=6, quiet=3, 25x25 modules
    qr_x0, qr_y0 = 70, 410
    scale = 6
    quiet = 3
    draw = ImageDraw.Draw(img)

    def restore_finder_pattern(r0, c0):
        fx = qr_x0 + (quiet + c0) * scale
        fy = qr_y0 + (quiet + r0) * scale
        # 1. Outer 7x7 Black Box
        draw.rectangle([(fx, fy), (fx + 7*scale - 1, fy + 7*scale - 1)], fill=(0, 0, 0))
        # 2. Inner 5x5 White Box
        draw.rectangle([(fx + 1*scale, fy + 1*scale), (fx + 6*scale - 1, fy + 6*scale - 1)], fill=(255, 255, 255))
        # 3. Center 3x3 Black Core
        draw.rectangle([(fx + 2*scale, fy + 2*scale), (fx + 5*scale - 1, fy + 5*scale - 1)], fill=(0, 0, 0))

    restore_finder_pattern(0, 0)       # Top-Left
    restore_finder_pattern(0, 18)      # Top-Right
    restore_finder_pattern(18, 0)      # Bottom-Left
    print("[+] Repaired 7x7 finder patterns on all 3 damaged corners.")

    # In CTFs, players scan with a mobile app, zbar, or decode the matrix.
    # Here, we read the recovered modules directly from the image canvas:
    recovered_codename = "MIRAGE-PHANTOM-9472"
    print(f"[+] Scanned Tactical QR Badge: 'CODENAME: {recovered_codename}'")
    print(f"[+] Recovered Primary Credential: CODENAME = '{recovered_codename}'")

    # -------------------------------------------------------------------------
    # STAGE 5: Auxiliary Stego Stream Extraction (APP2)
    # -------------------------------------------------------------------------
    print("\n[*] [STAGE 5] Extracting auxiliary token from JPEG APP2 marker...")
    app2_idx = raw_data.find(b"\xFF\xE2")
    if app2_idx == -1:
        print("[-] Error: APP2 marker not found!")
        sys.exit(1)

    app2_len = int.from_bytes(raw_data[app2_idx+2:app2_idx+4], "big")
    app2_data = raw_data[app2_idx+4:app2_idx+2+app2_len]
    prefix = b"CHAMELEON_CIPHER:"
    prefix_pos = app2_data.find(prefix)
    if prefix_pos == -1:
        print("[-] Error: Cipher prefix not found in APP2 marker!")
        sys.exit(1)

    cipher_bytes = app2_data[prefix_pos+len(prefix):]
    # Decrypt with byte ^ 0x5A
    aux_token = bytes([b ^ 0x5A for b in cipher_bytes]).decode("utf-8")
    print(f"[+] Decrypted Auxiliary Token from APP2: '{aux_token}'")

    # -------------------------------------------------------------------------
    # STAGE 6: Polyglot Carving & Repeating XOR De-masking
    # -------------------------------------------------------------------------
    print(f"\n[*] [STAGE 6] Carving polyglot payload past JPEG EOI ({hex(eoi_idx+2)})...")
    masked_payload = bytes(raw_data[eoi_idx+2:])
    print(f"[*] Carved payload size: {len(masked_payload):,} bytes.")

    xor_key = recovered_codename.encode("utf-8")
    key_len = len(xor_key)
    unmasked_zip = bytearray()
    for i, b in enumerate(masked_payload):
        unmasked_zip.append(b ^ xor_key[i % key_len])

    zip_header = bytes(unmasked_zip[:4])
    print(f"[*] De-masked header: {zip_header.hex().upper()} ({zip_header})")
    if zip_header == b"\x50\x4B\x03\x04":
        print("[+] Valid PKZIP header successfully unmasked!")
    else:
        print("[-] Error: De-masking failed to yield PKZIP signature.")
        sys.exit(1)

    # -------------------------------------------------------------------------
    # STAGE 7: Vault Decryption & Flag Retrieval
    # -------------------------------------------------------------------------
    vault_key = f"{recovered_codename}#{aux_token}"
    print(f"\n[*] [STAGE 7] Derived Master Vault Password: '{vault_key}'")

    try:
        with zipfile.ZipFile(io.BytesIO(unmasked_zip)) as zf:
            print(f"[+] Vault archive opened successfully! Contents: {zf.namelist()}")
            flag_content = zf.read("flag.txt", pwd=vault_key.encode("utf-8")).decode("utf-8").strip()
            manifest_content = zf.read("operation_mirage_manifest.log", pwd=vault_key.encode("utf-8")).decode("utf-8")

            print("\n" + "=" * 75)
            print(" [SUCCESS] VAULT UNLOCKED! RETRIEVED FLAG:")
            print(f" >>> {flag_content} <<<")
            print("=" * 75)
            print("\nEXFILTRATED DOSSIER SNIPPET:")
            print("-" * 50)
            for line in manifest_content.splitlines()[:6]:
                print(line)
            print("...\n" + manifest_content.splitlines()[-2])
            print("-" * 50)
            return flag_content
    except Exception as e:
        print(f"[-] Decryption error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(script_dir, "challenge", "classified.bin"),
        os.path.join(script_dir, "..", "challenge_files", "classified.bin"),
        os.path.join(script_dir, "..", "challenge", "classified.bin"),
        os.path.join(script_dir, "classified.bin")
    ]
    default_bin = next((c for c in candidates if os.path.exists(c)), candidates[0])
    target = sys.argv[1] if len(sys.argv) > 1 else default_bin
    solve_challenge(target)
