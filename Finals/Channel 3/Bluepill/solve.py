import sys
import json
import math
import hashlib
from cryptography.hazmat.primitives import serialization


def xor_recover(data, password):
    key = hashlib.sha256(password.encode()).digest()
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def continued_fractions(e, n):
    while n:
        a = e // n
        yield a
        e, n = n, e - a * n


def convergents(cf):
    p0, p1 = 0, 1
    q0, q1 = 1, 0

    for a in cf:
        p = a * p1 + p0
        q = a * q1 + q0
        yield p, q
        p0, p1 = p1, p
        q0, q1 = q1, q


def wiener_attack(e, n):
    for k, d in convergents(continued_fractions(e, n)):
        if k == 0:
            continue

        numerator = e * d - 1
        if numerator % k:
            continue

        phi = numerator // k
        s = n - phi + 1
        discriminant = s * s - 4 * n

        if discriminant < 0:
            continue

        root = math.isqrt(discriminant)
        if root * root != discriminant or (s + root) % 2:
            continue

        p = (s + root) // 2
        q = (s - root) // 2

        if p * q == n:
            return d

    return None


def main():
    if len(sys.argv) != 4:
        print("Usage: tests/solve_player.py ARCHIVE PUBLIC_KEY PASSWORD")
        sys.exit(1)

    archive_path, public_key_path, password = sys.argv[1:]

    print("[1] Recovering XOR archive...")

    try:
        encrypted = open(archive_path, "rb").read()
        plaintext = xor_recover(encrypted, password)
        archive = json.loads(plaintext)
        if archive.get("format") != "ZION-RSA-ARCHIVE-1":
            raise ValueError("Unexpected archive format")
    except Exception:
        print("[-] Invalid archive or incorrect password")
        sys.exit(1)

    print("[+] Archive recovered")

    print("[2] Checking public key...")
    try:
        with open(public_key_path, "rb") as f:
            public_key = serialization.load_pem_public_key(f.read())

        public_numbers = public_key.public_numbers()
        n = int(archive["n"], 16)
        e = int(archive["e"], 16)
        c = int(archive["ciphertext"], 16)

        if public_numbers.n != n or public_numbers.e != e:
            raise ValueError("Public key mismatch")
    except Exception:
        print("[-] Public key does not match the recovered archive")
        sys.exit(1)

    print("[+] Public key matches")

    print("[3] Running Wiener's attack...")
    d = wiener_attack(e, n)

    if d is None:
        print("[-] Wiener's attack failed")
        sys.exit(1)

    print("[+] Private exponent recovered")
    print("[4] Decrypting RSA ciphertext...")

    message = pow(c, d, n)
    flag = message.to_bytes((message.bit_length() + 7) // 8, "big")

    print("[+] Decryption successful")
    print()
    print(flag.decode())


if __name__ == "__main__":
    main()
