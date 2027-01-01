import os
import math
import time
import sqlite3
import secrets
import tempfile
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, session

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load .env locally if present, without overriding explicit container/process env vars
load_dotenv(os.path.join(BASE_DIR, ".env"), override=False)

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "public", "templates"),
    static_folder=os.path.join(BASE_DIR, "public", "images"),
    static_url_path="/static/images",
)

COOLDOWN_SECONDS = int(os.environ.get("COOLDOWN_SECONDS", "10"))
REQUIRED_SOLVES = 10
STATE_DB_PATH = os.path.join(tempfile.gettempdir(), ".mc_geotracker_state.db")


def init_state_db() -> None:
    """Initialize SQLite store for server-side per-session cooldown tracking."""
    with sqlite3.connect(STATE_DB_PATH, timeout=5.0) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS cooldowns (sid TEXT PRIMARY KEY, until REAL NOT NULL)"
        )
        conn.commit()


def get_secret_key() -> str:
    """Return SECRET_KEY from env, or a container-wide persistent random key."""
    env_key = os.environ.get("SECRET_KEY", "").strip()
    if env_key:
        return env_key

    key_file = os.path.join(tempfile.gettempdir(), ".mc_geotracker_secret_key")
    generated = secrets.token_hex(32)

    try:
        fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(generated)
            f.flush()
        return generated
    except FileExistsError:
        for _ in range(20):
            with open(key_file, "r", encoding="utf-8") as f:
                val = f.read().strip()
                if val:
                    return val
            time.sleep(0.05)
        return generated


def get_dynamic_flag() -> str:
    """Read dynamic flag from environment variables."""
    for var_name in ("FLAG", "GZCTF_FLAG", "CTF_FLAG"):
        val = os.environ.get(var_name, "").strip()
        if val:
            return val
    return "L3m0n{FLAG_NOT_SET_IN_ENV}"


def ensure_session() -> str:
    """Ensure session has a unique server-tracked sid and valid completed list."""
    sid = session.get("sid")
    if not isinstance(sid, str) or not sid:
        sid = secrets.token_hex(16)
        session["sid"] = sid
        session.modified = True
    if "completed" not in session or not isinstance(session["completed"], list):
        session["completed"] = []
        session.modified = True
    return sid


def get_cooldown_remaining(sid: str) -> int:
    """Return remaining cooldown seconds for this session (0 if ready)."""
    now = time.time()
    until = 0.0

    session_until = session.get("cooldown_until", 0.0)
    if isinstance(session_until, (int, float)):
        until = max(until, float(session_until))

    try:
        with sqlite3.connect(STATE_DB_PATH, timeout=5.0) as conn:
            row = conn.execute("SELECT until FROM cooldowns WHERE sid = ?", (sid,)).fetchone()
            if row:
                until = max(until, float(row[0]))
    except sqlite3.Error:
        pass

    remaining = until - now
    return math.ceil(remaining) if remaining > 0 else 0


def set_cooldown(sid: str, seconds: int = COOLDOWN_SECONDS) -> None:
    """Apply a cooldown window in both the session cookie and server-side store."""
    now = time.time()
    until = now + seconds
    session["cooldown_until"] = until
    session.modified = True

    try:
        with sqlite3.connect(STATE_DB_PATH, timeout=5.0) as conn:
            conn.execute("DELETE FROM cooldowns WHERE until < ?", (now,))
            conn.execute(
                "INSERT INTO cooldowns (sid, until) VALUES (?, ?) "
                "ON CONFLICT(sid) DO UPDATE SET until = excluded.until",
                (sid, until),
            )
            conn.commit()
    except sqlite3.Error:
        pass


init_state_db()
app.secret_key = get_secret_key()

# Cookie security settings
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

if not any(os.environ.get(v, "").strip() for v in ("FLAG", "GZCTF_FLAG", "CTF_FLAG")):
    app.logger.warning("FLAG environment variable is not set; using placeholder flag.")

# Load coordinates from Herm.txt
locations = {}
herm_path = os.path.join(BASE_DIR, "admin", "Herm.txt")
try:
    with open(herm_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) >= 3:
                time_part = parts[0]
                x = int(parts[1])
                z = int(parts[2])
                img_name = f"2026-09-19_{time_part}.png"
                locations[img_name] = {"x": x, "z": z}
except Exception as e:
    print(f"Error loading coordinates from {herm_path}: {e}")


@app.route("/health", methods=["GET"])
def health():
    if not locations:
        return jsonify({"status": "error", "message": "No locations loaded"}), 500
    return jsonify({"status": "ok", "locations": len(locations)}), 200


@app.route("/")
def index():
    sid = ensure_session()
    completed = [img for img in dict.fromkeys(session["completed"]) if img in locations]
    images = list(locations.keys())
    cooldown_remaining = get_cooldown_remaining(sid)
    return render_template(
        "index.html",
        images=images,
        completed=completed,
        cooldown_remaining=cooldown_remaining,
    )


@app.route("/api/verify", methods=["POST"])
def verify():
    sid = ensure_session()

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    img_name = data.get("image")
    guess_x = data.get("x")
    guess_z = data.get("z")

    if not img_name or img_name not in locations:
        return jsonify({"error": "Invalid image"}), 400

    if isinstance(guess_x, bool) or isinstance(guess_z, bool):
        return jsonify({"error": "Coordinates must be integers"}), 400

    try:
        guess_x = int(guess_x)
        guess_z = int(guess_z)
    except (ValueError, TypeError):
        return jsonify({"error": "Coordinates must be integers"}), 400

    # Enforce cooldown after a wrong guess
    remaining = get_cooldown_remaining(sid)
    if remaining > 0:
        return (
            jsonify({
                "correct": False,
                "cooldown": remaining,
                "error": f"Cooldown active. Wait {remaining}s before your next guess.",
            }),
            429,
        )

    actual_x = locations[img_name]["x"]
    actual_z = locations[img_name]["z"]

    # Check if within 1 block (3x3 grid around actual)
    if abs(guess_x - actual_x) <= 1 and abs(guess_z - actual_z) <= 1:
        if img_name not in session["completed"]:
            session["completed"].append(img_name)
            session.modified = True

        valid_count = len(set(img for img in session["completed"] if img in locations))

        return jsonify({
            "correct": True,
            "completed_count": valid_count,
        })

    set_cooldown(sid, COOLDOWN_SECONDS)
    return jsonify({
        "correct": False,
        "cooldown": COOLDOWN_SECONDS,
        "message": f"Incorrect coordinates. Wait {COOLDOWN_SECONDS}s before your next guess.",
    })


@app.route("/api/flag", methods=["GET"])
def get_flag():
    completed_raw = session.get("completed", [])
    if not isinstance(completed_raw, list):
        completed_raw = []

    # Require 10 unique, valid solved locations
    valid_completed = set(img for img in completed_raw if img in locations)

    if len(valid_completed) >= REQUIRED_SOLVES:
        return jsonify({"success": True, "flag": get_dynamic_flag()})
    else:
        return (
            jsonify({
                "success": False,
                "message": f"You need {REQUIRED_SOLVES - len(valid_completed)} more locations!",
            }),
            403,
        )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(debug=False, host="0.0.0.0", port=port)
