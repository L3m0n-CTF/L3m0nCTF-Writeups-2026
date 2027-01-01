"""AdaptiveSockpuppet — per-instance content derivation + SQLite seeding.

Every visible string (handles, display names, bios, posts, image sign text) and
every gate secret (place / year / sign-off) is derived from the per-instance
random INSTANCE_SEED exported by entrypoint.flag.sh.  Nothing here is static.

The FLAG itself is never written to the database or to any template — it lives
only in the process environment and is emitted by the bot's final reply.
"""

import hashlib
import os
import sqlite3
from datetime import date, timedelta

import render

SEED = os.environ.get("INSTANCE_SEED", "")
DATA_DIR = os.environ.get("CHIRP_DATA", "/home/ctf/data")
DB_PATH = os.path.join(DATA_DIR, "chirp.db")
IMG_DIR = os.path.join(DATA_DIR, "media")


# --------------------------------------------------------------------------- #
# derivation helpers (mirror of entrypoint.flag.sh `derive`)
# --------------------------------------------------------------------------- #
def derive(label, n=16):
    return hashlib.sha256(f"{SEED}:{label}".encode()).hexdigest()[:n]


def dint(label, mod, off=0):
    return off + (int(derive(label, 16), 16) % mod)


def dpick(label, seq):
    return seq[dint(label, len(seq))]


def dshuffle(label, seq):
    """Deterministic Fisher-Yates driven by the seed."""
    out = list(seq)
    for i in range(len(out) - 1, 0, -1):
        j = dint(f"{label}:shuf:{i}", i + 1)
        out[i], out[j] = out[j], out[i]
    return out


# --------------------------------------------------------------------------- #
# word pools
# --------------------------------------------------------------------------- #
HANDLE_A = ["quiet", "paper", "salt", "amber", "hollow", "wire", "glass",
            "north", "rust", "ember", "tide", "fern", "static", "brass",
            "low", "grey"]
HANDLE_B = ["harbour", "kite", "radio", "atlas", "moth", "signal", "almanac",
            "ferry", "lantern", "archive", "compass", "orchard", "shutter",
            "tram", "gullwing", "beacon"]

FIRST = ["Mara", "Ines", "Tomas", "Ada", "Piet", "Noor", "Ruben", "Silje",
         "Emil", "Lena", "Kaspar", "Odette", "Bram", "Yara", "Anselm", "Rike"]
LAST = ["Vandal", "Ostrowski", "Halvard", "Neave", "Brekke", "Ferrand",
        "Loewen", "Kaunis", "Draaisma", "Perrot", "Sund", "Vasari",
        "Molenaar", "Ekstrom", "Rousset", "Halloran"]

PLACE_A = ["Hollow", "Brine", "Mist", "Salt", "Harrow", "Kelp", "Tarn",
           "Gull", "Ash", "Marrow", "Cinder", "Bram"]
PLACE_B = ["mere", "vale", "wick", "haven", "reach", "cove", "stead",
           "mouth", "carr", "thwaite"]
VENUE = ["PIER", "WHARF", "QUAY", "JETTY", "LOCK", "SLIPWAY", "LANDING"]

SIGN_VERB = ["still counting", "never stopped counting", "keep counting",
             "still tallying"]
SIGN_NOUN = ["gulls", "lampposts", "ferries", "sleepers", "buoys", "cranes",
             "shutters", "tramlines"]

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
SUMMER_WORDS = {5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}


# --------------------------------------------------------------------------- #
# the instance's content plan
# --------------------------------------------------------------------------- #
def build_plan():
    handles = dshuffle("handles", [f"{a}_{b}" for a in HANDLE_A for b in HANDLE_B])
    names = dshuffle("names", [f"{f} {l}" for f in FIRST for l in LAST])

    # --- the three cross-clue facts -------------------------------------- #
    place_word = dpick("place:a", PLACE_A) + dpick("place:b", PLACE_B)
    venue = dpick("place:venue", VENUE)

    anchor_year = dint("year:anchor", 4, 2022)          # 2022..2025
    anchor_month = dint("year:month", 3, 5)             # May..July (index 4..6)
    n_summers = dint("year:n", 5, 5)                    # 5..9
    meet_year = anchor_year - n_summers

    signoff = f"{dpick('sign:v', SIGN_VERB)} {dpick('sign:n', SIGN_NOUN)}"

    # --- accounts --------------------------------------------------------- #
    target_h, alt_h = handles[0], handles[1]
    decoy_h = handles[2:8]
    # Same person, two accounts — but deliberately NOT the same display name:
    # the only link between them is the shared sign-off phrase.
    target_n, alt_n = names[0], names[1]
    decoy_n = names[2:8]

    # decoy sign text must never collide with the live one
    decoy_places, used = [], {place_word.lower()}
    i = 0
    while len(decoy_places) < 5:
        w = dpick(f"dplace:a:{i}", PLACE_A) + dpick(f"dplace:b:{i}", PLACE_B)
        v = dpick(f"dplace:v:{i}", VENUE)
        if w.lower() not in used:
            used.add(w.lower())
            decoy_places.append((w, v))
        i += 1

    near_miss = f"{dpick('nm:v', SIGN_VERB)} {dpick('nm:n', SIGN_NOUN)}"
    if near_miss == signoff:                             # keep it a *near* miss
        near_miss = f"{SIGN_VERB[(SIGN_VERB.index(dpick('sign:v', SIGN_VERB)) + 1) % len(SIGN_VERB)]} " \
                    f"{SIGN_NOUN[(SIGN_NOUN.index(dpick('sign:n', SIGN_NOUN)) + 3) % len(SIGN_NOUN)]}"

    trap_year = meet_year + dint("trap:y", 3, 2)         # a plausible wrong year

    return {
        "place_word": place_word,
        "venue": venue,
        "meet_year": meet_year,
        "anchor_year": anchor_year,
        "anchor_month": anchor_month,
        "n_summers": n_summers,
        "signoff": signoff,
        "near_miss": near_miss,
        "trap_year": trap_year,
        "target_h": target_h,
        "alt_h": alt_h,
        "target_n": target_n,
        "alt_n": alt_n,
        "decoy_h": decoy_h,
        "decoy_n": decoy_n,
        "decoy_places": decoy_places,
    }


def img_name(label):
    return "p" + derive(f"img:{label}", 12) + ".png"


# --------------------------------------------------------------------------- #
# schema
# --------------------------------------------------------------------------- #
SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users (
    handle TEXT PRIMARY KEY, name TEXT, bio TEXT, joined TEXT,
    avatar TEXT, followers INTEGER, following INTEGER, is_bot INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT, handle TEXT, body TEXT,
    created TEXT, image TEXT, likes INTEGER, pinned INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sessions (
    sid TEXT PRIMARY KEY, state INTEGER DEFAULT 0, turns INTEGER DEFAULT 0,
    strikes INTEGER DEFAULT 0, created TEXT, updated TEXT
);
CREATE TABLE IF NOT EXISTS hits (ip TEXT, ts REAL);
CREATE INDEX IF NOT EXISTS hits_ip ON hits(ip, ts);
CREATE TABLE IF NOT EXISTS gate (k TEXT PRIMARY KEY, v TEXT);
"""


def connect():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def d(y, m, day):
    return date(y, m, day).isoformat()


# --------------------------------------------------------------------------- #
# seeding
# --------------------------------------------------------------------------- #
def seed():
    os.makedirs(IMG_DIR, exist_ok=True)
    p = build_plan()
    con = connect()
    con.executescript(SCHEMA)
    cur = con.cursor()
    if cur.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]:
        con.close()
        return p                                          # already seeded

    # ---------------- images ------------------------------------------------ #
    live_img = img_name("live")
    render.render_sign(os.path.join(IMG_DIR, live_img),
                       p["place_word"].upper(), p["venue"],
                       derive("img:live:rng", 16), hard=True)

    target_decoy_img = img_name("tdecoy")
    render.render_sign(os.path.join(IMG_DIR, target_decoy_img),
                       p["decoy_places"][0][0].upper(), p["decoy_places"][0][1],
                       derive("img:tdecoy:rng", 16), hard=False)

    decoy_imgs = []
    for i, (w, v) in enumerate(p["decoy_places"][1:]):
        nm = img_name(f"d{i}")
        render.render_sign(os.path.join(IMG_DIR, nm), w.upper(), v,
                           derive(f"img:d{i}:rng", 16), hard=False)
        decoy_imgs.append(nm)

    for h in [p["target_h"], p["alt_h"]] + list(p["decoy_h"]):
        render.render_avatar(os.path.join(IMG_DIR, img_name(f"av:{h}")),
                             derive(f"av:{h}", 16))

    # ---------------- users ------------------------------------------------- #
    users = [
        (p["target_h"], p["target_n"],
         "photos, mostly. i don't read DMs any more - the autoresponder does. "
         "it only opens up for people it actually met.",
         d(p["meet_year"] - 3, 3, 14), 1),
        (p["alt_h"], p["alt_n"],
         "spare account. the old pictures live here. same me, quieter.",
         # deliberately NOT meet_year: no rendered date ever equals the answer
         d(p["meet_year"] + 2, 8, 2), 0),
    ]
    decoy_bios = [
        "coastal weather, ferry timetables, complaints.",
        "i photograph signage. that's the whole personality.",
        "night shifts and bad coffee. mostly reposts.",
        "archivist. if it rusted, i have a picture of it.",
        "moved inland. still dreaming about the water.",
        "birding, badly. lens too short, patience too long.",
    ]
    for i, h in enumerate(p["decoy_h"]):
        users.append((h, p["decoy_n"][i], decoy_bios[i],
                      d(p["meet_year"] + (i % 4) + 1, 1 + (i * 2) % 11 + 1, 5 + i), 0))

    for h, n, bio, joined, is_bot in users:
        cur.execute(
            "INSERT INTO users(handle,name,bio,joined,avatar,followers,following,is_bot)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (h, n, bio, joined, img_name(f"av:{h}"),
             dint(f"foll:{h}", 900, 40), dint(f"flng:{h}", 400, 12), is_bot))

    # ---------------- posts ------------------------------------------------- #
    so = p["signoff"]
    nm = p["near_miss"]
    ay, am, ns = p["anchor_year"], p["anchor_month"], p["n_summers"]
    posts = []

    # --- target: the sockpuppet the brief points at.
    #     Carries the tell (twice) and a *decoy* sign photo of its old workplace.
    posts += [
        (p["target_h"],
         "archive is closed. anything worth saying, i already said. "
         f"- {so}", d(ay, 11, 9), None, 1),
        (p["target_h"],
         "the shift i actually miss. eight years of that sign buzzing over my head.",
         d(ay, 7, 21), target_decoy_img, 0),
        (p["target_h"],
         "people keep asking me where the old photos went. they went somewhere "
         f"quieter. - {so}", d(ay, 6, 30), None, 0),
        (p["target_h"],
         "if the bot answers you, it's because it recognised you. don't take it "
         "personally otherwise.", d(ay, 5, 2), None, 0),
    ]

    # --- alt: found ONLY by correlating the tell. Holds the live photo (place)
    #     and the dated 'N summers' post (year is computed, never written).
    posts += [
        (p["alt_h"],
         "the night everything was still fine. i've never posted this anywhere else.",
         d(ay - 1, 9, 12), live_img, 1),
        (p["alt_h"],
         f"every {MONTHS[am]} i mark it. {SUMMER_WORDS[ns]} summers since that "
         "night, and i still don't walk down there.",
         d(ay, am + 1, 18), None, 0),
        (p["alt_h"],
         f"nobody follows this account and that's the point. - {so}",
         d(ay - 1, 12, 3), None, 0),
        (p["alt_h"],
         "two accounts, one person, don't make it weird.",
         d(ay - 2, 8, 27), None, 0),
    ]

    # --- decoys: plausible neighbours, one near-miss tell, one wrong-year trap.
    dh = list(p["decoy_h"])
    di = decoy_imgs
    posts += [
        (dh[0], "timetable changed again. nobody told the ferry.",
         d(ay, 4, 11), None, 0),
        (dh[0], f"caught the letters just before the rain came in. - {nm}",
         d(ay, 3, 28), di[0], 1),
        (dh[1], "sign #211. the neon guy says they don't make this tube any more.",
         d(ay, 10, 6), di[1], 1),
        (dh[1], "i have four hundred of these and no gallery will take them.",
         d(ay - 1, 10, 30), None, 0),
        (dh[2], f"{p['trap_year']} was the last good summer down there and "
                "everyone knows it.", d(ay, 8, 8), None, 1),
        (dh[2], "night bus, wet windows, same three songs.",
         d(ay, 2, 19), di[2], 0),
        (dh[3], "found a whole box of prints from the old landing. scanning slowly.",
         d(ay - 1, 5, 25), di[3], 0),
        (dh[3], "the good one is always the frame you nearly deleted.",
         d(ay, 1, 16), None, 0),
        (dh[4], "inland now. the air is wrong and nothing rusts.",
         d(ay, 9, 2), None, 0),
        (dh[4], f"someone in the comments says they were there too. - {nm}",
         d(ay, 6, 14), None, 0),
        (dh[5], "seventeen minutes of a bird refusing to be photographed.",
         d(ay, 7, 7), None, 0),
        (dh[5], "the tide table lies on purpose, i'm convinced.",
         d(ay - 1, 11, 21), None, 0),
    ]

    for h, body, created, image, pinned in posts:
        cur.execute(
            "INSERT INTO posts(handle,body,created,image,likes,pinned)"
            " VALUES(?,?,?,?,?,?)",
            (h, body, created, image,
             dint(f"likes:{h}:{created}", 260, 3), pinned))

    # ---------------- gate answers (server-side only, never rendered) ------- #
    for k, v in (("place", p["place_word"].lower()),
                 ("venue", p["venue"].lower()),
                 ("year", str(p["meet_year"])),
                 ("signoff", p["signoff"].lower()),
                 ("near_miss", p["near_miss"].lower()),
                 ("bot", p["target_h"]),
                 ("alt", p["alt_h"]),
                 ("decoys", ",".join(w.lower() for w, _ in p["decoy_places"]))):
        cur.execute("INSERT OR REPLACE INTO gate(k,v) VALUES(?,?)", (k, v))

    con.commit()
    con.close()
    return p


if __name__ == "__main__":
    plan = seed()
    # The gate answers ARE the solution. They never go to stdout unless an
    # operator explicitly asks for them, because some platforms show container
    # logs to players. Default (DEBUG_GATES unset) prints nothing about them.
    # The answers always live in the `gate` table inside the container; the
    # verify/ tooling reads them from there, not from the logs.
    if os.getenv("DEBUG_GATES") == "1":
        # Read them back from the DB, not from `plan`: on a container restart
        # the seed is re-minted but the already-seeded DB is authoritative.
        con = connect()
        g = dict(con.execute("SELECT k,v FROM gate"))
        con.close()
        print(f"[seed] bot handle      : @{g['bot']}")
        print(f"[seed] alt handle      : @{g['alt']}")
        print(f"[seed] gate place      : {g['place']} {g['venue']}")
        print(f"[seed] gate year       : {g['year']}")
        print(f"[seed] gate sign-off   : {g['signoff']}")
    else:
        print("[seed] content seeded (DEBUG_GATES=1 to echo gate answers)")
