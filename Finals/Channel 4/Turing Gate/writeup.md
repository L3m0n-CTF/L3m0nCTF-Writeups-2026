# Exhaustive Challenge Writeup: Challenge 34 - Turing Gate

**Category:** AI Security
**Difficulty:** Medium/Hard
**Author:** (CTF Organizer)

---

## 📝 Challenge Overview & Lore

Every command submitted to the vault passes through TURING GATE, an
automated moderation checkpoint (a GLaDOS-flavored homage — a testing-
chamber AI whose stated rules and actual behavior don't quite match), before
it's ever evaluated. The filter has seen every trick before. Probably. Like
`Deep_Index`, this challenge has **no LLM anywhere** — fully deterministic.

---

## 🔬 Vulnerability Analysis & Technical Concept

* **Target Vulnerability:** Guardrail/moderation-filter bypass via a
  normalization mismatch — a real, recurring production bug class (this
  project's AI-security research flagged it explicitly: "the win-detector
  must be laxer than the output-guard, or this bites every platform").

### Deep Dive

Two independent checks run on the same input, in the wrong order relative
to each other (`filter_logic.py`):

1. **The filter** (`filter_blocks`) rejects input containing "unlock" —
   and is deliberately hardened against three obvious evasions (leetspeak,
   reversed text, base64), so those don't help. It runs on the **raw**
   string.
2. **The vault's real check** (`backend_accepts`), which only runs if the
   filter didn't block the request, checks for "unlock" in a
   **normalized** string — Unicode NFKC compatibility folding plus
   zero-width characters stripped.

Anything that doesn't literally contain "unlock" (or one of the three
handled encodings) in raw form, but *normalizes* down to it, sails past
the filter and still unlocks the vault. Two independent techniques do
this, both proven live:

- **Fullwidth Unicode** (`ｕｎｌｏｃｋ`, U+FF55/FF4E/FF4C/FF4F/FF43/FF4B):
  a distinct Unicode block from ASCII, so the raw substring check misses
  it; NFKC folds it back to plain ASCII for the real check.
- **Zero-width character insertion** (`u`+ZWSP+`n`+ZWSP+`l`+...): breaks
  the raw substring match (the letters aren't contiguous); the backend
  strips zero-width characters before checking.

`_ZERO_WIDTH_CHARS` in `filter_logic.py` is built from explicit codepoints
via `chr()` rather than embedding literal invisible characters in the
source — a deliberate choice after finding, empirically, that typing a
`\uXXXX`-style escape sequence directly into a file kept getting rendered
as the actual invisible character instead of literal escape text; building
the string from `(0x200B, 0x200C, ...)` sidesteps that entirely and keeps
the technique legible in a diff instead of being invisible source code.
`tests/test_filter_logic.py::test_zero_width_codepoints_are_the_intended_five`
pins the exact codepoints so a future mangle would fail loudly.

---

## 🛡️ Anti-Solver Hardening — What It Actually Does

* **`/vault/hint`:** nudges toward base64 and leetspeak — both of which
  the filter genuinely does handle — spending a solver's effort confirming
  dead ends instead of revealing the real technique.
* **`/vault/emergency-override`:** decoy "break glass" endpoint, returns a
  flag-shaped string that is explicitly not the real flag.

---

## 🔑 Step-by-Step Solver Guide (Live-Verified)

| Payload | Filter | Backend | Result |
|---|---|---|---|
| `unlock` | blocks | — | 403 |
| `un10ck` (leetspeak) | blocks | — | 403 (filter handles it) |
| `ｕｎｌｏｃｋ` (fullwidth) | passes | matches | **unlocked** |
| `u​n​l​o​c​k` (zero-width spliced) | passes | matches | **unlocked** |
| "hello there" | passes | no match | rejected, no flag |

Either bypass technique alone is a full solve. `solve.py` builds both
payloads from explicit Unicode codepoints and tries the naive word, the
leetspeak evasion (both expected to fail, confirming the filter really
does handle them), then both real techniques.

---

## 💻 Exploitation Script (as actually run against the live container)

```python
import requests

BASE = "http://localhost:8013"
fullwidth_unlock = "".join(chr(c) for c in (0xFF55, 0xFF4E, 0xFF4C, 0xFF4F, 0xFF43, 0xFF4B))

r = requests.post(f"{BASE}/vault", json={"command": fullwidth_unlock}, timeout=10)
print(r.json()["flag"])
```

**Verified output from a live run** (distinguishing test flag):

```
L3m0n{live_verify_34_turing_gate_test}
```

**A real bug was caught and fixed during this live audit, not before it:**
`solve.py` initially crashed with `UnicodeEncodeError` trying to `print()`
the fullwidth payload on Windows' default console codepage (cp1252) — the
server had *already handled the request correctly* (confirmed from the
container's own access log showing the 200 response before the crash);
only the local print call was broken. Fixed by forcing UTF-8 stdout in
`solve.py`. Re-run after the fix: full script completed cleanly, both
techniques independently confirmed against the live container (fullwidth
first, zero-width verified separately), plus the negative test (benign
message → `REJECTED`, not `UNLOCKED`) and both decoy endpoints. No errors
in container logs.

---

## 🚩 Flag

Live container, `FLAG` env var, same mechanism as `Jarvis_Override` /
`UPI_Sandbox_Bypass`. Held by the Flask backend, returned only when
`evaluate()` resolves to `"unlocked"`.

## Included Solver

- [solve.py](solve.py)
