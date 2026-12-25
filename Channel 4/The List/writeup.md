# The Mentalist, Episode 5: The List

> **Internal document — never shipped to participants.** This file records design rationale, the ground truth and the solution.
> What a participant receives is built by `package.py`. Do not paste any of the below into a challenge description or a board blurb.

**Category:** Forensics (memory)
**Difficulty:** Medium/Hard
**Series:** The Mentalist, episode 5 of 7. Opened with episode 4's flag and lead. Solving it yields the lead that keys episode 6.

## Description

Episode 4's referral named JUDITH CAIRNS, who keeps "the list" for "him".
The review asks the Bureau for anything it holds on her. There is one
thing. On Tue 22 Sep 2015 agents on an unrelated financial matter served a
warrant at the Ridge House and found Cairns at a laptop. She closed what
was on the screen before they reached her. The drive is encrypted and has
never been opened, but the examiner copied the laptop's memory first, and
the copy was never destroyed. What she closed was the list. It is still in
the memory copy, in the notebook application's heap, freed but not
cleared. Read it as she last kept it: the word it gives, and the name it
now gives the man Evelyn Marsh called LANTERN MOTH.

This is a **static, per-participant downloadable artifact**. There is no
live service. `package_for_participant(secret, participant_id, out_dir)`
(`package.py`) writes `the_list_<participant_id>.zip`, containing:

| File | Contents |
| --- | --- |
| `README.txt` | The brief: what was asked for, how the reply is released, and the two things to bring back. |
| `DFS-2026-0412.sealed` | The Digital Forensics Section's reply, sealed (below). About 200 KB. Per participant. |
| `unseal.py` | Records' release tool. **Episode 2's `unseal.py`, byte for byte**, as in episodes 3 and 4 (asserted against all three). |

Once opened (`python unseal.py`), it releases `DFS-2026-0412/`:

| File | Contents |
| --- | --- |
| `dfs_response.txt` | The Section's letter: the 2015 search, what she did, why the copy still exists, what is attached, and the terms of the certificate. Fixed. |
| `lab_note.txt` | The examiner's note: the laptop, the capture, how the copy was reduced, the LiME layout, what each Volatility table is, and the clock. Fixed. |
| `CAIRNS-LT_20150922.lime` | The reduced memory copy, LiME format. About 700 KB, about 170 pages. Per participant. |
| `pslist.csv` | Volatility 3 `windows.pslist`, 36 processes. |
| `vadinfo.csv` | `windows.vadinfo` for the 17 processes in session 1. About 300 rows. Per participant. |
| `memmap.csv` | `windows.memmap` for the same processes, joined, PID first. About 130 rows. Per participant. |
| `certificate.sealed` | The second seal. It opens on the answer and holds the flag (below). Per participant. |

Nothing a participant reads says what to look for or how. The brief, the
letter, the lab note and the certificate's prompts are held by
`tests/test_package.py` to a ban list: heap, freed, free list, alloc,
overwrite, carve, fragment, remnant, reassemble, rebuild, splice,
contiguous, adjacent, boundary, CRC, checksum, revision, stale, strings,
grep, unicode/UTF, deleted, slack, unallocated, page table, translate,
scatter, "in order", Quire, structure, recover, orphan and others. The
brief and the letter additionally may not say LiME, Volatility, pslist,
vadinfo, memmap, VAD, physical, virtual, page, process, UTC or WinPmem.
The lab note may describe its own file's layout (header, byte, hex).

## Opening the reply

The same pattern and the same tool as episodes 2–4. The reply is sealed
against **both** things episode 4 hands over:

- the name the referral gives, `JUDITH CAIRNS` (fixed), and
- the referral's reference, which is episode 4's flag,
  `generate_flag(secret, participant_id, "mentalist_visualize")` (per participant).

The prompts are "Reference of the referral that named her" and "Her name,
as the referral gives it" (episode 4's referral ends "Quote the reference
in anything that follows from this referral"). Parameters are episode
2–4's exactly: `scrypt(n=2^17, r=8, p=1, dklen=64)` over
`seal + "\n" + name`, a SHAKE-256 stream, an HMAC-SHA256 tag. Salt:
`HMAC-SHA256(secret, "<pid>:mentalist_the_list:salt")[:16]`. `JUDITH
CAIRNS` is printed three times in episode 4's circular, so the 128-bit
per-participant flag has to be part of the key.

### The second seal: the certificate

As in episodes 3 and 4, the flag is not in the reply's plaintext at all.
It is the reference of a DFS certificate, sealed with the same tool and
format against **the answer**:

- `seal` = the word the list gives, as last kept: two words, per
  participant, drawn from episode 4's own 256-word door list (never the
  same as that participant's episode 4 door words). Any case and
  spacing.
- `name` = `ELLIS WARREN`, the name the list, as last kept, gives LANTERN
  MOTH. Any case and spacing; the word break is kept.

Salt: `HMAC(secret, "<pid>:mentalist_the_list:certificate-salt")[:16]`.
Cost: **n=2^18** (256 MiB), episode 3's `FINDING_KDF_N` and episode 4's
`REFERRAL_KDF_N` exactly (asserted). The chain's own seal keeps 2^17. So
the two-layer scheme is unchanged: chain seal keyed on the previous flag
and lead at the standard cost, flag seal keyed on this episode's answer at
twice the cost. Measured on the dev machine: 0.5 s per chain attempt, 1.0
s per certificate attempt.

**What the oracle gives a guesser.** Every word and every name that a raw
read of the image produces is refused (asserted). Nothing of the list --
not the real name, not a fragment of it, not the new word, not the notes
that label them -- is in the image as text, in any encoding or case: every
copy of the list is a zlib stream (asserted with a GNU-`strings`
equivalent at minimum lengths 3-6, ASCII and UTF-16 both endiannesses;
swept over 200 participants). There is no prefix or fragment to guess
from: a guesser has nothing to try until the stream has been put back in
virtual order, and at that point the analysis is done. Every wrong reading
in the traps table is refused.

## What happened (ground truth)

All local times Pacific daylight time, UTC−7.

- **Sat 19 Sep 2015, 16:02.** The laptop (`CAIRNS-LT`, Windows 10 Pro
  build 10240, 8 GB, BitLocker) boots at the Ridge House, where Cairns is
  keeping the September Quiet Room (episode 4's calendar: 1–28 September).
- **Sat 19 Sep, 20:41–21:04.** A Quire session opens the list (revision
  N−1, saved in February 2015) and exits with it open. Nothing is freed,
  nothing is overwritten; its pages go back to the system.
- **His letter of 14 Sep 2015** gives a new word and the name for LANTERN
  MOTH, and says to add it.
- **Mon 21 Sep, 23:05–23:25** (per participant, to the second). Cairns
  makes the change and saves: revision N (per participant, 31–64).
- **Tue 22 Sep, 07:16.** Firefox opens the organisation's members' page
  ("The September Room, 2015").
- **07:20:31.** Quire starts again (PID 5712) and opens the list. It
  decrypts revision N into one heap block and revision N−1 into another,
  kept for "revert".
- **07:38.** Agents serve the warrant (Financial Crimes matter 15-2207, the
  Ridge House building fund).
- **07:41:12.** She closes the list. Both blocks are freed. Quire does not
  clear them (it wipes the copy it had inflated into its window, not the
  file buffer). The allocator writes its free-list links over the first
  16 bytes of each, which is where the document's magic was. Quire's
  start screen then allocates a string, which the allocator carves from
  the front of the older block: the older revision's header is gone; its
  stream, just behind the header, survives.
- **07:57–08:06.** The examiner runs WinPmem from his own drive (cmd.exe,
  conhost.exe, winpmem.exe appear in pslist) and captures memory.
- **March 2016.** The DA declines the matter. The laptop goes back to her.
  The capture's hold is never lifted, so it is kept, in the same way that
  episode 4's circular expected REC-IMG-03 to be wiped and IT kept an
  image instead.
- **Thu 1 Oct 2026.** The Section replies to the review.

### The list, as last kept

**Rules** (his, as she wrote them): kept for him by J.C., read here in
September; no name added or struck but on his letter; where no one is
written as bringing a name in, he brought it in himself; **he is on this
list, under his own name, as one of us**; **every name struck below the
line, he has stood in the room with afterwards, in daylight, and nobody
wondered at it**; the word changes only on his letter.

**Above the line** (13 people in county and state offices):

| No. | Name | Office | Since | Brought in by | Status / note |
| --- | --- | --- | --- | --- | --- |
| 1 | JUDITH CAIRNS | The Lodi Rooms, then the Ridge House | 1997 | — | KEEPER |
| 2 | NATHAN COLLIER | San Joaquin County Sheriff's Office, crime scene unit, French Camp | before Lodi | — | |
| 3 | DOUGLAS REEVE | San Joaquin County Coroner's Office, deputy coroner, French Camp | before Lodi | — | |
| 4 | PETER LANGLEY | CBI Forensic Imaging Unit, Sacramento | before Lodi | — | |
| 5 | VIVIAN ASHE | The Lodi Rooms, Friday readings | 1998 | — | STRUCK, DECEMBER 2006. "Asked who the clerk calls." |
| 6 | MIRIAM TESSARO | CBI Records, Sacramento | 2001 | J.C. | Took the calls 2006; the Holloway page 2014; left the Bureau Jan 2015; "to be kept quiet" |
| 7 | IRENE PASCOE | Central Valley Courier, classifieds and the personal column | 1999 | J.C. | Sends on anything in the personal column that quotes a reference |
| 8 | SHARON TILLEY | Lodi Police Department, dispatch | 2000 | No. 2 | Hears the calls first |
| 9 | GLEN FAIRBAIRN | Pacific Bell, subpoena compliance | 2002 | No. 4 | Says who is asking for whose calls |
| 10 | TERESA VALDEZ | DMV, Stockton | 2003 | J.C. | Plates and addresses |
| 11 | CAROL WYNN | DOJ latent print unit, Sacramento | 2003 | No. 3 | "The lifts from Alder Row went through her" |
| 12 | KENNETH MARLOWE | San Joaquin County Superior Court, clerk's office | 2004 | No. 6 | Sees the warrants before they are served |
| 13 | BRIAN KOVACS | El Dorado County Sheriff's Office, Placerville | 2011 | J.C. | Keeps the road to the Ridge House quiet |

**Below the line:** ROSA DELANEY (struck 11 Dec 2004), KAREN WHITFIELD
(20 Aug 2005), LYDIA MONTOYA (18 Mar 2006), EVELYN MARSH (4 Nov 2006) —
the victims in cases 04-1202, 05-0877, 06-0311, 06-1147 — and **ELLIS
WARREN**, known as LANTERN MOTH: "Evelyn's source. Lydia Montoya's friend.
Found through the personal column, August 2015." Added on his letter of 14
September 2015. OPEN.

**The word:** per participant, "On his letter of 14 September 2015."

In revision N−1 (February 2015) the moth's name is `NOT YET KNOWN` ("Called
himself this on the Bureau's tip line", on his word, November 2006) and
the word is **that participant's episode 4 door words** ("From the summer
circular, 2014"). Everything else is the same.

## The memory copy

### Format

- **`CAIRNS-LT_20150922.lime`**: real LiME: for each run of consecutive
  physical pages, a 32-byte header (`<IIQQ8s`: magic `0x4C694D45`,
  version 1, first address, last address inclusive, reserved), then the
  pages. It holds the private pages of the 17 session-1 processes that are
  not all zero, and the non-zero pages no running process owns (about 40:
  what exited processes left). Frames are drawn from the laptop's RAM map
  (1 MB–3 GB, 4 GB–9 GB) in small runs that never touch, so each run is
  its own range.
- **`pslist.csv`, `vadinfo.csv`, `memmap.csv`**: Volatility 3's column
  sets and CSV conventions (`TreeDepth`, hex addresses, `File output =
  Disabled`, `ImageFileName` cut to 14 characters as the kernel stores it,
  such as `ShellExperienc`, Firefox 40 as a 32-bit `Wow64` process with 32-bit
  addresses). `memmap` is one run per PID joined, PID prepended, as the
  lab note says. Its `Offset in File` matches the LiME layout (asserted).

### Quire's document

Quire's file is compressed, then encrypted. Opening it decrypts the file
into one heap block, in the layout it encrypts to disk: `QUIREDOC` magic,
format (4), header length, a 16-byte document id, revision, record count,
saved time (FILETIME), the title (`the list`, UTF-16LE), the records'
inflated length and the stream's length, then a CRC-32 of the header
**from offset 0x10** (80 bytes in all). Then the records as **one zlib
stream** (RFC 1950, level 9, about 2 KB). Inflated (about 5.4 KB): 25
records, each `length, type, number, field count, 0`, then fields (`tag,
byte length, UTF-16LE text with NUL`), then a CRC-32 of the record. Types:
1 rule, 2 member, 3 name, 4 word. Quire inflates the records into its
window and wipes that copy on close; it does not wipe the file buffer. So
the only text of Quire's in the image is the header's title and the start
screen; no record is text anywhere.

**Why compressed (hardening, after an audit).** In the first build the
records were plain UTF-16 and the page cut was inside the name (`ELLIS
WAR` | `REN`). `strings -el -n 3` on the image printed `ELLIS WARNER` (the
physical-order splice), and elsewhere `REN` on the line before `LANTERN
MOTH`, then the new word on the line before `On his letter of 14 September
2015.`: WAR + REN, and the word, with no memmap at all. One page boundary
cannot hide a 12-character UTF-16 string from `strings` (one side of the
cut is always 10 or more readable characters), and the same holds for the
word. Deflating the records removes the text entirely; the page cut now
falls in the stream, which is what makes the virtual-order rebuild
necessary.

### Where everything is

| What | Where | What a raw read shows | Why it fails |
| --- | --- | --- | --- |
| **The list, revision N** (genuine) | Quire's document heap (a 64 KB private `VadS`), freed at 07:41. Its first 16 bytes are free-list links into the same heap. | Nothing as text. In physical order its first two pages are one LiME run and the page after them is Explorer's. A page boundary cuts the stream late, at a point chosen so that what it inflates to before the cut ends **before the record naming LANTERN MOTH** (`body_cuts`). Read in file order the header checks (revision N) and the stream inflates through the struck names, then runs into Explorer's page and breaks: no name, no word. The page holding the rest starts mid-block and cannot be inflated on its own at any offset (asserted). | It is genuine. Rebuilt in virtual order from memmap, the stream inflates whole (Adler-32), all 25 records check, and the name reads `ELLIS WARREN`. |
| **Revision N−1**, kept for revert | Same heap, below the list. The start screen took the front of its block. | Its header is gone; its stream, right behind where the header was, inflates whole: 25 records that check, with the old word and `NOT YET KNOWN`. It is first in virtual order, so the first word record in Quire's heap is the old word (asserted). | No header: no revision, nothing ties the records to a document. The old word is episode 4's door words. |
| **The Sat 19 Sep session** | A page no running process owns (`old_session`). | The only document in the image that still has its `QUIREDOC` magic; whole inside one page, so it inflates straight from the file: revision N−1, the same document id, the old word, `NOT YET KNOWN`. Every stream that inflates straight from the file is revision N−1's (asserted). | No owner: belongs to no running process. Older revision. |
| **The members' page** | Firefox's heap (twice: the parsed page and the network buffer). | ASCII HTML: "The September Room, 2015", a list of six members, "The word at the door is BRIGHT MORNING", and the decoy flag in an HTML comment. | Another process, no document structure, a public word. |
| **The shortcut to the stick** | Explorer's second heap. | A real MS-SHLLINK blob to `E:\TOOLS`, removable volume, serial `0x3E1F0A7C`. | Not a trap: a story payoff (below). |

The Explorer page placed physically straight after the list's first part
is an ordinary page of Explorer's first heap.

### Grounding

- **Freed memory is not cleared.** Heap `free()` returns a block to the
  allocator without zeroing it (Windows' NT heap, glibc and the rest).
  Contents survive until reallocated. Encrypted-notebook applications that
  hold plaintext in the heap and do not wipe it on close are a real and
  common finding.
- **Freeing writes list links over the start of the block.** A freed
  block's first user bytes become the free list's forward/back pointers
  (NT heap `_HEAP_FREE_ENTRY.FreeList`, glibc `fd`/`bk`). Anything that
  relies on a magic at offset 0 misses a freed structure.
- **Reuse carves the front of a free block.** A smaller allocation from a
  larger free block takes its front and puts the remainder back with a
  fresh header and links.
- **Physical memory is not in virtual order.** Page tables map each 4 KB
  virtual page to any frame. A structure that spans pages is contiguous
  only in the process's view. Volatility's `memmap` is exactly that
  mapping, and its `strings` plugin exists to attribute physical hits to
  a process and address. Carving across a page boundary in a raw image
  splices whatever frame happens to follow.
- **Pages of exited processes** go back to the free list un-cleared until
  the zero-page thread gets to them (see Simplifications).
- **VADs** (`vadinfo`) give each process's regions: images (`Vad `,
  `PAGE_EXECUTE_WRITECOPY`, with the file), private heaps and stacks
  (`VadS`, `PAGE_READWRITE`, `PrivateMemory 1`), mapped NLS files.
- **Live capture before shutdown** is standard when the disk is encrypted:
  once off, BitLocker's key is gone. WinPmem was the usual free tool in
  2015.

## Solution

1. `python unseal.py` → reference `L3m0n{<episode 4 flag>}`, name `JUDITH
   CAIRNS`.
2. Read the lab note. Parse the LiME headers (or use memmap's `Offset in
   File`).
3. `strings` finds the decoy flag first (ASCII, Firefox) and the members'
   page. `strings -el` finds Quire's start screen and the title `the
   list`, and nothing of the list itself.
4. `QUIREDOC` occurs once, in a page nobody owns. After its header
   (title, two lengths, CRC) comes `78 DA`: a zlib stream. Inflated, it is
   length-prefixed records of UTF-16 fields, each with a trailing CRC-32.
   That copy is revision N−1 (old word, `NOT YET KNOWN`).
5. Attribute: memmap maps physical pages to PID and virtual address;
   vadinfo maps those to regions. The same header shape (title, lengths,
   CRC from 0x10) also occurs, newer (revision N), in `Quire.exe`'s
   private heap (PID 5712); read in file order its stream breaks after the
   struck names. The members' page is Firefox's.
6. Rebuild Quire's private `PAGE_READWRITE` regions in virtual order from
   memmap (zero-fill the pages the copy leaves out). Find documents by
   structure (the magic is gone from the freed ones) and inflate each
   stream.
7. In Quire's heap there is one whole document, revision N (header,
   stream and 25 records check), and below it the stream of an older
   revision with no header. In the pages nobody owns there is revision N−1 with its magic,
   which cannot be ordered and is older. Take revision N.
8. Its last record is the word. Its fifth name record, known as `LANTERN
   MOTH`, is `ELLIS WARREN`.
9. `python unseal.py DFS-2026-0412/certificate.sealed` → the word and
   `ELLIS WARREN`. The certificate's reference, wrapped as `L3m0n{...}`, is
   the flag. The name is the lead.

`solve_reference.py` does exactly this. It works from the zip plus episode
4's flag and name, runs the `unseal.py` shipped in the zip, and never
imports `generate.py`, `package.py`, `flag_hmac` or the source-tree tool.
It contains no answer, no PID and not the magic (asserted). It cross-checks
memmap against the LiME headers, rebuilds every session-1 process's
private writable regions, finds documents by header CRC (never by magic),
inflates each one's stream, scans unowned pages separately, keeps only whole documents in a live
process, takes the highest revision, reads the alias to look for from the
certificate's own prompt, and reads the three candidates by the list's
rules.

```
python solve_reference.py the_list_<id>.zip --seal 'L3m0n{<episode 4 flag>}' [--name 'JUDITH CAIRNS']
flag  L3m0n{...}
lead  ELLIS WARREN
```

## Decoys and traps

Every one is refused by the certificate
(`tests/test_generate.py::test_every_wrong_reading_is_refused`) and fails a
check the tests name.

| Shortcut | What it gives | Why it is wrong |
| --- | --- | --- |
| `strings \| grep L3m0n` | `L3m0n{cl0s3d_1s_n0t_g0n3}`, in an HTML comment "for whoever reads what was closed". | Leetspeak, per the series convention. In Firefox's heap, not the list. The only flag-shaped string in the reply (asserted). Refused as a word. |
| Take the members' page as "the list" | Word `BRIGHT MORNING`, six members. | Firefox's process; the public Welcome Evenings word. |
| `strings` / `strings -el`, any minimum length, then piece the name or the word together | Nothing: no copy of the list is text. | Every copy is deflated (`test_strings_alone_cannot_reassemble_the_name_or_the_word`). |
| Take the document that still has its magic (first thing a `QUIREDOC` search finds), or inflate every zlib stream in the file | Episode 4's door words, `NOT YET KNOWN`. | A page no process owns; revision N−1. Its word is the one Tessaro gave at the door in 2014, which a participant who solved episode 4 will recognise: tempting, and old. |
| Take the first word/name records in Quire's heap | The same old word, `NOT YET KNOWN`. | The previous revision, kept for revert: header gone, stream orphaned, below the list in the heap. |
| Take the newest header and read it straight from the image | The struck names, then a broken stream: no name, no word. | The page after the first part is Explorer's. In virtual order the stream inflates whole and reads `ELLIS WARREN`. |
| The alias, the keeper, a candidate, first or last name only, the words reversed or one word, someone else's word | — | Refused. |

## Misdirection, and threads

### New in this episode

| Name / detail | Where | What it is |
| --- | --- | --- |
| **The three sponsorless men** (Collier, Reeve, Langley) | the list | **The narrowing.** The rules say he is on the list under his own name and that sponsorless names were brought in by him; he is therefore one of the five sponsorless entries, and only three are neither the keeper nor struck. Each brought in one other member (Tilley, Wynn, Fairbairn), so sponsorship does not separate them. |
| **"Stood in the room ... afterwards, in daylight"** | the list's rules | **The identifying detail** for episode 6 (below). |
| **ELLIS WARREN** | the list | LANTERN MOTH's real name. **The lead for episode 6.** Marked OPEN on his letter of 14 Sep 2015. Whether he is alive is not said. |
| **The four struck names** | the list | Victims of 04-1202, 05-0877, 06-0311, 06-1147, named for the first time. LYDIA MONTOYA is the woman LANTERN MOTH knew (episode 2: "I knew one of the women from the earlier scenes"). |
| **IRENE PASCOE** (the Courier's personal column) | the list | How they found him: episode 2's TL-1131 told the Bureau to reach him with a notice in that column. |
| **CAROL WYNN** (DOJ latent prints) | the list | "The lifts from Alder Row went through her": episode 1's EX-07. A hook for print evidence in episode 6. |
| **Tilley, Fairbairn, Valdez, Marlowe, Kovacs** | the list | The network: dispatch, phone subpoenas, DMV, warrants, the road to the Ridge House. Colour and hooks. |
| **The 2015 search** (matter 15-2207, the building fund) | letter | The Ridge House renovation in episode 4's news item. RUTH FERRAND (Treasurer) is implied, not named. |

### From episodes 1–4

| Thread | Here |
| --- | --- |
| **Who "he" is** (ep4) | **Narrowed, not resolved**: NATHAN COLLIER, DOUGLAS REEVE or PETER LANGLEY. |
| **What "the list" is** (ep4) | **Resolved**: the inner rooms' people in public offices, and the names he has marked. "Add no name until he writes" meant no new mark until his letter; the letter added LANTERN MOTH. |
| **Vivian Ashe's fate** (ep2–4) | **Touched, deliberately not resolved.** Struck from the rooms in December 2006, the month of her last tip-line call, "asked who the clerk calls" (episode 3's "V.A. ... Friday"). She is above the line, not below: nothing says she died. |
| **Whose USB stick** (ep3, ep4) | **Resolved for 2015**: Explorer's shortcut to `E:\TOOLS` on volume 3E1F-0A7C. Cairns took it back, as the circular ordered, and it was in her laptop that week. Where it is now is open. |
| **"Imaged instead of wiped"** (ep3–4) | **Echoed**: the capture should have been destroyed in 2016 and was kept. |
| **Tessaro** (ep3–4) | Consistent: left the Bureau January 2015, "to be kept quiet". |
| **Jonah Keller** (ep1, ep3–4) | **Not on the list** (stated in the certificate): consistent with "does what he is asked and does not ask why". Why he opened EX-14 at 22:51 stays open. |
| **The Lodi Rooms closing** (ep4) | Not addressed. Open. |
| **Voss, the "attached sheet", EX-15** (ep1–2) | Not used. Voss is not on the list; the certificate does not say so. See "Unsure about". |
| **Episode 4's door words** | Reused as the list's pre-letter word, so the stale copies echo a participant's own episode 4 answer. |

Fixed facts this episode adds:
- Sep 2015: Cairns at the Ridge House for the September room; laptop
  `CAIRNS-LT`; Financial Crimes matter 15-2207 (the building fund); search
  Tue 22 Sep 07:38; list closed 07:41:12; capture 07:58:12–08:06:40 by
  DFS-11 (exhibit DF-15-2207-04); DA declined March 2016; DFS reply
  DFS-2026-0412 (1 Oct 2026), certificate DFS-2026-0419.
- His letter of 14 Sep 2015 changed the word and named LANTERN MOTH.
- The list's members, offices and names as in the tables above (the
  source of truth is `generate.py`: `RULES`, `MEMBERS`, `STRUCK`,
  `MOTH_NOW`).
- The earlier victims: ROSA DELANEY (11 Dec 2004), KAREN WHITFIELD (20 Aug
  2005), LYDIA MONTOYA (18 Mar 2006).

## Lead handed to episode 6

```
ELLIS WARREN
```

Exactly that string: uppercase, one ASCII space. It is `generate.LEAD`,
identical for every participant, and appears only in the list's current
revision, only readable after rebuilding Quire's heap in virtual order. To
open episode 6 the same way, seal it with this episode's flag plus `ELLIS
WARREN`, using the same `unseal.py`:

```python
unseal.seal_contents(contents_zip,
                     seal=generate_flag(secret, pid, "mentalist_the_list"),  # this episode's flag
                     name="ELLIS WARREN",                                     # this episode's lead
                     salt=<16 bytes, per participant>,
                     meta={"record": ..., "asks": [..., ...], "unpack_to": ...})
```

**The narrowing episode 6 inherits:**

- **Candidates:** NATHAN COLLIER (San Joaquin County Sheriff's Office,
  crime scene unit), DOUGLAS REEVE (San Joaquin County Coroner's Office,
  deputy coroner), PETER LANGLEY (CBI Forensic Imaging Unit, Sacramento).
- **Identifying detail:** "Every name struck below the line, he has stood
  in the room with afterwards, in daylight, and nobody wondered at it."
  He attended all four scenes (04-1202, 05-0877, 06-0311, 06-1147) in an
  official capacity. All three jobs could put a man in those rooms, so
  this does not resolve by itself; episode 6's own evidence (scene entry
  logs, coroner's reports, FIU photo logs, or ELLIS WARREN's own account)
  has to show which of them was in all four.

## Flag

Per participant: `shared/flag_hmac.generate_flag(secret, participant_id,
"mentalist_the_list")`. It appears only as the "Certificate reference"
inside `certificate.sealed`, as bare 32 hex. The brief says to wrap it as
`L3m0n{...}`. It is not in the reply's plaintext or the image, in ASCII
or UTF-16 (asserted).

## Anti-agent design

Calibrated for Medium/Hard. The lever is that every naive read of the
image produces a finished-looking answer, and each one is wrong for a
reason only structure or provenance shows.

- **`strings` gets the decoy and a public word, and nothing else.** No
  copy of the list is text, in any width; not a fragment of the name or
  the word is printable (the first build leaked both to `strings -el -n
  3`; see "Why compressed").
- **Carving gets the old list.** Every zlib stream that inflates straight
  from the file is revision N−1, and its word is one a solver of episode
  4 recognises.
- **Recency without provenance gets nothing.** The newest header is the
  real document, but read in file order its stream breaks before the
  name; the rest is on a page elsewhere that cannot be inflated alone.
- **Structure without recency picks the old one.** The first word in
  Quire's heap, and the only document with its magic, are both the
  previous revision.
- **The flag is sealed against the answer.** Grepping or trying every hex
  string gets nothing; every wrong reading is refused.
- **Per participant**: the new word, the old word (episode 4's), the
  revision, the save time, the document id, every heap address, the page
  frames and the noise. A shared answer transfers only the lead.

## Tests

`python -m pytest TheMentalist/05_The_List` runs 90 tests in about 3
minutes. Most of that is scrypt and the full chain.

- `tests/test_generate.py`: the flag, determinism, shared vs per
  participant; unlock inputs against episode 4; the old word being
  episode 4's door words; the document format (round trip, the stream,
  header CRC from 0x10, one flipped byte breaking a record, no text in
  the document image); the genuine list whole in virtual order with
  free-list links; the stream crossing the page boundary before the name,
  no permitted cut giving the name or word from the first part, and the
  second part not inflating alone at any offset; the real name absent
  from the image in every encoding; the physical-order read breaking
  before the name; Explorer's page after it; every look-alike (previous
  revision headerless and first in the heap, the older session whole but
  unowned and the only magic, Firefox's page and decoy); `strings`/
  `strings -el` behaviour, and the audit regression
  `test_strings_alone_cannot_reassemble_the_name_or_the_word` (a GNU
  `strings` equivalent at lengths 3-6, ASCII and UTF-16LE/BE, six
  participants); the shortcut; LiME well-formedness; memmap against the image
  and the VADs; Volatility's columns; the story against episodes 1–4; the
  rules leaving three men; name collisions; the flag only in the
  certificate; both seals, their costs, salts, forgiving input, and every
  wrong reading refused.
- `tests/test_package.py`: zip contents; the tool identical to episodes
  2–4; ban lists over the brief, letter, lab note and prompts; no names or
  flags outside the seal; flag-shaped strings; `out_dir` hygiene.
- `tests/test_solve_reference.py`: end-to-end solves for two participants;
  refusal of another participant's episode 4 flag; the document found
  where it should be and the only other one unowned and not whole; a
  12-participant sweep that also checks each shortcut's wrong answer; the
  raw-image read giving neither name nor word, the magic copy, the first word in the heap and the
  first flag-shaped string all refused by the certificate; the
  participant's two-step path through the shipped `unseal.py`; solver
  independence; the CLI; and **both chain tests**:
  `test_chain_from_episode_4`, and `test_full_chain_from_episode_1`
  (episodes 1 → 2 → 3 → 4 → 5, each opened only with the previous
  solver's output; episodes 1–3's flags shown not to open episode 5).

A one-off sweep of 200 participants (not in the suite) confirmed the
solver, the absence of the real name, the word and any 4-character piece
of either from every ASCII and UTF-16 string, the physical-order read
breaking before the name, and the second part of the stream not
inflating alone at any of its first 512 offsets, for every one of them
(after the strings hardening, Nov 2026).

## Simplifications

- **A reduced copy, not an 8 GB raw image.** Zero pages and
  executable/library pages are left out, as the lab note says. There are
  no kernel structures: Volatility's output is supplied, not derivable,
  in the way episode 3 supplied MFTECmd's.
- **Heap internals are only as real as the puzzle needs.** Block headers
  are 16 bytes of noise (a real NT heap encodes them with a per-heap key),
  free-list links are real pointers into the same heap, and reuse takes
  the front of a free block. Nothing requires decoding a heap header.
- **Page persistence.** Pages of the Sat 19 Sep session survive, un-zeroed,
  until Tuesday. Windows' zero-page thread would normally clear free pages
  well before that on a running machine; a laptop asleep in between
  (lid closed) makes it more plausible, and the studies of freed-memory
  persistence vary widely. Treated as given.
- **Explorer's page following the list's.** Two processes' pages sitting
  next to each other in physical memory is ordinary; that the stream is
  cut just before the name is arranged.
- **Quire wipes its window's copy but not its file buffer.** Arranged so
  that the only copy of the records is the compressed one. Wiping the
  displayed plaintext and forgetting the read buffer is a plausible real
  bug.
- **Quire** is fictional. Its format is invented, and designed to be
  inferable from the bytes.

## Unsure about (story commitments that compound)

- **Red John is one of three new men.** Collier, Reeve and Langley are
  introduced here. Langley (CBI FIU) invites the link to episode 1's
  "FIU camera 3" and the decoy taunt in EX-14's comment, which may be too
  strong a pointer; episode 6 should make sure all three stay live until
  its own evidence decides.
- **"He is on this list under his own name"** logically clears everyone
  not on it, including Harlan Voss. If episode 7 wants Voss as a late
  suspect, the rule has to be a lie he told his own keeper.
- **The list is partly a kill list.** The four struck victims are named
  and the moth is "OPEN". This makes Ellis Warren's fate the obvious
  stakes for episode 6.
- **Vivian Ashe** is struck from the rooms in December 2006; her death is
  implied, not stated.
- **Case-number dates.** The earlier victims' dates were chosen to fit the
  case numbers' order; nothing in episodes 1–4 fixed them.

Previous: [Visualize](../Visualize/writeup.md). Next: [Blood Type](../Blood%20Type/writeup.md).
