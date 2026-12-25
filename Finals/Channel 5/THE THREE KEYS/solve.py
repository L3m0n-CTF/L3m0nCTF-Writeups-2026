#!/usr/bin/env python3
"""
solve.py  —  CREATOR-ONLY reference solver for "The Three Keys"

This script solves the challenge using ONLY what a player would have:
    player_package/stage1/public.pem
    player_package/stage1/file1.enc
    player_package/stage2/file2.enc
    player_package/stage2/params.txt
    player_package/stage3/file3.bin
    player_package/stage3/metadata.txt

It performs its own RSA factoring (Pollard's rho) rather than reading
any secret values, to prove the challenge is solvable purely from the
distributed files.

Run:
    python3 solve.py
"""

import os
import re
import math
import hashlib
import base64

from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

HERE = os.path.dirname(os.path.abspath(__file__))
PLAYER_ROOT = os.path.abspath(os.path.join(HERE, "..", "player_package"))
STAGE1_DIR = os.path.join(PLAYER_ROOT, "stage1")
STAGE2_DIR = os.path.join(PLAYER_ROOT, "stage2")
STAGE3_DIR = os.path.join(PLAYER_ROOT, "stage3")


# --------------------------------------------------------------------------
# Shared helpers (mirrors of the generator's crypto primitives)
# --------------------------------------------------------------------------

def pkcs7_unpad(data, block_size):
    pad_len = data[-1]
    if pad_len < 1 or pad_len > block_size or len(data) < pad_len:
        raise ValueError("bad PKCS#7 padding")
    if data[-pad_len:] != bytes([pad_len]) * pad_len:
        raise ValueError("bad PKCS#7 padding")
    return data[:-pad_len]


def extended_gcd(a, b):
    if a == 0:
        return b, 0, 1
    g, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    return g, x, y


def modinv(a, m):
    g, x, _ = extended_gcd(a, m)
    if g != 1:
        raise ValueError("modular inverse does not exist")
    return x % m


def fermat_factor(n, max_iter=80_000_000):
    """
    Fermat's factorization method. Works well when n's two prime
    factors are close together (n = p*q, p and q both near sqrt(n)).
    Writes n = a^2 - b^2 = (a-b)(a+b) and searches for an a such that
    a^2 - n is a perfect square. Converges in roughly (p-q)^2 / (2*sqrt(n))
    steps -- fast when p and q are close, regardless of how large n is.
    """
    a = math.isqrt(n) + 1
    for _ in range(max_iter):
        b2 = a * a - n
        b = math.isqrt(b2)
        if b * b == b2:
            return a - b, a + b
        a += 1
    raise RuntimeError("Fermat factorization did not converge -- primes may not be close enough")


def aes_cbc_decrypt(ciphertext_bytes, key32, iv16):
    cipher = Cipher(algorithms.AES(key32), modes.CBC(iv16))
    decryptor = cipher.decryptor()
    padded = decryptor.update(ciphertext_bytes) + decryptor.finalize()
    return pkcs7_unpad(padded, 16)


def rsa_block_decrypt(ciphertext_bytes, n, d):
    n_bytes = (n.bit_length() + 7) // 8
    block_size = n_bytes - 1
    out = bytearray()
    for i in range(0, len(ciphertext_bytes), n_bytes):
        c_block = ciphertext_bytes[i:i + n_bytes]
        c = int.from_bytes(c_block, "big")
        m = pow(c, d, n)
        out += m.to_bytes(block_size, "big")
    return pkcs7_unpad(bytes(out), block_size)


# --------------------------------------------------------------------------
# STAGE 1 — factor n from public.pem, derive d, decrypt file1.enc
# --------------------------------------------------------------------------

def solve_stage1():
    print("=== STAGE 1: Weak RSA ===")

    with open(os.path.join(STAGE1_DIR, "public.pem"), "rb") as f:
        pubkey = load_pem_public_key(f.read())
    numbers = pubkey.public_numbers()
    n, e = numbers.n, numbers.e
    print(f"[*] n = {n}  ({n.bit_length()} bits)")
    print(f"[*] e = {e}")

    print("[*] Factoring n with Fermat's factorization method (p, q are close)...")
    p, q = fermat_factor(n)
    assert p * q == n
    print(f"[+] p = {p}")
    print(f"[+] q = {q}")

    phi = (p - 1) * (q - 1)
    d = modinv(e, phi)
    print(f"[+] d = {d}")

    with open(os.path.join(STAGE1_DIR, "file1.enc"), "rb") as f:
        ciphertext = f.read()

    plaintext = rsa_block_decrypt(ciphertext, n, d)
    text = plaintext.decode("utf-8")
    print("[+] Stage 1 plaintext recovered:\n")
    print(text)

    flag_part_1 = re.search(r"FLAG_PART_1=(\S+)", text).group(1)
    key_source = re.search(r"KEY_SOURCE=(\S+)", text).group(1)

    return flag_part_1, key_source


# --------------------------------------------------------------------------
# STAGE 2 — derive AES key from KEY_SOURCE, decrypt file2.enc
# --------------------------------------------------------------------------

def solve_stage2(key_source):
    print("\n=== STAGE 2: AES-256-CBC ===")

    with open(os.path.join(STAGE2_DIR, "params.txt")) as f:
        params = f.read()
    iv_hex = re.search(r"IV=([0-9a-fA-F]+)", params).group(1)
    iv16 = bytes.fromhex(iv_hex)
    print(f"[*] IV = {iv_hex}")

    key32 = hashlib.sha256(key_source.encode("utf-8")).digest()
    print(f"[*] AES key = SHA256({key_source!r}) = {key32.hex()}")

    with open(os.path.join(STAGE2_DIR, "file2.enc"), "rb") as f:
        ciphertext = f.read()

    plaintext = aes_cbc_decrypt(ciphertext, key32, iv16)
    text = plaintext.decode("utf-8")
    print("[+] Stage 2 plaintext recovered:\n")
    print(text)

    flag_part_2 = re.search(r"FLAG_PART_2=(\S+)", text).group(1)
    key3 = re.search(r"KEY3=(\S+)", text).group(1)

    return flag_part_2, key3


# --------------------------------------------------------------------------
# STAGE 3 — reverse, Base85-decode, AES decrypt
# --------------------------------------------------------------------------

def solve_stage3(key3):
    print("\n=== STAGE 3: Reverse + Base85 + AES-256-CBC ===")

    with open(os.path.join(STAGE3_DIR, "metadata.txt")) as f:
        meta = f.read()
    iv_hex = re.search(r"IV=([0-9a-fA-F]+)", meta).group(1)
    iv16 = bytes.fromhex(iv_hex)
    print(f"[*] IV = {iv_hex}")
    print("[*] ENCODING=BASE85, TRANSFORMATION=REVERSE (per metadata.txt)")

    with open(os.path.join(STAGE3_DIR, "file3.bin"), "rb") as f:
        reversed_b85 = f.read()

    b85 = reversed_b85[::-1]
    ciphertext = base64.b85decode(b85)

    key32 = hashlib.sha256(key3.encode("utf-8")).digest()
    print(f"[*] AES key = SHA256({key3!r}) = {key32.hex()}")

    plaintext = aes_cbc_decrypt(ciphertext, key32, iv16)
    text = plaintext.decode("utf-8")
    print("[+] Stage 3 plaintext recovered:\n")
    print(text)

    flag_part_3 = re.search(r"FLAG_PART_3=(\S+)", text).group(1)
    return flag_part_3


def main():
    flag_part_1, key_source = solve_stage1()
    flag_part_2, key3 = solve_stage2(key_source)
    flag_part_3 = solve_stage3(key3)

    final_flag = flag_part_1 + flag_part_2 + flag_part_3
    print("\n" + "=" * 50)
    print(f"[+] FINAL FLAG: {final_flag}")
    print("=" * 50)


if __name__ == "__main__":
    main()
