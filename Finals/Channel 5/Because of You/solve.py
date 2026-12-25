import os
import sys
import re
import argparse
import subprocess
import tempfile


def inspect_metadata(file_path: str):
    """Inspects file metadata using exiftool to find decoys and hints."""
    print(f"[*] Step 1: Inspecting metadata with exiftool on '{file_path}'...")
    res = subprocess.run(["exiftool", file_path], capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[!] Warning: exiftool failed: {res.stderr}")
        return None, None

    metadata = res.stdout
    comment_match = re.search(r"Comment\s*:\s*(.+)", metadata)
    hint_match = re.search(r"Hint\s*:\s*(.+)", metadata)

    decoy = comment_match.group(1).strip() if comment_match else None
    hint = hint_match.group(1).strip() if hint_match else None

    if decoy:
        print(f"[!] Planted Decoy Flag in metadata: {decoy}")
    if hint:
        print(f"[+] Found Hint in metadata: {hint}")

    return decoy, hint


def extract_with_steghide(file_path: str, passphrase: str) -> str:
    """Extracts hidden payload using steghide with the given passphrase."""
    print(f"[*] Step 2: Extracting payload with steghide using passphrase '{passphrase}'...")
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt") as tmp:
        tmp_path = tmp.name

    try:
        cmd = ["steghide", "extract", "-sf", file_path, "-p", passphrase, "-xf", tmp_path, "-f"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"steghide extract failed:\n{res.stderr}")

        with open(tmp_path, "r", encoding="utf-8", errors="replace") as f:
            flag = f.read().strip()
        return flag
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def main():
    parser = argparse.ArgumentParser(description="Because of You - CTF Audio Steganography Solver")
    parser.add_argument("file", nargs="?", default=None, help="Path to tRUe.wav")
    parser.add_argument("--passphrase", "-p", default="Elysia", help="Passphrase for steghide (default: Elysia)")

    args = parser.parse_args()

    # Locate input file
    file_path = args.file
    if not file_path:
        for candidate in ["tRUe.wav", os.path.join("..", "challenge_files", "tRUe.wav"), os.path.join("challenge_files", "tRUe.wav")]:
            if os.path.exists(candidate):
                file_path = candidate
                break

    if not file_path or not os.path.exists(file_path):
        print("[!] Error: Challenge file 'tRUe.wav' not found.")
        sys.exit(1)

    print("=" * 65)
    print("  Because of You - CTF Audio Steganography Solver")
    print("=" * 65)

    # 1. Metadata inspection
    decoy, hint = inspect_metadata(file_path)

    # 2. Extract payload
    flag = extract_with_steghide(file_path, args.passphrase)

    # 3. Output result
    print("=" * 65)
    print(f"[+] REAL FLAG RECOVERED: {flag}")
    print("=" * 65)


if __name__ == "__main__":
    main()
