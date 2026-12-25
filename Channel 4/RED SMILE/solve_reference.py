"""Independent reference solver for The Mentalist, episode 1: Red Smile.

Works from a participant's downloaded zip (or the bare exhibit_14.jpg)
alone. It never imports generate.py, never sees the server secret, and
assumes nothing about *where* the file was damaged -- it walks the JPEG
segment chain the way a participant does in a hex editor and reasons about
each hole from the bytes that survive around it.

1. The file does not start with SOI (FF D8). The first segment's length
   field and identifier survive: a 16-byte segment carrying "JFIF\\0" is
   the JFIF APP0 segment, which the JFIF spec requires immediately after
   SOI. So the first four bytes were FF D8 FF E0.

2. Walking the chain from there, it breaks: at some offset the next two
   bytes are not a marker. The next real marker is found further on; the
   bytes in between are a marker, a length, and a body. That body is a
   frame header (P, Y, X, Nf, then Nf three-byte component specs), and its
   length is fixed by the spec at Lf = 8 + 3*Nf. There is no other frame
   header anywhere in the file, so this is it.

3. Which SOFn? The rest of the file decides: 8-bit precision, Huffman
   tables present and no arithmetic-coding conditioning (DAC) segment,
   and a single scan with Ss=0, Se=63, Ah=Al=0 (sequential, not
   progressive) with table selectors <= 1. That is baseline DCT: SOF0.

4. Decode. If the custody log in the zip records an intake hash, confirm
   the repaired bytes match it exactly.

5. Read the photograph. A participant looks at it; this reads the photo
   slate and the index card with a glyph matcher against the 6x11 bitmap
   face that ships inside Pillow (the face the slate and card are printed
   in), after locating each line by its known opening words.
"""
import hashlib
import io
import re
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SOI = b"\xff\xd8"
FLAG_RE = re.compile(r"^L3m0n\{[0-9a-f]{32}\}$")
INTAKE_HASH_RE = re.compile(r"SHA-256 at intake:\s*([0-9a-f]{64})")

# Markers that begin a length-prefixed segment in a JPEG header.
FRAME_MARKERS = {m for m in range(0xC0, 0xD0)} - {0xC4, 0xC8, 0xCC}
SEGMENT_MARKERS = FRAME_MARKERS | {0xC4, 0xCC, 0xDA, 0xDB, 0xDD, 0xFE} | set(range(0xE0, 0xF0))

CELL_W, CELL_H = 6, 11
DARK = 100            # luminance below this is ink
MAX_PREFIX_MISMATCH = 12
MAX_GLYPH_MISMATCH = 10


class RepairError(ValueError):
    pass


def _be16(buf, i: int) -> int:
    return (buf[i] << 8) | buf[i + 1]


# --------------------------------------------------------------------------
# Structural repair
# --------------------------------------------------------------------------

def _restore_start(buf: bytearray) -> None:
    if buf[0:2] == SOI and buf[2] == 0xFF and buf[3] in SEGMENT_MARKERS:
        return
    length = _be16(buf, 4)
    if bytes(buf[6:11]) == b"JFIF\x00" and length >= 16:
        app = 0xE0
    elif bytes(buf[6:12]) == b"Exif\x00\x00":
        app = 0xE1
    else:
        raise RepairError("file start is damaged and the first segment is unrecognisable")
    buf[0:4] = SOI + bytes([0xFF, app])


def _walk(buf, pos: int):
    """Follow segment lengths from `pos`. Returns (segments, hole_offset),
    hole_offset being None if the chain reached SOS intact."""
    segments = []
    while pos + 4 <= len(buf):
        if buf[pos] != 0xFF or buf[pos + 1] not in SEGMENT_MARKERS:
            return segments, pos
        marker = buf[pos + 1]
        length = _be16(buf, pos + 2)
        segments.append((pos, marker, length))
        if marker == 0xDA:
            return segments, None
        pos += 2 + length
    raise RepairError("ran off the end of the file before a scan")


def _next_clean_chain(buf, start: int) -> int:
    """First offset after `start` from which the segment chain walks cleanly
    all the way to SOS."""
    pos = start
    while True:
        pos = buf.find(b"\xff", pos + 1)
        if pos < 0 or pos > 65536:
            raise RepairError("no intact segment chain after the damaged region")
        if buf[pos + 1] in SEGMENT_MARKERS:
            try:
                _, hole = _walk(buf, pos)
            except RepairError:
                continue
            if hole is None:
                return pos


def _parse_frame_body(body: bytes):
    precision, height, width, nf = body[0], _be16(body, 1), _be16(body, 3), body[5]
    if len(body) != 6 + 3 * nf or nf not in (1, 3, 4) or precision not in (8, 12):
        raise RepairError("gap does not hold a frame header")
    comps = [body[6 + 3 * k:9 + 3 * k] for k in range(nf)]
    ids = [c[0] for c in comps]
    if len(set(ids)) != nf or not height or not width:
        raise RepairError("gap does not hold a frame header")
    for _cid, hv, tq in comps:
        if not (1 <= hv >> 4 <= 4 and 1 <= hv & 15 <= 4 and tq <= 3):
            raise RepairError("gap does not hold a frame header")
    return precision, height, width, nf, comps


def _choose_frame_marker(buf, segments, precision: int, comps) -> int:
    markers = [m for _, m, _ in segments]
    if 0xCC in markers:
        raise RepairError("arithmetic conditioning present: not a Huffman frame")
    if 0xC4 not in markers:
        raise RepairError("no Huffman tables: not a Huffman frame")
    sos = [off for off, m, _ in segments if m == 0xDA]
    off = sos[0]
    ns = buf[off + 4]
    selectors = buf[off + 5:off + 5 + 2 * ns]
    ss, se, ahal = buf[off + 5 + 2 * ns:off + 8 + 2 * ns]
    if (ss, se, ahal) != (0, 63, 0):
        raise RepairError(f"scan is not sequential (Ss={ss} Se={se}); not baseline")
    tables_ok = all(selectors[2 * k + 1] >> 4 <= 1 and selectors[2 * k + 1] & 15 <= 1
                    for k in range(ns))
    qtables_ok = all(c[2] <= 1 for c in comps)
    if precision == 8 and tables_ok and qtables_ok:
        return 0xC0  # baseline sequential DCT
    return 0xC1      # extended sequential DCT, Huffman


def repair_jpeg(data: bytes) -> bytes:
    buf = bytearray(data)
    _restore_start(buf)

    segments, hole = _walk(buf, 2)
    repaired_frame = False
    while hole is not None:
        if any(m in FRAME_MARKERS for _, m, _ in segments):
            raise RepairError(f"chain broken at {hole} and a frame header already exists")
        nxt = _next_clean_chain(buf, hole)
        gap = bytes(buf[hole:nxt])
        # marker (2) + length (2) + body (6 + 3*Nf)
        if (len(gap) - 10) % 3:
            raise RepairError(f"gap of {len(gap)} bytes at {hole} cannot be a frame header")
        precision, _h, _w, nf, comps = _parse_frame_body(gap[4:])
        tail, _ = _walk(buf, nxt)
        marker = _choose_frame_marker(buf, segments + tail, precision, comps)
        buf[hole:hole + 4] = bytes([0xFF, marker]) + (8 + 3 * nf).to_bytes(2, "big")
        repaired_frame = True
        segments, hole = _walk(buf, 2)

    if not repaired_frame and not any(m in FRAME_MARKERS for _, m, _ in segments):
        raise RepairError("no frame header found")
    return bytes(buf)


# --------------------------------------------------------------------------
# Reading the photograph
# --------------------------------------------------------------------------

def _bitmap_font():
    try:
        return ImageFont.load_default_imagefont()
    except AttributeError:  # Pillow < 10.1
        return ImageFont.load_default()


def _render(text: str) -> np.ndarray:
    im = Image.new("L", (CELL_W * len(text), CELL_H), 0)
    ImageDraw.Draw(im).text((0, 0), text, font=_bitmap_font(), fill=255)
    return np.asarray(im) > 127


def _find(grid: np.ndarray, tmpl: np.ndarray, max_mismatch: int):
    """All (y, x) where `tmpl` sits in `grid` with <= max_mismatch differing
    cells, best first. Mismatches = |g| + |t| - 2*(g.t), with the
    correlation done by FFT and the window sums by an integral image."""
    H, W = grid.shape
    h, w = tmpl.shape
    if H < h or W < w:
        return []
    g = grid.astype(np.float64)
    t = tmpl.astype(np.float64)
    shape = (H + h - 1, W + w - 1)
    corr = np.fft.irfft2(np.fft.rfft2(g, shape) * np.fft.rfft2(t[::-1, ::-1], shape), shape)
    corr = corr[h - 1:H, w - 1:W]
    ii = np.zeros((H + 1, W + 1))
    ii[1:, 1:] = g.cumsum(0).cumsum(1)
    wsum = ii[h:, w:] - ii[:-h, w:] - ii[h:, :-w] + ii[:-h, :-w]
    mism = wsum + t.sum() - 2.0 * corr
    ys, xs = np.nonzero(mism < max_mismatch + 0.5)
    order = np.argsort(mism[ys, xs], kind="stable")
    return [(int(ys[k]), int(xs[k])) for k in order]


def _ink_grids(gray: np.ndarray):
    """Sample the image at every candidate magnification and cell phase."""
    for scale in (3, 2, 4, 5):
        for py in range(scale):
            for px in range(scale):
                yield gray[py + scale // 2::scale, px + scale // 2::scale] < DARK


def _read_after(grid, y: int, x: int, glyphs: dict, stop: str):
    """Classify cells left to right from (y, x) until `stop`. Returns
    (text, total_mismatch) or None if a cell matches nothing well."""
    out, total = [], 0
    col = x
    while col + CELL_W <= grid.shape[1] and len(out) < 64:
        cell = grid[y:y + CELL_H, col:col + CELL_W]
        best, dist = min(((c, int(np.count_nonzero(cell != g))) for c, g in glyphs.items()),
                         key=lambda item: item[1])
        if dist > MAX_GLYPH_MISMATCH:
            return None
        total += dist
        if best == stop:
            return "".join(out), total
        out.append(best)
        col += CELL_W
    return None


def read_line(gray: np.ndarray, prefix: str, charset: str, stop: str) -> str:
    """Find `prefix` printed in the photo, then read glyphs after it until
    `stop`. Returns what was read between the two.

    Every magnification/phase that finds the prefix produces a candidate
    read; the one whose cells matched their glyphs most cleanly wins. An
    off-centre sampling phase can still find the prefix but read a glyph
    on its blurred edge, so the first hit is not trusted on its own."""
    tmpl = _render(prefix)
    glyphs = {c: _render(c) for c in charset + stop}
    best = None
    for grid in _ink_grids(gray):
        for y, x in _find(grid, tmpl, MAX_PREFIX_MISMATCH)[:4]:
            prefix_miss = int(np.count_nonzero(grid[y:y + CELL_H, x:x + tmpl.shape[1]] != tmpl))
            got = _read_after(grid, y, x + tmpl.shape[1], glyphs, stop)
            if got is None:
                continue
            text, miss = got
            score = (prefix_miss + miss) / (len(prefix) + len(text) + 1)
            if best is None or score < best[0]:
                best = (score, text)
    if best is None:
        raise ValueError(f"could not read a line starting {prefix!r}")
    return best[1]


def read_flag(img: Image.Image) -> str:
    gray = np.asarray(img.convert("L"))
    flag = "L3m0n{" + read_line(gray, "L3m0n{", "0123456789abcdef", "}") + "}"
    if not FLAG_RE.match(flag):
        raise ValueError(f"seal line did not read as a flag: {flag!r}")
    return flag


def read_lead(img: Image.Image) -> str:
    gray = np.asarray(img.convert("L"))
    return read_line(gray, 'ASK FOR "', "ABCDEFGHIJKLMNOPQRSTUVWXYZ -'", '"')


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

def solve_jpeg_bytes(data: bytes, intake_sha256: str = None):
    """Returns (flag, lead, repaired_bytes)."""
    repaired = repair_jpeg(data)
    if intake_sha256 is not None and hashlib.sha256(repaired).hexdigest() != intake_sha256:
        raise RepairError("repaired file does not match the intake hash")
    img = Image.open(io.BytesIO(repaired))
    img.load()
    return read_flag(img), read_lead(img), repaired


def _from_zip(zip_path: str):
    with zipfile.ZipFile(zip_path) as z:
        jpgs = [n for n in z.namelist() if n.lower().endswith(".jpg")]
        if len(jpgs) != 1:
            raise ValueError(f"expected one photograph in the bundle, found {jpgs}")
        data = z.read(jpgs[0])
        intake = None
        for name in z.namelist():
            if name.lower().endswith(".txt"):
                m = INTAKE_HASH_RE.search(z.read(name).decode("utf-8", "replace"))
                if m:
                    intake = m.group(1)
    return data, intake


def solve_from_zip(zip_path: str):
    """(flag, lead) from a participant's zip."""
    data, intake = _from_zip(zip_path)
    flag, lead, _ = solve_jpeg_bytes(data, intake)
    return flag, lead


def solve_from_file(path: str):
    """(flag, lead, repaired_bytes) from a zip or a bare .jpg."""
    if zipfile.is_zipfile(path):
        data, intake = _from_zip(path)
    else:
        with open(path, "rb") as f:
            data, intake = f.read(), None
    return solve_jpeg_bytes(data, intake)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        print("usage: python solve_reference.py <red_smile_*.zip | exhibit_14.jpg> [repaired_out.jpg]")
        sys.exit(1)
    flag, lead, repaired = solve_from_file(sys.argv[1])
    if len(sys.argv) == 3:
        with open(sys.argv[2], "wb") as f:
            f.write(repaired)
    print(f"flag  {flag}")
    print(f"lead  {lead}")
