"""Independent reference solver for The Mentalist, episode 7: Red John.

Works from a participant's downloaded zip plus everything the series gave
them: episode 6's flag (the case opening's reference) and the six names the
review followed, one from each episode. It never imports generate.py, never
sees the server secret, and holds no answer.

1. Open Major Crimes' reply with the release tool shipped in the bundle,
   on episode 6's flag and the sixth name.

2. The stick. Check the copy against the lab's SHA-256. Read the master
   boot record, then the FAT32 boot sector of the one partition, then the
   file allocation table. Walk every directory from the root, keeping
   entries marked deleted (first byte 0xE5) and rebuilding long names from
   the long-name slots in front of them, the deleted 8.3 name's lost first
   letter put back from the long name and checked by the long-name
   checksum.

3. What was taken off it. A deleted file's chain is gone from the table,
   but its entry still gives where it began and how long it was, and
   nothing has been written over it (the clusters are free). A deleted file
   whose naive run of clusters crosses another deleted file's start was
   written in two sittings: skip the other files' clusters and carry on.
   Clusters that are free, belong to no entry, and are not zero are what is
   left of files whose entries were written over: carve them, one file
   from each cluster that begins a letter, to the first NUL.

4. The letters. Each is a heading in clear and then five-letter groups.
   Langley's statement says how they were written: a Vigenere table on an
   alphabet keyed by the name of whatever the letter is about, stepped by
   the word at the door. The period falls out of the index of coincidence,
   which does not care what order the alphabet is in. For each of the six
   names, key the alphabet on it, take each column's shift by chi-squared
   against English, tidy the shifts with a bigram model, and keep the
   reading only if it reads as English and holds one line. Each name must
   open exactly one letter. A letter none of them opens is set aside.

5. The lines. Laid one on another as the step says ("A on A is A and B on
   B is C": addition mod 26), the six give one message. It ends with the
   word.

6. Who he is: the letter that says it is locked with its writer's own name
   was opened by that name.

7. Open the arrest record with the word and that name, and read its
   reference.
"""
import argparse
import importlib.util
import os
import hashlib
import io
import math
import re
import struct
import sys
import types
import zipfile
from collections import Counter

FLAG_RE = re.compile(r"^L3m0n\{[0-9a-f]{32}\}$")
REFERENCE_RE = re.compile(r"Arrest reference\s+([0-9a-f]{32})\b")
LAB_SHA_RE = re.compile(r"SHA-256\s+([0-9a-f]{64})")
GROUP_ROW = re.compile(r"^[A-Z]{1,5}(?: [A-Z]{1,5})*$")

ENGLISH = {
    "A": 8.167, "B": 1.492, "C": 2.782, "D": 4.253, "E": 12.702, "F": 2.228, "G": 2.015,
    "H": 6.094, "I": 6.966, "J": 0.153, "K": 0.772, "L": 4.025, "M": 2.406, "N": 6.749,
    "O": 7.507, "P": 1.929, "Q": 0.095, "R": 5.987, "S": 6.327, "T": 9.056, "U": 2.758,
    "V": 0.978, "W": 2.360, "X": 0.150, "Y": 1.974, "Z": 0.074,
}
_TOTAL = sum(ENGLISH.values())
ENGLISH_P = [ENGLISH[c] / _TOTAL for c in sorted(ENGLISH)]
A_Z = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

MAX_PERIOD = 30
IC_FLOOR = 0.050          # a column of English with a line of noise in it
# Mean log-probability per bigram (pydoc's English). Measured: his letters
# read at -2.51 to -2.63 outside their lines; the right alphabet with
# chi-squared shifts, before tidying, -2.70 to -3.27; a wrong alphabet
# -3.89 to -4.56; eighty-five random letters -4.0 at best.
BIGRAM_FLOOR = -2.75      # a letter, read
ROUGH_FLOOR = -3.6        # worth tidying
MESSAGE_FLOOR = -3.4      # the lines laid together
LINE_START, LINE_END = "LINEBEGINS", "LINEENDS"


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
    spec = importlib.util.spec_from_file_location("red_john_release_tool", canonical_path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def _unzip(blob: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        return {n: z.read(n) for n in z.namelist()}


def open_reply(zip_path: str, seal: str, name: str):
    """(tool, {filename: bytes}) of Major Crimes' reply."""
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


# --------------------------------------------------------------------------
# FAT32
# --------------------------------------------------------------------------

class FatEntry:
    def __init__(self, path, name, attr, deleted, start, size, created, written, short):
        self.path, self.name, self.attr, self.deleted = path, name, attr, deleted
        self.start, self.size, self.created, self.written, self.short = start, size, created, written, short
        self.clusters = []

    @property
    def is_dir(self) -> bool:
        return bool(self.attr & 0x10)

    def __repr__(self):
        return f"<{'deleted ' if self.deleted else ''}{self.path} @{self.start} {self.size}>"


def _fat_datetime(date: int, time: int, tenth: int = 0) -> str:
    if not date:
        return ""
    y, mo, d = 1980 + (date >> 9), (date >> 5) & 15, date & 31
    h, mi, s = time >> 11, (time >> 5) & 63, (time & 31) * 2 + tenth // 100
    return f"{y:04d}-{mo:02d}-{d:02d} {h:02d}:{mi:02d}:{s:02d}"


def _lfn_checksum(sfn: bytes) -> int:
    s = 0
    for b in sfn:
        s = (((s & 1) << 7) + (s >> 1) + b) & 0xFF
    return s


def _lfn_chars(e: bytes) -> list:
    units = struct.unpack("<5H", e[1:11]) + struct.unpack("<6H", e[14:26]) + struct.unpack("<2H", e[28:32])
    return list(units)


class Fat32:
    def __init__(self, image: bytes):
        self.image = image
        if image[510:512] != b"\x55\xaa":
            raise SolveError("no boot signature in sector 0")
        parts = []
        for k in range(4):
            p = image[0x1BE + 16 * k:0x1CE + 16 * k]
            kind = p[4]
            start, count = struct.unpack("<II", p[8:16])
            if kind and count:
                parts.append((kind, start, count))
        fat32 = [p for p in parts if p[0] in (0x0B, 0x0C)]
        if len(fat32) != 1:
            raise SolveError(f"expected one FAT32 partition, found {parts}")
        _, self.part_start, self.part_sectors = fat32[0]
        b = image[self.part_start * 512:self.part_start * 512 + 512]
        (self.bytes_per_sector, self.sec_per_clus, self.reserved, self.num_fats, root_ents, tot16,
         _media, fat16) = struct.unpack("<HBHBHHBH", b[0x0B:0x18])
        self.total = struct.unpack("<I", b[0x20:0x24])[0]
        self.fat_size, _flags, _ver, self.root_cluster = struct.unpack("<IHHI", b[0x24:0x30])
        self.serial = struct.unpack("<I", b[0x43:0x47])[0]
        if root_ents or tot16 or fat16 or b[0x52:0x5A] != b"FAT32   ":
            raise SolveError("the partition is not FAT32")
        self.cluster_size = self.bytes_per_sector * self.sec_per_clus
        data_sectors = self.total - self.reserved - self.num_fats * self.fat_size
        self.cluster_count = data_sectors // self.sec_per_clus
        if self.cluster_count < 65525:
            raise SolveError("too few clusters for FAT32")
        fat_off = (self.part_start + self.reserved) * self.bytes_per_sector
        raw = image[fat_off:fat_off + (self.cluster_count + 2) * 4]
        self.fat = [x & 0x0FFFFFFF for x in struct.unpack(f"<{self.cluster_count + 2}I", raw)]
        self.data_start = self.part_start + self.reserved + self.num_fats * self.fat_size
        self.entries = []
        self._walk(self.root_cluster, "", set())

    def cluster(self, c: int) -> bytes:
        off = (self.data_start + (c - 2) * self.sec_per_clus) * self.bytes_per_sector
        return self.image[off:off + self.cluster_size]

    def chain(self, c: int) -> list:
        out = []
        while 2 <= c < 0x0FFFFFF8 and c not in out:
            out.append(c)
            c = self.fat[c]
        return out

    def _walk(self, first: int, path: str, seen: set):
        if first in seen:
            return
        seen.add(first)
        raw = b"".join(self.cluster(c) for c in self.chain(first))
        pending = []
        for i in range(0, len(raw), 32):
            e = raw[i:i + 32]
            if e[0] == 0x00:
                pending = []
                continue
            if e[11] == 0x0F:
                pending.append(e)
                continue
            deleted = e[0] == 0xE5
            short = bytearray(e[0:11])
            name = None
            if pending:
                pieces = pending[::-1]
                units = []
                for p in pieces:
                    units += _lfn_chars(p)
                text = ""
                for u in units:
                    if u in (0x0000, 0xFFFF):
                        break
                    text += chr(u)
                want = pieces[0][13]
                if deleted and text:
                    short[0] = ord(text[0].upper())
                if _lfn_checksum(bytes(short)) == want and all(p[13] == want for p in pieces):
                    name = text
            pending = []
            if bytes(e[0:2]) in (b". ", b".."):
                continue
            ntres = e[12]
            if name is None:
                base, ext = bytes(short[0:8]).decode("latin-1").rstrip(), bytes(short[8:11]).decode("latin-1").rstrip()
                if ntres & 0x08:
                    base = base.lower()
                if ntres & 0x10:
                    ext = ext.lower()
                name = base + ("." + ext if ext else "")
                if deleted:
                    name = "?" + name[1:]
            attr = e[11]
            tenth, ctime, cdate, _adate, hi, wtime, wdate, lo, size = struct.unpack("<BHHHHHHHI", e[13:32])
            entry = FatEntry(f"{path}\\{name}", name, attr, deleted, (hi << 16) | lo, size,
                             _fat_datetime(cdate, ctime, tenth), _fat_datetime(wdate, wtime), bytes(short))
            self.entries.append(entry)
            if entry.is_dir and not deleted and entry.start:
                self._walk(entry.start, entry.path, seen)

    # -- what is where -------------------------------------------------------

    def place(self):
        """Give every entry its clusters: live ones from the table, deleted
        ones from where they began, skipping anything that belongs to
        another file. Returns the set of clusters something claims."""
        live = set()
        for c in range(2, self.cluster_count + 2):
            if self.fat[c]:
                live.add(c)
        for e in self.entries:
            if not e.deleted and e.start:
                e.clusters = self.chain(e.start)
        gone = [e for e in self.entries if e.deleted and e.size and e.start]
        need = {id(e): -(-e.size // self.cluster_size) for e in gone}
        starts = {e.start: e for e in gone}
        claimed = set()
        # Files whose own run is free and crosses no other file's start were
        # written in one piece.
        simple = []
        for e in gone:
            run = range(e.start, e.start + need[id(e)])
            if all(c not in live for c in run) and not any(s in starts and s != e.start for s in run):
                e.clusters = list(run)
                claimed.update(run)
                simple.append(e)
        for e in gone:
            if e in simple:
                continue
            got, c = [], e.start
            while len(got) < need[id(e)] and c < self.cluster_count + 2:
                if c not in live and c not in claimed:
                    got.append(c)
                c += 1
            e.clusters = got
            claimed.update(got)
        return live | claimed

    def read(self, e: FatEntry) -> bytes:
        return b"".join(self.cluster(c) for c in e.clusters)[:e.size]

    def carve(self, taken: set) -> list:
        """Files left in clusters nobody claims: one from each cluster that
        begins a letter, through the clusters after it, to the first NUL."""
        out, c = [], 2
        top = self.cluster_count + 2
        while c < top:
            if c in taken:
                c += 1
                continue
            data = self.cluster(c)
            if not data.startswith(b"FOR "):
                c += 1
                continue
            first, buf = c, bytearray(data)
            c += 1
            while c < top and c not in taken and b"\x00" not in buf:
                nxt = self.cluster(c)
                if nxt.startswith(b"FOR ") or not any(nxt):
                    break
                buf += nxt
                c += 1
            out.append({"cluster": first, "data": bytes(buf).split(b"\x00", 1)[0]})
        return out


# --------------------------------------------------------------------------
# The letters
# --------------------------------------------------------------------------

def parse_letter(data: bytes) -> dict:
    text = data.decode("ascii", "replace").replace("\r\n", "\n")
    lines = text.split("\n")
    rows = [ln for ln in lines[1:] if GROUP_ROW.match(ln.strip())]
    return {"heading": lines[0].strip(), "cipher": "".join(rows).replace(" ", ""),
            "clear": [ln for ln in lines[1:] if ln.strip() and not GROUP_ROW.match(ln.strip())]}


def keyed_alphabet(name: str) -> str:
    out = []
    for c in re.sub(r"[^A-Z]", "", name.upper()) + A_Z:
        if c not in out:
            out.append(c)
    return "".join(out)


def ic(values) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    counts = Counter(values)
    return sum(k * (k - 1) for k in counts.values()) / (n * (n - 1))


def periods(text: str, max_len: int = MAX_PERIOD) -> list:
    """Lengths whose columns read like a language, shortest first. The index
    of coincidence is the same whatever order the alphabet is in. A word
    with a letter repeated at some distance makes that divisor of its
    length score nearly as well, so every length close to the best is a
    candidate, and the reading decides."""
    scores = {n: sum(ic(text[i::n]) for i in range(n)) / n for n in range(1, max_len + 1)}
    best = max(scores.values())
    if best < IC_FLOOR:
        raise SolveError("no length gives columns that read like a language")
    return sorted(n for n, s in scores.items() if s >= 0.9 * best)


def chi_squared(counts, n) -> float:
    return sum((counts[i] - n * ENGLISH_P[i]) ** 2 / (n * ENGLISH_P[i]) for i in range(26))


class Bigrams:
    """English bigram log-probabilities, from the documentation every Python
    carries with it."""

    def __init__(self):
        from pydoc_data.topics import topics
        text = re.sub(r"[^A-Z]", "", " ".join(topics.values()).upper())
        pairs = Counter(text[i:i + 2] for i in range(len(text) - 1))
        total = sum(pairs.values()) + 26 * 26
        self.table = [[math.log((pairs.get(a + b, 0) + 1) / total) for b in A_Z] for a in A_Z]
        firsts = Counter(text[:-1])
        self.cond = [[self.table[i][j] - math.log((firsts.get(A_Z[i], 0) + 26) / total)
                      for j in range(26)] for i in range(26)]

    def score(self, s: str) -> float:
        """Mean log P(next letter | letter)."""
        idx = [ord(c) - 65 for c in s]
        return sum(self.cond[a][b] for a, b in zip(idx, idx[1:])) / max(1, len(idx) - 1)


_BIGRAMS = None


def bigrams() -> Bigrams:
    global _BIGRAMS
    if _BIGRAMS is None:
        _BIGRAMS = Bigrams()
    return _BIGRAMS


def _outside_line(plain: str) -> str:
    a = plain.find(LINE_START)
    b = plain.find(LINE_END, a + len(LINE_START)) if a >= 0 else -1
    if a < 0 or b < 0:
        return plain
    return plain[:a] + plain[b + len(LINE_END):]


def solve_letter(cipher: str, name: str, n: int):
    """Read one letter with its alphabet keyed on `name`. Returns the reading
    or None if this name does not open it."""
    k = keyed_alphabet(name)
    pos = {c: i for i, c in enumerate(k)}
    idx = [pos[c] for c in cipher]
    shifts = []
    for j in range(n):
        col = idx[j::n]
        best = None
        for s in range(26):
            counts = [0] * 26
            for x in col:
                counts[ord(k[(x - s) % 26]) - 65] += 1
            score = chi_squared(counts, len(col))
            if best is None or score < best[0]:
                best = (score, s)
        shifts.append(best[1])
    model = bigrams().cond
    letter_of = [ord(c) - 65 for c in k]
    p = [letter_of[(x - shifts[i % n]) % 26] for i, x in enumerate(idx)]
    # A wrong alphabet, or a wrong length, gives noise whatever the shifts.
    if bigrams().score("".join(A_Z[x] for x in p)) < ROUGH_FLOOR:
        return None

    # Tidy the shifts: one column at a time, the shift that makes the
    # bigrams it touches most English.
    for _ in range(6):
        changed = False
        for j in range(n):
            positions = range(j, len(idx), n)
            best = None
            for s in range(26):
                total = 0.0
                for i in positions:
                    here = letter_of[(idx[i] - s) % 26]
                    if i > 0:
                        total += model[p[i - 1]][here]
                    if i + 1 < len(idx):
                        total += model[here][p[i + 1]]
                if best is None or total > best[0]:
                    best = (total, s)
            if best[1] != shifts[j]:
                shifts[j] = best[1]
                for i in positions:
                    p[i] = letter_of[(idx[i] - shifts[j]) % 26]
                changed = True
        if not changed:
            break
    plain = "".join(A_Z[x] for x in p)
    if plain.count(LINE_START) != 1 or plain.count(LINE_END) != 1:
        return None
    if plain.find(LINE_END) < plain.find(LINE_START):
        return None
    if bigrams().score(_outside_line(plain)) < BIGRAM_FLOOR:
        return None
    return {"name": name, "word": "".join(k[s] for s in shifts), "plain": plain, "period": n}


def line_of(plain: str) -> str:
    a = plain.index(LINE_START) + len(LINE_START)
    return plain[a:plain.index(LINE_END, a)]


def add_lines(lines) -> str:
    return "".join(A_Z[sum(ord(s[i]) - 65 for s in lines) % 26] for i in range(len(lines[0])))


# --------------------------------------------------------------------------
# Putting it together
# --------------------------------------------------------------------------

def read_stick(files: dict) -> dict:
    image = files[_one(files, ".dd")]
    note = files[_one(files, "lab_note.txt")].decode("utf-8")
    m = LAB_SHA_RE.search(note)
    if not m or hashlib.sha256(image).hexdigest() != m.group(1):
        raise SolveError("the copy does not match the lab's SHA-256")
    fs = Fat32(image)
    taken = fs.place()
    found = []
    for e in fs.entries:
        if e.is_dir or not e.size:
            continue
        data = fs.read(e)
        if data.startswith(b"FOR "):
            found.append({"where": e.path, "deleted": e.deleted, "entry": e, "data": data,
                          "clusters": e.clusters})
    for o in fs.carve(taken):
        found.append({"where": f"cluster {o['cluster']}", "deleted": True, "entry": None,
                      "data": o["data"], "clusters": None})
    return {"fs": fs, "letters": found}


def analyse(files: dict, names) -> dict:
    """Everything up to, not including, the arrest record."""
    names = list(names)
    stick = read_stick(files)
    opened, set_aside = [], []
    for item in stick["letters"]:
        letter = parse_letter(item["data"])
        if len(letter["cipher"]) < 100:
            continue
        lengths = periods(letter["cipher"])
        readings = []
        for name in names:
            for n in lengths:
                r = solve_letter(letter["cipher"], name, n)
                if r:
                    readings.append(r)
                    break
        if len(readings) > 1:
            raise SolveError(f"{item['where']} opens with more than one name")
        if readings:
            opened.append(dict(item, **letter, **readings[0]))
        else:
            set_aside.append(dict(item, **letter, periods=lengths))
    by_name = {}
    for o in opened:
        by_name.setdefault(o["name"], []).append(o)
    missing = [name for name in names if name not in by_name]
    if missing:
        raise SolveError(f"no letter on the stick opens with {missing}")
    if any(len(v) != 1 for v in by_name.values()) or len(opened) != len(names):
        raise SolveError("each name should open exactly one letter")
    lines = [line_of(o["plain"]) for o in opened]
    if len({len(x) for x in lines}) != 1:
        raise SolveError("the lines are not all the same length")
    message = add_lines(lines)
    if bigrams().score(message.rstrip("X")) < MESSAGE_FLOOR:
        raise SolveError(f"the lines laid together do not read: {message}")
    at = message.find("WORD")
    if at < 0:
        raise SolveError(f"the lines laid together give no word: {message}")
    word = message[at + 4:].rstrip("X")
    own = [o for o in opened if "LOCKEDWITHMYOWNNAME" in o["plain"]]
    if len(own) != 1:
        raise SolveError("no one letter says it is locked with its writer's own name")
    return {"stick": stick, "opened": opened, "set_aside": set_aside, "lines": lines,
            "message": message, "word": word, "who": own[0]["name"],
            "serial": f"{stick['fs'].serial >> 16:04X}-{stick['fs'].serial & 0xFFFF:04X}"}


def read_arrest(tool, files: dict, word: str, who: str) -> str:
    blob = files[_one(files, "arrest.sealed")]
    released = _unzip(tool.open_contents(blob, word, who))
    text = next(iter(released.values())).decode("utf-8")
    m = REFERENCE_RE.search(text)
    if not m:
        raise SolveError("the arrest record has no reference")
    flag = f"L3m0n{{{m.group(1)}}}"
    if not FLAG_RE.match(flag):
        raise SolveError(f"reference did not read as a flag: {flag!r}")
    return flag


def solve_reply(tool, files: dict, names) -> dict:
    result = analyse(files, names)
    result["flag"] = read_arrest(tool, files, result["word"], result["who"])
    result["lead"] = result["who"]
    return result


def solve_from_zip(zip_path: str, seal: str, names):
    """(flag, who he is) from a participant's zip, episode 6's flag, and the
    six names the series gave, in order. The sixth opens the reply."""
    names = list(names)
    if not names:
        raise SolveError("no names given")
    tool, files = open_reply(zip_path, seal, names[-1])
    result = solve_reply(tool, files, names)
    return result["flag"], result["lead"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Reference solver, The Mentalist episode 7.")
    ap.add_argument("zip", help="red_john_<id>.zip")
    ap.add_argument("--seal", required=True, help="episode 6's flag (the case opening's reference)")
    ap.add_argument("--names", nargs=6, required=True, metavar="NAME",
                    help="the six names the series gave, episode 1 to episode 6")
    args = ap.parse_args(argv)
    flag, lead = solve_from_zip(args.zip, args.seal, args.names)
    print(f"flag  {flag}")
    print(f"lead  {lead}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
