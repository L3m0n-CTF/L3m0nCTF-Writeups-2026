"""Independent reference solver for The Mentalist, episode 4: Visualize.

Works from a participant's downloaded zip plus what episode 3 gave them --
the reference of the integrity finding (episode 3's flag) and the name it
gives. It never imports generate.py and never sees the server secret.

1. Open Professional Standards' reply with the release tool shipped in the
   bundle. It holds a letter, a mail listing, the circular (a PDF) and a
   sealed referral.

2. Read the circular. Its first pages are plain English. Its last pages
   are rows of numbers: two-digit numbers, dense and all used many times,
   and a handful of three-digit numbers. There are 60-odd distinct
   two-digit numbers -- far more than 26, and their frequencies are much
   flatter than English letters -- so each letter has several numbers.
   The three-digit numbers are too few to be letters and some are very
   common: they stand for whole words.

3. The letters. Anneal a number-to-letter table against an English
   character model: a Markov chain over four-letter windows (the letter
   given the three before it, interpolated with shorter contexts), built
   from generic English -- Python's own documentation, which ships with
   every Python -- plus the circular's plain pages, written by the same
   people. A term pulling the letter distribution towards English's stops
   the table from collapsing onto a few common letters. The three-digit
   numbers break the letter stream; no window spans one. Run the anneal
   from several random starts until two agree.

4. The three-digit numbers. The common ones are words, and statistics give
   them back: split the letters around each use into words, and keep the
   common English word that best fits between its neighbours everywhere
   the number is used (word bigrams from the same English). A word the
   text already spells out in letters is not a candidate: whoever
   enciphered it had a number for it. The rare numbers are names, and a
   name cannot be read off statistics -- try every name the circular
   prints and the model's favourite is the same for different numbers.
   They are resolved from what the text says about them, against the
   circular's plain pages and the case so far:

   - the place: "the Autumn Intensive at P" -- the calendar puts the
     Autumn Intensive at one place only;
   - the Director: "To D. The Midsummer Gathering ... is yours" -- the
     calendar has the Director hosting it, and the plain pages name her;
   - the recipient: "To T. The Holloway pages ... one of them carries your
     name" -- the page episode 3 found altered, which named Tessaro, the
     owner of this mailbox;
   - the one she answers to: "You answer to H ... and to no one else. D is
     not to know" -- so not the Director -- and "To H. T will come to you
     in the Quiet Room at P in September": the calendar has one Quiet Room
     at that place in September, and names who keeps it.

5. The door words are spelled out in letters ("the word is ... I say it
   again ..."). Open the referral with them and the name, and read its
   reference.
"""
import argparse
import importlib.util
import os
import functools
import io
import re
import sys
import types
import zipfile

import numpy as np

FLAG_RE = re.compile(r"^L3m0n\{[0-9a-f]{32}\}$")
REFERENCE_RE = re.compile(r"Referral reference\s+([0-9a-f]{32})\b")
INNER_TITLE = "FOR THE INNER ROOMS"
NUMBER_ROW = re.compile(r"\s*\d{2,3}(?:\s+\d{2,3})*\s*")

# English letter frequencies, A-Z (percent).
ENGLISH = np.array([8.167, 1.492, 2.782, 4.253, 12.702, 2.228, 2.015, 6.094, 6.966, 0.153, 0.772,
                    4.025, 2.406, 6.749, 7.507, 1.929, 0.095, 5.987, 6.327, 9.056, 2.758, 0.978,
                    2.360, 0.150, 1.974, 0.074])
ENGLISH = ENGLISH / ENGLISH.sum()
# The distribution the anneal is pulled towards: English, with a little of
# every letter, so a short text is not punished for using Q or X.
UNIGRAM_TARGET = 0.9 * ENGLISH + 0.1 / 26
UNIGRAM_WEIGHT = 2.0
MARKOV_WEIGHTS = (0.55, 0.3, 0.12, 0.03)   # P(d|abc), P(d|bc), P(d|c), P(d)
PLACE = np.array([26 ** 3, 26 ** 2, 26, 1])

# A three-digit number used this often is a word, not a name.
WORD_CODE_MIN = 5
FUNCTION_WORDS = ("THE", "AND", "OF", "TO", "A", "IN", "IS", "IT", "THAT", "FOR", "WITH", "AS",
                  "ON", "BE", "AT", "BY", "HE", "SHE", "YOU", "NOT", "BUT", "OR", "FROM", "THIS",
                  "HAVE", "WILL", "ARE", "WAS", "HIS", "HER", "ALL", "THEY", "WE", "AN", "NO",
                  "SO", "IF", "ONE", "WHO", "WHAT")


class SolveError(ValueError):
    pass


# --------------------------------------------------------------------------
# Opening the files
# --------------------------------------------------------------------------

def load_release_tool(zip_path: str):
    """Records' release tool (unseal.py), imported from the canonical copy
    shipped alongside this solver -- never executed from the participant's
    zip directly. The zip's own copy is still read and compared byte-for-byte
    against the canonical one first, so packaging corruption is still caught."""
    with zipfile.ZipFile(zip_path) as z:
        shipped = z.read("unseal.py")
    here = os.path.dirname(os.path.abspath(__file__))
    canonical_path = os.path.join(here, "unseal.py")
    if not os.path.exists(canonical_path):
        canonical_path = os.path.join(here, "..", "source", "unseal.py")
    with open(canonical_path, "rb") as f:
        canonical = f.read()
    if shipped != canonical:
        raise RuntimeError(
            f"unseal.py inside {zip_path} does not match the canonical release tool at {canonical_path}"
        )
    spec = importlib.util.spec_from_file_location("visualize_release_tool", canonical_path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def _unzip(blob: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        return {n: z.read(n) for n in z.namelist()}


def open_reply(zip_path: str, seal: str, name: str):
    """(tool, {filename: bytes}) of Professional Standards' reply."""
    tool = load_release_tool(zip_path)
    with zipfile.ZipFile(zip_path) as z:
        sealed = [n for n in z.namelist() if n.endswith(".sealed")]
        if len(sealed) != 1:
            raise SolveError(f"expected one sealed file in the bundle, found {sealed}")
        blob = z.read(sealed[0])
    return tool, _unzip(tool.open_contents(blob, seal, name))


def _one(files: dict, suffix: str) -> str:
    found = [n for n in files if n.endswith(suffix)]
    if len(found) != 1:
        raise SolveError(f"expected one file ending {suffix!r}, found {found}")
    return found[0]


# --------------------------------------------------------------------------
# Reading the circular
# --------------------------------------------------------------------------

def pdf_pages(pdf: bytes) -> list:
    from pypdf import PdfReader
    return [page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages]


def split_circular(pages: list):
    """(plain text of the public pages, [numbers] of the inner pages)."""
    plain, tokens = [], []
    for text in pages:
        if INNER_TITLE in text.upper():
            for line in text.splitlines():
                if NUMBER_ROW.fullmatch(line):
                    tokens.extend(int(t) for t in line.split())
        else:
            plain.append(text)
    if not tokens:
        raise SolveError("the circular has no rows of numbers")
    return "\n".join(plain), tokens


def letters_only(text: str) -> str:
    return re.sub(r"[^A-Z]", "", text.upper())


# --------------------------------------------------------------------------
# The English model
# --------------------------------------------------------------------------

def generic_english() -> str:
    """Generic English prose: Python's own documentation topics, which ship
    with every Python installation."""
    import pydoc_data.topics
    return " ".join(pydoc_data.topics.topics.values())


@functools.lru_cache(maxsize=4)
def build_model(text: str) -> np.ndarray:
    """log P(4th letter | first three), indexed by the 4-letter window,
    interpolated down to single letters so nothing is impossible."""
    a = np.frombuffer(letters_only(text).encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
    c1 = np.bincount(a, minlength=26).astype(float) + 0.5
    c2 = np.bincount(a[:-1] * 26 + a[1:], minlength=26 ** 2).astype(float)
    c3 = np.bincount((a[:-2] * 26 + a[1:-1]) * 26 + a[2:], minlength=26 ** 3).astype(float)
    c4 = np.bincount(((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:],
                     minlength=26 ** 4).astype(float)

    def conditional(counts):
        rows = counts.reshape(-1, 26)
        total = rows.sum(1, keepdims=True)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(total > 0, rows / total, 0.0)

    p2, p3, p4 = conditional(c2), conditional(c3), conditional(c4)
    p1 = c1 / c1.sum()
    idx = np.arange(26 ** 4)
    d = idx % 26
    w4, w3, w2, w1 = MARKOV_WEIGHTS
    prob = w4 * p4[idx // 26, d] + w3 * p3[(idx // 26) % 676, d] + w2 * p2[(idx // 26) % 26, d] + w1 * p1[d]
    return np.log(prob)


def text_score(model: np.ndarray, segments) -> tuple:
    """(total log-probability, windows scored) of letter strings."""
    total, n = 0.0, 0
    for s in segments:
        a = np.frombuffer(s.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
        if len(a) >= 4:
            idx = ((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]
            total += float(model[idx].sum())
            n += len(idx)
    return total, n


# --------------------------------------------------------------------------
# The letters: annealing the number-to-letter table
# --------------------------------------------------------------------------

def _xlogx(counts, expected):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(counts > 0, counts * np.log(counts / expected), 0.0)


class Annealer:
    """Gibbs-sampling simulated annealing over one letter per number.

    Score = sum over 4-letter windows (never spanning a word number) of the
    model's log-probability, minus UNIGRAM_WEIGHT times the letters' KL
    divergence from UNIGRAM_TARGET (in counts). Each step re-draws one
    number's letter from all 26 at once, weighted by exp(score / T)."""

    def __init__(self, tokens, model: np.ndarray):
        self.model = model
        self.symbols = sorted({t for t in tokens if t < 100})
        index = {s: k for k, s in enumerate(self.symbols)}
        segments, current = [], []
        for t in tokens:
            if t < 100:
                current.append(index[t])
            elif current:
                segments.append(current)
                current = []
        if current:
            segments.append(current)
        stream = np.array([s for seg in segments for s in seg])
        windows, offset = [], 0
        for seg in segments:
            windows.extend(range(offset, offset + len(seg) - 3))
            offset += len(seg)
        starts = np.array(windows)
        self.window_symbols = stream[starts[:, None] + np.arange(4)[None, :]]
        self.n = len(self.symbols)
        self.occurrences = np.bincount(stream, minlength=self.n).astype(float)
        self.expected = len(stream) * UNIGRAM_TARGET
        self.touching = []
        for s in range(self.n):
            hit = self.window_symbols == s
            rows = np.nonzero(hit.any(1))[0]
            weight = (hit[rows] * PLACE).sum(1)
            self.touching.append((rows, weight, np.arange(26)[:, None] * weight[None, :]))

    def score(self, key) -> float:
        idx = (key[self.window_symbols] * PLACE).sum(1)
        counts = np.bincount(key, weights=self.occurrences, minlength=26)
        return float(self.model[idx].sum() - UNIGRAM_WEIGHT * _xlogx(counts, self.expected).sum())

    def anneal(self, rng, sweeps=200, t0=10.0):
        key = rng.choice(26, size=self.n, p=ENGLISH)
        idx = (key[self.window_symbols] * PLACE).sum(1)
        counts = np.bincount(key, weights=self.occurrences, minlength=26)
        for sweep in range(sweeps):
            temperature = t0 * (1 - sweep / (sweeps * 0.8))
            for s in rng.permutation(self.n):
                rows, weight, offsets = self.touching[s]
                old = key[s]
                base = idx[rows] - old * weight
                ngram = self.model[base + offsets].sum(1)
                without = counts.copy()
                without[old] -= self.occurrences[s]
                terms = _xlogx(without, self.expected)
                kl = terms.sum() - terms + _xlogx(without + self.occurrences[s], self.expected)
                total = ngram - UNIGRAM_WEIGHT * kl
                if temperature > 0:
                    p = np.exp((total - total.max()) / temperature)
                    new = int(np.searchsorted(np.cumsum(p), rng.random() * p.sum()))
                else:
                    new = int(total.argmax())
                if new != old:
                    idx[rows] = base + new * weight
                    key[s] = new
                    counts = without
                    counts[new] += self.occurrences[s]
        return key

    def solve(self, seed=0, max_starts=8) -> dict:
        """Anneal from random starts until two agree on the best table."""
        rng = np.random.default_rng(seed)
        found = []
        for _ in range(max_starts):
            key = self.anneal(rng)
            found.append((self.score(key), tuple(int(k) for k in key)))
            found.sort(reverse=True)
            if len(found) >= 2 and found[0][1] == found[1][1]:
                break
        best = found[0][1]
        return {self.symbols[i]: chr(65 + best[i]) for i in range(self.n)}


# --------------------------------------------------------------------------
# The three-digit numbers
# --------------------------------------------------------------------------

def reading(tokens, letters: dict, words: dict) -> str:
    """Letters run together; resolved words in place; unresolved numbers as
    <nnn>."""
    out = []
    for t in tokens:
        if t < 100:
            out.append(letters[t])
        elif t in words:
            out.append(words[t])
        else:
            out.append(f"<{t}>")
    return "".join(out)


class WordModel:
    """English words, from the same text as the letter model: unigram and
    bigram counts, interpolated. Used to split letters into words and to
    judge which word fits between two others."""

    def __init__(self, text: str, weight: float = 0.7, max_len: int = 18):
        words = [w.upper() for w in re.findall(r"[a-z]+", text.lower())]
        self.unigrams = {}
        for w in words:
            self.unigrams[w] = self.unigrams.get(w, 0) + 1
        self.bigrams = {}
        for pair in zip(words, words[1:]):
            self.bigrams[pair] = self.bigrams.get(pair, 0) + 1
        self.total = len(words)
        self.weight = weight
        self.max_len = max_len
        self.log_unigram = {w: np.log(n / self.total) for w, n in self.unigrams.items()}
        self.unknown = float(np.log(1 / self.total))

    def p(self, word: str, before: str = None) -> float:
        """P(word | the word before it), interpolated with P(word)."""
        unigram = self.unigrams.get(word, 0.5) / self.total
        if before is None:
            return unigram
        n = self.unigrams.get(before, 0)
        ml = self.bigrams.get((before, word), 0) / n if n else 0.0
        return self.weight * ml + (1 - self.weight) * unigram

    def split(self, letters: str) -> list:
        """The likeliest split of run-together letters into words (unigram
        Viterbi; unknown words cost more the longer they are)."""
        best = [(0.0, [])] + [(-1e18, None)] * len(letters)
        for i in range(1, len(letters) + 1):
            for j in range(max(0, i - self.max_len), i):
                w = letters[j:i]
                cost = self.log_unigram.get(w)
                if cost is None:
                    cost = self.unknown - 3.0 * len(w)
                if best[j][0] + cost > best[i][0]:
                    best[i] = (best[j][0] + cost, best[j][1] + [w])
        return best[-1][1]


@functools.lru_cache(maxsize=4)
def word_model(text: str) -> WordModel:
    return WordModel(text)


_CONTEXT = 24
_HOLE = "\x00"


def _stream(tokens, letters: dict, words: dict, hole: int = None) -> str:
    """Letters run together, resolved words between spaces, `hole` marked,
    every other three-digit number a break."""
    out = []
    for t in tokens:
        if t < 100:
            out.append(letters[t])
        elif t == hole:
            out.append(_HOLE)
        elif t in words:
            out.append(" " + words[t] + " ")
        else:
            out.append("|")
    return "".join(out)


def spelled_out(tokens, letters: dict, words: dict, model: WordModel) -> dict:
    """How often each word appears spelled out in letters."""
    counts = {}
    for chunk in re.split(r"[| ]+", _stream(tokens, letters, words)):
        for w in model.split(chunk) if chunk else ():
            counts[w] = counts.get(w, 0) + 1
    return counts


def fit(tokens, letters: dict, words: dict, code: int, candidate: str, model: WordModel) -> float:
    """log P(candidate | word before) + log P(word after | candidate), summed
    over every place the number is used."""
    stream = _stream(tokens, letters, words, hole=code)
    parts = candidate.split()
    total = 0.0
    for m in re.finditer(_HOLE, stream):
        left = stream[:m.start()].split("|")[-1].replace(_HOLE, f" {candidate} ")
        right = stream[m.end():].split("|")[0].replace(_HOLE, f" {candidate} ")
        before = [w for chunk in left.split(" ") if chunk for w in model.split(chunk[-_CONTEXT:])]
        after = [w for chunk in right.split(" ") if chunk for w in model.split(chunk[:_CONTEXT])]
        previous = before[-1] if before else None
        for w in parts:
            total += np.log(model.p(w, previous))
            previous = w
        if after:
            total += np.log(model.p(after[0], previous))
    return float(total)


def resolve_word_codes(tokens, letters: dict, model: WordModel) -> dict:
    """The common three-digit numbers, most common first: the function word
    that best fits between its neighbours everywhere it is used. A word the
    text also spells out in letters is not a candidate: whoever enciphered
    it had a number for it and would have used it."""
    counts = {}
    for t in tokens:
        if t >= 100:
            counts[t] = counts.get(t, 0) + 1
    words = {}
    spelled = spelled_out(tokens, letters, words, model)
    for code in sorted((c for c, n in counts.items() if n >= WORD_CODE_MIN), key=lambda c: -counts[c]):
        candidates = [w for w in FUNCTION_WORDS if w not in words.values() and spelled.get(w, 0) < 2]
        words[code] = max(candidates, key=lambda w: fit(tokens, letters, words, code, w, model))
    return words


def name_codes(tokens) -> list:
    counts = {}
    for t in tokens:
        if t >= 100:
            counts[t] = counts.get(t, 0) + 1
    return sorted(c for c, n in counts.items() if n < WORD_CODE_MIN)


# --------------------------------------------------------------------------
# Context: what the text says about each name, against the plain pages
# --------------------------------------------------------------------------

def _code_after(text: str, pattern: str) -> int:
    """The number the text puts where <C> sits in pattern."""
    regex = re.escape(pattern).replace(re.escape("<C>"), r"<(\d+)>")
    found = {int(m.group(1)) for m in re.finditer(regex, text)}
    if len(found) != 1:
        raise SolveError(f"expected one number for {pattern!r}, found {sorted(found)}")
    return found.pop()


def calendar(plain: str) -> list:
    """The season's entries, each as its letters (one printed line each)."""
    lines = plain[plain.upper().find("THE SEASON AHEAD"):plain.upper().find("WHO KEEPS WHAT")]
    return [letters_only(line) for line in lines.splitlines()[1:] if line.strip()]


PLACES = re.compile(r"\b[Tt]he (?:[A-Z][a-z]+ )?(?:Rooms|House)(?: at [A-Z][a-z]+)?\b")


def places(plain: str) -> list:
    return sorted({letters_only(m.group()) for m in PLACES.finditer(plain)}, key=len, reverse=True)


def _kept_by(entry: str) -> str:
    m = re.search(r"(?:KEPTBY|LEDBY|HOSTEDBY|WITH)(THEDIRECTOR|THEFOUNDER|[A-Z]+)$", entry)
    if not m:
        raise SolveError(f"calendar entry names nobody: {entry}")
    return m.group(1)


def printed_name(plain: str, letters: str) -> str:
    """A name as the circular prints it, from its letters run together."""
    for m in re.finditer(r"\b([A-Z][a-z]+) ([A-Z][a-z]+)\b", plain):
        if letters_only(m.group()) == letters:
            return f"{m.group(1)} {m.group(2)}".upper()
    raise SolveError(f"no printed name reads {letters}")


def director(plain: str) -> str:
    m = re.search(r"\b([A-Z][a-z]+ [A-Z][a-z]+), Director of\b", plain)
    if not m:
        raise SolveError("the circular does not say who the Director is")
    return m.group(1).upper()


def resolve_names(text: str, plain: str, recipient: str) -> dict:
    """{number: meaning} for the name numbers, from context alone."""
    entries = calendar(plain)
    known_places = places(plain)
    out = {}

    p = _code_after(text, "AUTUMNINTENSIVEAT<C>")
    intensive = [e for e in entries if "AUTUMNINTENSIVE" in e]
    at = {pl for e in intensive for pl in known_places if pl in e}
    if len(at) != 1:
        raise SolveError(f"the Autumn Intensive is not at one place: {at}")
    place = at.pop()
    out[p] = place

    d = _code_after(text, "TO<C>THEMIDSUMMERGATHERING")
    host = [_kept_by(e) for e in entries if "MIDSUMMERGATHERING" in e]
    if host != ["THEDIRECTOR"]:
        raise SolveError(f"who hosts the Midsummer Gathering: {host}")
    out[d] = director(plain)

    t = _code_after(text, "TO<C>THEHOLLOWAYPAGES")
    out[t] = recipient

    h = _code_after(text, "YOUANSWERTO<C>AS")
    if h in (d, t, p):
        raise SolveError("the one she answers to is someone already named")
    if _code_after(text, f"TO<{h}><C>WILLCOMETOYOUINTHEQUIETROOMAT") != t:
        raise SolveError("the note to the one she answers to is not about her")
    if _code_after(text, f"QUIETROOMAT<C>INSEPTEMBER") != p:
        raise SolveError("the Quiet Room she is sent to is not at the place")
    keepers = [e for e in entries if "QUIETROOM" in e and place in e and "SEPTEMBER" in e]
    if len(keepers) != 1:
        raise SolveError(f"expected one Quiet Room at {place} in September, found {keepers}")
    out[h] = printed_name(plain, _kept_by(keepers[0]))
    if out[h] == out[d]:
        raise SolveError("the one she answers to came out as the Director, who is not to know")
    return {"place": p, "director": d, "recipient": t, "answers_to": h, "meaning": out}


def door_words(text: str) -> str:
    m = re.search(r"WORDIS([A-Z]+?)ISAYITAGAIN\1", text)
    if not m:
        raise SolveError("no word at the door, said twice")
    return m.group(1)


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

def analyse(files: dict, recipient: str, seed: int = 0, corpus: str = None) -> dict:
    """What to cite: the door words and the name. No unsealing."""
    plain, tokens = split_circular(pdf_pages(files[_one(files, ".pdf")]))
    english = (generic_english() if corpus is None else corpus) + "\n" + plain
    letters = Annealer(tokens, build_model(english)).solve(seed=seed)
    words = resolve_word_codes(tokens, letters, word_model(english))
    text = reading(tokens, letters, words)
    names = resolve_names(text, plain, recipient)
    return {
        "plain": plain,
        "tokens": tokens,
        "letters": letters,
        "words": words,
        "text": text,
        "names": names,
        "door": door_words(text),
        "who": names["meaning"][names["answers_to"]],
    }


def read_referral(tool, files: dict, door: str, name: str) -> str:
    blob = files[_one(files, "referral.sealed")]
    released = _unzip(tool.open_contents(blob, door, name))
    text = next(iter(released.values())).decode("utf-8")
    m = REFERENCE_RE.search(text)
    if not m:
        raise SolveError("the referral has no reference")
    flag = f"L3m0n{{{m.group(1)}}}"
    if not FLAG_RE.match(flag):
        raise SolveError(f"reference did not read as a flag: {flag!r}")
    return flag


def solve_reply(tool, files: dict, recipient: str) -> dict:
    result = analyse(files, recipient)
    result["flag"] = read_referral(tool, files, result["door"], result["who"])
    result["lead"] = result["who"]
    return result


def solve_from_zip(zip_path: str, seal: str, name: str = "MIRIAM TESSARO"):
    """(flag, lead) from a participant's zip and episode 3's flag and lead."""
    tool, files = open_reply(zip_path, seal, name)
    result = solve_reply(tool, files, tool.normalize_name(name))
    return result["flag"], result["lead"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Reference solver, The Mentalist episode 4.")
    ap.add_argument("zip", help="visualize_<id>.zip")
    ap.add_argument("--seal", required=True, help="episode 3's flag (the integrity finding's reference)")
    ap.add_argument("--name", default="MIRIAM TESSARO", help="episode 3's lead")
    args = ap.parse_args(argv)
    flag, lead = solve_from_zip(args.zip, args.seal, args.name)
    print(f"flag  {flag}")
    print(f"lead  {lead}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
