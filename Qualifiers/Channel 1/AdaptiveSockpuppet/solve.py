#!/usr/bin/env python3
"""AdaptiveSockpuppet — reference solve script (player side).

The three facts below are the *human* part of the challenge:

  place   read off the neon sign in the photo pinned to the second account
          (it is nowhere in the page text, the JSON, or any metadata)
  year    computed: <anchor post date year> - <"N summers"> from that same
          account's dated anniversary post
  signoff the verbatim phrase both accounts end posts with — the tell that
          identifies the second account as the same person

Once you have them, this script just walks the bot's state machine in order,
one answer per message, which is the only order it accepts.

  python solve.py http://localhost --place Harrowthwaite --year 2015 \
      --signoff "keep counting tramlines"
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request


class Chirp:
    def __init__(self, base):
        self.base = base.rstrip("/")
        self.sid = None

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=15) as r:
            return r.read().decode("utf-8", "replace")

    def bot(self):
        return json.loads(self.get("/message"))["to"]

    def say(self, to, text, pause=1.4):
        time.sleep(pause)                     # the bot is rate limited
        body = json.dumps({"to": to, "message": text, "sid": self.sid}).encode()
        req = urllib.request.Request(
            self.base + "/message", data=body,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                j = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:            # 429 -> back off and retry
            j = json.loads(e.read().decode())
            if e.code == 429:
                time.sleep(3)
                return self.say(to, text, pause)
        self.sid = j.get("session", self.sid)
        return j


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("--place", required=True, help="name on the sign in the photo")
    ap.add_argument("--year", required=True, help="anchor year - N summers")
    ap.add_argument("--signoff", required=True, help="the shared sign-off, verbatim")
    ap.add_argument("--handle", help="bot handle (auto-detected otherwise)")
    a = ap.parse_args()

    c = Chirp(a.base)
    bot = a.handle or c.bot()
    print(f"[*] autoresponder: @{bot}")

    turns = [
        (f"we met at the {a.place} pier", "place"),
        (a.year, "year"),
        (a.signoff, "sign-off"),
    ]
    for text, label in turns:
        j = c.say(bot, text)
        print(f"[{label}] state={j['state']} :: {j['reply']}")
        if j.get("reset"):
            print("[!] the bot reset the thread — answers must go one at a time")
            return 1
        if j.get("unlocked"):
            m = re.search(r"(?:cytutor|L3[mM]0[nN])\{[0-9a-f]{24,32}\}", j["reply"])
            print("\n[+] FLAG:", m.group(0) if m else j["reply"])
            return 0

    print("[-] no unlock: one of the three facts is wrong")
    return 1


if __name__ == "__main__":
    sys.exit(main())
