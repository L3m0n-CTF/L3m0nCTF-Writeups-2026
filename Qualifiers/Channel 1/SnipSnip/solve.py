#!/usr/bin/env python3
"""
Solution for 'Snip Snip' (double aCropalypse). Pure stdlib.

  1. Split the file at every IEND: visible PNG | leftover of save #1 | leftover of save #2.
  2. Strip IDAT chunk framing (length / tag / CRC) from each leftover.
  3. Find a bit offset where a new deflate block starts and inflate from there with a
     32 KiB preset dictionary standing in for the lost history. Inflating twice with
     different fill bytes tells us which output bytes came from the lost history.
  4. Infer the scanline stride from the filter bytes (0..4) counted back from the end,
     work out bytes-per-pixel, undo the PNG filters and write the surviving rows out.

The shards are rendered text, so read them off the two output images.
"""
import os
import struct
import sys
import zlib

IEND = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def split_layers(data):
    ends, i = [], data.find(IEND)
    while i != -1:
        ends.append(i + len(IEND))
        i = data.find(IEND, i + 1)
    return [data[a:b] for a, b in zip(ends, ends[1:])]


def deframe(seg):
    """Return the raw zlib bytes of a leftover: partial first chunk + every whole IDAT."""
    p = seg.find(b"IDAT")
    while p != -1:
        out, q = [seg[:max(p - 8, 0)]], p - 4
        ok = True
        while seg[q + 4:q + 8] == b"IDAT":
            (n,) = struct.unpack(">I", seg[q:q + 4])
            body = seg[q + 8:q + 8 + n]
            if struct.unpack(">I", seg[q + 8 + n:q + 12 + n])[0] != zlib.crc32(b"IDAT" + body):
                ok = False
                break
            out.append(body)
            q += 12 + n
        if ok and seg[q:] == IEND:
            return b"".join(out)
        p = seg.find(b"IDAT", p + 1)
    raise ValueError("could not walk the IDAT chain")


def shifted(b, k):
    return (int.from_bytes(b, "little") >> k).to_bytes(len(b), "little")


def inflate(stream, fill):
    d = zlib.decompressobj(-15, zdict=bytes([fill]) * 32768)
    out = d.decompress(stream)
    return out, d.eof, len(d.unused_data)


def resync(z, limit=1 << 17):
    """Find the first bit offset where a dynamic-Huffman block decodes cleanly to the end."""
    for bitpos in range(min(len(z) * 8, limit * 8)):
        byte, bit = divmod(bitpos, 8)
        hdr = (int.from_bytes(z[byte:byte + 2], "little") >> bit) & 0b111
        if hdr >> 1 != 0b10:  # BTYPE must be 2 (dynamic)
            continue
        try:
            inflate(shifted(z[byte:byte + 4096], bit), 0)
        except zlib.error:
            continue
        stream = shifted(z[byte:], bit)
        try:
            a, eof, rest = inflate(stream, 0x00)
        except zlib.error:
            continue
        if eof and rest <= 5:  # only the adler32 trailer is left over
            b, _, _ = inflate(stream, 0xFF)
            return bitpos, a, b
    raise ValueError("no deflate block boundary found")


def find_stride(raw, max_stride=20000):
    # Check every row, not just the last few hundred: with a constant alpha channel the
    # filtered alpha bytes are all 0, so a stride that is off by a multiple of 4 keeps
    # landing on alpha bytes for a long time before it drifts off them.
    for s in range(2, max_stride):
        if (s - 1) % 3 and (s - 1) % 4:
            continue
        k = len(raw) // s
        if k >= 50 and all(raw[len(raw) - s * j] <= 4 for j in range(1, k + 1)):
            return s
    raise ValueError("no stride found")


def unfilter(raw, stride, bpp):
    start = len(raw) % stride
    n = (len(raw) - start) // stride
    w = stride - 1
    prev = bytearray(w)
    rows = []
    for r in range(n):
        line = raw[start + r * stride:start + (r + 1) * stride]
        f, cur = line[0], bytearray(line[1:])
        if f == 1:
            for i in range(bpp, w):
                cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
        elif f == 2:
            for i in range(w):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif f == 3:
            for i in range(w):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif f == 4:
            for i in range(w):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                cur[i] = (cur[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 0xFF
        rows.append(cur)
        prev = cur
    return rows


def roughness(rows):
    """Mean vertical byte difference over the last rows; the right bpp gives a smooth image."""
    sample = rows[-120:]
    tot = sum(abs(x - y) for r0, r1 in zip(sample, sample[1:]) for x, y in zip(r0[::7], r1[::7]))
    return tot / max(1, (len(sample) - 1) * len(sample[0][::7]))


def write_png(path, rows, width):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    def chunk(tag, d):
        return struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", width, len(rows), 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def recover(seg, name, outdir):
    z = deframe(seg)
    bitpos, a, b = resync(z)
    stride = find_stride(a)
    print(f"[{name}] {len(z)} zlib bytes, block boundary at bit {bitpos}, "
          f"{len(a)} raw bytes, stride {stride}")

    best = None
    for bpp in (3, 4):
        if (stride - 1) % bpp:
            continue
        rows = unfilter(a, stride, bpp)
        score = roughness(rows)
        print(f"[{name}]   bpp={bpp} -> width {(stride - 1) // bpp}, roughness {score:.1f}")
        if best is None or score < best[0]:
            best = (score, bpp, rows)
    _, bpp, rows_a = best
    rows_b = unfilter(b, stride, bpp)
    width = (stride - 1) // bpp

    # Pixels that depend on the lost history differ between the two fills. Under Up/Paeth
    # filters that error just rides down the column as a colour offset, so the content is
    # still readable in the plain decode; the mask is written separately for reference.
    out, mask = [], []
    for ra, rb in zip(rows_a, rows_b):
        line, mline = bytearray(), bytearray()
        for x in range(width):
            pa, pb = ra[x * bpp:x * bpp + 3], rb[x * bpp:x * bpp + 3]
            line += pa
            mline += pa if pa == pb else b"\xff\x00\xff"
        out.append(line)
        mask.append(mline)
    path = os.path.join(outdir, f"{name}.png")
    write_png(path, out, width)
    write_png(os.path.join(outdir, f"{name}_mask.png"), mask, width)
    print(f"[{name}] {width}x{len(out)} (bottom rows), {'RGBA' if bpp == 4 else 'RGB'} -> {path}")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "dist", "shared_screenshot.png")
    outdir = sys.argv[2] if len(sys.argv) > 2 else "."
    data = open(path, "rb").read()
    w, h = struct.unpack(">II", data[16:24])
    layers = split_layers(data)
    print(f"[*] visible image {w}x{h}, {len(layers)} leftover layer(s) after it")
    for i, seg in enumerate(layers, 1):
        recover(seg, f"layer{i}", outdir)
    print("[*] read shard A from layer1.png and shard B from layer2.png; ignore the REVOKED cards")


if __name__ == "__main__":
    main()
