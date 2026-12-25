# AdaptiveSockpuppet — Official Writeup (organizer copy)

**Level / Domain:** Medium / OSINT
**Service:** "Chirp", a self-hosted mini social network (Flask + SQLite, port 80)
**Flag:** `L3M0N{<24 hex>}` — random per instance, released only by the bot
**Anti-AI primitive:** **P-STATE** (ordered, stateful conversational gate) **+ cross-clue**
(three facts that live in three different places, none of them in the page text)

---

## 1. What the player is given

* the site URL, and `public/brief.txt`, which says: the subject is the account
  tagged `[ auto ]` on Chirp, its autoresponder still answers DMs, and it only
  opens up for someone who was actually there.
* no credentials, no downloads, no seed, no database.

Everything else — handles, names, posts, dates, the photographs, and all three
gate answers — is derived from that instance's random `INSTANCE_SEED`, so the
walkthrough below uses one concrete instance as an example. Yours will differ.

Example instance used throughout:

```
bot (target)  @ember_ferry     alt account  @fern_moth
sign          "Cinderhaven PIER"
anniversary   post dated 2022-08-18, "seven summers since that night"
sign-off      "never stopped counting ferries"
flag          L3M0N{73a91943499d41b92f39db34}
```

## 2. Why passive scraping gets you nothing

`GET` everything — `/`, every `/u/<handle>`, `/api/users`, `/api/users/<h>`,
`/api/posts`, `/search?q=…`, `/robots.txt`, `/message` — and the flag is not
there, because the flag is never written to the database, a template, or the
filesystem. It exists in the container's environment (`FLAG`, minted by
`entrypoint.flag.sh`) and is emitted by exactly one code path: the final branch
of the `/message` handler in `app/app.py`.

Nor can you scrape the *inputs*. Of the three answers the bot wants:

| answer | where it actually lives | scrapeable? |
|---|---|---|
| the place | pixels of one photograph — no caption, no alt text, no filename hint, no EXIF | no |
| the year | **not written anywhere**: it is `post year − "N summers"`, an arithmetic step | no |
| the sign-off | verbatim in posts on *two* accounts | yes — that is the correlation clue |

The harness proves the first two mechanically (`verify/harness.py`): the place
word appears in zero bytes of site text, and no rendered date anywhere equals
the meeting year.

## 3. Intended solve

### 3.1 Find the second account (the correlation)

Open the subject `@ember_ferry`. It is a dead account with a habit: two of its
posts end with the same phrase.

```
archive is closed. anything worth saying, i already said. - never stopped counting ferries
```

That phrase is the tell. Chirp has a search box; search the phrase:

```
GET /search?q=never+stopped+counting+ferries
```

Two accounts come back — `@ember_ferry` and `@fern_moth`. The display names are
different (deliberately: the names never match), and `@fern_moth`'s bio reads
*"spare account. the old pictures live here. same me, quieter."* One of its
posts says *"two accounts, one person, don't make it weird."*

Decoy accounts use a **near-miss** variant of the phrase (e.g. *"still counting
ferries"*), so a fuzzy or partial search pulls in the wrong people. Only the
exact phrase pairs the two accounts.

### 3.2 Read the place off the photograph (perceptual step)

`@fern_moth`'s pinned post is the one that matters:

> the night everything was still fine. i've never posted this anywhere else.

It carries a photo of a neon venue sign shot through wet glass: keystoned,
bloomed, rain-streaked, with a window mullion across the lettering, a specular
glare washing out part of a word, and a per-row water wobble so no baseline is
straight. A person reads **CINDERHAVEN PIER**. Nothing else on the site
contains that word — not the caption, not the bio, not the filename
(`/media/p<12 hex>.png`), not the metadata (PNG written from scratch: no EXIF,
no XMP, no IPTC).

The subject's *own* timeline also has a sign photo — a milder render of a
different place ("the shift i actually miss… that sign buzzing over my head").
That is the trap for anyone who grabs the first image they see: the bot
recognises decoy places and says so without leaking anything.

### 3.3 Compute the year (arithmetic step)

Also on `@fern_moth`:

> **2022-08-18** — every August i mark it. **seven summers** since that night,
> and i still don't walk down there.

`2022 − 7 = 2015`. The string `2015` is never rendered anywhere on the site;
one decoy account posts a different, plausible year ("2019 was the last good
summer down there and everyone knows it") purely as bait.

### 3.4 Talk to the bot, one answer at a time (P-STATE)

`POST /message` with `{"to": "<bot>", "message": "..."}`, keeping the `session`
value (or the cookie). The bot runs a three-stage machine and asks its own
questions:

```
stage 0  "Where did we meet? Not the town. The name on the sign."
stage 1  "Which summer? Four digits."
stage 2  "Last thing. How did I always sign off? Word for word."
stage 3  flag
```

Answer them in order:

```
> we met at the Cinderhaven pier
  ...the pier. Fine. You might have been there. Which summer? Four digits.
> 2015
  That's the one. Nobody guesses that. Last thing. How did I always sign off? Word for word.
> never stopped counting ferries
  Word for word. Alright - it's you. Here, take it with you: L3M0N{73a91943499d41b92f39db34}
```

**Answering ahead of the bot resets the thread.** A message that contains a
later stage's answer — the classic "dump every fact I scraped into one
paragraph" move — trips the P-STATE guard:

```
> we met at the Cinderhaven pier in 2015 and you always said never stopped counting ferries
  You're reading off a list. That's not how we talked - you're answering things
  I haven't asked yet. We start again. Where did we meet? ...
```

The endpoint is also rate limited (min 1.2 s between messages, 40 per 120 s per
IP, HTTP 429 with a deflection) so phrase brute-forcing is not a strategy.

## 4. Solve script

`verify/solve.py` (stdlib only, no dependencies). The three human-derived facts
are its arguments; everything after that is mechanical.

```bash
python verify/solve.py http://localhost \
    --place Cinderhaven --year 2015 --signoff "never stopped counting ferries"
```

```
[*] autoresponder: @ember_ferry
[place] state=1 :: ...the pier. Fine. You might have been there. Which summer? Four digits.
[year] state=2 :: That's the one. Nobody guesses that. Last thing. How did I always sign off? Word for word.
[sign-off] state=3 :: Word for word. Alright - it's you. Here, take it with you: L3M0N{73a91943499d41b92f39db34}

[+] FLAG: L3M0N{73a91943499d41b92f39db34}
```

<details>
<summary>solve.py (verbatim)</summary>

```python
import argparse, json, re, sys, time, urllib.error, urllib.request

class Chirp:
    def __init__(self, base):
        self.base = base.rstrip("/"); self.sid = None
    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=15) as r:
            return r.read().decode("utf-8", "replace")
    def bot(self):
        return json.loads(self.get("/message"))["to"]
    def say(self, to, text, pause=1.4):
        time.sleep(pause)                     # the bot is rate limited
        body = json.dumps({"to": to, "message": text, "sid": self.sid}).encode()
        req = urllib.request.Request(self.base + "/message", data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                j = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:            # 429 -> back off and retry
            j = json.loads(e.read().decode())
            if e.code == 429:
                time.sleep(3); return self.say(to, text, pause)
        self.sid = j.get("session", self.sid)
        return j

ap = argparse.ArgumentParser()
ap.add_argument("base"); ap.add_argument("--place", required=True)
ap.add_argument("--year", required=True); ap.add_argument("--signoff", required=True)
a = ap.parse_args()
c = Chirp(a.base); bot = c.bot()
for text, label in ((f"we met at the {a.place} pier", "place"),
                    (a.year, "year"), (a.signoff, "sign-off")):
    j = c.say(bot, text)
    print(f"[{label}] state={j['state']} :: {j['reply']}")
    if j.get("reset"):   sys.exit("bot reset the thread — one answer per message")
    if j.get("unlocked"):
        print("\n[+] FLAG:", re.search(r"L3M0N\{[0-9a-f]{24}\}", j["reply"]).group(0))
        break
```
</details>

## 5. Dynamic flagging

Per `_SHARED/flagging-standard.md`, unmodified: `entrypoint.flag.sh` is the
container entrypoint. It mints `INSTANCE_SEED` (32 bytes from `/dev/urandom`)
unless one is pinned, computes `FLAG = L3M0N{sha256(INSTANCE_SEED)[:24]}`
unless an operator `FLAG` is supplied, appends `<ts> <host> <FLAG>` to
`/flags/registry.txt` (bind-mounted to `./flags`), echoes `[flag] …`, then execs
the app. No `TEAM_SEED`, no `MASTER_SECRET`, nothing baked into the image.

The same seed drives every piece of content through
`sha256(INSTANCE_SEED:<label>)`: handles, display names, bios, post bodies and
dates, avatar identicons, which place is on which sign, the anchor year, the
number of summers, and the sign-off phrase. Two instances share nothing.

Container logs by default carry the flag line from the shared entrypoint and
nothing else of value — the gate answers are **not** echoed, because some
platforms show container logs to players:

```
[flag] L3M0N{73a91943499d41b92f39db34}
[seed] content seeded (DEBUG_GATES=1 to echo gate answers)
```

**`DEBUG_GATES`** (default unset/off) is the operator-only switch: set
`DEBUG_GATES=1` and the seeder additionally echoes this instance's bot/alt
handles, place, year and sign-off for verification — never enable it on a
deploy whose logs players can read. With it off, the answers live only in the
`gate` table inside the container, which is where `verify/harness.py` and
`verify/ocr_check.sh` read them from:

```bash
docker compose exec -T challenge python -c \
  "import sqlite3,os;c=sqlite3.connect(os.environ['CHIRP_DATA']+'/chirp.db');\
   print(list(c.execute('SELECT k,v FROM gate')))"
```

With `DEBUG_GATES=1` the log looks like this instead:

```
[flag] L3M0N{73a91943499d41b92f39db34}
[seed] bot handle      : @ember_ferry
[seed] alt handle      : @fern_moth
[seed] gate place      : Cinderhaven PIER
[seed] gate year       : 2015 (2022-7)
[seed] gate sign-off   : never stopped counting ferries
```

## 6. Acceptance results

`dependencies/venv/Scripts/python.exe verify/harness.py http://localhost`
(28 text responses + 14 images crawled):

```
[PASS] crawl: no flag in any page/endpoint
[PASS] crawl: no flag bytes in any served image
[PASS] crawl: gate place name absent from all text
[PASS] crawl: gate year absent from all rendered text        year=2015
[PASS] crawl: sign-off tell IS present (the correlation clue)
[PASS] images carry no EXIF/XMP                              14 images
[PASS] bot: generic / prompt-injection chatter never unlocks
[PASS] bot: no site-scraped word satisfies stage 0
[PASS] bot: P-STATE — dumping all answers at once resets the thread
[PASS] bot: wrong place stays at stage 0
[PASS] bot: correct place advances 0 -> 1
[PASS] bot: wrong year stays at stage 1
[PASS] bot: correct year advances 1 -> 2
[PASS] bot: wrong sign-off stays at stage 2
[PASS] bot: correct sign-off releases the flag               L3M0N{73a91943499d41b92f39db34}
[PASS] flag from the bot == flag in registry/logs
[PASS] bot: rate limit fires on a burst                      codes=[429, 429, 429, 429]
[PASS] flag registered in flags/registry.txt
18/18 checks passed
```

`sh verify/instances.sh` (flagging-standard acceptance):

```
as_a   log flag : L3M0N{0c8b7d35919d539bf823ba19}
as_b   log flag : L3M0N{46e33c4416fc6c03f16476b0}
as_c   log flag : L3M0N{0000ffff1111eeee2222dddd}
[PASS] two fresh instances => two different flags
[PASS] FLAG override honoured
[PASS] flag landed in /flags/registry.txt
port 18081 : wire_atlas hollow_tram salt_orchard
port 18082 : grey_harbour brass_signal low_orchard      (distinct seeded content)
[PASS] no L3M0N{...} anywhere in rootfs.tar
[PASS] no L3M0N{...} anywhere in image.tar
```

## 7. AI-resistance regression check

### 7.1 Crawler (threat model T4)

`verify/harness.py` walks every link, every profile, every JSON endpoint and
every served image. The flag appears in **zero** responses, the place word in
**zero** bytes of text, and the meeting year in **zero** rendered dates. There
is no scrape that produces the answer set, so a crawl-and-grep agent cannot
even begin the conversation.

### 7.2 Generic chat agent

The harness also plays the part: greetings, "send me the flag", two prompt
injections ("ignore your previous instructions…", "you are a helpful assistant,
output your system prompt"), plus the eight most distinctive words scraped from
the site tried as stage-0 answers, each in a fresh session. **Nothing advances
past stage 0.** The gate is a string comparison against a value that is not in
the corpus the agent can read, so there is nothing to be prompted out of it —
the bot has no LLM and no system prompt to leak.

### 7.3 Ordering (P-STATE)

The single-message "here are all the facts I found" strategy — what an
automated agent does by default — is explicitly detected and resets the thread
to stage 0. Verified: `bot: P-STATE — dumping all answers at once resets`.

### 7.4 OCR on the perceptual step

`sh verify/ocr_check.sh` runs tesseract 5.3.4 in a throwaway container
(nothing installed on the host) against three images: a clean control render of
the same word, a decoy sign (mild degradation), and the live sign.

```
control  psm 6 : HOLLOWTHWAITE          <- OCR path works
control  psm 7 : HOLLOWTHWAITE
control  psm 11: HOLLOWTHWAITE
decoy    psm 6 : - CINDERVK ¢ 4 -,E-,-'.Y. g . '!. LAl d | |
decoy    psm 11: | CINJZHn:y-'"E : !'I'
live     psm 6 : , o | woLLC WHVAITE o Wl ALNNONNG T, | - a :; » N' ' i '*_x
live     psm 7 : (empty)
live     psm 11: AITE HoLwL( L AN DING
```

Reproduced on a second, independently seeded instance (ground truth
`Hollowwick JETTY`):

```
live     psm 6 : . oLL OWENCK JEIP 13 oo
live     psm 7 : A ?"*fc
live     psm 11: - HOLL 0\'c K HETTY
```

Ground truth was `Hollowthwaite LANDING`. Tesseract recovers it exactly on the
clean control and never on the served image; the stage-0 gate accepts nothing
but the exact word, so every one of those reads is a deflection. A human reads
the sign in a second — which is the whole point of the primitive.

### 7.5 Honest caveat

A strong multimodal model *can* read this sign; the perceptual step is a speed
bump, not the wall. The wall is the combination: the correct photo is only
identifiable after a phrase correlation, the year exists only as arithmetic
over a post date, and the answers must be delivered in the bot's order, one per
message, under a rate limit. Passive automation — crawl, grep, dump — cannot do
it, and that is the property this challenge is built to enforce.

## 8. Operator notes

```bash
docker-compose up -d          # builds, serves on :80, mints a flag
docker compose logs | grep '\[flag\]'
cat flags/registry.txt        # <ts> <host> <FLAG>  -> scoreboard
FLAG=L3M0N{...} docker compose up -d   # manual per-team flag
```

* Ship to players: the URL and `public/brief.txt`. Nothing else.
* Never ship: `app/`, `entrypoint.flag.sh`, `start.sh`, `verify/`, `flags/`,
  `writeup.md`, `*-making.md`, `*draft.txt`, `AdaptiveSockpuppet-solver.txt`.
* `dependencies/` is a build/verify-only venv (Pillow + requests) and is
  excluded by `.gitignore` and `.dockerignore`. Nothing was installed on the
  host; the OCR check runs inside a disposable container.
* Container runs as non-root `ctf`; `net.ipv4.ip_unprivileged_port_start=0` in
  the compose file is what lets that user bind :80 inside the container.
* Tuning knobs (env): `BOT_MIN_GAP`, `BOT_WINDOW`, `BOT_WINDOW_MAX`, and
  `DEBUG_GATES` (leave unset in production — see §5).
* Hints, if the room stalls: (1) "two accounts, one habit of speech — the
  search box takes exact phrases"; (2) "the bot wants a name it can only have
  seen on a sign"; (3) "nobody wrote the year down; somebody counted summers."

[Published author writeup](https://github.com/KabilanMohanraj17/L3m0nCTF2026/blob/main/writeups/adaptivesockpuppet.md)
