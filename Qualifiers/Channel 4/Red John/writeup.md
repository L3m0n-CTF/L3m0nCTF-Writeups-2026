# The Mentalist, Episode 7: Red John

> **Internal document — never shipped to participants.** This file records design rationale, the ground truth and the solution.
> What a participant receives is built by `package.py`. Do not paste any of the below into a challenge description or a board blurb.

**Category:** Forensics (FAT32 deleted-file recovery and carving) / Crypto (keyed-alphabet polyalphabetic cryptanalysis, secret sharing) — a synthesis of the whole series
**Difficulty:** Insane
**Series:** The Mentalist, episode 7 of 7, the finale. Opened with episode 6's flag and lead. Solving it needs **all six leads** the series handed on, and yields the last flag in the case.

## Description

Episode 6's case opening (MC-2026-0226) named DOUGLAS REEVE, the deputy
coroner whose blood was on Ellis Warren's side step. Major Crimes served two
warrants at 06:00 on Mon 12 Oct 2026. Reeve's house was empty and he was
gone. In Nathan Collier's gun safe was a small USB stick: volume serial
3E1F-0A7C, the volume BulkFileChanger ran from on 2 Aug 2014 (episode 3), the
one Judith Cairns was told to take back (episode 4), and the one her laptop
had open in September 2015 (episode 5). Peter Langley came in with counsel
and made a statement. The review gets the reply: the image of the stick,
the lab's note, the statement, and a sealed arrest record that opens on the
word Reeve will open his door to, and his name.

The stick was the network's courier from 2013 to 2016. "He" put his letters
on it, each recipient read hers and took it off, and nothing taking a file
off a FAT volume does clears it. There are six of his letters on it, each
locked on the name of what it is about. Those six names are the six leads
the review followed. Each letter carries one line of a message split six
ways. Laid together, the six lines say where he will be if they ever come
for him, and the word.

This is a **static, per-participant downloadable artifact**. There is no
live service. `package_for_participant(secret, participant_id, out_dir)`
(`package.py`) writes `red_john_<participant_id>.zip` (about 236 KB),
containing:

| File | Contents |
| --- | --- |
| `README.txt` | The brief: what happened, how the reply is released, and the one thing to bring back. |
| `MC-2026-0233.sealed` | Major Crimes' reply, sealed (below). Per participant. |
| `unseal.py` | Records' release tool. **Episode 2's `unseal.py`, byte for byte** (md5 `7e5a5d9d43ffc01e106af9d97c45d7c1`), as in episodes 3–6 (asserted against all five). **Not extended.** |

Once opened (`python unseal.py`), it releases `MC-2026-0233/`:

| File | Contents |
| --- | --- |
| `mc_response.txt` | Major Crimes' letter: the two warrants, Reeve gone, the stick in Collier's safe, Langley's statement, the terms of the arrest. Fixed. |
| `langley_statement.txt` | Peter Langley's statement: the 2006 comment in EX-14, how the letters came, **how they were written** (the in-fiction description of the cipher), and his suspicion of Collier. Fixed. |
| `lab_note.txt` | DFS's note on exhibit E-07: size, how it was copied, the SHA-256 of the copy, one FAT32 partition, the volume serial and that it matches finding IF-2026-0417 and certificate DFS-2026-0419, and that FAT keeps local times. Per participant (the hash). |
| `E07_usb_stick.dd` | The raw image of the stick: 64,000,000 bytes, MBR + one FAT32 partition. Per participant. |
| `arrest.sealed` | The flag seal. It opens on the answer (below). Per participant. |

Nothing a participant reads names or describes the technique.
`tests/test_package.py` enforces four ban lists over the brief, Major
Crimes' letter, the lab's note, Langley's statement and every sealed-file
prompt:

- **Crypto:** cipher, Vigenère, Quagmire, encrypt, decrypt, keyword, key, plaintext, shift, Caesar, coincidence, Kasiski, frequency, share, split, XOR, modulo, tableau, polyalphabetic, substitution, decode, encode, chi-squared, and others.
- **Forensic:** deleted, carve, recover, undelete, fragment, slack, unallocated, orphan, LFN, long name, cluster, directory entry, 0xE5, checksum, FSInfo, allocation, next free, hint, erased, wiped, removed, hidden.
- **Synthesis** (what the review must work out for itself): six, line, lead, Starlite, room 12, motel. (Langley's statement may say "line": he typed "a line" into EX-14's comment.)
- **For the brief and Major Crimes' letter**, written by people who never looked inside the stick: FAT, sector, partition, volume, serial, image, bytes, SHA.

Langley's statement is the in-fiction nudge for the cipher, in his own
words ("a square of letters … each row began one letter further along …
the order came from a name … the name of whatever the writing was about …
which row to use came from the word at the door"). It is deliberate: the
finale should be Insane, not unfair, and without it the keyed alphabet would
be a guess.

**The first five leads appear nowhere in plain text in anything a
participant receives** — not in any prose, not in the image in ASCII or
UTF-16, with or without the space (asserted). An agent that has not played
episodes 1–5 has no key for five of the six letters.

## Opening the reply

The same pattern and the same tool as episodes 2–6. The reply is sealed
against both things episode 6 hands over:

- the subject the case opening gives, `DOUGLAS REEVE` (fixed), and
- the case opening's reference, which is episode 6's flag,
  `generate_flag(secret, participant_id, "mentalist_blood_type")` (per participant).

The prompts are "Reference of the case Major Crimes opened in October 2026"
and "Name of its subject, as the case opening gives it" (episode 6's case
opening: "Quote the reference in anything that follows from this case").
Episode 6's README suggested "Reference of the case opened on Ellis
Warren's death"; that would print lead 5 in the clear, and this episode
keeps the first five leads out of everything a participant receives, so the
prompt names the case by when it was opened instead.
The parameters are episodes 2–6's exactly: `scrypt(n=2^17, r=8, p=1,
dklen=64)` over `seal + "\n" + name`, a SHAKE-256 stream, an HMAC-SHA256
tag. Salt `HMAC-SHA256(secret, "<pid>:mentalist_red_john:salt")[:16]`.
`DOUGLAS REEVE` is printed in episode 6's elimination index, so the 128-bit
per-participant flag has to be part of the key. `unseal.py` is unchanged:
nothing in this episode needed a new header field.

### The second seal: the arrest record

As in episodes 3–6, the flag is not in the reply's plaintext. It is the
"Arrest reference" in `arrest.sealed`, sealed with the same tool against
**the answer**:

- `seal` = the word he will open the door to: two words, per participant,
  drawn from episode 4's 256-word door list, never one of the participant's
  episode 4 or episode 5 words. Any case and spacing (`normalize_seal`
  drops all whitespace), so `CAMELLIA BLOSSOM`, `camelliablossom` and the
  run-together form the lines give all work.
- `name` = `DOUGLAS REEVE`. His name: the in-fiction final answer.

Salt `HMAC(secret, "<pid>:mentalist_red_john:arrest-salt")[:16]`. Cost
**n=2^18** (256 MiB, ~1 s), episode 3's `FINDING_KDF_N`, 4's
`REFERRAL_KDF_N`, 5's `CERTIFICATE_KDF_N` and 6's `CASE_KDF_N` exactly
(asserted). The two-layer scheme is unchanged: the chain seal is keyed on
the previous flag and lead at 2^17, the flag seal on this episode's own
answer at 2^18.

**What brute force costs.** The name is known, so the word carries the
gate. The 256-word list is server-side; even with it, the pairs left are
252 × 251 = 63,252 at ~1 s each, about 17.5 CPU-hours. Without it, a
dictionary of word pairs is ~10^8. With five of the six lines there is
**nothing** to narrow it: any five lines are independent of the message
(proof below). With all six it is immediate. Every wrong reading in the
traps table is refused (asserted).

## What happened (ground truth)

Local times are Pacific. A FAT volume records the local clock of whatever
machine wrote it; these are those clocks.

| When | Who | On the stick |
| --- | --- | --- |
| Mon 18 Nov 2013, 18:14 | him | Formats it (episode 3's Prefetch has the volume created 02:14:55 UTC on the 19th). `TOOLS\`, downloads `BulkFileChanger.zip`, unpacks `BulkFileChanger.exe` (modified 2013-07-29, kept from the zip), test-runs it (`BulkFileChanger.cfg`), deletes the zip. |
| Mon 21 Jul 2014, 21:40, 21:52 | him | **the card** and **the box**, for M.T. (Tessaro received circular 71 that morning, episode 4). |
| Sat 2 Aug 2014, ~23:2x | M.T. | BulkFileChanger runs from the stick (episode 3's Prefetch `LastRun`, per participant) and rewrites its settings on exit: the `.cfg`'s written time is episode 3's stomp time, and it remembers the time it was told to type, 14/03/2008 and the page's original seconds (per participant, asserted against episode 3). The rewrite frees the 2013 settings cluster, which is still there. |
| Sun 3 Aug 2014 | M.T. | Takes the card and the box off. |
| Sat 27 Sep 2014, at the Ridge House | him | **the clerk**, for J.C. She reads it and takes it off that night; he takes the stick home. |
| Mon 14 Sep 2015, 22:05 | him | **the keeper**, for J.C.: his letter of 14 September 2015 (episode 5). |
| Sun 20 Sep 2015, 22:13:58 | J.C.'s Windows 10 laptop | Mounts it: `System Volume Information\IndexerVolumeGuid`, `WPSettings.dat`. Episode 5's shortcut to `E:\TOOLS` is 22:14:03, five seconds later (asserted). |
| Mon 21 Sep 2015, 23:31 | J.C. | After saving the list (episode 5, 23:05–23:25), takes the keeper off. |
| Sat 20 Feb 2016, 20:31, 20:58 | him | **the garage**, for N.C., and the first sitting of **the step**. |
| Wed 24 Feb 2016, 21:10–21:30 | him | The kit: `pngbits.exe`, `taunt.txt` (**episode 6's eight-bit taunt, byte for byte**), `comment.txt` (**episode 6's PNG comment, byte for byte**). Then the rest of the step, appended. |
| Fri 4 Mar 2016, 14:41 | N.C. | After re-saving the north master at 14:22 (episode 6's manifest), takes everything off. Keeps the stick. |
| Sat 10 Oct 2026, 21:47 | Collier | Warned (the warrants sat in the Superior Court clerk's office from Friday: Kenneth Marlowe, "sees the warrants before they are served", episode 5), writes **the camera**, live, into `TOOLS\`. |
| Mon 12 Oct 2026, 06:00 | Major Crimes | Reeve gone; the stick in Collier's safe. |
| Sat 17 Oct 2026, 05:41 | Major Crimes | Room 12, the Starlite Motor Lodge. The review's agent gives the word. He opens the door. (In the arrest record only.) |

### The stick (`E07_usb_stick.dd`)

Real FAT32, built by `generate.Volume` and read independently by the
solver's own parser and by 7-Zip (`7z l` lists the MBR, "FAT32", the volume
ID 1042221692 = 0x3E1F0A7C and the live files; asserted when 7-Zip is
installed).

- **Device:** 125,000 sectors of 512 bytes (a 64 MB stick). MBR with one
  partition, type 0x0C, LBA 63 to the end (CHS-aligned, as old sticks came).
- **Volume:** `MSDOS5.0`, 512-byte sectors, 1 sector per cluster, 32
  reserved sectors, 2 FATs of 961 sectors, root at cluster 2, FSInfo at 1,
  backup boot at 6, 122,983 clusters (≥ 65,525, so FAT32 by the spec's
  count), volume ID 0x3E1F0A7C, no label. FSInfo's free count and next-free
  hint match the FAT (asserted). Both FATs identical.
- **Allocation:** clusters next-fit from the FSInfo hint, which FAT32 keeps
  on the volume, so a freed cluster is not reused until the hint wraps (it
  never does here). Directory slots first-fit, deleted slots included.
  Deleting a file marks its 8.3 entry and its long-name entries 0xE5, zeroes
  its FAT chain, and (as Windows does on FAT32) clears the start cluster's
  high word; every start cluster here is below 65,536, so nothing is lost.

`TOOLS\` as found (one 512-byte cluster, 16 slots, team-alpha / test secret):

| Slots | Entry | State |
| --- | --- | --- |
| 0–1 | `.` `..` | |
| 2–4 | `the camera.txt` (2 LFN + `THECAM~1.TXT`) | **live**, 2026-10-10. Written over the garage's deleted entry, which was written over the keeper's, which was written over the clerk's, which was written over the card's. |
| 5–7 | `BulkFileChanger.exe` | live |
| 8–10 | `BulkFileChanger.cfg` | live |
| 11–12 | `the step.txt` (LFN + `σHESTE~1TXT`) | deleted, entry intact; written over the box's |
| 13–15 | `pngbits.exe`, `taunt.txt`, `comment.txt` | deleted, 8.3 only, NT lower-case flags |

Data (clusters for team-alpha under the test secret; everything up to the
card is fixed, and from the box on the numbers shift by a cluster or two
per participant, because the letters' lengths do):

| Clusters | What | Entry left? |
| --- | --- | --- |
| 4–118 | `BulkFileChanger.zip` (still a valid zip) | no |
| 119–232 | `BulkFileChanger.exe` | live |
| 233 | the 2013 `.cfg` | no |
| 234–237 | **the card** | **no — carve** |
| 238–240 | **the box** | **no — carve** |
| 241 | the 2014 `.cfg` | live |
| 242–244 | **the clerk** | **no — carve** |
| 245–247 | **the keeper** | **no — carve** |
| 248–250 | `System Volume Information` and its two files | live |
| 251–253 | **the garage** | **no — carve** |
| 254–255 | **the step**, first sitting | yes (deleted) |
| 256–327, 328, 329 | `pngbits.exe`, `taunt.txt`, `comment.txt` | yes (deleted) |
| 330 | **the step**, second sitting | (same entry) |
| 331–332 | `the camera.txt` | live |

So **five of the six letters have no directory entry at all** and must be
carved from clusters no entry claims; the sixth, **the step**, has its
deleted entry but lies in two pieces with the kit between them. Its entry
says it was created on 20 Feb and written on 24 Feb, after the kit; read
straight on from its start for its size, it runs into `pngbits.exe`'s `MZ`
and does not decrypt (asserted). Every letter's data is intact where it was
written (asserted).

## His letters

Each file: a heading in clear (`FOR M.T.  --  THE CARD`), a blank line,
then the letter in five-letter groups, ten to a row, CRLF. No full name of
anyone is ever written on the stick (initials, or what a thing is; asserted
over every letter's plaintext). Numbers are spelled out.

| File | Locked on (lead) | For | Written | Word at the door | Says |
| --- | --- | --- | --- | --- | --- |
| the card | **LANTERN MOTH** (ep1) | M.T. | 21 Jul 2014 | ep4's door words | EX-14: have the archivist open it and leave his desk; "spoil the beginning of the photograph, and the beginning of the picture inside it" (episode 1's two damage sites, SOI/APP0 and SOF0). Enter the second moth call (TL-1164A) from the Starlite front desk under her own name. "You took the agent's sheet … out of the file." "You kept the twelfth away from the agent once already" (TL-1142). **"The Starlite is mine."** |
| the box | **CLARA HOLLOWAY** (ep2) | M.T. | 21 Jul 2014 | ep4's door words | The Holloway page names her (4 Oct 2006). Read-only off, Paint, cover below the date line, the program on this stick, times back to 14 March 2008 to the second, leave the day it was made alone, read-only back on, re-baseline the manifest. **"She took room twelve at the Starlite for one night that October, to meet me … she kept the matchbook."** |
| the clerk | **MIRIAM TESSARO** (ep3) | J.C. | 27 Sep 2014 | ep4's door words | She did it; "they kept a picture of the whole of" the machine; keep her quiet, she will leave the Bureau when he writes; do not strike her; add nothing until he writes. |
| the keeper | **JUDITH CAIRNS** (ep4) | J.C. | 14 Sep 2015 | ep4's door words | **His letter of 14 September 2015.** The moth has a name ("on the paper … not on the stick"); his Courier notice; "M.T. took his groups off the desk that November, and I read them the spring after. His reference was" **the participant's own episode 2 flag, spelled as he dictated it**; I.P. watched for it; put him below the line, open; **"the word at the door is" episode 5's word**. |
| the garage | **ELLIS WARREN** (ep5) | N.C. | 20 Feb 2016 | ep5's word | The north master: save it again from its picture, write a new report in P.L.'s name with his own profile, seal it on the county's figure with the heading copied, red, row by row, lowest bit; the taunt and the comment; "Leave the east master as it is." |
| the step | **DOUGLAS REEVE** (ep6) | N.C. | 20 + 24 Feb 2016 | ep5's word | **"This one is locked with my own name."** "You have always known which of the three of us I am. P.L. never did." **"The four drops on the step are mine."** The bulb, the hand, the swabs under the unit's number. Then: "There are six lines … Laid one on another … A on A is A and B on B is C, the six of them say where I will be if they ever come for me, and the word I will open the door to." |

And Collier's file:

| File | Locked on | For | Written | Word | Says |
| --- | --- | --- | --- | --- | --- |
| the camera (live) | PETER LANGLEY | "THE AGENT WHO FINALLY OPENS THIS" (+ the decoy flag, in clear) | 10 Oct 2026 | ep5's word | "Locked with my own name, Peter Langley … I was the camera in every room … Douglas Reeve and Nathan Collier did what my letters told them … The other lines are old and they are wrong. This is the line that matters … The word at the door is BRIGHT MORNING." |

### His table (the cipher)

A Vigenère tableau on a keyed alphabet, the ACA's **Quagmire III**: with
`K` the alphabet keyed on the name (the name's letters, first occurrence
only, then the rest of A–Z in order) and `w` the word at the door,

    c[i] = K[(K⁻¹[p[i]] + K⁻¹[w[i mod n]]) mod 26]

i.e. the row for indicator letter `w` is `K` rotated to begin at `w`
(indicator under K's first letter). This is exactly the square Langley
describes, asserted by building the square row by row in
`test_the_cipher_is_the_square_langley_describes`.

**Why the names are necessary.** The index of coincidence is invariant
under relabelling the alphabet, so the period falls out without the name
(columns ≈ 0.060–0.069 against ≈ 0.040 for the letter as a whole,
asserted). But each column is a shift *along K*, so chi-squared column
solving against English works only with the right `K`. With the right name,
column chi-squared plus a bigram tidy-up recovers every shift; with any
other name (the other five leads, Collier's, Dray, Magpie, Vivian Ashe, the
plain alphabet) no shift reads (asserted). Measured over 25 participants ×
7 files × 11 names: the right name's rough reading scores −2.70 to −3.27
(mean bigram log-probability), every wrong name −3.89 to −4.56, eighty-five
random letters −4.0 at best. Letters run 890–1,550 letters at periods 6–18,
so at least ~50 letters per column.

**The words.** The 2014 and 2015 letters are stepped by the participant's
own episode 4 door words and episode 5 word (asserted against those
generators). A participant who kept them can read with (name, word) at
once; anyone can recover them by column analysis, and they read out as two
English words. The keeper announces episode 5's word, which is the 2016
letters' word: a free cross-check.

### The six lines (the synthesis)

The message, letters only, padded with `X` to 85 (no door word has an X):

    IF THEY COME FOR ME I WILL BE IN ROOM TWELVE AT THE STARLITE.
    AT THE DOOR GIVE THE WORD <W1><W2>

is split into six lines by **additive secret sharing over Z/26**: lines
1–5 are uniformly random letters, line 6 is the message minus their sum.
Each letter carries one (`LINE BEGINS … LINE ENDS`, inside the
ciphertext). Laid together, `Σ lines mod 26` (A = 0; "A on A is A and B on
B is C") gives the message back.

**Any five lines are independent of the message.** Lines 1–5 are i.i.d.
uniform. Leave out line j ≤ 5: line 6 = M − line j − (the other four), and
line j is uniform and independent of the rest, so line 6 is uniform and
independent of the four kept — the five kept are jointly uniform whatever M
is. Leave out line 6: lines 1–5 are uniform by construction. So with five
of the six names, a participant has exactly zero information about the word
(asserted for every omitted line, over six participants: no word, no
STARLITE, no ROOMTWELVE, and the result scores as noise). Collier's line,
added as a seventh or swapped for any of the six, also gives noise
(asserted).

## How all six leads are used (mechanically)

1. **DOUGLAS REEVE** (episode 6) opens the reply, with episode 6's flag.
2. **Each of the six leads** is the keyword of one letter's alphabet:
   LANTERN MOTH → the card, CLARA HOLLOWAY → the box, MIRIAM TESSARO → the
   clerk, JUDITH CAIRNS → the keeper, ELLIS WARREN → the garage, DOUGLAS
   REEVE → the step. Without a letter's name, its line is unreadable.
3. **All six lines** are needed for the message: five reveal nothing.
4. The message gives **the word**; the step, which says it is locked with
   its writer's own name and opens only with DOUGLAS REEVE, gives **his
   name**. Word + name open the arrest record, which holds the flag.

`solve_reference.py` takes the six names as input (`--names`, episode 1 to
episode 6, the sixth also opening the reply) and holds none of them in its
source (asserted). `tests/test_solve_reference.py` proves:

- **any five of the six** names fail (one test per omitted name);
- **a wrong name** in place of a lead (CURTIS DRAY, MAGPIE, EVELYN MARSH,
  VIVIAN ASHE, NATHAN COLLIER) opens nothing;
- **PETER LANGLEY** (Collier's frame) opens Collier's file, whose line
  breaks the message, whether added or swapped in;
- the **full chain 1→7**, using only what each earlier solver recovered,
  needs every one of the six names those solvers produced (dropping each in
  turn fails).

The names are used as a set (the lines commute): any order works, each
name finds its own letter. The participant-facing mapping is in his words:
**the card** (episode 1's index card: LANTERN MOTH), **the box** (episode
2's "box held by": CLARA HOLLOWAY), **the clerk** (episode 3: MIRIAM
TESSARO), **the keeper** (episode 4: the one who keeps the list), **the
garage** (episode 6's scene; the moth's name from episode 5), **the step**
(episode 6's drops). Five of those headings are only inside carved
clusters.

## The Reeve question

Episode 6's build left a choice: confirm Reeve, or reveal him as an
operative and someone else as Red John — the second only if the series had
already earned it. I hunted the six episodes for anything recurring:

| Recurring thread | Episodes | Could it carry a different Red John? |
| --- | --- | --- |
| **The Starlite Motor Lodge, room 12** | ep1 (case file 11/06, 11/28; EX-09 matchbook "12"), ep2 (TL-1113 "a man came to the room"; TL-1164A forged *from its front desk*, putting the papers *in room twelve*; TL-1168 "the owner will not let him look through the register") | The strongest recurring element in the series, a location labelled a dead end four times. It never pointed at a *person*: the owner was never named. → **Paid off, not twisted**: the Starlite is Reeve's (family trust since 1971); the man in room 12 in October 2006 was him; his bolt-hole is room 12; the forger used his own motel as the impostor's bait. |
| **Jonah Keller** | ep1, 2, 3, 4, 5 | Always an instrument ("does what he is asked"). Episode 5 states he is not on the list, and the list's rule says *he* is on it under his own name. Making Keller Red John would make the rule a lie and the ep3 door log (Keller out at 22:58) meaningless. → **Resolved**: Tessaro asked him to open EX-14 and leave his session. |
| **Harlan Voss** | ep1, 2 | Not on the list. His odd behaviour (TL-1142 never received; TL-1176 "hold it for me personally") is explained by Tessaro intercepting the routing and removing his sheet. → **Cleared**, his sheet found in room 12. |
| **Raymond Pruitt** | ep2 (operator), ep3 (logged the box "Linked case: none entered"; one DENIED badge at the Imaging Room on 30 Jul 2014) | Not on the list; peripheral. → Left as colour. |
| **Vivian Ashe** | ep2, 3, 4, 5 | A victim ("struck, December 2006"), never a suspect. → **Resolved**: her 2006 "fall on her stairs" was ruled an accident by Deputy Coroner D. Reeve — the same move as Warren's. |
| **FIU camera 3 / the "camera" taunts** | ep1, ep6 | Already subverted in episode 6 as the frame on Langley. → Collier reuses it in 2026 ("the camera"). |
| **The taunting decoys** | every episode | One voice ("for the agent who finally opens this" …). → **His**: Langley typed ep1's on a letter's instruction; the ep6 taunt and comment are on the stick in *his* kit. Collier imitates it in 2026. |

Against a twist: episode 5's rules (he is on the list, under his own name,
sponsorless) leave Collier, Reeve and Langley; Langley's sealed 2015 report
and the forgery that frames him clear him; episode 6's drops are Reeve's
blood, dry before he officially arrived. Nothing recurring supports a
fourth man, and the only list-consistent alternative, Collier, is better
used as the surviving red herring. **Decision: confirm Douglas Reeve**, with
proof that goes beyond episode 6's single murder:

- **Cryptographic self-identification.** "This one is locked with my own
  name" — and it opens only with DOUGLAS REEVE. The writer's own name is a
  key to his own letter.
- **Authorship of the whole network.** The same writer, in the same table,
  ordered EX-14's damage (ep1), TL-1164A and the TL-1131 interception
  (ep2), the Holloway page (ep3), took the stick back (ep4), added the moth
  and changed the word (ep5 — the participant's own word), and the north
  master forgery (ep6 — the exact taunt and comment bytes).
- **The drops** ("The four drops on the step are mine"), matching episode
  6's DNA.
- **The 2006 murder.** "She took room twelve at the Starlite … to meet me";
  "The Starlite is mine."
- **The arrest**: room 12, the word, the framed EX-15 card, Evelyn's laptop
  and tapes, Voss's missing sheet, the brushes and the enamel, his square.

## Solution

1. `python unseal.py` → reference `L3m0n{<episode 6 flag>}`, name `DOUGLAS
   REEVE`. The reply is released.
2. Read everything. Langley says how the letters were written and that they
   went round on a stick. The lab note's serial is the stick from episodes
   3–5.
3. Check the image against the lab's SHA-256. Parse the MBR → FAT32 at
   LBA 63 → BPB, FSInfo, FAT.
4. Walk the directories, keeping deleted entries. `TOOLS\` holds two live
   programs, Collier's live `the camera.txt` (2026!), and four deleted
   entries: `the step.txt` (its long name back by the checksum once its
   first letter is restored from the long name), `pngbits.exe`,
   `taunt.txt`, `comment.txt`.
5. The step: its run from its start crosses `pngbits.exe`'s start; its
   entry says created before the kit, written after. Skip the three kit
   files' clusters and take the rest after them.
6. Carve the clusters nobody claims: from each that begins `FOR `, through
   the clusters after it, to the first NUL. Five letters: the card, the
   box (for M.T.), the clerk, the keeper (for J.C.), the garage (for N.C.).
   (Plus noise: the 2013 zip, the 2013 settings file.)
7. Each letter: groups → ciphertext. Column IC gives the period. Key the
   alphabet on the name its heading points at (or try all six), solve each
   column's shift against English, read. The keyed letters give each
   recipient's line; the indicators read as the door words.
8. Collier's file opens with none of the six names (with PETER LANGLEY and
   episode 5's word it opens, and is a frame: names in full, a public
   word, a line that fits nothing, written two days before the search).
9. Lay the six lines together mod 26: **IF THEY COME FOR ME I WILL BE IN
   ROOM TWELVE AT THE STARLITE. AT THE DOOR GIVE THE WORD W1W2**.
10. `python unseal.py MC-2026-0233/arrest.sealed` → `W1 W2`, `DOUGLAS
    REEVE`. The arrest reference, wrapped as `L3m0n{...}`, is the flag.

`solve_reference.py` does exactly this, from the zip, episode 6's flag and
the six names. It runs the `unseal.py` shipped in the zip; never imports
`generate.py`, `package.py`, `flag_hmac` or the source-tree tool; holds no
name, place, door word, serial or magic of the answer (asserted). Its own
FAT32 parser handles MBR, BPB, FAT chains, LFN reassembly with checksum
(restoring a deleted 8.3 name's first letter from the long name), deleted
entries, two-piece files (skipping clusters other entries claim) and
carving. Its English is Python's own `pydoc_data.topics` (bigrams) plus a
standard letter-frequency table. It tries every period close to the best
column IC, shortest first, because a door word with a letter repeated at a
divisor of its length lets that divisor score nearly as well (seen in 2 of
the first 120 participants before the fix). Over **300 participants**
(`measure-secret`, 0–299) it recovers every letter, the word and the name
for every one; 0.84 s mean, 1.45 s worst per participant.

```
python solve_reference.py red_john_<id>.zip --seal 'L3m0n{<episode 6 flag>}' \
    --names "LANTERN MOTH" "CLARA HOLLOWAY" "MIRIAM TESSARO" "JUDITH CAIRNS" "ELLIS WARREN" "DOUGLAS REEVE"
flag  L3m0n{...}
lead  DOUGLAS REEVE
```

## Decoys and traps

Each sits on a shortcut and gives a wrong answer that looks finished. Every
one is refused (`test_generate.py::test_every_wrong_reading_is_refused` and
the shortcut tests in `test_solve_reference.py`).

| Shortcut | What it gives | Why it is wrong |
| --- | --- | --- |
| `strings \| grep L3m0n` on the image | In order: `L3m0n{h3_f3ll_0ff_th3_l4dd3r}` and `L3m0n{wh4t_th3_c4m3r4_s4w}` (episode 6's, in the deleted kit), then **`L3m0n{th3_c4m3r4_n3v3r_bl1nk5}`** (new, in clear on Collier's live file) | Leetspeak, per the series' convention. All refused. The new one is the most visible file's second line. |
| "The stick was in Collier's safe, so Collier is him" | (word, NATHAN COLLIER) | Two letters are *for* N.C.; the step tells N.C. "you have always known which of the three of us I am" and "the four drops … are mine". Refused. **Collier stays plausible until the step — the hardest letter — is read.** |
| Read Collier's live file as genuine | PETER LANGLEY, BRIGHT MORNING | Written 10 Oct 2026, after the case opened; names in full (he never does); the public Welcome Evenings word (episode 5's members' page); its line fits nothing. Refused. |
| Read the step straight on from its entry | Ciphertext then `MZ…` | Two sittings; the kit lies between. Does not decrypt. |
| Read only what the directory shows | One deleted letter, the step | Five letters have no entry. They are in clusters nobody claims. |
| Standard Vigenère / column shifts on A–Z | Nothing reads | The alphabet is keyed on a name. |
| Try every name episode 5's list prints | Only PETER LANGLEY opens anything (Collier's file) | The first five leads are not on any page of this episode. |
| Five of six names / Collier's line in place of one | Noise | Additive sharing: five lines say nothing. |
| Subtract or XOR the lines | Noise | "A on A is A and B on B is C": addition mod 26. |
| Episode 4's door words or episode 5's word as the answer | Refused | They are what his letters are stepped by, not the last word. |
| The place instead of the word ("ROOM TWELVE", "STARLITE"), one word, reversed, the alias, the surname, "RED JOHN" | Refused | The prompt asks for the word and his name. |

## Misdirection, and threads

### New in this episode

| Name / detail | Where | What it is |
| --- | --- | --- |
| **The stick in Collier's safe** | Major Crimes' letter, lab note | Possession points at Collier. He kept it after the north master; he is the accessory, not him. |
| **"the camera"** (Collier, 10 Oct 2026) | live file | The last frame on Langley, in the series' taunting voice. Exposed by its date, its rule-breaking, its word, and the arithmetic of the lines. |
| **Langley's suspicion of Collier** | statement | "He always seemed to know things before they happened." A human herring; Langley never knew which of the other two. |
| **Acampo** | letter | Reeve's house. |
| **pngbits.exe** | stick | His tool for the north master, as BulkFileChanger was for the Holloway page: "use what you are given". |
| **The last word** | the six lines | Never given at any door. |

### From episodes 1–6

| Thread | Here |
| --- | --- |
| **Who "he" is** (ep4–6) | **DOUGLAS REEVE**, by his own lock, his own confession, and the arrest. |
| **EX-15, the card** (ep1, ep6) | Framed on the wall of room 12. |
| **EX-14's damage, J. Keller at 22:51** (ep1, 3, 4, 5) | The card letter: Keller opened it for Tessaro; she "spoiled the beginning" (ep1's two sites). |
| **The decoy comment in EX-14** (ep1) | Langley typed it on a letter's instruction (statement). |
| **The missing attached sheet** (ep1) | Tessaro took it out of the file (the card); found in room 12. |
| **Starlite / room 12 / the matchbook** (ep1, ep2) | His motel; where Evelyn met him; his bolt-hole; the last word's door. |
| **TL-1131 routed but never received; TL-1176** (ep2) | Tessaro kept the groups from Voss's desk. |
| **TL-1164A** (ep2, ep3) | Entered by Tessaro in Keller's session on his written instruction. |
| **The network read TL-1131** (ep6, open) | **Resolved**: "I read them the spring after" — and the keeper quotes the participant's own episode 2 reference. |
| **The Holloway page, BulkFileChanger, the stick** (ep3, ep4, ep5) | The box letter; the stick's settings file remembers episode 3's typed time and was rewritten at episode 3's stomp time. |
| **"Use what you are given … take back what she was given"** (ep4) | The stick, and the clerk letter ("she gave you this stick in the quiet room"). |
| **The list's word; his letter of 14 Sep 2015** (ep5) | The keeper is that letter; its word is the participant's episode 5 answer; the 2014 letters are stepped by the participant's episode 4 answer. |
| **The stick in Cairns's laptop, 20 Sep 2015** (ep5) | The Windows 10 mount's `System Volume Information` five seconds earlier. |
| **How Collier knew the sealed format** (ep6, open) | The garage letter: "seal it on your figure, with the heading copied exactly from his." |
| **The north master's taunt and comment** (ep6) | His, in the kit, ten days before the re-save. |
| **The east master survived** (ep6) | "Leave the east master as it is. I do not think he would have troubled to put the same thing in both." |
| **Vivian Ashe's fate** (ep2–5) | Reopened: an "accident" ruled by Reeve. |
| **Voss** (ep1, 2) | Cleared, told. |
| **The list's members** (ep5) | Referred. Marlowe's warning is why Reeve was gone. |

## Flag

Per participant: `shared/flag_hmac.generate_flag(secret, participant_id,
"mentalist_red_john")`. It appears only as the "Arrest reference" inside
`arrest.sealed`, as bare 32 hex; the brief says to wrap it as `L3m0n{...}`.
It is not in the reply's plaintext, the image, or any letter, in ASCII or
UTF-16 (asserted).

## Anti-agent design

Calibrated for Insane, a step above episode 6, and deliberately synthetic:

- **Five keys are not in the bundle.** The first five leads exist only in
  the participant's own notes from episodes 1–5. An agent that starts cold
  at episode 7 cannot key five of the six letters, and five lines give
  provably nothing.
- **Every naive look lands on a decoy or a frame**: `strings` gives three
  leetspeak flags; the one live letter is Collier's frame; the stick's
  possession points at Collier.
- **The directory lies by omission**: five letters have no entry; the one
  that does is in two pieces.
- **The cipher defeats the standard tool**: Vigenère column solving on
  A–Z fails; the period shows, but nothing reads without the name.
- **The arithmetic is unforgiving**: one wrong letter in any line, a wrong
  combination, or Collier's line, and the message is noise.
- **Per participant**: the lines, the last word, the 2014/2015 words (the
  participant's own episode 4 and 5 answers), episode 2's reference in the
  keeper, the settings file's times (episode 3's), every byte of the image
  and its hash, the salts. A shared answer transfers only the name.

## Tests

`python -m pytest TheMentalist/07_Red_John` runs **125 tests** (69 + 17 +
39) in about 3 minutes; most of that is scrypt and the full chain.

- **`tests/test_generate.py`** (69): flag and determinism; shared vs per
  participant; unlock inputs against episode 6; **the six leads against
  every earlier episode's `LEAD`**; the verdict against episode 5's
  candidates; the words against episodes 4 and 5; the keeper's word and
  episode 2 reference; the keyed alphabet; **the cipher built row by row as
  Langley describes**; round trips; no other name reads any letter; column
  IC; the plain alphabet failing; **six lines giving the message, any five
  giving nothing, Collier's line fitting nothing, only addition working**;
  letters never writing a name; the step's self-lock; Collier's file
  breaking the rules; the letters against episodes 1–6; the MBR, BPB,
  backup boot, FSInfo, both FATs; the serial against episodes 3–5; live
  chains; the `TOOLS\` folder as found; the step's long name via its
  checksum; five letters with no entry; nothing overwritten; the step in
  two pieces around the kit and unreadable straight on; the settings file
  against episode 3; the Windows 10 mount against episode 5's shortcut;
  the kit against episode 6; Collier's file; the orphan zip still a zip;
  **7-Zip reading the volume**; no lead 1–5 anywhere in any encoding; the
  flag nowhere; the decoys the only flag-shaped strings; the lab hash; both
  seals, their costs (matched to episodes 3–6), salts, forgiving input; the
  arrest record's threads; **every wrong reading refused**.
- **`tests/test_package.py`** (17): zip contents; the tool byte-identical
  to episodes 2–6 and its md5; the per-participant reply; the released
  files; the four ban lists over every piece of prose and every prompt; no
  lead 1–5 in anything a participant reads; flag-shaped strings outside and
  inside; the flag nowhere; `out_dir` hygiene.
- **`tests/test_solve_reference.py`** (39): end-to-end for two
  participants; another participant's episode 6 flag refused; the solver's
  exact path (five carved at their clusters, the step rebuilt around the
  kit, Collier's file set aside, every letter's word and plaintext, the
  message, the name); a 14-participant sweep; **any five of six names
  failing (6 tests)**; **wrong names failing (5)**; PETER LANGLEY opening
  only Collier's file and breaking the lines; order not mattering; the step
  read straight on failing; the first looks giving only decoys; Collier and
  Langley refused as the name; the participant's own path through the
  shipped `unseal.py` CLI; solver independence; the CLI; **the chain from
  episode 6**; and **the full chain 1→7** using only each earlier solver's
  recovered flag and name, with every earlier flag shown not to open the
  reply and every one of the six recovered names shown to be needed.

## Simplifications

- **A 64 MB stick formatted FAT32 with 512-byte clusters.** Windows'
  default for that size would be FAT16 (or larger clusters). FAT32 is what
  2013 sticks carried, and small clusters keep the image small; the
  geometry is spec-valid (≥ 65,525 clusters) and 7-Zip reads it.
- **Allocation is modelled**, not run on Windows: next-fit clusters from a
  persisted hint, first-fit directory slots. Both are documented driver
  behaviours; the exact Windows heuristics vary by version.
- **The programs are stand-ins**: `BulkFileChanger.exe` and `pngbits.exe`
  are an MZ/PE header, a product string and noise. Nothing needs them to
  run. The settings file's keys are invented, not BulkFileChanger's real
  format.
- **No slack beyond zeros**: file slack is zero, as modern Windows writes
  it.
- **Letters are long** (890–1,550 letters) so that a known-alphabet column
  solve is reliable for every participant; real letters might be shorter.
- **The plant's line** is random; Collier could not have made it fit
  without the other four people's lines.

## Unsure about

- **A Quagmire III hill-climber could, in principle, read a letter without
  its name.** With ~1,000 letters and periods 6–18, an expert with
  CrypTool 2 or CryptoCrack might recover a keyed alphabet unaided. If they
  do, the alphabet reads back as the name it was keyed on (e.g.
  `LANTERMOH…`), so the bypass rediscovers the lead. It costs far more than
  having played the series, and the five-of-six proof still holds for
  anyone who cannot read a letter. Documented rather than hidden.
- **Langley's statement is explicit about the table.** Removing it would
  make the episode harder but turn the keyed alphabet into a guess.
- **Reeve's ownership of the Starlite** is new in this episode. It
  contradicts nothing (the owner was never named) and is how the finale
  pays off the series' most repeated dead end, but it is an addition.
- **Collier writing a frame onto a stick full of recoverable letters**
  assumes a crime-scene criminalist who did not know deleted files survive
  on FAT. Plausible, not certain.
- **Vivian Ashe's death** is stated only in the sealed arrest record.

## Included Solver

- [solve_reference.py](solve_reference.py)
