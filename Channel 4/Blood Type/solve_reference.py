"""Independent reference solver for The Mentalist, episode 6: Blood Type.

Works from a participant's downloaded zip plus what episode 5 gave them --
the certificate's reference (episode 5's flag) and the name it gives. It
never imports generate.py and never sees the server secret.

1. Open Records' reply with the release tool shipped in the bundle. It
   holds the county's file on Ellis Warren's death: its summary, the scene
   log, the Forensic Imaging Unit's delivery note, measurements and two
   master photographs, the county's evidence manifest and elimination
   index, and a sealed case opening.

2. Provenance. The unit's delivery note records each master's SHA-256 at
   delivery. Keep only the masters that still match it.

3. The masters are PNGs at 16 bits a channel. Read them at that depth
   (Pillow and most tools bring them down to eight bits, which throws the
   low byte away) and look through the bit planes, row by row and column
   by column, for anything the release tool can open -- each plane on its
   own, and every two planes XORed together (the unit's note: "none of it
   is in any one colour on its own"; the real report is blue bit 0 XOR red
   bit 0, column by column, and no single plane shows it). Its header says
   what it is sealed on, and how many bytes follow the header.

4. The bloodstains. For every stain the unit classed as impact spatter:
   impact angle = asin(width / length); its direction, clockwise from
   straight up facing the wall, gives the way the drop was going along the
   wall. Run the drop backwards from the stain into the garage: a line.
   Lines that pass close to one point are one event; find each such point
   by least squares. The answer is each point to the nearest 10 cm, highest
   first, three figures each, as the sealed file's prompt asks.

5. Open the unit's sealed report with that answer and the name the source
   registered under (from Records' letter). It gives the laboratory request
   that typed the drops on the side step, and the profile.

6. Compare the profile, locus by locus by name, with every entry in the
   county's elimination index. Exactly one entry must agree at every locus
   the laboratory could type.

7. Open the case opening with the request number followed by both points
   (as given to the unit's report), and that name, and read its reference.
"""
import argparse
import importlib.util
import os
import csv
import hashlib
import io
import math
import re
import struct
import sys
import types
import zipfile
import zlib

import numpy as np

FLAG_RE = re.compile(r"^L3m0n\{[0-9a-f]{32}\}$")
REFERENCE_RE = re.compile(r"Case reference\s+([0-9a-f]{32})\b")
REQUEST_RE = re.compile(r"laboratory\s+request\s+([A-Z]\d{2}-\d{4,6})")
ALIAS_RE = re.compile(r"under\s+the\s+name\s+([A-Z][A-Z]*(?: [A-Z]+)*)")
EAST_WALL_RE = re.compile(r"east\s+wall\s+stands\s+(\d+(?:\.\d+)?)\s+cm\s+east")
SHA_LINE_RE = re.compile(r"^\s*(\S+\.png)\s+([0-9a-f]{64})\s*$", re.M)
NEAREST_RE = re.compile(r"to the nearest (\w+)")
NUMBER_WORDS = {"five": 5, "ten": 10, "twenty": 20}

PNG_SIG = b"\x89PNG\r\n\x1a\n"
TAU_CM = 10.0          # how close a line must pass to belong to a point
MIN_LINES = 5


class SolveError(ValueError):
    pass


# --------------------------------------------------------------------------
# Opening the files
# --------------------------------------------------------------------------

def load_release_tool(zip_path: str):
    """Records' release tool (unseal.py), imported from the canonical copy
    shipped alongside this solver -- never executed from the participant's
    zip directly. The zip's own copy is still read and compared byte-for-byte
    against the canonical one first, so packaging corruption is still caught."""
    with zipfile.ZipFile(zip_path) as z:
        shipped = z.read("unseal.py")
    here = os.path.dirname(os.path.abspath(__file__))
    canonical_path = os.path.join(here, "unseal.py")
    if not os.path.exists(canonical_path):
        canonical_path = os.path.join(here, "..", "source", "unseal.py")
    with open(canonical_path, "rb") as f:
        canonical = f.read()
    if shipped != canonical:
        raise RuntimeError(
            f"unseal.py inside {zip_path} does not match the canonical release tool at {canonical_path}"
        )
    spec = importlib.util.spec_from_file_location("blood_type_release_tool", canonical_path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def _unzip(blob: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        return {n: z.read(n) for n in z.namelist()}


def open_reply(zip_path: str, seal: str, name: str):
    """(tool, {filename: bytes}) of Records' reply."""
    tool = load_release_tool(zip_path)
    with zipfile.ZipFile(zip_path) as z:
        sealed = [n for n in z.namelist() if n.endswith(".sealed")]
        if len(sealed) != 1:
            raise SolveError(f"expected one sealed file in the bundle, found {sealed}")
        blob = z.read(sealed[0])
    return tool, _unzip(tool.open_contents(blob, seal, name))


def _one(files: dict, suffix: str) -> str:
    found = [n for n in files if n.endswith(suffix)]
    if len(found) != 1:
        raise SolveError(f"expected one file ending {suffix!r}, found {found}")
    return found[0]


def _text(files: dict, suffix: str) -> str:
    return files[_one(files, suffix)].decode("utf-8")


# --------------------------------------------------------------------------
# PNG, at its own depth
# --------------------------------------------------------------------------

def read_png(blob: bytes):
    """(samples, text) for a non-interlaced truecolour PNG, at the depth it
    is stored: samples is (rows, cols, channels), uint16 for 16-bit."""
    if not blob.startswith(PNG_SIG):
        raise SolveError("not a PNG")
    pos, idat, text, ihdr = len(PNG_SIG), [], {}, None
    while pos < len(blob):
        (n,) = struct.unpack_from(">I", blob, pos)
        kind, data = blob[pos + 4:pos + 8], blob[pos + 8:pos + 8 + n]
        if struct.unpack_from(">I", blob, pos + 8 + n)[0] != zlib.crc32(kind + data):
            raise SolveError(f"bad CRC in {kind!r}")
        if kind == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", data)
        elif kind == b"IDAT":
            idat.append(data)
        elif kind == b"tEXt":
            k, _, v = data.partition(b"\0")
            text[k.decode("latin-1")] = v.decode("latin-1")
        pos += 12 + n
    cols, rows, depth, ctype, _, _, interlace = ihdr
    channels = {2: 3, 6: 4}.get(ctype)
    if channels is None or depth not in (8, 16) or interlace:
        raise SolveError("only non-interlaced RGB/RGBA is read here")
    bpp = channels * depth // 8
    stride = cols * bpp
    raw = zlib.decompress(b"".join(idat))
    out = np.zeros((rows, stride), dtype=np.uint8)
    prev = np.zeros(stride, dtype=np.uint8)
    for y in range(rows):
        kind = raw[y * (stride + 1)]
        line = np.frombuffer(raw, np.uint8, stride, y * (stride + 1) + 1).astype(np.int32)
        if kind == 0:
            cur = line.astype(np.uint8)
        elif kind == 1:
            cur = (np.cumsum(line.reshape(cols, bpp), axis=0) % 256).astype(np.uint8).ravel()
        elif kind == 2:
            cur = ((line + prev) % 256).astype(np.uint8)
        elif kind in (3, 4):
            cur = _unfilter_slow(kind, line, prev, bpp)
        else:
            raise SolveError(f"unknown filter {kind}")
        out[y] = cur
        prev = cur
    if depth == 16:
        samples = out.view(">u2").reshape(rows, cols, channels).astype(np.uint16)
    else:
        samples = out.reshape(rows, cols, channels)
    return samples, text


def _unfilter_slow(kind, line, prev, bpp):
    cur = [0] * len(line)
    for i in range(len(line)):
        a = cur[i - bpp] if i >= bpp else 0
        b = int(prev[i])
        if kind == 3:
            pred = (a + b) >> 1
        else:
            c = int(prev[i - bpp]) if i >= bpp else 0
            p = a + b - c
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
        cur[i] = (int(line[i]) + pred) & 0xFF
    return np.array(cur, dtype=np.uint8)


# --------------------------------------------------------------------------
# Anything sealed in the low bits
# --------------------------------------------------------------------------

def _positions(rows: int, cols: int, order: str, count: int) -> np.ndarray:
    k = np.arange(count, dtype=np.int64)
    if order == "row":
        return k
    return (k % rows) * cols + k // rows


def plane_stream(samples, planes, order, nbytes, msb_first=True) -> bytes:
    """The bits of one or more (channel, bit) planes, XORed together, read
    row by row or column by column from the top left."""
    rows, cols = samples.shape[:2]
    pos = _positions(rows, cols, order, nbytes * 8)
    bits = np.zeros(len(pos), dtype=np.uint8)
    for channel, bit in planes:
        bits ^= ((samples[:, :, channel].reshape(-1)[pos] >> bit) & 1).astype(np.uint8)
    return np.packbits(bits, bitorder="big" if msb_first else "little").tobytes()


def bit_stream(samples, channel, order, bit, nbytes, msb_first=True) -> bytes:
    return plane_stream(samples, [(channel, bit)], order, nbytes, msb_first)


def find_sealed(tool, samples) -> list:
    """Every file in the release tool's format that starts at the top left
    corner of some bit plane -- or of two bit planes XORed together -- read
    row by row or column by column, either bit order. A pair is only looked
    at if neither of its planes holds anything on its own (otherwise it is
    the same file again, XORed with a blank plane).
    [{planes, channel, bit, order, msb_first, header, blob}]"""
    depth = 16 if samples.dtype == np.uint16 else 8
    rows, cols, channels = samples.shape
    magic = tool.MAGIC
    nbits = len(magic) * 8
    planes = [(c, b) for c in range(channels) for b in range(depth)]
    found = []
    for order in ("row", "col"):
        pos = _positions(rows, cols, order, nbits)
        starts = {p: ((samples[:, :, p[0]].reshape(-1)[pos] >> p[1]) & 1).astype(np.uint8)
                  for p in planes}
        for msb_first in (True, False):
            bo = "big" if msb_first else "little"
            singles = [(p,) for p in planes]
            hit = set()
            for group in singles + [(p, q) for i, p in enumerate(planes) for q in planes[i + 1:]]:
                if len(group) == 2 and (group[0] in hit or group[1] in hit):
                    continue
                bits = starts[group[0]] if len(group) == 1 else starts[group[0]] ^ starts[group[1]]
                if np.packbits(bits, bitorder=bo).tobytes() != magic:
                    continue
                try:
                    head = plane_stream(samples, group, order, 8192, msb_first)
                    header, head_len = tool.read_header(head)
                    total = head_len + int(header["length"])
                except (tool.ReleaseRefused, KeyError, ValueError, TypeError):
                    continue        # the magic by chance, or no length: not a file
                if total * 8 > rows * cols:
                    continue
                if len(group) == 1:
                    hit.add(group[0])
                blob = plane_stream(samples, group, order, total, msb_first)
                found.append({"planes": tuple(("RGBA"[c], b) for c, b in group),
                              "channel": "^".join("RGBA"[c] for c, _ in group),
                              "bit": group[0][1] if len(group) == 1 else None,
                              "order": order, "msb_first": msb_first, "header": header, "blob": blob})
    return found


def delivered_hashes(note: str) -> dict:
    return {name: digest for name, digest in SHA_LINE_RE.findall(note)}


def as_delivered(files: dict) -> dict:
    """{name: sha matches?} for every photograph the delivery note lists."""
    want = delivered_hashes(_text(files, "_delivery_note.txt"))
    if not want:
        raise SolveError("the delivery note lists no hashes")
    return {name: hashlib.sha256(files[name]).hexdigest() == digest for name, digest in want.items()}


# --------------------------------------------------------------------------
# The bloodstains
# --------------------------------------------------------------------------

def east_wall(note: str) -> float:
    m = EAST_WALL_RE.search(note)
    if not m:
        raise SolveError("the delivery note does not say where the east wall is")
    return float(m.group(1))


def read_stains(text: str) -> list:
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        out.append({"stain": r["stain"], "surface": r["surface"], "across": float(r["across_cm"]),
                    "up": float(r["up_cm"]), "width": float(r["width_mm"]),
                    "length": float(r["length_mm"]), "direction": float(r["direction_deg"]),
                    "type": r["type"]})
    return out


def wall_frame(surface: str, east: float):
    """(origin of 'across', across unit vector, inward normal) in (E, S, H)."""
    if surface == "NORTH WALL":
        return np.array([0.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
    if surface == "EAST WALL":
        return np.array([east, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]), np.array([-1.0, 0.0, 0.0])
    raise SolveError(f"unknown surface {surface!r}")


def trajectory(stain: dict, east: float):
    """(where the stain is, unit vector pointing back the way the drop came)."""
    zero, across, inward = wall_frame(stain["surface"], east)
    up = np.array([0.0, 0.0, 1.0])
    where = zero + stain["across"] * across + stain["up"] * up
    impact = math.asin(stain["width"] / stain["length"])
    g = math.radians(stain["direction"])
    along_wall = math.sin(g) * across + math.cos(g) * up
    going = math.cos(impact) * along_wall - math.sin(impact) * inward
    back = -going
    return where, back / np.linalg.norm(back)


def _off_line(x, line) -> float:
    p, u = line
    w = x - p
    return float(np.linalg.norm(w - (w @ u) * u))


def nearest_point(lines) -> np.ndarray:
    m = sum(np.eye(3) - np.outer(u, u) for _, u in lines)
    b = sum((np.eye(3) - np.outer(u, u)) @ p for p, u in lines)
    return np.linalg.solve(m, b)


def group_lines(lines):
    """Points where lines meet: the pair crossing that most lines pass
    near, refined; its lines removed; again. ([(point, members)], leftover)."""
    left = set(range(len(lines)))
    groups = []
    while len(left) >= MIN_LINES:
        best, best_members = None, []
        ordered = sorted(left)
        for i in ordered:
            for j in ordered:
                if j <= i:
                    continue
                (p, u), (q, v) = lines[i], lines[j]
                # Closest points of two lines.
                r = p - q
                uv = u @ v
                den = 1.0 - uv * uv
                if den < 1e-9:
                    continue
                s = (uv * (v @ r) - (u @ r)) / den
                t = ((v @ r) - uv * (u @ r)) / den
                a, b = p + s * u, q + t * v
                if np.linalg.norm(a - b) > 2 * TAU_CM:
                    continue
                c = (a + b) / 2
                members = [k for k in ordered if _off_line(c, lines[k]) < TAU_CM]
                if len(members) > len(best_members):
                    best, best_members = c, members
        if len(best_members) < MIN_LINES:
            break
        for _ in range(5):
            best = nearest_point([lines[k] for k in best_members])
            best_members = [k for k in sorted(left) if _off_line(best, lines[k]) < TAU_CM]
        best = nearest_point([lines[k] for k in best_members])
        groups.append((best, best_members))
        left -= set(best_members)
    return groups, sorted(left)


def areas_of_origin(stains_text: str, note: str) -> dict:
    stains = read_stains(stains_text)
    east = east_wall(note)
    impact = [s for s in stains if s["type"] == "IMPACT"]
    lines = [trajectory(s, east) for s in impact]
    groups, leftover = group_lines(lines)
    if not groups:
        raise SolveError("the impact stains do not meet anywhere")
    if leftover:
        raise SolveError(f"impact stains that belong to no event: {[impact[k]['stain'] for k in leftover]}")
    groups.sort(key=lambda g: -g[0][2])
    return {"points": [g[0] for g in groups],
            "members": [[impact[k]["stain"] for k in g[1]] for g in groups],
            "stains": stains}


def round_to(x: float, step: int) -> int:
    return int(math.floor(x / step + 0.5)) * step


def answer_for(prompt: str, points) -> str:
    """The points written the way the sealed file's prompt asks: to the
    nearest ten, three figures each, highest first."""
    m = NEAREST_RE.search(prompt)
    if not m:
        raise SolveError("the prompt does not say how to round")
    word = m.group(1).lower()
    step = NUMBER_WORDS.get(word) or int(word)
    if "three figures" not in prompt:
        raise SolveError("the prompt does not say how to write the figures")
    return " ".join(f"{round_to(v, step):03d}" for p in points for v in p)


# --------------------------------------------------------------------------
# The profile and the index
# --------------------------------------------------------------------------

def _alleles(text: str):
    text = text.strip()
    if not text or text.lower() in ("no result", "inc", "inconclusive", "-"):
        return None
    parts = [a for a in re.split(r"[,/ ]+", text) if a]
    return frozenset(parts)


def lab_profile(report: str) -> dict:
    """The table under the result: one locus per line."""
    prof = {}
    for line in report.splitlines():
        m = re.match(r"^\s{4,}((?:D\d+S\d+)|CSF1PO|TH01|TPOX|vWA|FGA|AMEL)\s{2,}(.+?)\s*$", line)
        if m:
            prof[m.group(1).upper()] = _alleles(m.group(2))
    if len(prof) < 10:
        raise SolveError("no profile in the report")
    return prof


def index_entries(index_text: str) -> list:
    out = []
    for r in csv.DictReader(io.StringIO(index_text)):
        loci = {k.upper(): _alleles(v) for k, v in r.items()
                if k not in ("index_id", "name", "role", "agency", "sampled")}
        out.append({"index_id": r["index_id"], "name": r["name"], "loci": loci})
    return out


def compare(profile: dict, entry: dict) -> tuple:
    """(loci that agree, loci compared): every locus the profile has a
    result for, matched by name."""
    typed = [k for k, v in profile.items() if v is not None]
    agree = sum(entry["loci"].get(k) == profile[k] for k in typed)
    return agree, len(typed)


def whose(profile: dict, index_text: str) -> dict:
    scores = [(compare(profile, e), e) for e in index_entries(index_text)]
    full = [e for (agree, n), e in scores if agree == n]
    if len(full) != 1:
        raise SolveError(f"expected one entry to agree everywhere, found {[e['name'] for e in full]}")
    return {"entry": full[0], "scores": {e["name"]: s for s, e in scores}}


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

def alias(files: dict) -> str:
    m = ALIAS_RE.search(_text(files, "records_response.txt"))
    if not m:
        raise SolveError("Records' letter does not give the name he registered under")
    return m.group(1)


def analyse(tool, files: dict) -> dict:
    """Everything up to, not including, the case opening."""
    note = _text(files, "_delivery_note.txt")
    provenance = as_delivered(files)
    sealed = {}
    for name in sorted(n for n in files if n.endswith(".png")):
        samples, _ = read_png(files[name])
        sealed[name] = find_sealed(tool, samples)
    genuine = [(name, f) for name, ok in provenance.items() if ok for f in sealed.get(name, [])]
    if len(genuine) != 1:
        raise SolveError(f"expected one sealed file in a photograph that is as delivered, found "
                         f"{[(n, f['channel'], f['order']) for n, f in genuine]}")
    master, unit = genuine[0]
    origin = areas_of_origin(_text(files, "_bloodstains.csv"), note)
    answer = answer_for(unit["header"]["asks"][0], origin["points"])
    name = alias(files)
    report_files = _unzip(tool.open_contents(unit["blob"], answer, name))
    report = next(iter(report_files.values())).decode("utf-8")
    m = REQUEST_RE.search(report)
    if not m:
        raise SolveError("the unit's report gives no laboratory request")
    profile = lab_profile(report)
    match = whose(profile, _text(files, "_elimination_index.csv"))
    return {"provenance": provenance, "sealed": sealed, "master": master, "unit": unit,
            "origin": origin, "answer": answer, "alias": name, "report": report,
            "request": m.group(1), "profile": profile, "match": match,
            "who": match["entry"]["name"]}


def case_key(request: str, answer: str) -> str:
    """The case opening's first prompt: the request number, then both
    points written as for the unit's report."""
    return f"{request} {answer}"


def read_case_opening(tool, files: dict, key: str, who: str) -> str:
    blob = files[_one(files, "case_opening.sealed")]
    released = _unzip(tool.open_contents(blob, key, who))
    text = next(iter(released.values())).decode("utf-8")
    m = REFERENCE_RE.search(text)
    if not m:
        raise SolveError("the case opening has no reference")
    flag = f"L3m0n{{{m.group(1)}}}"
    if not FLAG_RE.match(flag):
        raise SolveError(f"reference did not read as a flag: {flag!r}")
    return flag


def solve_reply(tool, files: dict) -> dict:
    result = analyse(tool, files)
    result["flag"] = read_case_opening(tool, files, case_key(result["request"], result["answer"]),
                                       result["who"])
    result["lead"] = result["who"]
    return result


def solve_from_zip(zip_path: str, seal: str, name: str = "ELLIS WARREN"):
    """(flag, lead) from a participant's zip and episode 5's flag and lead."""
    tool, files = open_reply(zip_path, seal, name)
    result = solve_reply(tool, files)
    return result["flag"], result["lead"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Reference solver, The Mentalist episode 6.")
    ap.add_argument("zip", help="blood_type_<id>.zip")
    ap.add_argument("--seal", required=True, help="episode 5's flag (the certificate's reference)")
    ap.add_argument("--name", default="ELLIS WARREN", help="episode 5's lead")
    args = ap.parse_args(argv)
    flag, lead = solve_from_zip(args.zip, args.seal, args.name)
    print(f"flag  {flag}")
    print(f"lead  {lead}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
