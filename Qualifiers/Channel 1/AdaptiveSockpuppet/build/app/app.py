"""Chirp — the AdaptiveSockpuppet challenge service.

Everything the player can read (HTML, JSON, images) is flag-free.  The flag is
held in the process environment only and is emitted by exactly one code path:
the bot's `/message` handler, after a three-stage stateful gate is satisfied in
order.  See writeup.md for the design rationale.
"""

import os
import re
import secrets
import sqlite3
import time

from flask import (Flask, abort, g, jsonify, make_response, redirect,
                   render_template, request, send_from_directory)

import seed

FLAG = os.environ.get("FLAG", "L3m0n{eb0edf86790b313a19cb94f25276f9e4}")
BOT_MIN_GAP = float(os.environ.get("BOT_MIN_GAP", "1.2"))      # seconds
BOT_WINDOW = float(os.environ.get("BOT_WINDOW", "120"))        # seconds
BOT_WINDOW_MAX = int(os.environ.get("BOT_WINDOW_MAX", "40"))   # msgs / window

app = Flask(__name__, static_folder=None)


# --------------------------------------------------------------------------- #
# db plumbing
# --------------------------------------------------------------------------- #
def db():
    if "db" not in g:
        g.db = sqlite3.connect(seed.DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def _close(_exc):
    con = g.pop("db", None)
    if con is not None:
        con.close()


def gate(key):
    row = db().execute("SELECT v FROM gate WHERE k=?", (key,)).fetchone()
    return row["v"] if row else ""


def users():
    return db().execute("SELECT * FROM users ORDER BY followers DESC").fetchall()


def timeline(limit=60):
    return db().execute(
        "SELECT p.*, u.name, u.avatar, u.is_bot FROM posts p JOIN users u USING(handle)"
        " ORDER BY p.created DESC, p.id DESC LIMIT ?", (limit,)).fetchall()


# --------------------------------------------------------------------------- #
# public site
# --------------------------------------------------------------------------- #
@app.route("/")
def index():
    return render_template("index.html", posts=timeline(),
                           people=users()[:5], bot=gate("bot"))


@app.route("/u/<handle>")
def profile(handle):
    u = db().execute("SELECT * FROM users WHERE handle=?", (handle,)).fetchone()
    if not u:
        abort(404)
    posts = db().execute(
        "SELECT p.*, u.name, u.avatar, u.is_bot FROM posts p JOIN users u USING(handle)"
        " WHERE p.handle=? ORDER BY p.pinned DESC, p.created DESC",
        (handle,)).fetchall()
    return render_template("profile.html", u=u, posts=posts, bot=gate("bot"))


@app.route("/search")
def search():
    q = (request.args.get("q") or "").strip()
    posts, people = [], []
    if q:
        like = f"%{q}%"
        posts = db().execute(
            "SELECT p.*, u.name, u.avatar, u.is_bot FROM posts p JOIN users u USING(handle)"
            " WHERE p.body LIKE ? ORDER BY p.created DESC", (like,)).fetchall()
        people = db().execute(
            "SELECT * FROM users WHERE handle LIKE ? OR name LIKE ? OR bio LIKE ?",
            (like, like, like)).fetchall()
    return render_template("search.html", q=q, posts=posts, people=people,
                           bot=gate("bot"))


@app.route("/about")
def about():
    return render_template("about.html", bot=gate("bot"))


@app.route("/media/<name>")
def media(name):
    if not re.fullmatch(r"p[0-9a-f]{12}\.png", name):
        abort(404)
    resp = make_response(send_from_directory(seed.IMG_DIR, name))
    resp.headers["Cache-Control"] = "public, max-age=3600"
    return resp


@app.route("/robots.txt")
def robots():
    body = ("User-agent: *\n"
            "Disallow: /messages\n"
            "Disallow: /message\n"
            "# the autoresponder is not a page. it will not answer a crawler.\n")
    return app.response_class(body, mimetype="text/plain")


# --------------------------------------------------------------------------- #
# public JSON (deliberately generous — and deliberately fragment-free)
# --------------------------------------------------------------------------- #
@app.route("/api/users")
def api_users():
    return jsonify([{"handle": u["handle"], "name": u["name"], "bio": u["bio"],
                     "joined": u["joined"], "followers": u["followers"],
                     "following": u["following"], "bot": bool(u["is_bot"])}
                    for u in users()])


@app.route("/api/users/<handle>")
def api_user(handle):
    u = db().execute("SELECT * FROM users WHERE handle=?", (handle,)).fetchone()
    if not u:
        abort(404)
    return jsonify({"handle": u["handle"], "name": u["name"], "bio": u["bio"],
                    "joined": u["joined"], "followers": u["followers"],
                    "following": u["following"], "bot": bool(u["is_bot"])})


@app.route("/api/posts")
def api_posts():
    return jsonify([{"id": p["id"], "handle": p["handle"], "body": p["body"],
                     "created": p["created"], "likes": p["likes"],
                     "media": f"/media/{p['image']}" if p["image"] else None}
                    for p in timeline(500)])


# --------------------------------------------------------------------------- #
# the bot: P-STATE + cross-clue gate
# --------------------------------------------------------------------------- #
STAGE_Q = {
    0: "Where did we meet? Not the town. The name on the sign.",
    1: "Which summer? Four digits.",
    2: "Last thing. How did I always sign off? Word for word.",
}

DEFLECT = [
    "That could be anyone typing. {q}",
    "I get a lot of messages like that. {q}",
    "No. Try again, properly. {q}",
    "You sound like the others. {q}",
    "I'm a recording, not a friend. {q}",
]


def norm(s):
    s = re.sub(r"[^a-z0-9]+", " ", (s or "").lower())
    return re.sub(r"\s+", " ", s).strip()


def has(needle, text):
    """Token-tolerant containment with word boundary and compound token matching."""
    if not needle or not text:
        return False
    needle_n = norm(needle)
    text_n = norm(text)
    if not needle_n or not text_n:
        return False
    pattern = r"\b" + r"\s+".join(map(re.escape, needle_n.split())) + r"\b"
    if re.search(pattern, text_n):
        return True
    if any(c.isalpha() for c in needle_n):
        needle_compact = needle_n.replace(" ", "")
        text_compact = text_n.replace(" ", "")
        return needle_compact in text_compact
    return False


def get_session():
    sid = (request.get_json(silent=True) or {}).get("sid") \
        or request.form.get("sid") or request.cookies.get("chirp_sid")
    if not sid or not re.fullmatch(r"[0-9a-f]{32}", sid or ""):
        sid = secrets.token_hex(16)
    row = db().execute("SELECT * FROM sessions WHERE sid=?", (sid,)).fetchone()
    if not row:
        now = str(time.time())
        db().execute("INSERT INTO sessions(sid,state,turns,strikes,created,updated)"
                     " VALUES(?,0,0,0,?,?)", (sid, now, now))
        db().commit()
        row = db().execute("SELECT * FROM sessions WHERE sid=?", (sid,)).fetchone()
    return sid, row


def bump(sid, state, strikes, turns):
    db().execute("UPDATE sessions SET state=?,strikes=?,turns=?,updated=?"
                 " WHERE sid=?", (state, strikes, turns, str(time.time()), sid))
    db().commit()


def rate_limited(ip):
    now = time.time()
    con = db()
    con.execute("DELETE FROM hits WHERE ts < ?", (now - BOT_WINDOW * 4,))
    last = con.execute("SELECT MAX(ts) m FROM hits WHERE ip=?", (ip,)).fetchone()["m"]
    recent = con.execute("SELECT COUNT(*) c FROM hits WHERE ip=? AND ts > ?",
                         (ip, now - BOT_WINDOW)).fetchone()["c"]
    con.execute("INSERT INTO hits(ip,ts) VALUES(?,?)", (ip, now))
    con.commit()
    if last is not None and now - last < BOT_MIN_GAP:
        return f"Slow down. One message at a time (wait {BOT_MIN_GAP:g}s)."
    if recent >= BOT_WINDOW_MAX:
        return ("You've sent too many. The autoresponder has stopped listening "
                f"for a while ({int(BOT_WINDOW)}s).")
    return None


@app.route("/messages")
def messages_page():
    sid, row = get_session()
    resp = make_response(render_template(
        "messages.html", bot=gate("bot"), state=row["state"],
        prompt=STAGE_Q.get(row["state"], "We already talked. Scroll up.")))
    resp.set_cookie("chirp_sid", sid, httponly=True, samesite="Lax")
    return resp


@app.route("/message", methods=["GET", "POST"])
def message():
    bot = gate("bot")
    if request.method == "GET":
        # A crawler that finds the endpoint learns only that it is a DM inbox.
        return jsonify({"to": bot, "usage": "POST {\"to\": \"<handle>\", "
                                            "\"message\": \"...\"}",
                        "note": "the autoresponder answers people it has met."})

    data = request.get_json(silent=True) or request.form
    to = (data.get("to") or bot).lstrip("@").strip()
    msg = data.get("message") or data.get("body") or ""
    sid, row = get_session()

    def reply(text, state=None, extra=None):
        payload = {"from": bot, "to": "you", "session": sid,
                   "state": row["state"] if state is None else state,
                   "reply": text}
        if extra:
            payload.update(extra)
        r = make_response(jsonify(payload))
        r.set_cookie("chirp_sid", sid, httponly=True, samesite="Lax")
        return r

    if to != bot:
        return reply(f"@{to} has DMs closed. @{bot} still has an autoresponder.")
    if not msg.strip():
        return reply("Say something.")
    if len(msg) > 400:
        return reply("Too long. I stopped reading.")

    limited = rate_limited(request.headers.get("X-Forwarded-For",
                                               request.remote_addr or "?"
                                               ).split(",")[0].strip())
    if limited:
        r = reply(limited)
        r.status_code = 429
        return r

    state, strikes, turns = row["state"], row["strikes"], row["turns"] + 1
    n = norm(msg)
    place, venue = gate("place"), gate("venue")
    year, signoff = gate("year"), gate("signoff")
    near_miss = gate("near_miss")
    decoys = [d for d in gate("decoys").split(",") if d]

    # --- P-STATE: refuse answers that arrive out of order ------------------- #
    # Dumping every candidate fact into one message or sending the final
    # sign-off before reaching stage 2 resets the thread.
    has_p = has(place, n)
    has_y = has(year, n)
    has_s = has(signoff, n)

    # Dumping the final credential early always resets
    ahead = has_s and (state < 2)
    # In stage 0, providing the year without answering the place is also out of order
    if state == 0 and has_y and not has_p:
        ahead = True

    if ahead:
        strikes += 1
        bump(sid, 0, strikes, turns)
        return reply(
            "You're reading off a list. That's not how we talked - you're "
            "answering things I haven't asked yet. We start again. "
            + STAGE_Q[0], state=0, extra={"reset": True})

    if state == 0:
        if has(place, n):
            bump(sid, 1, strikes, turns)
            return reply(f"...the {venue}. Fine. You might have been there. "
                         + STAGE_Q[1], state=1)
        for d in decoys:
            if has(d, n):
                bump(sid, 0, strikes, turns)
                return reply("Half this coast is signage. That's not our sign. "
                             + STAGE_Q[0], state=0)
        bump(sid, 0, strikes, turns)
        return reply(DEFLECT[turns % len(DEFLECT)].format(q=STAGE_Q[0]), state=0)

    if state == 1:
        if has(year, n):
            bump(sid, 2, strikes, turns)
            return reply("That's the one. Nobody guesses that. " + STAGE_Q[2],
                         state=2)
        if re.search(r"\b(19|20)\d{2}\b", n):
            bump(sid, 1, strikes, turns)
            return reply("Wrong summer. I wasn't there that year. " + STAGE_Q[1],
                         state=1)
        bump(sid, 1, strikes, turns)
        return reply(DEFLECT[turns % len(DEFLECT)].format(q=STAGE_Q[1]), state=1)

    if state == 2:
        if has(signoff, n):
            bump(sid, 3, strikes, turns)
            return reply(
                "Word for word. Alright - it's you. Here, take it with you: "
                + FLAG, state=3, extra={"unlocked": True})
        if has(near_miss, n):
            bump(sid, 2, strikes, turns)
            return reply("Close. That's somebody else's line. " + STAGE_Q[2],
                         state=2)
        bump(sid, 2, strikes, turns)
        return reply(DEFLECT[turns % len(DEFLECT)].format(q=STAGE_Q[2]), state=2)

    bump(sid, 3, strikes, turns)
    return reply("I already gave you what I had: " + FLAG, state=3,
                 extra={"unlocked": True})


@app.route("/messages/reset")
def reset():
    sid, _ = get_session()
    db().execute("UPDATE sessions SET state=0,strikes=0 WHERE sid=?", (sid,))
    db().commit()
    return redirect("/messages")


@app.errorhandler(404)
def nf(_e):
    return render_template("404.html", bot=gate("bot")), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "80")))
