#!/usr/bin/env python3
"""
author/solve.py — Official author solver for PRESSURE COOKER.

Demonstrates safe, non-destructive, streaming traversal of the 100-level
nested ZIP chain without full recursive disk expansion.

Stops at depth 100, extracts `final/flag.txt`, validates format, and prints it.
"""

import io
import os
import sys
import zipfile

MAX_DEPTH = 100
MAX_EXTRACTION_CEILING = 100 * 1024 * 1024  # 100 MB safe processing limit
CHAIN_COMMENT = b"X-Pressure-Chain: active"


def solve(zip_path, verbose=False):
    if not os.path.exists(zip_path):
        raise FileNotFoundError(f"Challenge archive not found at: {zip_path}")

    with open(zip_path, "rb") as f:
        current_data = f.read()

    depth = 0
    total_bytes_processed = 0

    while True:
        depth += 1
        if depth > MAX_DEPTH:
            raise RuntimeError(f"Depth exceeded MAX_DEPTH ({depth} > {MAX_DEPTH})! Stopping.")

        total_bytes_processed += len(current_data)
        if total_bytes_processed > MAX_EXTRACTION_CEILING:
            raise RuntimeError(f"Safety ceiling breached: processed {total_bytes_processed} bytes > {MAX_EXTRACTION_CEILING}")

        zf = zipfile.ZipFile(io.BytesIO(current_data), "r")
        with zf:
            namelist = zf.namelist()

            # Check if we reached Level 100 with final target
            if "final/flag.txt" in namelist:
                if depth != 100:
                    raise RuntimeError(f"Flag found at unexpected depth {depth} (expected 100)!")
                flag_data = zf.read("final/flag.txt").decode("utf-8").strip()
                if not flag_data.startswith("L3m0n{") or not flag_data.endswith("}"):
                    raise ValueError(f"Recovered text is not in valid flag format: {flag_data}")
                if verbose:
                    print(f"[+] Reached Level {depth}: found final/flag.txt")
                return flag_data, depth

            # Search for next nested ZIP in the active chain
            next_zip_bytes = None
            next_zip_name = None
            for name in namelist:
                if name.endswith(".zip"):
                    candidate_bytes = zf.read(name)
                    try:
                        with zipfile.ZipFile(io.BytesIO(candidate_bytes), "r") as test_zf:
                            if test_zf.comment == CHAIN_COMMENT:
                                next_zip_name = name
                                next_zip_bytes = candidate_bytes
                                break
                    except Exception:
                        continue

            if not next_zip_bytes:
                raise RuntimeError(f"Level {depth}: could not identify next nested archive.")

            if verbose and (depth <= 3 or depth % 25 == 0 or depth >= 98):
                print(f"[*] Depth {depth:3d} -> next container: {next_zip_name}")

            # Advance to next layer, freeing previous buffer
            current_data = next_zip_bytes


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    default_challenge = os.path.join(root, "challenge", "pressure.zip")
    
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    verbose = "-v" in sys.argv or "--verbose" in sys.argv
    target = args[0] if args else default_challenge
    try:
        flag, depth = solve(target, verbose=verbose)
        print(f"SOLVED: Depth={depth} | Flag={flag}")
        return 0
    except Exception as e:
        print(f"SOLVER FAILED: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
