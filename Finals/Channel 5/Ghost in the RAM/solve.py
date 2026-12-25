#!/usr/bin/env python3
"""
Ghost in the RAM - automated solver.

Given the handout capture.pcap and client.core, this:

  1. extracts the single target TLS 1.2 ClientHello random from the PCAP,
  2. scans the core dump for TLSKC001 packed key records,
  3. selects the record whose client_random matches the PCAP,
  4. writes an NSS keylog line:  CLIENT_RANDOM <64 hex> <96 hex>,
  5. asks tshark to decrypt the HTTP conversation,
  6. exports HTTP objects, opens recovery.pack, reads .layer2_notes,
  7. prints the flag.

Only tshark and the Python standard library are required.
"""

import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

MAGIC = b"TLSKC001"
RECORD_SIZE = 100
FLAG_RE = re.compile(r"L3m0n\{[0-9a-fA-F]{32}\}")

# Fields that may carry the ClientHello random depending on tshark version.
RANDOM_FIELDS = [
    "tls.handshake.random",
    "tls.handshake.random_bytes",
    "tls.handshake.client_random",
]


class SolveError(RuntimeError):
    pass


def log(msg, verbose=True):
    if verbose:
        print("[*] %s" % msg, file=sys.stderr)


def run(cmd, verbose=False):
    if verbose:
        print("[cmd] %s" % " ".join(cmd), file=sys.stderr)
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SolveError("command failed (%d): %s\n%s" % (
            p.returncode, " ".join(cmd), p.stderr.decode("utf-8", "replace")))
    return p.stdout.decode("utf-8", "replace")


def find_tshark(explicit):
    if explicit:
        if not os.path.isfile(explicit):
            raise SolveError("tshark not found at %s" % explicit)
        return explicit
    for name in ("tshark", "tshark.exe"):
        p = shutil.which(name)
        if p:
            return p
    raise SolveError(
        "tshark was not found on PATH. Install Wireshark/tshark and re-run, "
        "or pass --tshark /path/to/tshark.")


def extract_client_randoms(pcap, tshark, verbose):
    """Return the set of unique ClientHello randoms (lowercase hex)."""
    last_err = None
    for field in RANDOM_FIELDS:
        try:
            out = run([tshark, "-r", pcap,
                       "-Y", "tls.handshake.type == 1",
                       "-T", "fields", "-e", field], verbose)
        except SolveError as e:
            last_err = e
            continue
        values = set()
        for line in out.splitlines():
            for token in line.split("\t"):
                token = token.strip().lower().replace(":", "")
                if re.fullmatch(r"[0-9a-f]{64}", token):
                    values.add(token)
        if values:
            log("ClientHello random field: %s" % field, verbose)
            return values
    raise SolveError(
        "could not extract a ClientHello random from %s. "
        "Is it a TLS capture? (%s)" % (pcap, last_err or "no values"))


def scan_core(core_path, verbose):
    """Scan the core for valid-looking TLSKC001 records."""
    with open(core_path, "rb") as f:
        data = f.read()

    records = []
    start = 0
    while True:
        off = data.find(MAGIC, start)
        if off < 0:
            break
        start = off + 1
        if off + RECORD_SIZE > len(data):
            continue
        raw = data[off:off + RECORD_SIZE]
        session_id = struct.unpack_from("<I", raw, 8)[0]
        client_random = raw[12:44]
        master_secret = raw[44:92]
        timestamp = struct.unpack_from("<Q", raw, 92)[0]

        # Structural plausibility.  This rejects the bare "TLSKC001" string
        # literal in the stripped binary's read-only data.
        if not (0 < session_id < 1_000_000):
            continue
        if not (1_600_000_000 <= timestamp <= 2_200_000_000):
            continue
        if client_random == b"\x00" * 32:
            continue
        if master_secret == b"\x00" * 48:
            continue

        records.append({
            "offset": off,
            "session_id": session_id,
            "client_random": client_random.hex(),
            "master_secret": master_secret.hex(),
            "timestamp": timestamp,
        })

    log("found %d structured TLSKC001 record(s)" % len(records), verbose)
    return records


def keylog_line(rec):
    return "CLIENT_RANDOM %s %s\n" % (rec["client_random"], rec["master_secret"])


def tshark_http(pcap, tshark, keylog, verbose):
    return run([tshark, "-r", pcap,
                "-o", "tls.keylog_file:%s" % keylog,
                "-Y", "http",
                "-T", "fields",
                "-e", "http.request.uri",
                "-e", "http.response.code"], verbose)


def export_objects(pcap, tshark, keylog, outdir, verbose):
    os.makedirs(outdir, exist_ok=True)
    run([tshark, "-r", pcap,
         "-o", "tls.keylog_file:%s" % keylog,
         "--export-objects", "http,%s" % outdir, "-q"], verbose)


def flag_from_pack(pack_path):
    if not zipfile.is_zipfile(pack_path):
        raise SolveError("%s is not a zip archive" % pack_path)
    with zipfile.ZipFile(pack_path) as z:
        names = z.namelist()
        target = None
        for n in names:
            if n.endswith(".layer2_notes"):
                target = n
                break
        if target is None:
            raise SolveError(
                "recovery.pack has no .layer2_notes member (members: %s)"
                % ", ".join(names))
        text = z.read(target).decode("utf-8", "replace")
    m = FLAG_RE.search(text)
    if not m:
        raise SolveError("no L3m0n{<32 hex>} flag found in .layer2_notes")
    return m.group(0), text


def main():
    ap = argparse.ArgumentParser(
        description="Solve 'Ghost in the RAM' from capture.pcap + client.core")
    ap.add_argument("--pcap", default="capture.pcap")
    ap.add_argument("--core", default="client.core")
    ap.add_argument("--tshark", default=None)
    ap.add_argument("--keylog-out", default=None,
                    help="where to write the keylog (default: temp file)")
    ap.add_argument("--workdir", default=None,
                    help="scratch directory (default: temp dir)")
    ap.add_argument("--record-index", type=int, default=None,
                    help="force candidate record N instead of matching the "
                         "PCAP random (negative test)")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    try:
        if not os.path.isfile(args.pcap):
            raise SolveError("PCAP not found: %s" % args.pcap)
        if not os.path.isfile(args.core):
            raise SolveError("core not found: %s" % args.core)

        tshark = find_tshark(args.tshark)
        log("tshark: %s" % tshark, args.verbose)

        randoms = extract_client_randoms(args.pcap, tshark, args.verbose)
        log("unique ClientHello random(s): %d" % len(randoms), args.verbose)
        for r in sorted(randoms):
            log("  client_random=%s" % r, args.verbose)

        records = scan_core(args.core, args.verbose)
        if not records:
            raise SolveError(
                "no TLSKC001 records found in %s (wrong core dump?)"
                % args.core)

        for i, rec in enumerate(records):
            log("  [%d] off=0x%x sid=%d ts=%d random=%s"
                % (i, rec["offset"], rec["session_id"], rec["timestamp"],
                   rec["client_random"]), args.verbose)

        if args.record_index is not None:
            if not (0 <= args.record_index < len(records)):
                raise SolveError("--record-index out of range (0..%d)"
                                 % (len(records) - 1))
            chosen = records[args.record_index]
            log("forcing candidate %d (negative-test mode)" % args.record_index,
                args.verbose)
        else:
            if len(randoms) != 1:
                log("WARNING: expected exactly one ClientHello random, got %d"
                    % len(randoms), True)
            matches = [r for r in records if r["client_random"] in randoms]
            if not matches:
                raise SolveError(
                    "no core record matches the PCAP ClientHello random. "
                    "Candidates in core: %s"
                    % ", ".join(r["client_random"][:16] + "..." for r in records))
            chosen = matches[0]
            log("matched record offset=0x%x session_id=%d"
                % (chosen["offset"], chosen["session_id"]), args.verbose)

        workdir = args.workdir
        tmp = None
        if workdir is None:
            tmp = tempfile.mkdtemp(prefix="ghost-ram-")
            workdir = tmp
        os.makedirs(workdir, exist_ok=True)

        if args.keylog_out:
            keylog = args.keylog_out
            os.makedirs(os.path.dirname(os.path.abspath(keylog)), exist_ok=True)
        else:
            keylog = os.path.join(workdir, "session.keys")
        with open(keylog, "w") as f:
            f.write(keylog_line(chosen))
        log("wrote keylog %s" % keylog, args.verbose)

        http = tshark_http(args.pcap, tshark, keylog, args.verbose)
        if args.verbose:
            log("decrypted HTTP:", True)
            for line in http.splitlines():
                print("    %s" % line, file=sys.stderr)
        if "/archive/recovery.pack" not in http:
            raise SolveError(
                "TLS decryption did not reveal the archive request. "
                "The chosen record does not belong to this capture.")
        if not re.search(r"\b200\b", http):
            log("WARNING: no HTTP 200 seen in decrypted stream", True)

        objdir = os.path.join(workdir, "http_objects")
        if os.path.isdir(objdir):
            shutil.rmtree(objdir)
        export_objects(args.pcap, tshark, keylog, objdir, args.verbose)

        packs = []
        for root, _dirs, files in os.walk(objdir):
            for name in files:
                if name == "recovery.pack" or name.endswith(".pack"):
                    packs.append(os.path.join(root, name))
        if not packs:
            raise SolveError(
                "recovery.pack was not exported from the decrypted stream")
        pack = packs[0]
        log("exported %s (%d bytes)" % (pack, os.path.getsize(pack)),
            args.verbose)

        flag, notes = flag_from_pack(pack)
        if args.verbose:
            log("--- .layer2_notes ---", True)
            for line in notes.splitlines():
                print("    %s" % line, file=sys.stderr)

        print(flag)
        return 0
    except SolveError as e:
        print("[!] %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
