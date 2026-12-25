#!/usr/bin/env python3
"""
Reference solver for MC GEO-TRACKER (Minec).

Submits 10 exact coordinates from Herm.txt to /api/verify using a persistent
HTTP cookie session, then retrieves the dynamic flag from /api/flag.

Usage:
    python solve.py [BASE_URL]
Example:
    python solve.py http://127.0.0.1:5000
"""

import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.request


def load_coordinates(herm_path: str):
    coords = []
    with open(herm_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) >= 3:
                coords.append((f"2026-09-19_{parts[0]}.png", int(parts[1]), int(parts[2])))
    return coords


def main():
    base_url = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000").rstrip("/")
    herm_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Herm.txt")
    coords = load_coordinates(herm_path)
    if len(coords) < 10:
        raise RuntimeError(f"Expected at least 10 coordinates in {herm_path}, found {len(coords)}")

    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

    # Initialize session
    opener.open(f"{base_url}/").read()

    # Submit first 10 coordinates
    for idx, (img_name, x, z) in enumerate(coords[:10], start=1):
        payload = json.dumps({"image": img_name, "x": x, "z": z}).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/api/verify",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with opener.open(req) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        if not result.get("correct"):
            raise RuntimeError(f"Failed verification for {img_name} ({x}, {z}): {result}")
        print(f"[{idx}/10] Verified {img_name} -> ({x}, {z}), completed={result.get('completed_count')}")

    # Fetch dynamic flag
    with opener.open(f"{base_url}/api/flag") as resp:
        flag_data = json.loads(resp.read().decode("utf-8"))

    if not flag_data.get("success"):
        raise RuntimeError(f"Failed to retrieve flag: {flag_data}")

    print(f"[+] Dynamic Flag: {flag_data['flag']}")


if __name__ == "__main__":
    main()
