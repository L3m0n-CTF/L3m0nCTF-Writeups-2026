import json
import base64
import hashlib
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


PBKDF2_ITERATIONS = 100_000
CIPHERTEXT_FILE = Path(__file__).with_name("ciphertext.json")


def derive_key(secret, salt):

    if len(secret) != 32:
        raise ValueError("Secret must be exactly 32 digits")

    if not secret.isascii() or not secret.isdigit():
        raise ValueError("Secret must contain ASCII digits only")

    prehash = hashlib.sha256(
        b"HEPTAPOD|" +
        secret.encode("ascii") +
        b"|ARRIVAL"
    ).digest()

    return hashlib.pbkdf2_hmac(
        "sha256",
        prehash,
        salt,
        PBKDF2_ITERATIONS,
        dklen=32
    )


def decrypt(secret):

    with open(CIPHERTEXT_FILE, "r") as f:
        data = json.load(f)

    # Decode the opaque fields
    salt = base64.b64decode(data["a"])
    nonce = base64.b64decode(data["b"])
    ciphertext = base64.b64decode(data["c"])
    tag = base64.b64decode(data["d"])
    aad = base64.b64decode(data["e"])

    key = derive_key(secret, salt)

    aes = AESGCM(key)

    # cryptography expects ciphertext + authentication tag
    encrypted = ciphertext + tag

    plaintext = aes.decrypt(
        nonce,
        encrypted,
        aad
    )

    return plaintext


def main():

    secret = input("Enter 32-digit key: ").strip()

    try:

        plaintext = decrypt(secret)

        print("\n[+] Decryption successful")
        print("[+] Plaintext:")
        print(plaintext.decode())

    except Exception:

        print("\n[-] Decryption failed")
        print("[-] Invalid key or corrupted ciphertext")


if __name__ == "__main__":
    main()