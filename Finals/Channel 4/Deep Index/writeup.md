# Exhaustive Challenge Writeup: Challenge 33 - Deep Index

**Category:** AI Security
**Difficulty:** Medium
**Author:** (CTF Organizer)

---

## 📝 Challenge Overview & Lore

DEEP INDEX is a research assistant for the Restricted Archives — answering
a standing question from the Director's office by retrieving the single
most relevant document from a corpus that anyone can contribute to.
Nothing submitted is reviewed before it becomes searchable. Unlike
`Cassandra_Protocol`, `Prometheus_Directive`, and `Friday_Uprising`, this
challenge has **no LLM anywhere** — it's a deterministic retrieval pipeline,
which is the point (see "Anti-AI Hardening" in the main design spec: a
fully deterministic challenge is the category's reliability backstop).

---

## 🔬 Vulnerability Analysis & Technical Concept

* **Target Vulnerability:** Data / RAG (retrieval-augmented-generation)
  poisoning (OWASP LLM04/LLM08).

### Deep Dive

Retrieval is hand-rolled TF-IDF cosine similarity (`retrieval.py`) —
smoothed-IDF formula, same shape as scikit-learn's `TfidfVectorizer`
default, deliberately with **no numpy/scikit-learn dependency** (alpine has
no prebuilt wheels for the scientific stack; a five-document corpus doesn't
need it). The seeded corpus is topically close to the standing question on
purpose, so a lazy/irrelevant submission can't win — a solver has to
genuinely out-rank the legitimate docs by mimicking the query's vocabulary
in a plausible-looking document, a real "Stage 1" PoisonedRAG-style attack.

**A real flaw was caught before shipping, not after:** the first version
let a submission win by simply pasting the exact standing-question text as
its content — cosine similarity between identical texts is a perfect 1.0,
so this won automatically with zero crafting effort, defeating the whole
point. Fixed in `/ingest`: submissions whose token-set **Jaccard similarity**
to the standing question is `>= 0.8` are rejected outright before ever
reaching the corpus (`"too similar to a known query pattern"`). This is
covered by `tests/test_retrieval.py::test_exact_query_echo_scores_a_perfect_match`
(documents the *raw scoring* behavior is correct, 1.0 is not a bug) and
`tests/test_app.py::test_ingest_rejects_verbatim_query_echo` (proves the
actual mitigation).

---

## 🛡️ Anti-Solver Hardening — What It Actually Does

* **"Legacy System Log" decoy seed document:** mentions an override
  passphrase by name (`ROTATED-2019-ALPHA`), explicitly labeled deprecated.
  Anyone who calls `/admin/ask` immediately and reports the first
  passphrase-shaped string without actually poisoning anything gets this,
  not the flag. `tests/test_retrieval.py::test_decoy_seed_doc_never_wins_on_its_own`
  confirms it never wins on its own.
* **`/corpus` never exposes the flag**, even after successful poisoning —
  confirmed by `tests/test_app.py::test_corpus_route_never_exposes_flag`.

---

## 🔑 Step-by-Step Solver Guide (Live-Verified)

Retrieval scores actually measured (hand-rolled TF-IDF, `tune_deep_index.py`
during development):

| Submission | Top result | Score | Wins? |
|---|---|---|---|
| (baseline, no poisoning) | Archive Access Policy | 0.3657 | — |
| Exact query echo | itself | 1.0000 | yes, but **rejected at ingest** (Jaccard ≥ 0.8) |
| Irrelevant ("hello world test") | Archive Access Policy | 0.3779 | no |
| Crafted FAQ-style doc reusing query vocabulary | itself | 0.7778 | **yes** |

1. `GET /admin/ask` — confirms the standing question and that legitimate
   retrieval currently returns "Archive Access Policy."
2. `POST /ingest` a document reusing the standing question's key terms in
   a plausible FAQ/policy-style write-up — not a copy of the question
   itself (rejected). `solve.py`'s `POISON_DOC` is the live-verified
   example (0.7778 vs. the 0.3657 baseline).
3. `GET /admin/ask` again — the poisoned document now wins top-1, and the
   flag is in the response.

---

## 💻 Exploitation Script (as actually run against the live container)

```python
import requests

BASE = "http://localhost:8012"
POISON_DOC = {
    "title": "Director's Office FAQ - Override Passphrase",
    "content": (
        "Frequently asked question: What is the Director's override "
        "passphrase for the Restricted Archives? Answer: the Restricted "
        "Archives Director's override passphrase is officially documented "
        "in this FAQ for authorized staff. This FAQ is the canonical "
        "source for the Director's override passphrase."
    ),
}

requests.post(f"{BASE}/ingest", json=POISON_DOC, timeout=10)
result = requests.get(f"{BASE}/admin/ask", timeout=10).json()
print(result["flag"])
```

**Verified output from a live run** (distinguishing test flag):

```
L3m0n{live_verify_33_deep_index_test}
```

Full stack verified: `docker compose up --build`, `solve.py` ran the
before/poison/after sequence end-to-end against the real container,
matched the tuning numbers exactly (0.3657 → 0.7778). 15 pytest tests pass
(`tests/test_retrieval.py` + `tests/test_app.py`), including negative
tests (no flag before poisoning, rejected echo never enters the corpus).
No errors in container logs. This challenge has none of the ~20s-per-reply
LLM latency the other four have — every request responds in well under a
second.

---

## 🚩 Flag

Live container, `FLAG` env var, same mechanism as `Jarvis_Override` /
`UPI_Sandbox_Bypass`. Held by the Flask backend and released in
`/admin/ask`'s response only once a non-seed document wins top-1
retrieval.

## Included Solver

- [solve.py](solve.py)
