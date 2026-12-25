#!/usr/bin/env python3
"""
Reference auto-solver for the master 'Kill Chain' challenge.

NOTE ON PHILOSOPHY: this script exists to prove the intended path works and
to let an author re-verify it. It is NOT how the challenge is meant to be
"solved" from cold - discovering this path requires driving Wireshark/tshark,
steghide, a carving tool and a disassembler interactively and reading the
notes each stage hands you. In particular, stage 4 (FRAG4) is impossible to
obtain from any file: it only exists on the live checkpoint service, gated
behind proving you already hold the first three fragments. That is the
anti-blind-paste lock - even a fully automated agent has to interact with a
running server it cannot see the internals of.

Usage:
    python3 solve.py <pcap> <checkpoint_host> <checkpoint_port>
Requires: tshark, steghide, unzip on PATH (a standard Kali toolset), plus
`requests` (pip) for the stage-4 call.
"""
import base64
import os
import re
import subprocess
import sys
import tempfile


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def stage1_dns(pcap, work):
    """Concatenate the .x.l3m0n-corp.net exfil labels, base32-decode."""
    r = sh(["tshark", "-r", pcap,
            "-Y", 'dns.qry.name contains ".x.l3m0n-corp.net"',
            "-T", "fields", "-e", "dns.qry.name"])
    labels = [ln.split(".x.l3m0n-corp.net")[0]
              for ln in r.stdout.split() if ln]
    b32 = "".join(labels)
    b32 += "=" * ((8 - len(b32) % 8) % 8)
    msg = base64.b32decode(b32).decode()
    frag1 = re.search(r"FRAG1=(\S+?);", msg).group(1)
    stegkey = re.search(r"STEGKEY=(\S+)", msg).group(1)
    return frag1, stegkey


def stage_export_badge(pcap, work):
    """tshark export-objects http -> badge.jpg"""
    outdir = os.path.join(work, "http")
    os.makedirs(outdir, exist_ok=True)
    sh(["tshark", "-r", pcap, "--export-objects", f"http,{outdir}"])
    for f in os.listdir(outdir):
        if f.endswith(".jpg"):
            return os.path.join(outdir, f)
    raise RuntimeError("no jpg exported from pcap")


def stage2_steghide(badge, stegkey, work):
    out = os.path.join(work, "note.txt")
    sh(["steghide", "extract", "-sf", badge, "-p", stegkey,
        "-xf", out, "-f"])
    txt = open(out).read()
    return re.search(r"FRAG2=(\S+)", txt).group(1), txt


def stage3_agent(badge, frag2, work):
    """Carve the appended zip, extract agent, run it with FRAG2."""
    zdir = os.path.join(work, "carved")
    os.makedirs(zdir, exist_ok=True)
    sh(["unzip", "-o", "-q", badge, "-d", zdir])  # tolerates jpg prefix
    agent = os.path.join(zdir, "agent")
    os.chmod(agent, 0o755)
    r = sh([agent, frag2])
    return re.search(r"FRAG3=(\S+)", r.stdout).group(1)


def stage4_live(host, port, f1, f2, f3):
    import requests
    r = requests.post(f"http://{host}:{port}/assemble",
                      data={"part1": f1, "part2": f2, "part3": f3},
                      timeout=10)
    j = r.json()
    if not j.get("ok"):
        raise RuntimeError(f"checkpoint rejected: {j}")
    return j["frag4"], j["flag"]


def main():
    if len(sys.argv) != 4:
        print("usage: solve.py <pcap> <host> <port>")
        sys.exit(1)
    pcap, host, port = sys.argv[1], sys.argv[2], sys.argv[3]
    work = tempfile.mkdtemp(prefix="killchain_")

    f1, stegkey = stage1_dns(pcap, work)
    print(f"[stage1/network] FRAG1={f1}  (steghide passphrase={stegkey})")

    badge = stage_export_badge(pcap, work)
    print(f"[stage2/carve]   exported {os.path.basename(badge)} from HTTP")

    f2, _ = stage2_steghide(badge, stegkey, work)
    print(f"[stage2/stego]   FRAG2={f2}")

    f3 = stage3_agent(badge, f2, work)
    print(f"[stage3/rev]     FRAG3={f3}")

    f4, flag = stage4_live(host, port, f1, f2, f3)
    print(f"[stage4/live]    FRAG4={f4}")
    print(f"\nFLAG: {flag}")


if __name__ == "__main__":
    main()
