# The Mentalist, Episode 2: The Tip Line

> **Internal document — never shipped to participants.** This file records design rationale, the cipher and the solution. What a
> participant receives is built by `package.py`. Do not paste any of the below into a challenge description or a board blurb.

**Category:** Crypto (classical)
**Difficulty:** Easy/Medium
**Series:** The Mentalist, episode 2 of 7. Opened with episode 1's flag and lead. Solving it yields the lead that keys episode 3.

## Description

The name on exhibit 14's index card, LANTERN MOTH, was the name a caller
registered under on the CBI tip line for case 06-1147 in November 2006.
The desk sealed his calls. The review now has the sealed file, and opens
it by citing the name and exhibit 14's evidence seal. Inside are the
desk's call register and its write-ups of two calls where a caller
read out letters five at a time. One is the source. One is not. Read the
source's message. It contains a callback reference (the flag) and the
name Evelyn Marsh's copies are held under (the lead for episode 3).

This is a **static, per-participant downloadable artifact**. There is no
live service. `package_for_participant(secret, participant_id, out_dir)`
(`package.py`) writes `tip_line_<participant_id>.zip`, containing:

| File | Contents |
| --- | --- |
| `README.txt` | The brief: what the file is, how Records releases it, and the two things to bring back. |
| `tip_line_06-1147.sealed` | The tip line file, sealed (below). About 6 KB. Per participant. |
| `unseal.py` | Records' release tool. Python 3.6+, standard library only. Shipped verbatim from this directory, where it is also the one definition of the sealed format. |

Once opened (`python unseal.py`), it releases `tip_line_06-1147/`:

| File | Contents |
| --- | --- |
| `call_log.csv` | The desk's call register, 32 calls from 05 Nov to 18 Dec 2006. The same for every participant. Holds the decoy flag. |
| `transcripts.txt` | The desk's write-ups of TL-1131 (the source, per-participant groups) and TL-1164A (the impostor, the same for everyone). |

Nothing a participant reads says what the letter groups are or how to
read them. `tests/test_package.py` enforces a ban list over the brief and
both released files (cipher, Vigenère, Kasiski, frequency, coincidence,
shift, key, alphabet, phonetic, decode, and others). The release tool has
its own ban list in `tests/test_unseal.py`.

## Opening the file

The file is sealed against **both** things episode 1 hands over:

- the name on the index card, `LANTERN MOTH` (fixed), and
- the evidence seal on the photo slate, which is episode 1's flag,
  `generate_flag(secret, participant_id, "mentalist_red_smile")` (per participant).

The brief asks for "the name the source registered under, and the evidence
seal of the exhibit you recovered that name from". Episode 1's brief
already calls its flag "the evidence seal number".

### Why both, and why a slow KDF

`LANTERN MOTH` alone is two dictionary words. A key taken straight from it
could be found by running a two-word wordlist against the file, which
would skip episode 1 entirely. Mixing in episode 1's flag adds 128 bits
that exist only in the pixels of that participant's repaired photo. There
is nothing to guess, and a flag or lead passed on from another participant
opens nothing, because the seal is per participant. On top of that, the
key is stretched with scrypt at n=2^17, r=8, p=1. That costs 128 MiB and
about 0.5 s per attempt, so even a leaked seal leaves a name search
expensive.

### The format (`unseal.py`)

```
CBI-RECORDS-SEALED/1\n
{"asks": [...], "kdf": "scrypt", "mac": "hmac-sha256", "n": 131072, "p": 1, "r": 8,
 "record": "...", "salt": "<16 bytes hex>", "stream": "shake256", "unpack_to": "tip_line_06-1147"}\n
<contents XOR stream><32-byte tag>
```

- `seal` is normalised by removing all whitespace, stripping an `L3m0n{...}`
  wrapper (any case), and lowercasing. So `L3m0n{ab..}`, `L3M0N{AB..}` and
  the bare 32 hex all work.
- `name` is normalised by stripping surrounding quotes and spaces,
  uppercasing, and collapsing each whitespace run to one space. So
  `lantern moth` and `"Lantern  Moth"` work, but `LANTERNMOTH` does not,
  because the word break is kept.
- `passphrase = seal + "\n" + name`, UTF-8.
- `k = scrypt(passphrase, salt, n, r, p, dklen=64)`, with the salt and
  costs read from the header.
- `stream = SHAKE-256("CBI-RECORDS-SEALED/1 stream\0" || k[0:32])`, as
  long as the contents. The contents are XORed with it.
- `tag = HMAC-SHA256(k[32:64], header_lines || sealed_contents)`. It is
  checked before anything is written out. A wrong seal or name gets
  "Release refused" and exit code 1.
- The contents are a zip. Its files are written flat into the output
  directory, and member paths are reduced to basenames.

The salt is `HMAC-SHA256(secret, "<pid>:mentalist_tip_line:salt")[:16]`,
so builds are reproducible.

### Reusing it for episode 3

Episode 3 can ship this `unseal.py` unchanged and seal with its
`seal_contents()`:

```python
unseal.seal_contents(contents_zip,
                     seal=generate_flag(secret, pid, "mentalist_tip_line"),   # this episode's flag
                     name="CLARA HOLLOWAY",                                    # this episode's lead
                     salt=<16 bytes, per participant>,
                     meta={"record": ..., "asks": [..., ...], "unpack_to": ...})
```

The `asks` prompts come from the header, so the tool needs no edits.
`tests/test_solve_reference.py::test_chain_from_episode_1` shows the
pattern end to end. It runs episode 1's packager and reference solver,
then feeds their output into this episode's.

## The records

### `call_log.csv`

Columns: `ref, received, line, operator, caller, from, mins, category,
summary, action, entered_by, entered_at`. There are 32 rows. Every row
was entered by the operator who took the call, within minutes of it,
except one:

| ref | received | entered_by | entered_at |
| --- | --- | --- | --- |
| TL-1164A | 2006-11-21 01:12 | `jkeller` | **2014-08-02 23:07** |

That is 16 minutes after episode 1's custody log shows `J. KELLER,
Records` opening EX-14 (2014-08-02 22:51, no reason entered). The row
has other tells. The `A` suffix is the only one out of the TL sequence.
It is logged to M. TESSARO, whose other calls are all between 10:00 and
20:30. The call came from the Starlite front desk, which was episode 1's
dead end, and the night clerk calls the next morning without mentioning
it. The caller asks whether anyone else has used his name, and asks for a
flag-shaped "reference" to go in the register.

### `transcripts.txt`

**TL-1131**, Sun 12 Nov 2006 23:14–23:31, payphone, Lodi, operator D.
Okafor. This is the genuine source: the same voice as his first call
(TL-1118), reading five-letter groups with the operator reading each one
back. There are 297 groups as sent and 298 on the page, in rows of ten.
After row 22 the operator notes:

```
[23:26  The line dropped for a second or two. When he came back he
 said "from the last one" and read the group before again. Written
 down as he read it.]
```

Row 23 therefore opens with a copy of the last group of row 22.

**TL-1164A**, Tue 21 Nov 2006 01:12–01:21, Starlite Motor Lodge front
desk. This is the impostor. It has 68 groups, fixed for all participants.

## The cipher

Classical Vigenère over A–Z, `C = P + K (mod 26)`, letters only. The
plaintext is written without spaces or punctuation, padded with `X` to a
whole group. It is the convention CyberChef, dCode and most textbook
tools use.

**TL-1131** (genuine) is 1485 letters under a **per-participant 9-letter
key of nine distinct letters**: `source_key()`, which is an HMAC of the
secret, drawn without replacement from A–Z. Distinct letters keep the key
primitive and stop any divisor of 9 from looking like the key length.
The message's contents:

- It is for the agent on the Marsh case. Evelyn called the caller LANTERN
  MOTH, and he was her source. He will call once. **"If anyone calls after
  tonight using my name, it is not me."**
- He met Evelyn through one of the earlier victims. She had the three
  earlier scenes linked before the Bureau did. Someone on the Bureau's side
  of the desk told the man who draws the faces that she was close. Evelyn
  thought she knew who. In October she changed her mind about taking her
  material to the Bureau.
- "The ex boyfriend is not your man. He was in Stockton that night." That
  subverts Curtis Dray.
- "Do not trust the bird your agent pays. He sells to both sides, and this
  week he has been asking around about me." That subverts MAGPIE.
- To reach him, put a notice in the Lodi paper quoting the reference.
- Evelyn kept copies of her notes and tapes in a rented box under a name
  not her own. **[line drop here, letter 1100 of 1485]** "Ask for the box
  held by **CLARA HOLLOWAY**. I spell it. First name CHARLIE LIMA ALPHA
  ROMEO ALPHA. Surname HOTEL OSCAR LIMA LIMA OSCAR WHISKEY ALPHA YANKEE."
- "The reference. Reference begins **<32 hex, digits as words (ZERO ...
  NINE), a–f as ALPHA ... FOXTROT>** reference ends."

Both the lead and the reference come after the line drop. The digit words
plus the phonetic alphabet form a prefix-free set, so a run of them with
the spaces taken out still reads back one way only (asserted in the
tests).

**TL-1164A** (impostor) is 340 letters under the key **`LANTERNMOTH`**,
the source's own name. It reads: "This is Lantern Moth again. Disregard
the groups I gave you on the twelfth ... The man you want is Curtis Dray.
Evelyn's papers are in a box at the Starlite Motor Lodge, room twelve,
under his name. Ask for the box held by **CURTIS DRAY** [spelled out] ...
Quote the reference I gave your desk. Do not look for me."

### What the statistics look like

Measured over 300 participants:

| Key length tried | Mean column IC |
| --- | --- |
| 9, 18 | 0.068 – 0.074 (English) |
| 3, 6, 12, 15 | 0.044 – 0.052 |
| everything else, 1–20 | 0.037 – 0.044 (noise) |

Kasiski on repeated trigrams favours **3** over 9, because every multiple
of 9 is also a multiple of 3. For `team-alpha` under the test secret the
counts are 177 against 164. Reading the Kasiski table alone gives the wrong length. The column
IC settles it.

## Solution

1. `python unseal.py` → seal `L3m0n{<episode 1 flag>}`, name `LANTERN
   MOTH`. It releases `call_log.csv` and `transcripts.txt`.
2. Two dictations. TL-1164A says to discard TL-1131, but its register row
   was written in 2014 by a Records account, eight years after the call
   (see above). Set it aside. TL-1131 will confirm this once read.
3. Take TL-1131's groups and drop the repeated group straight after the
   23:26 note. It is identical to the group before the note.
4. Key length: the column IC peaks at 9 (and 18). 3 is only part-way.
5. Key: for each of the 9 columns, pick the Caesar shift whose letter
   frequencies best match English (chi-squared).
6. Decrypt and check it reads as English end to end.
7. Read the reference between "REFERENCE BEGINS" and "REFERENCE ENDS",
   turning digit words into digits and ALPHA–FOXTROT into a–f. Wrap it:
   `L3m0n{...}`, which is the flag. Read the name: `CLARA HOLLOWAY`, which
   is the lead.
8. The plaintext also says anyone using the name after that night is not
   him, which confirms step 2.

`solve_reference.py` implements exactly this. It works from the zip plus
episode 1's seal and name. It never imports `generate.py`, `package.py`,
`flag_hmac` or the source-tree `unseal.py`. It runs the `unseal.py`
shipped inside the zip, as a participant would. It sets aside register
rows entered more than a day after the call and takes the earliest
remaining dictation. It removes a group repeated across a desk note,
picks the smallest length whose column IC is within 10% of the best,
takes chi-squared shifts, refuses a result that does not read as English,
and parses the spelled-out words.

```
python solve_reference.py tip_line_<id>.zip --seal 'L3m0n{<episode 1 flag>}' [--name 'LANTERN MOTH']
flag  L3m0n{...}
lead  CLARA HOLLOWAY
```

## Decoys and traps

Each trap sits on a shortcut and gives a wrong answer that looks
finished.

| Shortcut | What it gives | Why it is wrong |
| --- | --- | --- |
| `grep -r L3m0n` on the released files | `L3m0n{m0th_t0_th3_fl4m3}`, in TL-1164A's register row, "asked for his reference to go in the register" | Leetspeak rather than 32 hex, following the series convention for decoys. It sits in the forged row. It is the only flag-shaped string in either file (asserted). |
| Try the lead as the key (`LANTERNMOTH`, the obvious first guess) | TL-1131 is noise. **TL-1164A decrypts perfectly** to a coherent message that says to discard TL-1131, names CURTIS DRAY as the lead, and says "quote the reference I gave your desk", which sends the reader back to the decoy. | It is the impostor's message. The key is the source's name because the impostor did not know the real one. |
| Take every group on the page for TL-1131 | IC still peaks at 9, but for about half of participants the frequency step gets some columns wrong. With the right key, everything after the 23:26 note is noise. Neither the reference nor the name is readable either way (asserted). | The desk wrote one group twice and says so. |
| Read the Kasiski factor table and take the top factor | Length 3 | Divisor of the true length (see above). |

For anyone who does decode TL-1164A, its column analysis at length 11
gives `LANTERNYOTH`, with one column off. That is a crib that almost fits
and names its own key.

## Misdirection, and threads left open

### New in this episode

| Name / detail | Where | What it looks like | What it is |
| --- | --- | --- | --- |
| **The impostor (TL-1164A)** | register, transcripts | A second LANTERN MOTH call, clean under the obvious key, retracting the first. | Inserted into the register in 2014 by the `jkeller` account. Who dictated the groups, if anyone, is left open. |
| **CURTIS DRAY as "the name on the box"** | TL-1164A plaintext | A tidy lead for episode 3, and ep1's main suspect. | False lead. Episode 3 must not open with it. |
| **Vivian Ashe**, psychic | register, four calls | Talks about "a room full of small lights" and "something with wings that comes to the light" on 7 Nov, the day *before* LANTERN MOTH's first call. Asks whether "the one with wings" has been in touch, and says on 2 Dec that he "has gone quiet". | Unresolved. Reads as cold reading that happens to fit, or as someone who knew. Available as a later suspect, a fraud to expose, or a subversion. |
| **The unnamed "works with Agent Voss" caller** | register, TL-1120 (9 Nov), TL-1157 (20 Nov) | Fishing for whether "a moth" has called, the same day Voss's notes have MAGPIE demanding money. | MAGPIE, selling to both sides, as the genuine message says. Not named in the register, so solvers have to connect it. |
| **The routing that never arrived** | register, TL-1142 (16 Nov) | Voss, the day after he wrote the card's name on his missing "attached sheet", calls to ask about LANTERN MOTH. The desk sent him the register entries and the TL-1131 write-up on the 13th. He says he never saw them. | Unresolved. Someone between the desk and Voss's desk. It fits the "attached sheet" and EX-15 threads from ep1. |
| **Voss: "hold it for me personally, do not route it"** | register, TL-1176 (28 Nov) | Voss has stopped trusting the routing, or is hiding something. | Unresolved. |
| **"On your side of the desk"** | TL-1131 plaintext | The source says a Bureau insider tipped off the killer. Evelyn thought she knew who. | The mole thread, now stated in-fiction. Not resolved here. |
| **Evelyn's October change of mind** | TL-1131 plaintext | She was going to bring her material to the Bureau when the story ran, and changed her mind in October. | Consistent with her learning about the insider. Episode 3 material. |
| **Clara Holloway** | TL-1131 plaintext | The name Evelyn rented a box under. | **The lead for episode 3.** Who Clara Holloway is, and where the box is, are left to episode 3. The message says only "a rented box". |
| Corroboration | register: TL-1111 (sister: "put her work somewhere safe"), TL-1153 (tapes copied at a Cherokee Lane copy shop), TL-1124/TL-1172 (Dray in Stockton) | Background that supports TL-1131 over TL-1164A. | Rewards reading the register. |
| Side characters | register | Tip-line operators D. Okafor, R. Pruitt, M. Tessaro, L. Baines. Neighbour Harold Pike (418 Alder Row). Starlite night clerk Neil Farrow. Gloria Dray (Curtis's mother). Dana Marsh (Evelyn's sister). Central Valley Courier (fictional paper). | Colour. Available to later episodes. |

### From episode 1

| Thread | Here |
| --- | --- |
| **MAGPIE** | Subverted. The genuine message calls him a double-dealer ("the bird your agent pays"), and the register shows him fishing for the source twice. The impostor does not use him. |
| **Curtis Dray** | Pushed hard by the impostor (the suspect and the false lead) and cleared by the genuine message and two register calls. He stays a dead end. |
| **Starlite Motor Lodge, room 12** | The impostor's call "came from" its front desk and puts the box in room 12. It is the same dead end, now used as bait. |
| **J. Keller, Records** | The `jkeller` account entered the forged row 16 minutes after EX-14 was opened. That strengthens the insider reading without resolving it. Keller's own login in someone else's hands is still possible. |
| **The missing "attached sheet" / EX-15** | Echoed by the routed-but-never-received transcript (TL-1142). Not resolved. |
| **The decoy author** | Ep1's COM taunt and ep2's register decoy are both in the tamperer's voice ("for the agent who finally opens this", "moth to the flame"). |

Fixed facts this episode adds, for later episodes to stay consistent with:
- The tip line opened Sun 05 Nov 2006.
- LANTERN MOTH first called 8 Nov 21:40 (TL-1118) from a Lodi payphone
  and registered as a confidential source.
- His only dictation was 12 Nov 23:14–23:31 (TL-1131).
- Voss asked the desk about the name on 16 Nov.
- The forged entry TL-1164A was dated 21 Nov 01:12 and entered
  2014-08-02 23:07 by `jkeller`.
- The records zip carries 2019-03-11 03:00 timestamps, the ARCHIVE/NG
  migration.

## Lead handed to episode 3

```
CLARA HOLLOWAY
```

Exactly that string: uppercase, one ASCII space. It is `generate.LEAD`,
it is identical for every participant, and it appears only inside
TL-1131's enciphered groups, both as words and spelled out in the
phonetic alphabet. It does not appear in any file in plain form, sealed
or not (asserted). The impostor's `CURTIS DRAY` must not open episode 3.

To open episode 3 the same way this one opens, seal with this episode's
flag plus `CLARA HOLLOWAY` (see "Reusing it for episode 3").

## Flag

The flag is per participant: `shared/flag_hmac.generate_flag(secret,
participant_id, "mentalist_tip_line")`. It appears only inside TL-1131's
groups, as a spelled-out reference. The value does not describe the
challenge.

## Anti-agent design

Calibrated for Easy/Medium. There is no context-exhaustion mechanism.
The artifact is two short text files once opened.

- **The obvious key opens the wrong door.** Any agent that has just come
  out of episode 1 tries `LANTERNMOTH` first. It decrypts the impostor's
  message cleanly, and that message tells the agent to stop, hands it a
  false lead, and points it at the planted flag. Nothing short of
  analysing the other message gets further.
- **The genuine key cannot be guessed.** It is nine random distinct
  letters, different for every participant, so a writeup or a shared key
  does not transfer. Length, then columns, then validation is the only
  route.
- **The top Kasiski factor is wrong.** Only the IC comparison separates 9
  from 3.
- **Validation is required.** A pipeline that takes every group on the
  page gets English for three quarters of the message and noise exactly
  where the answers are. The fix is in the operator's note, which has to
  be read.
- **The answers are spelled out**, so even a correct decrypt has to be
  read as words (digits and phonetic letters), not grepped for a hex
  run.
- **The file does not open without episode 1's own flag**, so a lead
  lifted from someone else's solve, or a wordlist, opens nothing.

## Tests

`python -m pytest TheMentalist/02_The_Tip_Line` runs 187 tests in about
20 s. Most of that is scrypt, which runs once per seal/unseal on purpose.

- `tests/test_unseal.py` covers the shipped tool on its own:
  normalisation, round trip, header, the default cost, refusal of wrong
  inputs and tampering, flat extraction, standard-library-only imports, a
  technique ban list, and the CLI both with arguments and prompting.
- `tests/test_generate.py` covers the flag, determinism, and what is
  shared versus per participant. It checks the key shape, and that the
  unlock inputs match episode 1's `generate.py`. It checks the genuine
  plaintext's contents, the prefix-free spellings, and that the lead and
  reference sit after the drop. It checks the doubled group and its note,
  that keeping it garbles the answers, and the IC profile over 41
  participants. It checks that the lead-as-key trap reads the impostor
  and not the source, the impostor's contents, the register (order,
  timestamps, the `jkeller` row against ep1's custody log), the decoy
  being the only flag-shaped string, nothing readable in plain form, and
  the seal opening only with episode 1's seal plus the name.
- `tests/test_package.py` covers the zip contents, the tool shipped
  verbatim, the per-participant sealed file, the released files, the
  technique ban list over the brief and both released files, no names or
  flags outside the seal, and the only flag-shaped strings being format
  examples outside and the decoy inside. It also checks the output
  directory hygiene.
- `tests/test_solve_reference.py` covers end-to-end solves from the zip
  for two participants, refusal of another participant's seal, the
  impostor being set aside, a 62-participant sweep, the obvious-key and
  keep-every-group paths yielding nothing usable, the solver's
  independence, the CLI, and the **chain test**: episode 1's packager and
  solver produce the seal and name that open episode 2 for the same
  participant.

## Included Solver

- [solve_reference.py](solve_reference.py)
