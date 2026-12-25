#!/usr/bin/env python3
"""
WORD.EXE - reference solver (no third-party deps).

usage: python3 solve.py server_recording.pcapng forsaken_pc.pcapng
"""
import struct, sys

def pcapng_packets(path):
    """yield (linktype, timestamp_us, data) for every Enhanced Packet Block"""
    raw = open(path, "rb").read()
    off, ifaces = 0, []
    while off < len(raw):
        btype, blen = struct.unpack_from("<II", raw, off)
        body = raw[off + 8: off + blen - 4]
        if btype == 1:                                  # IDB
            ifaces.append(struct.unpack_from("<H", body, 0)[0])
        elif btype == 6:                                # EPB
            iface, th, tl, cap, _ = struct.unpack_from("<IIIII", body, 0)
            yield ifaces[iface], (th << 32) | tl, body[20:20 + cap]
        off += blen

def keyboard_reports(path):
    """8-byte interrupt-IN reports from the keyboard endpoint (0x81)."""
    out = []
    for lt, ts, d in pcapng_packets(path):
        if lt != 249:                                   # ignore Ethernet noise
            continue
        hlen, _irp, _st, _fn, _info, _bus, dev, ep, xfer, dlen = struct.unpack_from("<HQIHBHHBBI", d, 0)
        if xfer == 1 and ep == 0x81 and dlen == 8:      # interrupt, kbd IN
            out.append(d[hlen:hlen + 8])
    return out

def main(srv, pc):
    a, b = keyboard_reports(srv), keyboard_reports(pc)
    print(f"[+] server reports: {len(a)}   player reports: {len(b)}")
    assert len(a) == len(b), "streams differ in length?!"

    flag = ""
    for i, (x, y) in enumerate(zip(a, b)):
        # byte0 = modifiers, byte1 = reserved, byte2 = first keycode.
        # modifier / reserved differences are decoys; only the keycode byte matters.
        delta = (y[2] - x[2]) & 0xFF
        if delta:
            print(f"  idx {i:4d}  server=0x{x[2]:02x}  player=0x{y[2]:02x}  delta={delta:3d}  -> {chr(delta)!r}")
            flag += chr(delta)
    print("\n[FLAG]", flag)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
