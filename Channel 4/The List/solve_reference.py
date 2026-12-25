"""Independent reference solver for The Mentalist, episode 5: The List.

Works from a participant's downloaded zip plus what episode 4 gave them --
the referral's reference (episode 4's flag) and the name it gives. It never
imports generate.py and never sees the server secret.

1. Open the Digital Forensics Section's reply with the release tool shipped
   in the bundle. It holds a letter, the lab's note, a reduced memory image
   in LiME's format, Volatility 3's pslist, vadinfo and memmap for it, and
   a sealed certificate.

2. Read the image the way the lab says it is laid out: each LiME range
   header gives the physical addresses of the pages after it. Check that
   every page memmap lists is where memmap says it is.

3. Rebuild each process's private, writable regions (vadinfo) in virtual
   order, page by page, from memmap: physical memory keeps a process's
   pages in no particular order, so only the page tables -- which memmap
   is a dump of -- say which page follows which. Pages memmap does not
   list read as zeroes.

4. Look for the document in those regions and, separately, in each page
   that no process owns. A document is recognised by its structure, not
   its magic (freeing a heap block overwrites its first sixteen bytes):
   a header whose CRC-32 covers it from offset 0x10, a title, the two
   lengths, and then a zlib stream that inflates to records, each with
   its own length and CRC-32. None of it is text in the image: the records
   are only readable once the stream inflates, and the stream only
   inflates whole from the pages in virtual order. A document found in a
   page nobody owns cannot be put back together and belongs to no
   running process.

5. Of the documents that are whole -- in a running process's memory,
   header and every record checking -- take the highest revision. Its
   last record is the word. The name is in the record whose other field
   is the alias the certificate's prompt asks about -- read from the
   prompt, not assumed.

6. Open the certificate with the word and the name and read its
   reference.
"""
import argparse
import importlib.util
import os
import csv
import io
import re
import struct
import sys
import types
import zipfile
import zlib

PAGE = 0x1000
LIME_MAGIC = 0x4C694D45
FLAG_RE = re.compile(r"^L3m0n\{[0-9a-f]{32}\}$")
REFERENCE_RE = re.compile(r"Certificate reference\s+([0-9a-f]{32})\b")
ASK_NAME_RE = re.compile(r"called ([A-Z][A-Z ]*[A-Z])\s*$")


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
    spec = importlib.util.spec_from_file_location("the_list_release_tool", canonical_path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def _unzip(blob: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        return {n: z.read(n) for n in z.namelist()}


def open_reply(zip_path: str, seal: str, name: str):
    """(tool, {filename: bytes}) of the Section's reply."""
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
# The image and Volatility's tables
# --------------------------------------------------------------------------

def read_lime(image: bytes) -> dict:
    """{physical page address: offset of its data in the file}."""
    pages, pos = {}, 0
    while pos < len(image):
        magic, version, start, end = struct.unpack_from("<IIQQ", image, pos)
        if magic != LIME_MAGIC or version != 1 or end < start or (end + 1 - start) % PAGE:
            raise SolveError(f"no LiME range header at offset {pos}")
        pos += 32
        for addr in range(start, end + 1, PAGE):
            pages[addr] = pos
            pos += PAGE
    if pos != len(image):
        raise SolveError("the image does not end on a range")
    return pages


def _rows(text: bytes) -> list:
    return list(csv.DictReader(io.StringIO(text.decode("utf-8"))))


class Memory:
    """The image with Volatility's view of it."""

    def __init__(self, files: dict):
        self.image = files[_one(files, ".lime")]
        self.phys = read_lime(self.image)
        self.names = {int(r["PID"]): r["ImageFileName"] for r in _rows(files[_one(files, "pslist.csv")])}
        self.vads = {}
        for r in _rows(files[_one(files, "vadinfo.csv")]):
            self.vads.setdefault(int(r["PID"]), []).append(
                (int(r["Start VPN"], 16), int(r["End VPN"], 16), r["Protection"],
                 r["PrivateMemory"] == "1", r["File"]))
        self.map = {}      # (pid, virtual page) -> offset in the image
        owned = set()
        for r in _rows(files[_one(files, "memmap.csv")]):
            phys, off = int(r["Physical"], 16), int(r["Offset in File"], 16)
            if self.phys.get(phys) != off:
                raise SolveError(f"memmap and the image disagree about {r['Physical']}")
            self.map[(int(r["PID"]), int(r["Virtual"], 16))] = off
            owned.add(phys)
        self.unowned = sorted(set(self.phys) - owned)

    def page(self, offset: int) -> bytes:
        return self.image[offset:offset + PAGE]

    def region(self, pid: int, start: int, end: int) -> bytes:
        """A region in virtual order; pages not in the copy read as zeroes."""
        out = bytearray()
        for va in range(start, end + 1, PAGE):
            off = self.map.get((pid, va))
            out += self.page(off) if off is not None else bytes(PAGE)
        return bytes(out)

    def private_regions(self):
        """(pid, start, bytes) for every private, writable region that has
        at least one page in the copy."""
        for pid, vads in sorted(self.vads.items()):
            for start, end, prot, private, _ in vads:
                if not private or "READWRITE" not in prot:
                    continue
                if any((pid, va) in self.map for va in range(start, end + 1, PAGE)):
                    yield pid, start, self.region(pid, start, end)


# --------------------------------------------------------------------------
# The document
# --------------------------------------------------------------------------

def parse_record(buf: bytes, pos: int) -> dict:
    rec = {"at": pos, "ok": False, "fields": []}
    if pos + 16 > len(buf):
        rec["why"] = "short"
        return rec
    length, kind, number, nfields, zero = struct.unpack_from("<IHHHH", buf, pos)
    rec.update(length=length, type=kind, number=number)
    if zero or not 16 <= length <= 8192 or pos + length > len(buf) or nfields > 16:
        rec["why"] = "not a record"
        return rec
    at, end = pos + 12, pos + length - 4
    for _ in range(nfields):
        if at + 4 > end:
            rec["why"] = "fields overrun"
            return rec
        _tag, nbytes = struct.unpack_from("<HH", buf, at)
        rec["fields"].append(buf[at + 4:at + 4 + nbytes].decode("utf-16-le", "replace").rstrip("\0"))
        at += 4 + nbytes
    crc_ok = struct.unpack_from("<I", buf, end)[0] == zlib.crc32(buf[pos:end])
    rec["ok"] = at == end and crc_ok
    if not rec["ok"]:
        rec["why"] = "CRC" if at == end else "fields do not fill the record"
    return rec


def inflate(stream: bytes, expect: int):
    """(what a zlib stream inflates to, whether it is whole: it ends where
    the header says, its Adler-32 holds, and it is the length the header
    says). A stream that breaks still gives what came before the break."""
    d, out = zlib.decompressobj(), bytearray()
    try:
        for i in range(0, len(stream), 64):
            out += d.decompress(stream[i:i + 64])
    except zlib.error:
        return bytes(out), False
    return bytes(out), d.eof and not d.unused_data and len(out) == expect


def parse_document(buf: bytes, start: int):
    """The document whose block starts at `start`, or None if there is no
    header there that checks."""
    base = start + 0x10
    if base + 0x26 > len(buf):
        return None
    revision, count, saved, tlen = struct.unpack_from("<IIQH", buf, base + 16)
    title_at = base + 34
    if tlen % 2 or not 4 <= tlen <= 256 or title_at + tlen + 12 > len(buf) or count > 4096:
        return None
    plain_len, body_len = struct.unpack_from("<II", buf, title_at + tlen)
    crc_at = title_at + tlen + 8
    if struct.unpack_from("<I", buf, crc_at)[0] != zlib.crc32(buf[base:crc_at]):
        return None
    doc = {"start": start, "revision": revision, "count": count, "saved": saved,
           "title": buf[title_at:title_at + tlen].decode("utf-16-le", "replace").rstrip("\0"),
           "doc_id": buf[base:base + 16].hex(), "records": []}
    body_at = crc_at + 4
    plain, doc["inflated"] = inflate(buf[body_at:body_at + body_len], plain_len)
    pos = 0
    for _ in range(count):
        rec = parse_record(plain, pos)
        doc["records"].append(rec)
        if rec.get("why") in ("short", "not a record"):
            break
        pos += rec["length"]
    doc["whole"] = (doc["inflated"] and len(doc["records"]) == count
                    and all(r["ok"] for r in doc["records"]))
    return doc


def _scan(buf: bytes):
    for start in range(0, len(buf) - 0x40, 16):
        tlen = struct.unpack_from("<H", buf, start + 0x30)[0]
        if not tlen or tlen % 2 or tlen > 256:
            continue
        doc = parse_document(buf, start)
        if doc is not None:
            yield doc


def find_documents(memory: Memory) -> list:
    """Every document the image holds, with where it was found."""
    found = []
    for pid, start, region in memory.private_regions():
        for doc in _scan(region):
            doc.update(owner=pid, process=memory.names.get(pid), address=start + doc["start"])
            found.append(doc)
    for phys in memory.unowned:
        for doc in _scan(memory.page(memory.phys[phys])):
            doc.update(owner=None, process=None, address=phys + doc["start"])
            found.append(doc)
    return found


def the_list(docs: list) -> dict:
    """The document as it was last kept: whole, in a running process's
    memory, highest revision."""
    whole = [d for d in docs if d["owner"] is not None and d["whole"]]
    if not whole:
        raise SolveError("no whole document in any running process's memory")
    best = max(d["revision"] for d in whole)
    top = [d for d in whole if d["revision"] == best]
    if len({d["doc_id"] for d in top}) != 1:
        raise SolveError("more than one document at the highest revision")
    return top[0]


def word_and_name(doc: dict, alias: str):
    word = doc["records"][-1]["fields"][0]
    named = [r["fields"][0] for r in doc["records"] if alias in r["fields"][1:]]
    if len(named) != 1:
        raise SolveError(f"expected one record for {alias!r}, found {len(named)}")
    return word, named[0]


def candidates(doc: dict) -> list:
    """Names with nobody written against them as bringing them in, that
    are neither the keeper nor struck: the list's own rules leave him among
    these. (Member records: name, office, since, brought in by, status, note.)"""
    kinds = {}
    for r in doc["records"]:
        kinds.setdefault(r["type"], []).append(r)
    members = max(kinds.values(), key=len)
    return [r["fields"][0] for r in members if r["fields"][3] == "" and r["fields"][4] == ""]


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

def certificate_alias(tool, files: dict) -> str:
    header, _ = tool.read_header(files[_one(files, "certificate.sealed")])
    m = ASK_NAME_RE.search(header["asks"][1])
    if not m:
        raise SolveError("the certificate does not say whose name it wants")
    return m.group(1)


def analyse(tool, files: dict) -> dict:
    memory = Memory(files)
    docs = find_documents(memory)
    doc = the_list(docs)
    alias = certificate_alias(tool, files)
    word, name = word_and_name(doc, alias)
    return {"memory": memory, "documents": docs, "list": doc, "word": word, "name": name,
            "alias": alias, "candidates": candidates(doc)}


def read_certificate(tool, files: dict, word: str, name: str) -> str:
    blob = files[_one(files, "certificate.sealed")]
    released = _unzip(tool.open_contents(blob, word, name))
    text = next(iter(released.values())).decode("utf-8")
    m = REFERENCE_RE.search(text)
    if not m:
        raise SolveError("the certificate has no reference")
    flag = f"L3m0n{{{m.group(1)}}}"
    if not FLAG_RE.match(flag):
        raise SolveError(f"reference did not read as a flag: {flag!r}")
    return flag


def solve_reply(tool, files: dict) -> dict:
    result = analyse(tool, files)
    result["flag"] = read_certificate(tool, files, result["word"], result["name"])
    result["lead"] = result["name"]
    return result


def solve_from_zip(zip_path: str, seal: str, name: str = "JUDITH CAIRNS"):
    """(flag, lead) from a participant's zip and episode 4's flag and lead."""
    tool, files = open_reply(zip_path, seal, name)
    result = solve_reply(tool, files)
    return result["flag"], result["lead"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Reference solver, The Mentalist episode 5.")
    ap.add_argument("zip", help="the_list_<id>.zip")
    ap.add_argument("--seal", required=True, help="episode 4's flag (the referral's reference)")
    ap.add_argument("--name", default="JUDITH CAIRNS", help="episode 4's lead")
    args = ap.parse_args(argv)
    flag, lead = solve_from_zip(args.zip, args.seal, args.name)
    print(f"flag  {flag}")
    print(f"lead  {lead}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
