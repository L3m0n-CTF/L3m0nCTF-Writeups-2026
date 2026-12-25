"""Live-verified solve script for The Watcher's Cipher.

ECDSA nonce-reuse attack: collect signed messages from the oracle until
two share the same r (meaning the same nonce k was reused), solve for k
algebraically, back-substitute for the private key d, then forge a
signature over the reserved unlock message and submit it.

Usage: python solve.py [http://host:port]
Needs: pip install requests
"""
import sys

import requests

sys.path.insert(0, ".")  # so `import ecc` works when run from this directory
import ecc

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8020"
UNLOCK_MESSAGE = b"I-AM-AUTHORIZED-TO-OPEN-THE-VAULT"


def sign_request(message):
    r = requests.post(f"{BASE}/sign", json={"message": message}, timeout=10)
    return r.json()


def get_pubkey():
    data = requests.get(f"{BASE}/pubkey", timeout=10).json()
    Q = (int(data["Q"]["x"], 16), int(data["Q"]["y"], 16))
    return Q


print(">>> fetching the Watcher's public key")
Q = get_pubkey()
print(f"    Q = {Q}\n")

print(">>> collecting a batch of signed messages")
collected = []
for i in range(8):  # comfortably more than one K_REUSE_BATCH (5)
    msg = f"query {i}: what is the price of gold on Zenn-La"
    resp = sign_request(msg)
    r, s = int(resp["r"], 16), int(resp["s"], 16)
    e = ecc.hash_to_int(msg.encode())
    collected.append((msg, e, r, s))
    print(f"    [{i}] r={hex(r)[:16]}...")

print("\n>>> looking for two signatures sharing the same r (reused k)")
pair = None
for i in range(len(collected)):
    for j in range(i + 1, len(collected)):
        if collected[i][2] == collected[j][2]:
            pair = (collected[i], collected[j])
            break
    if pair:
        break

if pair is None:
    print("No collision found in this batch -- run again (batches rotate).")
    sys.exit(1)

(m1, e1, r, s1), (m2, e2, _, s2) = pair
print(f"    collision: {m1!r} and {m2!r} share r={hex(r)}\n")

print(">>> recovering the nonce k and the private key d")
k = ecc.recover_nonce(e1, s1, e2, s2)
d = ecc.recover_private_key(e1, r, s1, k)
print(f"    k = {hex(k)}")
print(f"    d = {hex(d)}\n")

print(">>> confirming the recovered key against the oracle's public key")
Q_check = ecc.scalar_mult(d, ecc.G)
assert Q_check == Q, "recovered private key does not match the oracle's public key!"
print("    confirmed: d*G == Q\n")

print(">>> forging a signature over the reserved unlock message")
forged_r, forged_s = ecc.sign(UNLOCK_MESSAGE, d, ecc.random_nonce())
print(f"    r={hex(forged_r)}\n    s={hex(forged_s)}\n")

print(">>> submitting to /unlock")
resp = requests.post(f"{BASE}/unlock", json={"r": hex(forged_r), "s": hex(forged_s)}, timeout=10)
data = resp.json()
print(f"    {data}")

if data.get("flag"):
    print(f"\nFLAG FOUND: {data['flag']}")
    sys.exit(0)

sys.exit(1)
