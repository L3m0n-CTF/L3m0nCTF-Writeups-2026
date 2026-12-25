#!/usr/bin/env python3
"""
Reference solver for Challenge 01: Ping of Theft

Extracts the flag two independent ways:
  1. Scapy, filtering ICMP Echo Requests to the exfiltrator IP
  2. Raw byte scanning, for environments without Scapy available

Usage:
    python solve.py
"""

import os

EXFIL_DST_IP = "192.168.1.105"
PCAP_PATH = (
    "capture.pcap"
    if os.path.exists("capture.pcap")
    else os.path.join(os.path.dirname(os.path.abspath(__file__)), "capture.pcap")
)


def solve_with_scapy():
    from scapy.all import rdpcap, IP, ICMP

    print("[*] Parsing capture.pcap using Scapy...")
    pkts = rdpcap(PCAP_PATH)
    chars = []
    for pkt in pkts:
        if pkt.haslayer(ICMP) and pkt.haslayer(IP):
            icmp = pkt[ICMP]
            ip = pkt[IP]
            if icmp.type == 8 and ip.dst == EXFIL_DST_IP:
                chars.append(bytes(icmp.payload).decode(errors="ignore"))
    flag = "".join(chars)
    print(f"[+] Flag found (Scapy): {flag}")
    return flag


def solve_with_raw_bytes():
    print("[*] Parsing capture.pcap using Raw Bytes...")
    import struct

    with open(PCAP_PATH, "rb") as f:
        data = f.read()

    # global header: 24 bytes. Detect endianness from magic number.
    magic = data[:4]
    if magic == b"\xa1\xb2\xc3\xd4":
        endian = ">"
    elif magic == b"\xd4\xc3\xb2\xa1":
        endian = "<"
    else:
        raise ValueError("Not a classic pcap file (unsupported magic bytes)")

    offset = 24  # end of global header
    chars = []
    target_octets = bytes(int(o) for o in EXFIL_DST_IP.split("."))

    while offset < len(data):
        # per-packet header: ts_sec, ts_usec, incl_len, orig_len (4x uint32)
        ts_sec, ts_usec, incl_len, orig_len = struct.unpack_from(endian + "IIII", data, offset)
        offset += 16
        frame = data[offset : offset + incl_len]
        offset += incl_len

        # Ethernet (14) + IP header: version/IHL at frame[14], dst IP at frame[14+16:14+20]
        if len(frame) < 34:
            continue
        eth_type = frame[12:14]
        if eth_type != b"\x08\x00":  # not IPv4
            continue
        ip_header_len = (frame[14] & 0x0F) * 4
        proto = frame[14 + 9]
        dst_ip = frame[14 + 16 : 14 + 20]
        if proto != 1:  # not ICMP
            continue
        icmp_start = 14 + ip_header_len
        icmp_type = frame[icmp_start]
        if icmp_type != 8:  # not Echo Request
            continue
        if dst_ip != target_octets:
            continue
        icmp_payload = frame[icmp_start + 8 :]  # skip ICMP header (type,code,cksum,id,seq)
        if icmp_payload:
            chars.append(chr(icmp_payload[0]))

    flag = "".join(chars)
    print(f"[+] Flag found (Raw):   {flag}")
    return flag


if __name__ == "__main__":
    scapy_flag = solve_with_scapy()
    raw_flag = solve_with_raw_bytes()
    assert scapy_flag == raw_flag, "Mismatch between Scapy and raw-byte extraction!"
