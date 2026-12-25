"""Independent reference solver for The Mentalist, episode 3: Chain of Custody.

Works from a participant's downloaded zip plus what episode 2 gave them --
the callback reference in the source's message (episode 2's flag) and the
name the box is held under. It never imports generate.py and never sees
the server secret.

1. Open Records' reply with the release tool shipped in the bundle.

2. Find the file whose record lies about when it was last written. For
   every file in the $MFT export, take its USN journal records (same entry
   AND sequence number):

   - A file the journal saw being created is new on this drive. If its $SI
     created time is older than its $FILE_NAME created time, the older
     times came with it from wherever it was copied from. That is what a
     copy or a restore looks like. It is not a lie about this file's
     history, so it is set aside.
   - A file the journal did not see created, but did see written to, and
     whose $SI LastModified still claims a time before that write, has had
     its modified time put back. There must also be a basic-info change
     after the write, which is when that was done.

   Exactly one file fits. It must then be corroborated by Prefetch: a
   program that started between the write and the basic-info change.
   Programs whose trace loaded the file are reported as well.

3. The true last write is the journal's last content-change record for
   that file, to the second. The exports are UTC. Convert to the host's
   local time using the TimeZoneInformation values in the lab's note: the
   full rule (StandardStart/DaylightStart, Bias, DaylightBias), not the
   key name.

4. The door log is local time. Pair each badge's IN/OUT events at the
   Imaging Room (where the workstation stood) and take whoever was inside
   at that moment. Exactly one person must be.

5. Open the integrity finding with that local time and that name, and
   read its reference.
"""
import argparse
import importlib.util
import os
import csv
import datetime as dt
import io
import re
import sys
import types
import zipfile
from collections import defaultdict

TICKS = 10_000_000
EPOCH = dt.datetime(1601, 1, 1)
CONTENT = {"DataOverwrite", "DataExtend", "DataTruncation"}
FLAG_RE = re.compile(r"^L3m0n\{[0-9a-f]{32}\}$")
REFERENCE_RE = re.compile(r"Finding reference\s+([0-9a-f]{32})\b")
WORKSTATION_ROOM = "IMAGING ROOM"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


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
    spec = importlib.util.spec_from_file_location("chain_of_custody_release_tool", canonical_path)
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
# Time
# --------------------------------------------------------------------------

def parse_ticks(s: str) -> int:
    """'2014-08-03 06:19:54.7018966' or '2014-08-03 06:19:54' -> FILETIME ticks."""
    whole, _, frac = s.partition(".")
    d = dt.datetime.strptime(whole, "%Y-%m-%d %H:%M:%S") - EPOCH
    return (d.days * 86400 + d.seconds) * TICKS + (int(frac.ljust(7, "0")) if frac else 0)


def ticks_to_datetime(t: int) -> dt.datetime:
    return EPOCH + dt.timedelta(microseconds=t // 10)


_RULE = re.compile(r"month\s+(\d+),\s*week\s+(\d+),\s*(\w+),\s*(\d{1,2}):(\d{2})")


def host_clock(lab_note: str) -> dict:
    """The TimeZoneInformation values the lab transcribed."""
    clock = {}
    for key in ("Bias", "StandardBias", "DaylightBias", "ActiveTimeBias"):
        m = re.search(rf"^\s*{key}\s+(-?\d+)\s*$", lab_note, re.M)
        if not m:
            raise SolveError(f"lab note has no {key}")
        clock[key] = int(m.group(1))
    for key in ("StandardStart", "DaylightStart"):
        m = re.search(rf"^\s*{key}\s+(.+)$", lab_note, re.M)
        rule = _RULE.search(m.group(1)) if m else None
        if not rule:
            raise SolveError(f"lab note has no readable {key}")
        month, week, day, hh, mm = rule.groups()
        clock[key] = (int(month), int(week), DAYS.index(day.capitalize()), int(hh), int(mm))
    return clock


def _rule_date(year: int, rule) -> dt.datetime:
    """Windows' 'week n of the month' (n = 5 means the last), at the given hour."""
    month, week, weekday, hh, mm = rule
    first = dt.date(year, month, 1)
    day = first + dt.timedelta(days=(weekday - first.weekday()) % 7 + 7 * (week - 1))
    while day.month != month:
        day -= dt.timedelta(days=7)
    return dt.datetime.combine(day, dt.time(hh, mm))


def utc_to_local(t: int, clock: dict) -> dt.datetime:
    """UTC ticks to the host's wall clock. Windows: UTC = local + bias."""
    u = ticks_to_datetime(t)
    standard = clock["Bias"] + clock["StandardBias"]
    daylight = clock["Bias"] + clock["DaylightBias"]
    # DaylightStart is given in standard time, StandardStart in daylight time.
    begins = _rule_date(u.year, clock["DaylightStart"]) + dt.timedelta(minutes=standard)
    ends = _rule_date(u.year, clock["StandardStart"]) + dt.timedelta(minutes=daylight)
    bias = daylight if begins <= u < ends else standard
    return u - dt.timedelta(minutes=bias)


# --------------------------------------------------------------------------
# The drive
# --------------------------------------------------------------------------

def _reasons(row) -> set:
    return set(row["UpdateReasons"].split("|"))


def find_altered(mft_text: str, usn_text: str, prefetch_text: str) -> dict:
    journal = defaultdict(list)
    for r in csv.DictReader(io.StringIO(usn_text)):
        journal[(int(r["EntryNumber"]), int(r["SequenceNumber"]))].append(r)

    candidates, copied_in, agrees = [], [], []
    for row in csv.DictReader(io.StringIO(mft_text)):
        if row["InUse"] != "True" or row["IsDirectory"] == "True":
            continue
        recs = sorted(journal.get((int(row["EntryNumber"]), int(row["SequenceNumber"])), []),
                      key=lambda r: int(r["UpdateSequenceNumber"]))
        if not recs:
            continue
        path = row["ParentPath"] + "\\" + row["FileName"]
        if any("FileCreate" in _reasons(r) for r in recs):
            if parse_ticks(row["Created0x10"]) < parse_ticks(row["Created0x30"]):
                copied_in.append(path)
            continue
        writes = [parse_ticks(r["UpdateTimestamp"]) for r in recs if _reasons(r) & CONTENT]
        if not writes:
            continue
        last_write = max(writes)
        claimed = parse_ticks(row["LastModified0x10"])
        if claimed + TICKS >= last_write:
            agrees.append(path)
            continue
        resets = [parse_ticks(r["UpdateTimestamp"]) for r in recs
                  if "BasicInfoChange" in _reasons(r) and parse_ticks(r["UpdateTimestamp"]) > last_write]
        if not resets:
            continue
        candidates.append({
            "path": path,
            "name": row["FileName"],
            "last_write": last_write,
            "claimed_modified": claimed,
            "reset": min(resets),
            "record_changed": parse_ticks(row["LastRecordChange0x10"]),
            "journal_last": max(parse_ticks(r["UpdateTimestamp"]) for r in recs),
        })
    if len(candidates) != 1:
        raise SolveError(f"expected one file whose record contradicts the journal, found "
                         f"{[c['path'] for c in candidates]}")
    found = candidates[0]
    if abs(found["record_changed"] - found["journal_last"]) > TICKS:
        raise SolveError("the record's last change does not match the journal's last record")

    tail = found["path"][1:].upper()
    started_between, loaded_it = [], []
    for p in csv.DictReader(io.StringIO(prefetch_text)):
        last_run = parse_ticks(p["LastRun"])
        if found["last_write"] - found["last_write"] % TICKS <= last_run <= found["reset"]:
            started_between.append(p["ExecutableName"])
        if any(f.endswith(tail) for f in p["FilesLoaded"].split(", ")):
            loaded_it.append(p["ExecutableName"])
    if not started_between:
        raise SolveError("no program started between the write and the reset; nothing corroborates it")
    found.update({"started_between": started_between, "loaded_by": loaded_it,
                  "copied_in": copied_in, "consistent_edits": agrees})
    return found


# --------------------------------------------------------------------------
# The door log
# --------------------------------------------------------------------------

def inside(door_log_text: str, door: str, when: dt.datetime):
    """Cardholders the door log places inside `door` at local time `when`."""
    open_spans, spans = {}, []
    for r in csv.DictReader(io.StringIO(door_log_text)):
        if r["door"] != door or r["event"] != "GRANTED":
            continue
        t = dt.datetime.strptime(r["local_time"], "%Y-%m-%d %H:%M:%S")
        if r["reader"] == "IN":
            open_spans[r["cardholder"]] = t
        elif r["cardholder"] in open_spans:
            spans.append((open_spans.pop(r["cardholder"]), t, r["cardholder"]))
    return sorted({who for start, end, who in spans if start <= when <= end})


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

def analyse(files: dict) -> dict:
    """What to cite: the local time, to the second, and the name. No unsealing."""
    found = find_altered(_text(files, "_MFT.csv"), _text(files, "_UsnJrnl_J.csv"),
                         _text(files, "_Prefetch.csv"))
    clock = host_clock(_text(files, "lab_note.txt"))
    local = utc_to_local(found["last_write"], clock)
    people = inside(_text(files, "door_log.csv"), WORKSTATION_ROOM, local)
    if len(people) != 1:
        raise SolveError(f"expected one person in the {WORKSTATION_ROOM} at {local}, found {people}")
    found.update({"local": local, "time": local.strftime("%Y-%m-%d %H:%M:%S"), "who": people[0]})
    return found


def read_finding(tool, files: dict, time_text: str, name: str) -> str:
    blob = files[_one(files, "integrity_finding.sealed")]
    released = _unzip(tool.open_contents(blob, time_text, name))
    text = next(iter(released.values())).decode("utf-8")
    m = REFERENCE_RE.search(text)
    if not m:
        raise SolveError("the finding has no reference")
    flag = f"L3m0n{{{m.group(1)}}}"
    if not FLAG_RE.match(flag):
        raise SolveError(f"reference did not read as a flag: {flag!r}")
    return flag


def solve_reply(tool, files: dict) -> dict:
    result = analyse(files)
    result["flag"] = read_finding(tool, files, result["time"], result["who"])
    result["lead"] = result["who"]
    return result


def solve_from_zip(zip_path: str, seal: str, name: str = "CLARA HOLLOWAY"):
    """(flag, lead) from a participant's zip and episode 2's flag and lead."""
    tool, files = open_reply(zip_path, seal, name)
    result = solve_reply(tool, files)
    return result["flag"], result["lead"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Reference solver, The Mentalist episode 3.")
    ap.add_argument("zip", help="chain_of_custody_<id>.zip")
    ap.add_argument("--seal", required=True, help="episode 2's flag (the source's callback reference)")
    ap.add_argument("--name", default="CLARA HOLLOWAY", help="episode 2's lead")
    args = ap.parse_args(argv)
    tool, files = open_reply(args.zip, args.seal, args.name)
    result = solve_reply(tool, files)
    print(f"flag  {result['flag']}")
    print(f"lead  {result['lead']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
