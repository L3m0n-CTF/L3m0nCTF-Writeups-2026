"""Independent reference solver for The Mentalist, episode 2: The Tip Line.

Works from a participant's downloaded zip plus what episode 1 gave them --
the evidence seal off exhibit 14's photo slate (episode 1's flag) and the
name on its index card. It never imports generate.py and never sees the
server secret.

1. Open the file. The bundle ships Records' release tool (unseal.py); this
   runs that same tool, from the zip, with the seal and the name.

2. Decide which dictation to trust. The transcripts hold two: TL-1131
   (12 Nov 2006) and TL-1164A (21 Nov 2006), which says to throw TL-1131
   away. The call register says TL-1164A was entered in 2014, by a Records
   account, eight years after the call it describes -- every other row was
   entered within minutes. That is not a contemporaneous record, so it is
   set aside. (TL-1131, once read, says the same thing in its own words:
   anyone using the name after that night is not him.)

3. Take TL-1131's groups in order. The desk notes the line dropped once and
   the caller re-read the group before; that group appears twice across the
   note, and the second copy is dropped. Keeping it shifts everything after
   the note out of step with the key.

4. Key length. Average index of coincidence over the columns, for each
   candidate length: English text sits near 0.066, uniform noise near
   0.038. Multiples of the true length score as well as it does, and its
   divisors score part-way, so take the smallest length that scores like
   the best one.

5. Key. Each column is a Caesar shift of English; take the shift that
   minimises chi-squared against English letter frequencies.

6. Check the result reads as English before using it, then read the two
   spelled-out items: the reference (digits as words, a-f as phonetic
   letters) and the name ("FIRST NAME ... SURNAME ...").
"""
import argparse
import importlib.util
import os
import csv
import datetime
import io
import re
import sys
import types
import zipfile

ENGLISH = {
    "A": 8.167, "B": 1.492, "C": 2.782, "D": 4.253, "E": 12.702, "F": 2.228, "G": 2.015,
    "H": 6.094, "I": 6.966, "J": 0.153, "K": 0.772, "L": 4.025, "M": 2.406, "N": 6.749,
    "O": 7.507, "P": 1.929, "Q": 0.095, "R": 5.987, "S": 6.327, "T": 9.056, "U": 2.758,
    "V": 0.978, "W": 2.360, "X": 0.150, "Y": 1.974, "Z": 0.074,
}
_TOTAL = sum(ENGLISH.values())
ENGLISH_P = [ENGLISH[c] / _TOTAL for c in sorted(ENGLISH)]

ENGLISH_IC_FLOOR = 0.058
MAX_KEY_LENGTH = 20

NATO = dict(zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    ("ALPHA BRAVO CHARLIE DELTA ECHO FOXTROT GOLF HOTEL INDIA JULIETT KILO LIMA MIKE NOVEMBER "
     "OSCAR PAPA QUEBEC ROMEO SIERRA TANGO UNIFORM VICTOR WHISKEY XRAY YANKEE ZULU").split()))
DIGITS = dict(zip("0123456789", "ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE".split()))
REFERENCE_WORDS = {w: d for d, w in DIGITS.items()}
REFERENCE_WORDS.update({NATO[c]: c.lower() for c in "ABCDEF"})
NAME_WORDS = {w: c for c, w in NATO.items()}

FLAG_RE = re.compile(r"^L3m0n\{[0-9a-f]{32}\}$")
ENTRY_HEAD = re.compile(r"^(TL-\d+[A-Z]?)\s+\w{3} (\d{1,2} \w{3} \d{4})\s+(\d{2}:\d{2})")
GROUP_ROW = re.compile(r"^\s*\d+\s+((?:[A-Z]{5}\s*)+)$")
NOTE = object()


class SolveError(ValueError):
    pass


# --------------------------------------------------------------------------
# Opening the file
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
    spec = importlib.util.spec_from_file_location("tip_line_release_tool", canonical_path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def open_records(zip_path: str, seal: str, name: str) -> dict:
    """{filename: text} of the sealed file's contents."""
    tool = load_release_tool(zip_path)
    with zipfile.ZipFile(zip_path) as z:
        sealed = [n for n in z.namelist() if n.endswith(".sealed")]
        if len(sealed) != 1:
            raise SolveError(f"expected one sealed file in the bundle, found {sealed}")
        blob = z.read(sealed[0])
    contents = tool.open_contents(blob, seal, name)
    with zipfile.ZipFile(io.BytesIO(contents)) as z:
        return {n: z.read(n).decode("utf-8") for n in z.namelist()}


# --------------------------------------------------------------------------
# Paperwork
# --------------------------------------------------------------------------

def parse_transcripts(text: str):
    """[{ref, when, tokens}] where tokens are 5-letter groups, with NOTE
    wherever the desk interrupted the groups with a bracketed note."""
    entries, cur = [], None
    for line in text.splitlines():
        head = ENTRY_HEAD.match(line)
        if head:
            when = datetime.datetime.strptime(f"{head.group(2)} {head.group(3)}", "%d %b %Y %H:%M")
            cur = {"ref": head.group(1), "when": when, "tokens": []}
            entries.append(cur)
            continue
        if cur is None:
            continue
        row = GROUP_ROW.match(line)
        if row:
            cur["tokens"].extend(row.group(1).split())
        elif line.strip().startswith("[") and cur["tokens"]:
            cur["tokens"].append(NOTE)
    return [e for e in entries if any(t is not NOTE for t in e["tokens"])]


def groups_as_sent(tokens):
    """Drop a group re-read after an interruption: the same group on both
    sides of a desk note is one group, written down twice."""
    out, after_note = [], False
    for t in tokens:
        if t is NOTE:
            after_note = True
            continue
        if after_note and out and t == out[-1]:
            after_note = False
            continue
        after_note = False
        out.append(t)
    return out


def entered_after_the_fact(call_log_text: str, max_delay=datetime.timedelta(days=1)):
    """Refs whose register row was written long after the call itself."""
    late = set()
    for row in csv.DictReader(io.StringIO(call_log_text)):
        received = datetime.datetime.strptime(row["received"], "%Y-%m-%d %H:%M")
        entered = datetime.datetime.strptime(row["entered_at"], "%Y-%m-%d %H:%M")
        if entered - received > max_delay:
            late.add(row["ref"])
    return late


# --------------------------------------------------------------------------
# Cryptanalysis
# --------------------------------------------------------------------------

def ic(s: str) -> float:
    n = len(s)
    if n < 2:
        return 0.0
    counts = [0] * 26
    for c in s:
        counts[ord(c) - 65] += 1
    return sum(k * (k - 1) for k in counts) / (n * (n - 1))


def column_ic(text: str, length: int) -> float:
    return sum(ic(text[i::length]) for i in range(length)) / length


def key_length(text: str, max_len: int = MAX_KEY_LENGTH) -> int:
    scores = {n: column_ic(text, n) for n in range(1, max_len + 1)}
    best = max(scores.values())
    if best < ENGLISH_IC_FLOOR:
        raise SolveError(f"no candidate length up to {max_len} gives English-like columns")
    return min(n for n, s in scores.items() if s >= 0.9 * best)


def chi_squared(s: str) -> float:
    n = len(s)
    counts = [0] * 26
    for c in s:
        counts[ord(c) - 65] += 1
    return sum((counts[i] - n * ENGLISH_P[i]) ** 2 / (n * ENGLISH_P[i]) for i in range(26))


def best_shift(column: str) -> int:
    def score(shift):
        return chi_squared("".join(chr((ord(c) - 65 - shift) % 26 + 65) for c in column))
    return min(range(26), key=score)


def recover_key(text: str, length: int) -> str:
    return "".join(chr(best_shift(text[i::length]) + 65) for i in range(length))


def decrypt(text: str, key: str) -> str:
    ks = [ord(k) - 65 for k in key]
    return "".join(chr((ord(c) - 65 - ks[i % len(ks)]) % 26 + 65) for i, c in enumerate(text))


def reads_as_english(text: str) -> bool:
    return ic(text) >= ENGLISH_IC_FLOOR and chi_squared(text) / len(text) < 0.25


# --------------------------------------------------------------------------
# Reading what it says
# --------------------------------------------------------------------------

def read_spelled(text: str, pos: int, vocab: dict):
    """Consume phonetic words from pos. Returns (symbols, end). The word
    lists are prefix-free, so at most one word can start at any position."""
    out = []
    while True:
        for word, sym in vocab.items():
            if text.startswith(word, pos):
                out.append(sym)
                pos += len(word)
                break
        else:
            return "".join(out), pos


def read_reference(plain: str) -> str:
    start = plain.find("REFERENCEBEGINS")
    if start < 0:
        raise SolveError("no reference in the message")
    ref, end = read_spelled(plain, start + len("REFERENCEBEGINS"), REFERENCE_WORDS)
    if not plain.startswith("REFERENCEENDS", end):
        raise SolveError(f"reference not terminated where expected: {plain[end:end + 20]!r}")
    return ref


def read_name(plain: str) -> str:
    start = plain.find("FIRSTNAME")
    if start < 0:
        raise SolveError("no spelled name in the message")
    first, pos = read_spelled(plain, start + len("FIRSTNAME"), NAME_WORDS)
    if not plain.startswith("SURNAME", pos):
        raise SolveError("spelled name has no surname")
    surname, _ = read_spelled(plain, pos + len("SURNAME"), NAME_WORDS)
    return f"{first} {surname}"


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

def solve_records(call_log: str, transcripts: str) -> dict:
    late = entered_after_the_fact(call_log)
    entries = sorted(parse_transcripts(transcripts), key=lambda e: e["when"])
    trusted = [e for e in entries if e["ref"] not in late]
    if not trusted:
        raise SolveError("no dictation in the transcripts has a contemporaneous register entry")
    entry = trusted[0]
    ciphertext = "".join(groups_as_sent(entry["tokens"]))
    length = key_length(ciphertext)
    key = recover_key(ciphertext, length)
    plain = decrypt(ciphertext, key)
    if not reads_as_english(plain):
        raise SolveError(f"{entry['ref']} under key {key} does not read as English")
    flag = f"L3m0n{{{read_reference(plain)}}}"
    if not FLAG_RE.match(flag):
        raise SolveError(f"reference did not read as a flag: {flag!r}")
    return {
        "flag": flag,
        "lead": read_name(plain),
        "entry": entry["ref"],
        "set_aside": sorted(e["ref"] for e in entries if e is not entry),
        "key_length": length,
        "key": key,
        "plaintext": plain,
    }


def solve_from_zip(zip_path: str, seal: str, name: str = "LANTERN MOTH"):
    """(flag, lead) from a participant's zip and episode 1's seal and name."""
    files = open_records(zip_path, seal, name)
    result = solve_records(files["call_log.csv"], files["transcripts.txt"])
    return result["flag"], result["lead"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Reference solver, The Mentalist episode 2.")
    ap.add_argument("zip", help="tip_line_<id>.zip")
    ap.add_argument("--seal", required=True, help="episode 1's flag (the evidence seal on exhibit 14)")
    ap.add_argument("--name", default="LANTERN MOTH", help="episode 1's lead")
    args = ap.parse_args(argv)
    files = open_records(args.zip, args.seal, args.name)
    result = solve_records(files["call_log.csv"], files["transcripts.txt"])
    print(f"flag  {result['flag']}")
    print(f"lead  {result['lead']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
