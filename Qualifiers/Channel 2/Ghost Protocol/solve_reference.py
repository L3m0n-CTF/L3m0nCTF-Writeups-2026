"""Independent reference solver for Ghost_Protocol.

Operates only on a downloaded capture.pcap -- it does not import
generate.py and never sees the server secret, matching exactly what a
participant does.

The path
--------
1. Read the capture and keep only DNS *queries* (qr == 0). Responses echo
   the question section, so counting them too would double every payload.
2. Group queries by the domain under which they were made. Six domains
   carry queries whose leading label is a long, high-entropy, base32-
   shaped blob; the rest is ordinary browsing.
3. Within a group, the leading labels are base32. Decoding them is only
   half the job: capture order is not payload order. The DNS transaction
   ID of each query is a contiguous run, and that is the sequence number.
   Keying a dict on it both orders the payloads and absorbs the
   retransmitted duplicates for free.
4. The reassembled bytes are not text. They are XOR'd against a short
   repeating key that is nowhere in the capture, so recover it by
   crib-dragging the one thing every flag starts with -- `L3m0n{`.
   The crib is longer than the key, so it both yields the key and
   confirms its length, because the wrapped position has to agree.
5. Exactly one of the six domains produces a fully printable result that
   starts `L3m0n{` and ends `}`.
"""
import base64
import sys
from collections import defaultdict

from scapy.all import rdpcap, DNS, DNSQR

CRIB = b"L3m0n{"   # the flag delimiter -- the only known plaintext
MAX_KEY_BYTES = 16

# A channel is a domain carrying several base32-shaped labels. Ordinary
# browsing contributes at most one query per domain, and plenty of normal
# hostnames ("time", "outlook", "packages") happen to be valid base32, so
# the count is what separates a tunnel from noise -- NOT a minimum label
# length. The final chunk of a payload is usually short, and filtering on
# label length silently truncates exactly that chunk whenever the flag
# length makes it so (it does at 40 characters: a 4-byte tail encodes to a
# 7-character label). Found by re-solving a real packaged artifact.
MIN_CHANNEL_QUERIES = 3


def _b32_decode(label: str):
    """Lowercase unpadded base32 -> bytes, or None if it isn't base32."""
    padded = label.upper() + "=" * ((-len(label)) % 8)
    try:
        return base64.b32decode(padded)
    except Exception:
        return None


def extract_channels(pcap_path: str):
    """{domain: {transaction_id: payload_bytes}} for every domain whose
    queries carry a base32-shaped leading label."""
    channels = defaultdict(dict)
    for pkt in rdpcap(pcap_path):
        if not pkt.haslayer(DNS) or not pkt.haslayer(DNSQR):
            continue
        dns = pkt[DNS]
        if dns.qr != 0:  # answers repeat the question -- queries only
            continue
        qname = pkt[DNSQR].qname.decode(errors="ignore").rstrip(".")
        label, _, domain = qname.partition(".")
        if not domain:
            continue
        payload = _b32_decode(label)
        if payload is None:
            continue
        # Keyed on the transaction ID: this both establishes order and
        # collapses the retransmitted duplicates.
        channels[domain][dns.id] = payload
    return {
        domain: payloads
        for domain, payloads in channels.items()
        if len(payloads) >= MIN_CHANNEL_QUERIES
    }


def reassemble(seq_to_payload: dict) -> bytes:
    return b"".join(seq_to_payload[k] for k in sorted(seq_to_payload))


def recover_repeating_key(ciphertext: bytes, crib: bytes = CRIB):
    """Every key length consistent with `crib` sitting at offset 0.

    Capped at the crib length: a candidate key longer than the crib has no
    wrapped position to check, so it is unconstrained rather than
    "recovered", and every such length would just re-propose the same
    len(crib) bytes.
    """
    if len(ciphertext) < len(crib):
        return []
    stream = bytes(c ^ p for c, p in zip(ciphertext, crib))
    limit = min(MAX_KEY_BYTES, len(stream))
    found = []
    for length in range(1, limit + 1):
        candidate = stream[:length]
        if all(stream[i] == candidate[i % length] for i in range(len(stream))):
            found.append(candidate)
    return found


def xor_bytes(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def solve(pcap_path: str) -> str:
    channels = extract_channels(pcap_path)
    for domain, payloads in sorted(channels.items()):
        ciphertext = reassemble(payloads)
        for key in recover_repeating_key(ciphertext):
            try:
                text = xor_bytes(ciphertext, key).decode("ascii")
            except UnicodeDecodeError:
                continue
            if text.startswith("L3m0n{") and text.endswith("}") and text.isprintable():
                return text
    raise ValueError(
        f"no channel yielded a flag; inspected domains: {sorted(channels)}"
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python solve_reference.py <capture.pcap>")
        sys.exit(1)
    print(solve(sys.argv[1]))
