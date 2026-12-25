# The Mentalist, Episode 4: Visualize

> **Internal document — never shipped to participants.** This file records design rationale, the ground truth and the solution.
> What a participant receives is built by `package.py`. Do not paste any of the below into a challenge description or a board blurb.

**Category:** Crypto (classical) / Forensics
**Difficulty:** Medium
**Series:** The Mentalist, episode 4 of 7. Opened with episode 3's flag and lead. Solving it yields the lead that keys episode 5.

## Description

Episode 3's integrity finding named MIRIAM TESSARO, a Records clerk, as the
person who altered Evelyn Marsh's notebook page on Sat 2 Aug 2014. The
review asks Professional Standards for everything the Bureau holds on her.
Her retained Bureau mailbox holds one thing that is not Bureau business: the
Summer 2014 members' circular of Visualize, a self-development organisation.
Its first two pages are an ordinary newsletter. Its last two, "For the inner
rooms", are rows of numbers. Read them, work out who she answered to, and
cite the word she was told to give at the door.

This is a **static, per-participant downloadable artifact**. There is no
live service. `package_for_participant(secret, participant_id, out_dir)`
(`package.py`) writes `visualize_<participant_id>.zip`, containing:

| File | Contents |
| --- | --- |
| `README.txt` | The brief: what was asked for, how the reply is released, and the two things to bring back. |
| `PS-2026-1182.sealed` | Professional Standards' reply, sealed (below). About 11 KB. Per participant. |
| `unseal.py` | Records' release tool. **Episode 2's `unseal.py`, byte for byte**, as in episode 3 (asserted against both). |

Once opened (`python unseal.py`), it releases `PS-2026-1182/`:

| File | Contents |
| --- | --- |
| `ps_response.txt` | Professional Standards' letter: Tessaro's service, what was searched, what is attached, and the terms of the referral. Fixed. |
| `tessaro_mail_outside.csv` | The non-Bureau mail in her mailbox, Jul 2014 – Jan 2015. Eight rows. Fixed. |
| `circular_71.pdf` | "The Circular", Summer 2014, number 71. Four pages, US Letter. The two inner pages are per participant. |
| `referral.sealed` | The second seal. It opens on the answer and holds the flag (below). Per participant. |

Nothing a participant reads names or describes the cipher.
`tests/test_package.py` enforces a ban list (cipher, homophone,
nomenclator, substitution, frequency, crypt, decode, encode, plaintext,
alphabet, anneal, hill-climb, n-gram, statistic, Mary, Stuart, code,
symbol, key, table, extract, invisible, hidden and others) over the brief,
the letter, the mail listing, every word of the circular (front pages,
headings, footers, metadata and the decoy line) and the referral's
prompts.

## Opening the reply

This is the same pattern and the same tool as episodes 2 and 3. The reply
is sealed against **both** things episode 3 hands over:

- the name the integrity finding gives, `MIRIAM TESSARO` (fixed), and
- the finding's reference, which is episode 3's flag,
  `generate_flag(secret, participant_id, "mentalist_chain_of_custody")` (per participant).

The prompts are "Reference of the finding that named her" and "Her name,
as the finding gives it". Episode 3's finding says "Quote the reference in
anything that follows from this finding". The parameters are episode 2's
and 3's exactly: `scrypt(n=2^17, r=8, p=1, dklen=64)` over
`seal + "\n" + name`, a SHAKE-256 stream, and an HMAC-SHA256 tag. The salt
is `HMAC-SHA256(secret, "<pid>:mentalist_visualize:salt")[:16]`. `MIRIAM
TESSARO` is readable in plain text in episode 3's door log, so the
128-bit per-participant flag has to be part of the key.

### The second seal: the referral

As in episode 3, the flag is not in the reply's plaintext at all. It is the
reference of a Professional Standards referral, sealed with the same tool
and format against **the answer**:

- `seal` = the two words Tessaro was told to give at the door. They are
  per participant, drawn from a fixed list of 256 words, and appear only
  inside the numbers, spelled out twice ("THE WORD IS … I SAY IT AGAIN
  …"). `normalize_seal` removes whitespace and lowercases, so `FLINT
  CLIFF`, `flint cliff` and `FlintCliff` all work. They come **only from
  the letter-level cryptanalysis**.
- `name` = the person she answered to, as the circular prints the name:
  `JUDITH CAIRNS`. Any case and spacing works. It comes **only from
  resolving the nomenclator**.

The salt is `HMAC(secret, "<pid>:mentalist_visualize:referral-salt")[:16]`.
The referral is sealed at **n=2^18** (256 MiB), episode 3's
`FINDING_KDF_N` exactly (asserted). The chain's own seal keeps 2^17. So
the two-layer scheme is unchanged from episode 3: the chain seal is keyed
on the previous flag and lead at the standard cost, and the flag seal is
keyed on this episode's answer at twice the cost.

**What that costs a guesser (measured on the dev machine).** 1.45 s and
256 MiB per referral attempt, against 0.53 s for the chain seal. Without
the door words there is nothing to try. The list is 256 words and
server-side, so the ordered pairs number 65,280 even for someone who has
the list, and an English dictionary is a far larger space. With the door
words, which means the cryptanalysis is done, the name is one of the 40
people the circular prints. Trying them all through the referral takes
about a minute. That is the same trade episode 3 made (its time needed
the forensics, and the name was one of nine cardholders). A brute-forcer
skips the nomenclator reasoning this way, but not the cryptanalysis.
Every wrong reading is refused rather than accepted (asserted).

## What happened (ground truth)

This builds on episode 3. Tessaro, badge 1187, was a Records clerk from
2001 and on the 06-1147 tip-line rota in Nov–Dec 2006 (episode 2's M.
TESSARO). She joined the Imaging Section in 2009 and resigned on Fri 30 Jan
2015. She has not been approached.

- **Fri 18 Jul 2014.** Visualize's Valley Rooms (Sacramento) issue "The
  Circular", Summer 2014, number 71. The PDF's creation date says so.
- **Mon 21 Jul 2014, 06:15.** It reaches her Bureau mailbox. The Bureau
  has kept all staff mail since 1 Jul 2014.
- **The inner pages** carry five notes, enciphered as one run of numbers:
  1. *To all of the inner rooms.* "He is pleased with the year." The
     Founder will not come north. The season will be kept "exactly as it
     is printed". The Autumn Intensive at [the Ridge House] is full.
     Nothing about the rooms is to be written down at work. Bring the
     lonely and the angry to the Welcome Evenings.
  2. *To [the Director].* The Midsummer Gathering on 26 July is yours. You
     will not be told of the work in Sacramento this summer. If anyone
     asks about the Lodi Rooms, say only that they closed.
  3. *To [Tessaro].* The Holloway pages are still on the machine in your
     room and one of them carries your name. The machine is to be taken
     out on the fifth of August, its files copied and the old one wiped.
     Before then the page must say nothing, and the record must say
     nothing has changed. On the Saturday night the archivist will come in
     first and leave his desk open for you. "He does what he is asked and
     does not ask why." Use what you are given and take it away with you.
     You answer to [Cairns], as you have since the Lodi business, and to
     no one else. [The Director] is not to know. When it is done, go to
     [Cairns] and give the word at the door: *(two words, twice)*.
  4. *To [Cairns].* [Tessaro] will come to you in the Quiet Room at [the
     Ridge House] in September. See her alone and take back what she was
     given. She has served well since she took the calls in the autumn of
     2006. "He asks that you keep the list as before and add no name to it
     until he writes."
  5. Sign-off. The next circular comes at midwinter. "Visualize."
- **Sat 2 Aug 2014.** Episode 3's night, as ordered. Keller is in the
  annex 22:09–22:58 and Tessaro 23:02–23:38. Tessaro uses the `jkeller`
  session at 23:07 and 23:34, and runs BulkFileChanger from a USB stick.
- **Tue 5 Aug 2014.** REC-IMG-03 is retired. The circular expected it to
  be wiped. IT imaged it and kept the image, which is how episode 3 caught
  her.
- **Mon 11 Aug 2014.** She asks the Valley Rooms to write to her at home.
  No further Visualize mail reaches her Bureau mailbox.
- **Mon 28 Sep 2026.** Professional Standards replies to the review.

**Visualize (the Valley Rooms), as the circular prints it.** Founder SIMON
ALDRIDGE, at the House at Ojai. Director GRETA LINDQVIST, since 2009.
Guides: JUDITH CAIRNS (kept the Lodi Rooms 1998–2007, and keeps the Quiet
Room at the Ridge House each September), PAULINE ORTEGA (Autumn Intensive),
HELEN BRISCOE (the Wednesday Quiet Room, Sacramento) and OWEN MADDOX
(Welcome Evenings). CARL BENNETT is Registrar and looks after the Ridge
House. RUTH FERRAND is Treasurer. There are 31 new Second Room members. The
Ridge House is the retreat above Placerville. The Lodi Rooms had "the
readings Vivian Ashe gave there on Friday nights".

## The cipher

A **homophonic substitution cipher with a nomenclator**, the family of
systems used for diplomatic and court correspondence from the sixteenth to
the eighteenth century. It is the kind of system in the letters of Mary,
Queen of Scots that George Lasry, Norbert Biermann and Satoshi Tomokiyo
deciphered in 2023 (*Cryptologia*, "Deciphering Mary Stuart's Lost
Letters from 1578–1584"). Those letters had sat in the Bibliothèque
nationale de France, catalogued as something else. Their system combined
homophones for letters with nomenclature symbols for common words and
names (plus nulls and other devices, which this episode leaves out). The
letter-level key fell to computerised hill-climbing / simulated annealing,
and the nomenclature entries were largely identified from context.

Implemented in `generate.py`:

- **Homophones.** 62 two-digit numbers (from 10–99) stand for letters, in
  proportion to English letter frequency: E 7; T 6; O 5; A, I, N, S 4
  each; R, H 3 each; L, U, D, W, M 2 each; and one each for the other 12
  letters. Which numbers go to which letter is per participant. So is the
  choice among a letter's numbers at every occurrence, uniform at random.
  Every number is used.
- **Nomenclator.** Seven three-digit numbers (from 100–999, per
  participant) stand for whole units:
  - three function words, `THE` (38 uses), `AND` (19) and `OF` (11). These
    words are never spelled out in letters (asserted).
  - four names: the recipient (2 uses), the person she answers to (3), the
    Director (2) and the place, the Ridge House (2).
- **The text.** 1,430-odd letters plus 77 nomenclator uses, about 1,500
  numbers in all. Words run together with no punctuation. Q, X, J and Z
  appear 5, 5, 2 and 1 times, so the rare letters are there to be solved.
- **In the PDF**, 18 numbers to a row, separated by single spaces, in
  Courier. Numbers padded into aligned cells were tried first: xpdf's
  default mode read the aligned blanks as column gutters and scrambled the
  order. Now `pypdf` and xpdf's `pdftotext` in default, `-layout` and
  `-raw` modes all return the exact sequence, for every participant tried
  (asserted in `tests/test_generate.py`).

Measured over 40 participants (`measure-secret`, `p0`–`p39`):

| Property | Value |
| --- | --- |
| Distinct two-digit numbers used | 62 |
| Index of coincidence, numbers | ≈ 0.017 (a single-substitution English text sits at ≈ 0.066) |
| Index of coincidence, the letters behind them | ≈ 0.066 |
| Classic attack: commonest number = E, next = T, … | ≈ 1.5 % of letters right, at most 7 % (asserted under 25 %) |
| Reference solver | letters, word numbers, door words and name all right for 40 / 40 participants; 4 s each on average, 10 s at worst |
| Reference solver, generic English only (no help from the plain pages) | ≥ 97 % of letters (asserted), typically 98.5–100 % |

### Why the names cannot be solved statistically

The same statistics that read the letters also give back `THE`, `AND` and
`OF`. Scored as words between their neighbours, those three are right for
every participant. The four name numbers are another matter:

- **Counting** says nothing. They are used 2, 3, 2 and 2 times, with three
  tied.
- **Fitting**: `tests/test_solve_reference.py` puts every person and place
  the circular prints (47 candidates) in each name number's place and lets
  both models choose. The word model's favourite for three different
  numbers is the same phrase (`THE RIDGE HOUSE`), and the letter model
  gives one phrase (`THE VALLEY ROOMS`) to all four. Neither puts a
  person's true name first. Under the word and letter models the true
  names rank 47th and 47th of 47 (Tessaro), 6th and 7th (Cairns), and 9th
  and 14th (Lindqvist). The word model does put the Ridge House first for
  the place, but it puts it first for the recipient and the Director as
  well. Statistics prefer whatever is made of common English words. The
  test asserts that the favourites collide and that no person's true name
  is first.
- **Context** resolves all four uniquely (next section).

## Solution

1. `python unseal.py` → reference `L3m0n{<episode 3 flag>}`, name
   `MIRIAM TESSARO`. The reply is released.
2. Pages 3–4 of `circular_71.pdf` are rows of numbers. There are 62
   distinct two-digit ones, too many for letters one-for-one, and their
   frequencies are flat, so letters have several numbers each. The
   three-digit ones are too few to be letters, and some are very common,
   so they are whole words or names.
3. Letters: a homophonic solver (AZdecrypt, CrypTool 2's homophonic
   analyser, or a few dozen lines of simulated annealing against English
   n-grams). Treat the three-digit numbers as breaks, or give them symbols
   of their own. The text reads.
4. The common three-digit numbers read from context as THE, AND, OF.
5. The door words: "THE WORD IS *W1 W2*. I SAY IT AGAIN. *W1 W2*."
6. The names, from context:
   - `AUTUMN INTENSIVE AT [P]`. The calendar has one Autumn Intensive, at
     the Ridge House, so P = the Ridge House.
   - `TO [D]. THE MIDSUMMER GATHERING … IS YOURS`. The calendar: "Hosted
     by the Director". The roster: Greta Lindqvist, Director. So D =
     GRETA LINDQVIST.
   - `TO [T]. THE HOLLOWAY PAGES … ONE OF THEM CARRIES YOUR NAME … THE
     FIFTH OF AUGUST … THE SATURDAY NIGHT`. This is episode 3's page, which
     named Tessaro, and the mailbox is hers. So T = MIRIAM TESSARO.
   - `YOU ANSWER TO [H] … AND TO NO ONE ELSE. [D] IS NOT TO KNOW`. So H is
     not the Director, whatever the Founder's letter says. `TO [H]. [T]
     WILL COME TO YOU IN THE QUIET ROOM AT [P] IN SEPTEMBER`. The calendar
     has two Quiet Rooms, and only one at the Ridge House in September:
     "Kept by Judith Cairns". So H = JUDITH CAIRNS. "Since the Lodi
     business" agrees: she kept the Lodi Rooms until 2007.
7. `python unseal.py PS-2026-1182/referral.sealed` → the door words and
   `JUDITH CAIRNS`. The referral's reference, wrapped as `L3m0n{...}`, is
   the flag. The name is the lead.

`solve_reference.py` does exactly this. It works from the zip plus episode
3's flag and name. It runs the `unseal.py` shipped inside the zip and reads
the PDF with `pypdf`. It never imports `generate.py`, `package.py`,
`flag_hmac` or the source-tree tool, and contains none of the answers
(asserted). Its parts:

- **Letter model.** An interpolated order-3 Markov chain over letters,
  P(d|abc) backed off to P(d|bc), P(d|c) and P(d). It is built from
  generic English (`pydoc_data.topics`, Python's own documentation, which
  ships with every Python) plus the circular's plain pages.
- **Annealing.** Gibbs-sampling simulated annealing: each step re-draws one
  number's letter from all 26 at once, with a temperature schedule and
  random restarts until two agree. The score adds a KL-divergence pull
  towards English letter frequencies, smoothed. Without it, homophonic
  freedom lets the anneal collapse onto chains of frequent quadgrams
  ("SESSESS…"), which outscore real English. Real homophonic solvers
  carry an equivalent term.
- **Word numbers.** A unigram/bigram word model from the same English. The
  letters around each use are split into words, and the candidate with
  the best P(w | before)·P(after | w) wins. A word already spelled out in
  letters is excluded, because the encipherer had a number for it.
- **Name numbers.** The context rules above, against the calendar and
  roster parsed from the plain pages.

```
python solve_reference.py visualize_<id>.zip --seal 'L3m0n{<episode 3 flag>}' [--name 'MIRIAM TESSARO']
flag  L3m0n{...}
lead  JUDITH CAIRNS
```

## Decoys and traps

Each trap sits on a shortcut and gives a wrong answer that looks finished.
Every one is refused by the referral
(`tests/test_generate.py::test_every_wrong_reading_is_refused`).

| Shortcut | What it gives | Why it is wrong |
| --- | --- | --- |
| `pdftotext circular_71.pdf - \| grep L3m0n` | `L3m0n{s33_wh4t_y0u_w4nt_t0_s33}` in the line "for the one who reads what was not written for them." It is white 5-point text under the last row: invisible on the page, first in any text dump. | Leetspeak rather than 32 hex, per the series convention for decoys. It is not on the page a reader sees. It is the only flag-shaped string in the reply (asserted). It is also refused as a door word. |
| Stop at readable text | Door words, plus "you answer to [337]" | The referral needs a name, and the number is not one. |
| "Every member of the Valley Rooms answers to her" (the Founder's letter) | GRETA LINDQVIST | The inner pages: "[D] is not to know". D is the Director, who hosts the Midsummer Gathering. She is a real member and a dead end. |
| The one at [P] (the Ridge House) | PAULINE ORTEGA (the Autumn Intensive there), or CARL BENNETT ("looks after the Ridge House") | The note says the Quiet Room there, in September. Both are real members and dead ends. |
| "The Quiet Room" without the place | HELEN BRISCOE (the Wednesday Quiet Room, Sacramento, which also runs in September) | The note says the Quiet Room *at [P]*. |
| The head of the organisation | SIMON ALDRIDGE, the Founder | "The Founder will not come north". He is never one of the numbers. |
| "The archivist" | JONAH KELLER | He opened the room. She answers to someone else. |
| Names by statistics | Whatever is made of common words | See "Why the names cannot be solved statistically". |
| Surname or first name only, the words once, reversed, or said twice | — | The referral wants both words and the name as printed. |
| Someone else's door words | — | Door words are per participant. |

## Misdirection, and threads

### New in this episode

| Name / detail | Where | What it looks like | What it is |
| --- | --- | --- | --- |
| **Visualize, the Valley Rooms** | circular | A self-development organisation with public "rooms" and secret "inner rooms". | Light homage to the source's self-actualisation movement. None of its names or dialogue is used. |
| **JUDITH CAIRNS** | circular, referral | A Guide who kept the Lodi Rooms 1998–2007 and keeps the Ridge House Quiet Room each September. | **The lead for episode 5.** Tessaro's handler since "the Lodi business" (2006). She keeps "the list" for "him". |
| **"He"** | inner pages | "He is pleased with the year." "He asks that you keep the list … until he writes." | **Open.** Presumably the man who draws the faces. Never named. Not stated to be, or not to be, the Founder. |
| **"The list"** | inner pages | Cairns keeps it for him. No name is to be added until he writes. | **Open. A hook for episode 5 ("The List").** What it lists is not said. |
| **GRETA LINDQVIST** | circular | The Director, whom "every member answers to". | A dead end. She was "not to know". Whether she did is open. |
| **Pauline Ortega, Helen Briscoe, Carl Bennett, Simon Aldridge** | circular | Each matches part of the context. | Dead ends and colour. |
| **The Lodi Rooms, closed 2007** | circular, inner pages | "If any member asks about the Lodi Rooms, say only that they closed." | **Open.** Why they closed, a year after Evelyn's murder, is available to later episodes. |
| **The decoy line** | circular | "for the one who reads what was not written for them" | In the voice of the series' decoys (episodes 1–3). |
| **The address change, 11 Aug 2014** | mail listing | She moved her Visualize mail home nine days after the night. | Colour. It suggests she knew the work address had been careless. |

### From episodes 1–3

| Thread | Here |
| --- | --- |
| **Who Tessaro answered to** (ep3, open) | **Resolved: JUDITH CAIRNS**, since 2006 ("since the Lodi business"). |
| **Why August 2014** (ep3, open) | **Resolved, mostly.** REC-IMG-03 was to be taken out on 5 Aug 2014 and its files copied, and the Holloway page named her, so it had to "say nothing" first. The circular expected the old drive to be wiped. IT imaged and kept it. *Why the page named her* is episode 3's (Evelyn's note of 4 Oct 2006). |
| **Why Keller was in the Imaging Room** (ep3, open) | **Touched, not resolved.** "The archivist will come in first and leave his desk open for you. He does what he is asked and does not ask why." This explains the open `jkeller` session at 23:07 and 23:34. It does not say who asked him, whether he knew, or why he opened EX-14 at 22:51 (ep1). The referral says he has not been interviewed. |
| **Whose USB stick** (ep3, open) | **Touched.** "Use what you are given and take it away with you." "Take back what she was given" (Cairns, in September). So Visualize gave her the stick and Cairns was to take it back. Where it is now is open. Serial 3E1F0A7C is named in the referral, which is a hook for later forensics. |
| **The "attached sheet" / EX-15 / the ep1 damage** | Not used. Still open. |
| **The insider "on your side of the desk"** (ep2) | Confirmed as Tessaro. She "took the calls in the autumn of 2006", matching ep2's operator rota. |
| **Vivian Ashe / "V.A. … Friday"** (ep2, ep3) | **Touched, deliberately left open.** The circular's front page remembers "the readings Vivian Ashe gave there [the Lodi Rooms, kept by Cairns] on Friday nights". This fits Evelyn's note "V.A. says she can find out who the clerk calls. Friday.": Ashe was inside Visualize's Lodi Rooms. Her fate, and whether she found out, are open. |
| **Evelyn's October change of mind** (ep2) | Consistent. Nothing new. |
| **Voss, MAGPIE, Dray, the Starlite** | Not used. |

Fixed facts this episode adds, for later episodes to stay consistent with:
- Tessaro: Records clerk from 2001; tip-line rota Nov–Dec 2006; Imaging
  from 2009; resigned Fri 30 Jan 2015. Her Bureau mail was kept from 1 Jul
  2014. She received circular no. 71 on Mon 21 Jul 2014 06:15, and asked
  on Mon 11 Aug 2014 to be written to at home.
- Visualize: the Valley Rooms (Sacramento), the Ridge House (above
  Placerville), the House at Ojai (the Founder's), and the Lodi Rooms
  (1998–2007, kept by Cairns). The roster and the Summer–Winter 2014
  calendar are as printed in `generate.py` (`SEASON`, `WHO_KEEPS_WHAT`,
  `SECOND_ROOM`).
- Cairns was to see Tessaro alone at the Ridge House Quiet Room in
  September 2014 and take the stick back. Whether that happened is not
  stated.
- Professional Standards reply PS-2026-1182 (28 Sep 2026). Referral
  PS-2026-1190.

## Lead handed to episode 5

```
JUDITH CAIRNS
```

Exactly that string: uppercase, one ASCII space. It is `generate.LEAD`,
identical for every participant, and printed in the circular as "Judith
Cairns" (the Lodi Rooms news item, the calendar and the roster). To open
episode 5 the same way this episode opens, seal it with this episode's flag
plus `JUDITH CAIRNS`, using the same `unseal.py`:

```python
unseal.seal_contents(contents_zip,
                     seal=generate_flag(secret, pid, "mentalist_visualize"),  # this episode's flag
                     name="JUDITH CAIRNS",                                     # this episode's lead
                     salt=<16 bytes, per participant>,
                     meta={"record": ..., "asks": [..., ...], "unpack_to": ...})
```

The lead is readable in plain text here, among 40 printed names. Episode 5
stays closed without this episode's flag, which only the referral
releases. Episode 5 ("The List", memory forensics) can pick up "the list"
Cairns keeps "for him", the stick (serial 3E1F0A7C) she was to take back,
and the Lodi Rooms.

## Flag

Per participant: `shared/flag_hmac.generate_flag(secret, participant_id,
"mentalist_visualize")`. It appears only as the "Referral reference" inside
`referral.sealed`, as bare 32 hex. The brief says to wrap it as
`L3m0n{...}`. It is not anywhere in the reply's plaintext or the PDF,
compressed or not (asserted). The value does not describe the challenge.

## Anti-agent design

Calibrated for Medium. The main lever is the two stages, and there is no
context-exhaustion padding. The whole reply is about 11 KB. The PDF is
8 KB, and its text is about 8.7 KB, 4.9 KB of it numbers.

- **Readable text is not an answer.** The cryptanalysis gives the door
  words and a text in which the person she answers to is a number. An
  agent that stops there has half of what the referral needs.
- **The obvious name is planted.** The Founder's letter says every member
  answers to the Director. The inner pages say the Director is not to
  know. Two more real members each match half of the context (the place,
  or "the Quiet Room"). Only the conjunction of place, room and month
  names one person.
- **Names have no statistical solution.** An agent that tries to "fit" the
  name numbers with a language model gets a table that gives one meaning
  to several numbers (measured above).
- **The flag is sealed against the answer**, not written in the files.
  Grepping, or submitting every hex string, gets nothing. The flag-shaped
  string a text dump finds first is invisible on the page.
- **Per participant**: the number tables, the nomenclator's numbers, every
  homophone choice and the door words. A shared table or a shared pair of
  door words does not transfer.
- **Known limit**, as in episode 3: the referral is an oracle. With the
  door words (cryptanalysis done), trying all 40 printed names takes
  about a minute. That skips the reasoning but not the cryptanalysis.

## Tests

`python -m pytest TheMentalist/04_Visualize` runs 91 tests in about 3
minutes. Most of that is scrypt and the annealing.

- `tests/test_generate.py` covers:
  - the flag, determinism, and what is shared versus per participant
  - the unlock inputs against episode 3's `generate.py`: the lead, the
    challenge id, the finding id and the badge
  - the table's shape, the nomenclator's shape, that the numbers read back
    as the letter, that every number is used, and that nomenclator words
    are never spelled out
  - the rare letters present; homophones flattening the index of
    coincidence; the classic single-substitution attack failing, over four
    participants
  - the PDF: four pages, front and back, pypdf and `pdftotext`
    (default/`-layout`/`-raw`) reading the exact number sequence, no
    aligned padding, compressed streams, the decoy white and 5-point
  - 2014's weekdays in the calendar, and the calendar resolving each name
    one way
  - the story against episodes 2 and 3: the Holloway page naming Tessaro,
    the 5 Aug retirement and the imaged drive, the re-baselined record,
    Keller in before Tessaro, the stick's serial, Tessaro's 2006 calls,
    Vivian Ashe, the mail dates, and no name collisions
  - the decoy being the only flag-shaped string, the flag only in the
    referral, the door words only inside the numbers
  - both seals: their inputs, their costs (matched to episode 3), per
    participant salts, forgiving input, and every trap answer refused
- `tests/test_package.py` covers:
  - the zip contents, and the tool being byte-identical to episodes 2 and 3
  - the per-participant reply and the released file list
  - the ban lists over the brief, the letter, the mail listing, the whole
    circular with its metadata, and the referral's prompts
  - no names or flags outside the seal
  - flag-shaped strings: format examples outside, the decoy inside
  - `out_dir` hygiene
- `tests/test_solve_reference.py` covers:
  - end-to-end solves for two participants, and refusal of another
    participant's episode 3 flag
  - every letter, word and name read correctly
  - a 12-participant sweep, and ≥ 97 % of letters from generic English
    alone
  - the word numbers resolved by statistics
  - the name numbers too rare to count and unresolvable by fitting
  - the name numbers resolved by context, and the Founder's answer ruled
    out by the inner pages
  - the participant's own two-step path through the shipped `unseal.py`
    CLI
  - solver independence (no imports, no answers in its source), and the
    CLI
  - **both chain tests**:
    - `test_chain_from_episode_3`: episode 3's packager and solver feed
      episode 4.
    - `test_full_chain_from_episode_1`: episodes 1 → 2 → 3 → 4 for one
      participant. Each is opened only with the previous solver's output,
      and episodes 1's and 2's flags are shown not to open episode 4.

## Simplifications

- **No nulls, no doubling symbol.** Historical nomenclators often had
  both. Nulls would make the letter solve markedly harder than Medium.
- **Uniform homophone choice.** Real encipherers favoured some homophones.
  Uniform choice is the harder case for counting and the easier one for
  annealing.
- **Numbers, not drawn symbols.** Many nomenclators of the period were
  numeric. Numbers keep the ciphertext itself trivially extractable, and
  the brief asked that the file format not be the obstacle.
- **The reference solver's English** is Python's bundled documentation
  plus the circular's own plain pages, because that is what every Python
  has offline. A participant's tool with a standard English n-gram table
  does as well or better.

## Included Solver

- [solve_reference.py](solve_reference.py)
