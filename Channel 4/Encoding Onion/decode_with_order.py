#!/usr/bin/env python3
"""
Encoding Onion -- Pipeline-Order Decoder.

Decodes an Encoding Onion ciphertext using an ordered list of the
transformation pipeline stages (e.g. from GitHub or organizer reference).

Usage:
    python decode_with_order.py [output.txt] [order.txt]
"""
import argparse
import base64
import os
import re
import sys

# Precomputed 256-byte lookup tables for instant C-level bytes translation
_ROT13_TABLE = bytes(
    ((b - 65 + 13) % 26 + 65) if 65 <= b <= 90 else
    ((b - 97 + 13) % 26 + 97) if 97 <= b <= 122 else
    b
    for b in range(256)
)
_ROT47_TABLE = bytes(
    (33 + (b - 33 + 47) % 94) if 33 <= b <= 126 else b
    for b in range(256)
)


def rot13_bytes(data: bytes) -> bytes:
    return data.translate(_ROT13_TABLE)


def rot47_bytes(data: bytes) -> bytes:
    return data.translate(_ROT47_TABLE)


def b16_decode(data: bytes) -> bytes:
    return base64.b16decode(data.upper())


def b32_decode(data: bytes) -> bytes:
    return base64.b32decode(data)


def b32hex_decode(data: bytes) -> bytes:
    return base64.b32hexdecode(data)


def b64_decode(data: bytes) -> bytes:
    return base64.b64decode(data)


def b64url_decode(data: bytes) -> bytes:
    return base64.urlsafe_b64decode(data)


def a85_decode(data: bytes) -> bytes:
    return base64.a85decode(data)


def b85_decode(data: bytes) -> bytes:
    return base64.b85decode(data)


DECODERS = {
    "rot13":     rot13_bytes,
    "rot47":     rot47_bytes,
    "base16":    b16_decode,
    "base32":    b32_decode,
    "base32hex": b32hex_decode,
    "base64":    b64_decode,
    "base64url": b64url_decode,
    "ascii85":   a85_decode,
    "base85":    b85_decode,
}

NORMALIZE = {
    "rot13":     "rot13",
    "rot47":     "rot47",
    "base16":    "base16",
    "hex":       "base16",
    "base32":    "base32",
    "base32hex": "base32hex",
    "base64":    "base64",
    "base64url": "base64url",
    "ascii85":   "ascii85",
    "a85":       "ascii85",
    "base85":    "base85",
    "b85":       "base85",
}

FLAG_RE = re.compile(rb"^(?:L3m0n|flag)\{[a-zA-Z0-9_\-!@#$%^&*()+=?]+\}$")


def parse_order_file(path: str) -> list:
    """Parse an ordered transformation file into a list of canonical names."""
    chain = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Strip numbering prefix like '01.', '1.', '01:', '1 '
            m = re.match(r"^\d+[\.\:\-\)]?\s*(.+)$", line)
            if m:
                name_part = m.group(1).strip()
            else:
                name_part = line
            clean_key = name_part.lower().replace("-", "").replace("_", "").replace(" ", "")
            if clean_key in NORMALIZE:
                chain.append(NORMALIZE[clean_key])
            else:
                raise ValueError(f"Unknown encoding name '{name_part}' in {path}")
    return chain


def decode_with_order(ciphertext: bytes, chain: list, verbose: bool = False) -> bytes:
    """
    Given ciphertext and generation order, reverse the order and apply inverses.
    """
    cur = ciphertext.strip()
    rev_chain = list(reversed(chain))

    for i, step in enumerate(rev_chain, 1):
        if step not in DECODERS:
            raise ValueError(f"No decoder available for {step}")
        decoder = DECODERS[step]
        try:
            cur = decoder(cur)
        except Exception as e:
            raise RuntimeError(f"Failed reversing step {len(chain) - i + 1} ({step}): {e}") from e
        if verbose:
            print(f"Layer {i:3d}/100: reversed {step:<10} -> remaining size {len(cur)} bytes")

    return cur


def main():
    parser = argparse.ArgumentParser(description="Decode Encoding Onion using transformation order.")
    parser.add_argument("output", nargs="?", default="player/output.txt",
                        help="Path to output.txt (default: player/output.txt)")
    parser.add_argument("order", nargs="?", default="github_public/pipeline_spec.txt",
                        help="Path to order/spec file (default: github_public/pipeline_spec.txt)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print layer-by-layer decoding progress")
    args = parser.parse_args()

    if not os.path.exists(args.output):
        sys.exit(f"Error: Output file not found at {args.output}")
    if not os.path.exists(args.order):
        sys.exit(f"Error: Order file not found at {args.order}")

    data = open(args.output, "rb").read()
    chain = parse_order_file(args.order)

    if len(chain) != 100:
        print(f"[WARNING] Expected 100 layers, found {len(chain)} layers in {args.order}", file=sys.stderr)

    result = decode_with_order(data, chain, verbose=args.verbose)
    flag_str = result.decode("utf-8", errors="replace")

    print(f"\n[+] Successfully decoded {len(chain)} layers!")
    print(f"[+] Recovered plaintext: {flag_str}")

    if FLAG_RE.fullmatch(result):
        print("[+] Flag format verification: PASS")
        return 0
    else:
        print("[-] Flag format verification: FAIL", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
