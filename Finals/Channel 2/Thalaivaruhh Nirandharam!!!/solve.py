"""Live-verified solve script for Thalaivar-uh Nirandharam!

The research part of this OSINT challenge is done by hand (see writeup.md);
its result is answer_list.txt: every Tamil film with Rajinikanth in the lead,
in release order. This script then does exactly what the website does when a
player presses "Roll credits", but against a running instance:

  1. download the page's JavaScript bundle and pull out the shipped salt and
     the salted title-hash table (no titles ship, only hashes -> reel ids);
  2. map every line of answer_list.txt to its reel id;
  3. derive the sealing key  SHA-256("seal|" + SALT + "|" + id1|id2|...);
  4. GET /flagbox.json and open it (HMAC-checked keystream, as the browser does).

Same-day releases may be listed in any order on the site; the script simply
tries each order of a tie group until the HMAC tag checks out.

Usage: python solve.py [http://host:port] [answer_list.txt]
Needs: requests
"""
import hashlib
import hmac
import itertools
import os
import re
import sys
import unicodedata

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8016").rstrip("/")
LIST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "answer_list.txt")

PAIRS = [("zh", "l"), ("th", "t"), ("dh", "d"), ("ph", "p"), ("bh", "b"), ("kh", "k"), ("gh", "g"), ("sh", "s"), ("ch", "c"),
         ("ee", "i"), ("oo", "u"), ("w", "v"), ("aiy", "ay"), ("h", "")]


def norm(s):  # mirrors norm() in source/src/lib/reel.js
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"^\s*the\s+", "", s)
    s = re.sub(r"[^a-z0-9]", "", s)
    for a, b in PAIRS:
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def open_box(box, key):
    nonce, c = bytes.fromhex(box["n"]), bytes.fromhex(box["c"])
    if not hmac.compare_digest(hmac.new(key, nonce + c, hashlib.sha256).digest()[:16], bytes.fromhex(box["t"])):
        return None
    ks = b"".join(hashlib.sha256(key + nonce + i.to_bytes(4, "big")).digest() for i in range((len(c) + 31) // 32))
    return bytes(a ^ b for a, b in zip(c, ks)).decode()


S = requests.Session()
html = S.get(BASE + "/", timeout=15).text
bundle = S.get(BASE + re.search(r'src="(/assets/[^"]+\.js)"', html).group(1), timeout=15).text
Q = "[\"'`]"  # the minifier may quote strings with ", ' or `
reels = dict(re.findall(Q + r"?([0-9a-f]{20})" + Q + r"?:" + Q + r"([0-9a-f]{6})" + Q, bundle))
titles = [l.strip() for l in open(LIST, encoding="utf8") if l.strip()]

# the bundle carries two 16-hex salts (title salt, MCQ salt): the title salt is the one that maps titles into the table
salt = next(s for s in set(re.findall(Q + r"([0-9a-f]{16})" + Q, bundle)) if sha(s + ":" + norm(titles[0]))[:20] in reels)
ids = [reels.get(sha(salt + ":" + norm(t))[:20]) for t in titles]
missing = [t for t, i in zip(titles, ids) if i is None]
if missing:
    sys.exit(f"not in the reel table: {missing}")
print(f"[+] salt {salt}, {len(reels)} hashes in the bundle, all {len(ids)} titles recognised")

box = S.get(BASE + "/flagbox.json", timeout=15).json()
# same-day releases are sorted by reel id on the site; if the list's order differs, try each ordering of
# every 3-film window (cheap: the HMAC check is instant)
flag = open_box(box, bytes.fromhex(sha("seal|" + salt + "|" + "|".join(ids))))
if not flag:
    for p in range(len(ids) - 2):
        for perm in itertools.permutations(ids[p:p + 3]):
            trial = ids[:p] + list(perm) + ids[p + 3:]
            flag = open_box(box, bytes.fromhex(sha("seal|" + salt + "|" + "|".join(trial))))
            if flag:
                break
        if flag:
            break
print("[+] FLAG:", flag if flag else "box did not open (wrong order?)")
sys.exit(0 if flag else 1)
