import subprocess
import binascii
import base64
import hashlib

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7

password = b"776511bba4b8b93e7df5768afbfc1a45f942b7735d913211"
key = hashlib.sha256(password).digest()

output = subprocess.check_output(
    [
        "tshark",
        "-r", "traffic.pcap",
        "-Y", "icmp.type == 8",
        "-T", "fields",
        "-e", "data.data"
    ],
    text=True
)

for i, line in enumerate(output.splitlines(), 1):

    payload = binascii.unhexlify(line.strip()).split(b"|")[2]

    raw = base64.b64decode(payload)

    iv = raw[:16]
    ciphertext = raw[16:]

    decryptor = Cipher(
        algorithms.AES(key),
        modes.CBC(iv)
    ).decryptor()

    padded = decryptor.update(ciphertext) + decryptor.finalize()

    unpadder = PKCS7(128).unpadder()

    plaintext = unpadder.update(padded) + unpadder.finalize()

    print(f"Fragment {i}: {plaintext.decode()}")