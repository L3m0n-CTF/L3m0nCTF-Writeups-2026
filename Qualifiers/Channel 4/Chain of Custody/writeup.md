# The Mentalist, Episode 3: Chain of Custody

> **Internal document — never shipped to participants.** This file records design rationale, the ground truth and the solution.
> What a participant receives is built by `package.py`. Do not paste any of the below into a challenge description or a board blurb.

**Category:** Forensics (NTFS)
**Difficulty:** Medium
**Series:** The Mentalist, episode 3 of 7. Opened with episode 2's flag and lead. Solving it yields the lead that keys episode 4.

## Description

Episode 2's genuine message said Evelyn Marsh kept copies of her notes and
tapes in a rented box, "held by CLARA HOLLOWAY". The review asks CBI
Records for anything held under that name. Records finds a found-property
record, FP-08-0212: the box's contents, surrendered in 2008, scanned onto
the Imaging Section's workstation, and never linked to the case. Records'
item history says that no file in it has changed since the day it was
made. The review does not believe it. It gets the lab's exports from the
retained 2014 image of that workstation's drive, plus the annex door log
for the same week. From those it must work out which file was changed,
when its contents were really last changed, and who was in the room.

This is a **static, per-participant downloadable artifact**. There is no
live service. `package_for_participant(secret, participant_id, out_dir)`
(`package.py`) writes `chain_of_custody_<participant_id>.zip`, containing:

| File | Contents |
| --- | --- |
| `README.txt` | The brief: what was asked for, how Records releases it, and the two things to bring back. |
| `RR-2026-0931.sealed` | Records' reply, sealed (below). About 28 KB. Per participant. |
| `unseal.py` | Records' release tool. **Episode 2's `unseal.py`, byte for byte** (asserted against `../02_The_Tip_Line/unseal.py`). |

Once opened (`python unseal.py`), it releases `RR-2026-0931/`:

| File | Contents |
| --- | --- |
| `records_response.txt` | Records' covering letter: what FP-08-0212 is, where the files lived, what is attached, and the terms of the integrity finding. Fixed text. |
| `FP-08-0212_item_history.csv` | Records' own item history (the "evidence-log export"). It says nothing has changed. Holds the decoy flag. Fixed. |
| `lab_note.txt` | The Digital Forensics Section's note: source, volumes, the host's `TimeZoneInformation` values, what each export is and how it was filtered, and that the exports are UTC. Fixed. |
| `REC-IMG-03_D_MFT.csv` | D:'s `$MFT`, in the MFTECmd CSV layout, filtered to `.\FoundProperty`. About 303 rows (the records' files plus ScanDesk's OCR sidecars). Per participant. |
| `REC-IMG-03_D_UsnJrnl_J.csv` | D:'s `$UsnJrnl:$J`, in the MFTECmd CSV layout, filtered to `.\FoundProperty` from 28 Jul 2014 00:00 UTC. About 870 rows. Per participant. |
| `REC-IMG-03_C_Prefetch.csv` | `C:\Windows\Prefetch`, in the PECmd CSV layout. 29 rows. Per participant. |
| `annex_door_log.csv` | Facilities' door log, Mon 28 Jul – Mon 4 Aug 2014, **local time**. 342 events. Fixed. |
| `integrity_finding.sealed` | The second seal. It opens on the answer and holds the flag (below). Per participant. |

Nothing a participant reads says what to compare with what. The brief and
Records' letter do not even name the kinds of export. `tests/test_package.py`
enforces a ban list over every piece of prose (timestomp, mismatch,
discrepancy, tamper, SI<FN, $STANDARD_INFORMATION, $FILE_NAME, 0x10,
BasicInfo, time zone, DST, corroborate, compare, restore, and others). The
brief and Records' letter additionally may not say UTC, MFT, USN, journal,
Prefetch, NTFS or registry.

## Opening the reply

This is the same pattern and the same tool as episode 2. The reply is
sealed against **both** things episode 2 hands over:

- the name the box is held under, `CLARA HOLLOWAY` (fixed), and
- the callback reference in the source's message, which is episode 2's flag,
  `generate_flag(secret, participant_id, "mentalist_tip_line")` (per participant).

The prompts (from the sealed file's header) are "Reference the source left
for the Bureau to quote back to him" and "Name the box is held under".

The scheme is unchanged from episode 2, and the tool is the same file. The
seal is normalised by removing whitespace, removing an `L3m0n{...}`
wrapper and lowercasing. The name is uppercased with its whitespace
collapsed. The passphrase is `seal + "\n" + name`. The key is
`scrypt(passphrase, salt, n=2^17, r=8, p=1, dklen=64)`. The stream is
SHAKE-256 over `k[0:32]`, and the tag is HMAC-SHA256 over the header and
body, keyed by `k[32:64]`. The salt is
`HMAC-SHA256(secret, "<pid>:mentalist_chain_of_custody:salt")[:16]`. No
deviation from episode 2's parameters. `CLARA HOLLOWAY` alone is two
dictionary words, so the per-participant flag has to be part of the key.
A lead lifted from someone else's solve, or a wordlist, opens nothing.

### The second seal: the integrity finding

The flag is not in the reply's plaintext at all. It is the reference of an
integrity finding, sealed with the same tool and format against **the
answer**:

- `seal` = the local time, **to the second**, that the altered file's
  contents were really last changed, written `YYYY-MM-DD HH:MM:SS` (for
  example `2014-08-02 23:21:05`). `normalize_seal` removes spaces and
  lowercases, so surrounding or doubled spaces don't matter, but the
  format does. The prompt spells it out. The three journal records of
  the write fall in the same second, each in the first half of it, so
  truncating or rounding the 100 ns timestamp gives the same answer
  (asserted).
- `name` = the person the door log puts in the Imaging Room at that
  moment, as the door log prints it: `MIRIAM TESSARO`. Any case and
  spacing works.

The salt is `HMAC(secret, "<pid>:mentalist_chain_of_custody:finding-salt")[:16]`.
The prompts are "When the file's contents were really last changed (local
time, YYYY-MM-DD HH:MM:SS)" and "Name of the person who changed it, as the
door log gives it".

**One deliberate deviation.** The finding is sealed at scrypt **n=2^18**
(256 MiB, about 1 s per attempt) rather than episode 2's 2^17. Its key is
an answer drawn from a small space, not a 128-bit flag, so it gets the
extra stretch. The unseal tool reads the cost from the header, so nothing
else changes. The chain's own seal (the reply) keeps episode 2's
parameters exactly.

**Why a second seal.** The chain depends on each episode's flag being
something that can't be read off plaintext. Episode 1's flag is in pixels
and episode 2's is inside the cipher. If this episode's flag were a
visible 32-hex value in the exports (an object ID, a manifest hash, a
badge-event GUID), then anyone holding episode 3's reply could try every
such value against episode 4's box. At 0.5 s per scrypt attempt that is
minutes. Sealing the flag against the answer keeps it out of the plaintext.

**What that costs a guesser (measured, not estimated).** A blind search
pairs each of the nine cardholders with every distinct second that appears
anywhere in the three exports (about 1,100 of them), under each plausible
offset (0, −7 and −8 hours). That is about 30,000 attempts at roughly 1 s
and 256 MiB each, around 8 CPU-hours. It parallelises, RAM permitting, so
it is a real cost and not a wall. A minute-precision answer would have been
far cheaper, which is why it is seconds. The finding does act as an
oracle: a wrong reading is refused rather than silently accepted. Every
wrong reading in the traps table below is refused (asserted).

**The night-filter shortcut, and how it was closed.** An integrity audit
found that the background activity used to be weekday-only. Filtering every
export time to "Saturday night" left 7–8 seconds at the right offset (21–24
over all three readings), all on one file and all inside Tessaro's room
window; a throwaway script opened the finding in five attempts without any
of the real analysis. The night now carries ScanDesk's weekly OCR rebuild
and the pages Tessaro looked through first (see *Background activity*).
Measured over 40 participants, the same filter now leaves 321–339 seconds
at the right offset (958–1,009 over all three readings, so 8,600–9,100
second × cardholder pairs), 317–359 (second, person in the Imaging Room)
pairs, 79–101 seconds inside Tessaro's own window with at least ten on each
side of the answer, and 117–119 files with journal records that night
(113 of them written). `tests/test_background.py` holds all of this.

What noise cannot fix: someone who already reasons "Saturday night,
Tessaro" can skip the exports and try every second she was in the room
(23:12:09–23:33:14, 1,265 attempts, about 21 CPU-minutes). That bound comes
from the door log, which must name exactly one person, and from the
finding's scrypt cost, not from the exports. And the nine cardholders are
no real multiplier, since the door log puts at most one person in the
Imaging Room at any second; the room is the narrowing, not the name.

## What happened (ground truth)

All local times are Pacific daylight time, UTC−7.

**Fri 14 Mar 2008.** The box is imaged onto REC-IMG-03, `D:\FoundProperty\FP-08-0212\`.
It holds 49 files:

- notebook 1: `NB1\NB1_P01–P16.TIF`
- notebook 2: `NB2\NB2_P01–P14.TIF`
- six cassette sides: `TAPES\T1A–T3B.WAV`
- eight photocopies copied off the box's CD-R: `COPIES\CP01–08.TIF`, which
  keep the CD's 19 Oct 2006 modified times (the Cherokee Lane copy shop
  from episode 2's TL-1153)
- four photos: `PHOTOS\PH01–04.JPG`
- `FP-08-0212_inventory.pdf`

Everything is set read-only at 15:52. The machine runs XP, and D:'s USN
journal only exists from the Windows 7 install in June 2010, so these
files' `$SI` USN is 0.

**Sat 2 Aug 2014** (per participant: page N ∈ 3–13 and the exact seconds;
the door log is fixed):

| Local | UTC | What | Where it shows |
| --- | --- | --- | --- |
| 22:09–22:58 | 05:09–05:58 | JONAH KELLER in the annex. Imaging Room 22:14–22:55. (Episode 1: opens EX-14 at 22:51.) | door log |
| 23:02 | 06:02 | MIRIAM TESSARO badges in | door log |
| 23:07 | 06:07 | the `jkeller` account forges TL-1164A (episode 2) | ep2 register |
| 23:12 | 06:12 | Tessaro into the Imaging Room | door log |
| 23:12:50 – Paint | | She opens 4–6 other notebook pages through the shell, looking for the one that names her. Read only. | USN `ObjectIdChange` on each; MFT `ObjectIdFileDroid`. Nothing else on them changes. |
| 23:14:40–23:21:20 | | `NB2_P<N>.TIF` opened with the shell's "Edit" (MS Paint) | USN `ObjectIdChange`; MFT `ObjectIdFileDroid` (a v1 UUID minted at that instant, with the host MAC); PECmd `MSPAINT.EXE` LastRun, and its `FilesLoaded` includes the page |
| +3–4.5 min | | read-only cleared | USN `BasicInfoChange`, attributes `Archive` |
| +35–75 s | | **page painted over and saved in place**: the true last write | USN `DataTruncation` → `DataExtend\|DataTruncation` → `DataExtend\|DataTruncation\|Close`, all within one second |
| +2–3 min | | NirSoft BulkFileChanger launched from `\DEVICE\HARDDISKVOLUME4\TOOLS\` (a USB stick, serial 3E1F0A7C; not a volume on this drive) | PECmd: `BULKFILECHANGER.EXE`, RunCount 1, `.pf` created = modified, Volume1 = HarddiskVolume4 |
| +60–100 s | | Modified and Accessed typed back to the 2008 value, **whole seconds**. Created left alone. Read-only set again. | USN `BasicInfoChange`, attributes `ReadOnly\|Archive`; MFT `LastRecordChange0x10` = this instant (the tool cannot set it); `uSecZeros` True |
| 23:33 / 23:34 | 06:33 / 06:34 | Tessaro out of the Imaging Room. The `jkeller` account logs "Integrity check: PASSED ... Manifest re-baselined", ref = the decoy. | door log; item history |
| 23:38 | 06:38 | Tessaro out of the annex | door log |

Over participants, the answer runs from 23:18 to 23:26 and is, to the
second, all but unique per participant. Every one of her events, for every
participant, falls inside Tessaro's Imaging Room window. At UTC−8 it falls
inside Keller's, and at UTC read as local it falls in nobody's (asserted
over 81 participants).

**Mon 4 Aug 2014, 07:13–07:14** (per participant: page M ∈ 2–15). DEREK
SOLIS (IT, in the Imaging Room 06:58–07:40, alone) reboots, runs CHKDSK,
then clears read-only on `NB1_P<M>.TIF`, deletes it, and copies the backup
copy back with robocopy. Robocopy's default `/COPY:DAT` keeps the source's
created, modified and accessed times. The MFT record is reused one
sequence number on. Result: `$SI` times from 2008, `$FN` times from
Monday, and **`SI<FN` = True**. The journal shows `FileDelete` on seq s and
`FileCreate → DataExtend → …BasicInfoChange|Close` on seq s+1.
`ROBOCOPY.EXE`'s `FilesLoaded` includes the page. This is innocuous.

**Tue 5 Aug 2014.** REC-IMG-03 is retired and its drive imaged
(`REC-IMG-03_20140805.E01`). **24 Sep 2026.** The review runs the name
search.

### Background activity in the window

Real noise, so that no single event type points at the answer:

- New found property is scanned every weekday (FP-14-0388, -0391, -0402,
  -0405, -0409): `FileCreate` sequences, then read-only set (60+ files with
  a `BasicInfoChange`).
- Staff open files in Explorer, so there are several `ObjectIdChange`s.
- One bad scan is deleted and redone, reusing its MFT record: the same
  delete/recreate shape as the restore, without the carried-over times.
- **A legitimate edit to a 2008 file.** On Wed 30 Jul at 10:12, Baines
  clears read-only on `FP-08-0197\CONTENTS.TXT`, edits it in Notepad and
  sets read-only again. The journal shows a content change followed by a
  `BasicInfoChange` on a file created long before the window, which is the
  same shape as the tamper. But its `$SI` LastModified *is* the edit time.
- **ScanDesk's nightly OCR** (per participant: every time). A scheduled
  task, `SDOCR.EXE` at 22:30 every night since 24 Jun 2010, OCRs scanned
  pages (TIF) into sidecar text files under
  `.\FoundProperty\_SCANDESK\<record>\<page>.TXT`, outside the record
  folders. Weeknights: the pages created that day get new sidecars
  (`FileCreate` shape). Saturday nights: the whole library is rebuilt, every
  sidecar rewritten in place by two worker processes, a minute or two a
  page (`DataTruncation` → `DataExtend|DataTruncation` →
  `…|Close`, an old file written to). On Sat 2 Aug that runs from 22:30
  to around 23:55, straight through both Keller's and Tessaro's time in
  the room, about 330 distinct seconds and 113 written files. None of it
  is a second alteration: sidecars are not read-only (no
  `BasicInfoChange`), their `$SI` and `$FN` created times agree, `$SI`
  Modified is exactly the journal's last write, no sub-second is zero,
  and the task's Prefetch LastRun is Monday 22:30, nowhere near the
  write and reset. Its last run, on Monday, only does FP-14-0409's new
  pages. It keys on creation times, so it never notices the altered page
  (whose times say 2008) or the restored one (robocopy kept 2008's).
  This is what closes the night-filter shortcut (above). It also suggests
  why Tessaro chose a Saturday: the workstation is never busier at night.

## Grounding: why these artifacts say what they say

These are documented, real behaviours:

- **`$STANDARD_INFORMATION` vs `$FILE_NAME`.** User-mode APIs such as
  `SetFileTime` / `NtSetInformationFile(FileBasicInformation)`, which
  BulkFileChanger, PowerShell and most timestamp tools use, change the
  `$SI` times. `$FN` times are maintained by the NTFS driver: set at
  creation, and on rename/move. A SetFileTime-based tool also cannot
  choose the `$SI` "record changed" (E) time, because changing the times
  is itself a metadata change.
- **MFTECmd's flags** (checked against its documentation):
  - `SI<FN`: `$SI` created or modified earlier than the `$FN` value.
  - `uSecZeros`: a `$SI` created, modified or access time with zero
    sub-seconds.
  - `Copied`: `$SI` modified earlier than `$SI` created.

  Column orders for `$MFT` and `$J` follow MFTECmd's output classes.
  Reasons and attributes print as .NET flags names in ascending value order
  joined with `|`, for example `DataExtend|DataTruncation|Close`.
  Timestamps are `yyyy-MM-dd HH:mm:ss.fffffff`, UTC.
- **`SI<FN` is not proof of timestomping.** Copies and restores that keep
  source times trip it, and so does anything copied with preserved
  modified times (the CD copies). That is the point of the trap.
  Conversely, a careful stomp that leaves Created alone and types
  Modified back to a later-than-created whole second does *not* trip it.
- **USN journal.** Each record carries the cumulative reasons since the
  file was opened. A write that truncates and rewrites in place gives
  `DataTruncation`, `DataExtend`, then `…|Close`. A timestamp or
  attribute change gives `BasicInfoChange`. A file's `$SI` stores the USN
  of its last record. The record timestamps are the system clock at the
  moment of the change, independent of the file's own claimed times.
- **Prefetch on Windows 7** (format 23): one last-run time plus a run
  count, and no `PreviousRun0–6`. PECmd writes these as `Version` =
  `VistaOr7`. The `.pf` is written about ten seconds after launch, so a
  first-ever run has `.pf` created = modified. `FilesLoaded` covers the
  first ~10 s of the process, which is why a document opened on launch
  appears in it. The hash in the file name is the Vista/7 path hash. Our
  implementation reproduces the real Windows 7 names `CMD.EXE-4A81B364`
  and `EXPLORER.EXE-A80E4F97` (asserted). Volume paths are
  `\DEVICE\HARDDISKVOLUMEn`.
- **Object IDs** from Distributed Link Tracking are version-1 UUIDs. The
  60-bit timestamp and the host MAC can be decoded, which gives an
  independent "opened at" time.
- **Host time.** Zimmerman's tools write UTC. The Windows key name is
  "Pacific Standard Time" all year round; `ActiveTimeBias` 420 and the
  DaylightStart/StandardStart rule give UTC−7 in August.

## Solution

1. `python unseal.py` → reference `L3m0n{<episode 2 flag>}`, name
   `CLARA HOLLOWAY`. The reply is released.
2. Read the letter. The item history claims nothing changed, but the 2008
   and 2014 manifest hashes differ, and the 2014 "check" was entered by
   `jkeller` at 23:34 on the night of episodes 1 and 2.
3. Pair every `$MFT` row with its journal records by **entry and sequence
   number**.
   - `NB1_P<M>` (the first `SI<FN` hit) was created in the window. Its
     `$FN` time is its journal `FileCreate`, and its old `$SI` times came
     with the copy (ROBOCOPY loaded it). Set it aside.
   - The CD copies are `Copied` = True and untouched since 2008.
   - `CONTENTS.TXT`'s `$SI` modified time equals its journaled write.
     Set it aside.
   - `NB2_P<N>` was **not** created in the window, **was** written in it,
     and its `$SI` LastModified still claims 2008. Its record-changed time
     is a `BasicInfoChange` that came after the write. `uSecZeros` is True,
     and it is larger than its sibling pages (re-saved by Paint).
4. Corroborate with Prefetch: `BULKFILECHANGER.EXE` (RunCount 1, from a
   volume that isn't on this drive) started between the write and the
   `BasicInfoChange`. `MSPAINT.EXE` loaded the page, with LastRun matching
   the `ObjectIdChange`.
5. The true last write is the journal's `DataExtend|DataTruncation|Close`
   for that page, in UTC. Convert with the lab note's rule, which in
   August is UTC−7.
6. In the door log, the Imaging Room at that local time holds only
   **MIRIAM TESSARO**. Keller had left the annex at 22:58, yet the
   `jkeller` account was used at 23:07 (episode 2) and 23:34 (the item
   history).
7. `python unseal.py RR-2026-0931/integrity_finding.sealed` → the local
   time to the second (the journal's write record, converted) and
   `MIRIAM TESSARO`. The finding's reference, wrapped as `L3m0n{...}`, is
   the flag. The name is the lead.

`solve_reference.py` does exactly this. It works from the zip plus episode
2's flag and name, and runs the `unseal.py` shipped inside the zip. It
never imports `generate.py`, `package.py`, `flag_hmac` or the source-tree
tool. It parses the time-zone rule out of the lab note rather than
hard-coding an offset, and it refuses to answer unless exactly one file
contradicts the journal, Prefetch corroborates it, and exactly one person
was in the room.

```
python solve_reference.py chain_of_custody_<id>.zip --seal 'L3m0n{<episode 2 flag>}' [--name 'CLARA HOLLOWAY']
flag  L3m0n{...}
lead  MIRIAM TESSARO
```

## Decoys and traps

Each trap sits on a shortcut and gives a wrong answer that looks finished.
Every one is refused by the finding (asserted in `test_generate.py::test_every_wrong_reading_is_refused`).

| Shortcut | What it gives | Why it is wrong |
| --- | --- | --- |
| `grep -r L3m0n` on the reply | `L3m0n{n0th1ng_h3r3_h4s_ch4ng3d}`, the "check ref" of the 23:34 integrity check | Leetspeak rather than 32 hex. It was entered by the `jkeller` account after the change. It is the only flag-shaped string in the reply (asserted). |
| Filter `SI<FN` = True and take the first hit | `NB1_P<M>` → `$FN` created Mon 07:14 → **DEREK SOLIS** | It is a robocopy restore. The journal shows it being created, and ROBOCOPY loaded it. The other hits are the CD copies (`Copied`). |
| Read "Pacific Standard Time" / `Bias 480` literally (UTC−8) | 22:1x–22:2x → **JONAH KELLER**, the obvious suspect since episode 1 | August is daylight time: `ActiveTimeBias` 420 and the DaylightStart rule give UTC−7. |
| Treat the UTC times as local | Sunday 06:1x → nobody in the Imaging Room. Only GARY HALVORSEN, on patrol, is in the annex. | The lab note says the exports are UTC. |
| "Write then `BasicInfoChange` on an old file" from the journal alone | Two files: the page, and `FP-08-0197\CONTENTS.TXT` (Wed 10:12, when three imaging staff were in the room) | `CONTENTS.TXT`'s `$SI` modified time equals its write. Only the page's record contradicts the journal. |
| Use the record-changed time (`LastRecordChange0x10`) or the last `BasicInfoChange` | The time of the reset | That is when the times were put back, not when the contents changed. The brief asks for the contents. |
| Use the first `BasicInfoChange`, or MSPAINT's LastRun, or the `ObjectIdChange` | Read-only cleared / Paint started | Neither is the write. |
| Use the claimed `$SI` modified time | 14 Mar 2008 | That is the lie. |
| Give the time to the minute | `2014-08-02 23:2x` | The prompt asks for seconds. |
| Right time, the obvious suspect | (time, JONAH KELLER) | The door log places Keller outside by 22:58. |
| Filter every export time to Saturday night and try each second with whoever is in the room | About 330 seconds at the right offset, nearly 1,000 over all three readings, 80–100 inside Tessaro's window alone | Not wrong, just no longer a shortcut: ScanDesk's weekly OCR rebuild fills the night, so it costs a few hundred slow attempts, not five. |
| "The only file the journal saw that night" | Over a hundred: ScanDesk's sidecars, and the pages Tessaro opened first | Only the page's record contradicts the journal. |

## Misdirection, and threads

### New in this episode

| Name / detail | Where | What it looks like | What it is |
| --- | --- | --- | --- |
| **The restored page** (`NB1_P<M>`) | MFT, USN, Prefetch, door log | The textbook timestomp tell, `SI<FN`, on a page of Evelyn's notebook, done by IT on the Monday. | Innocuous robocopy restore. DEREK SOLIS is a false suspect. |
| **The CD copies** | MFT | Eight more `SI<FN` hits, with `uSecZeros` True. | Copies whose modified times come from the CD burned on 19 Oct 2006, which corroborates episode 2's TL-1153 (the Cherokee Lane copy shop). |
| **The legitimate edit** (`FP-08-0197\CONTENTS.TXT`) | USN, MFT, Prefetch | Same journal shape as the tamper. | An honest edit. |
| **ScanDesk's OCR sidecars** (`_SCANDESK\...`) | USN, MFT, Prefetch (`SDOCR.EXE`) | Old files written on the night of the change, all through Tessaro's time in the room. | A scheduled task's weekly rebuild. Honest times throughout. |
| **The other pages Tessaro opened** | USN, MFT | `ObjectIdChange` on notebook pages minutes before Paint. | She was looking for the page. Read only. |
| **"Pacific Standard Time"** | lab note | Invites UTC−8, which frames Keller. | The DST trap. |
| **The re-baselined manifest** | item history | "Integrity check: PASSED", jkeller, 23:34. | The cover-up. The 2008 and 2014 manifest hashes differ, and the 2019 migration checked against the 2014 baseline. |
| **The USB stick** (HarddiskVolume4, serial 3E1F0A7C, created 19 Nov 2013) | Prefetch | BulkFileChanger ran from it. | **Unresolved.** Whose stick, and where it is now, are available to later episodes. |
| **Why Keller was in the Imaging Room 22:14–22:55** | door log | Keller was there just before Tessaro. EX-14 was opened at 22:51 (episode 1). | **Unresolved.** Was Keller asked to come in and leave a session open? Complicit, or used? |
| **Why August 2014** | — | Episodes 1–3 all converge on one night, days before the workstation was retired and imaged. | **Unresolved.** Something prompted it. |
| **Evelyn's notebook page** (finding only) | finding | "Same clerk as in August. TESSARO on her badge ... asked whether I was still talking to 'my friend from the Valley'." | Evelyn suspected a Records clerk in October 2006. This is the "side of the desk" insider in episode 2's message, and the reason she changed her mind about going to the Bureau. |
| **"V.A."** (finding only) | finding | "V.A. says she can find out who the clerk calls. Friday." | **Episode 2's Vivian Ashe, touched and left open.** It reads as though the "psychic" knew Evelyn, which would explain how she knew "something with wings that comes to the light" before LANTERN MOTH's first call. Three of her four tip-line calls were taken by M. TESSARO. |
| Side characters | door log | ANITA ROUSE (Imaging), TOMAS VIDAL (Archive), GARY HALVORSEN (security), CONTRACTOR 14 (cleaning), DEREK SOLIS (IT). The episode 2 operators return as Records staff: LORNA BAINES, RAYMOND PRUITT, and MIRIAM TESSARO (now Imaging). | Colour and false suspects. |
| Harvest Mail & Parcel, box 118, S. Cherokee Lane, Lodi | Records' letter | Where the box was. | Colour. Available to later episodes. |

### From episodes 1 and 2

| Thread | Here |
| --- | --- |
| **J. Keller / `jkeller`** | **Subverted, fairly.** Keller's badge is out of the annex at 22:58. The `jkeller` account keeps working at 23:07 (TL-1164A) and 23:34 (the fake integrity check) while Tessaro is inside. Keller did open EX-14 at 22:51, so why Keller was there is left open. |
| **The insider "on your side of the desk"** (ep2) | **Named: MIRIAM TESSARO.** She was the tip-line operator M. TESSARO in 2006, and a Records clerk before that. In ep2 she took Voss's "never received the transcripts" query (TL-1142) and his "hold it for me personally" request (TL-1176), and the forged TL-1164A is logged to her. Who she answered to is open. |
| **The routed transcript that never arrived** (ep2 TL-1142) | Consistent with Tessaro handling the routing. Not stated outright. |
| **Evelyn's October change of mind** (ep2) | Explained by the restored page: she suspected the Records clerk. |
| **Vivian Ashe / "something with wings"** (ep2) | Touched through "V.A." in the restored page. Still open. |
| **Copy shop on Cherokee Lane** (ep2 TL-1153) | Corroborated: the CD's burn date is 19 Oct 2006. |
| **Store B2 flood, 2011; ARCHIVE/NG, 11 Mar 2019 03:00** (ep1) | Reused in the item history. |
| **Prior case 05-0877** (ep1) | Evelyn was requesting its file at the Records counter. |
| MAGPIE, Curtis Dray, Starlite Motor Lodge | Not used. They were already closed out in episode 2. |
| **The missing "attached sheet" / EX-15** (ep1) | Not used. Still open. |

Fixed facts this episode adds, for later episodes to stay consistent with:
- FP-08-0212: box 118 at Harvest Mail & Parcel, rented June 2006 under
  CLARA HOLLOWAY and paid to 30 Nov 2006. Surrendered 11 Mar 2008 (logged
  by `rpruitt`) and imaged 14 Mar 2008, 49 files. Physical items lost in
  the B2 flood.
- REC-IMG-03 (Win7; D: = the imaging library, serial A2E7-C014) was
  retired and imaged on 5 Aug 2014.
- Badges: 1187 MIRIAM TESSARO (Records/Imaging), 2219 JONAH KELLER
  (Records/Archive), 1203 LORNA BAINES, 1159 RAYMOND PRUITT, 2651 ANITA
  ROUSE, 2740 TOMAS VIDAL, 3304 DEREK SOLIS (IT), 0578 GARY HALVORSEN.
- Sat 2 Aug 2014: Keller in the annex 22:09–22:58. Tessaro in 23:02–23:38,
  and in the Imaging Room 23:12–23:33.
- Evelyn's note of 4 Oct 2006, notebook 2, as restored (see the finding
  text in `generate.py`).

## Lead handed to episode 4

```
MIRIAM TESSARO
```

Exactly that string: uppercase, one ASCII space. It is `generate.LEAD`,
identical for every participant, and printed as the `cardholder` of badge
1187 in the door log. To open episode 4 the same way this episode opens,
seal it with this episode's flag plus `MIRIAM TESSARO`, using the same
`unseal.py`:

```python
unseal.seal_contents(contents_zip,
                     seal=generate_flag(secret, pid, "mentalist_chain_of_custody"),  # this episode's flag
                     name="MIRIAM TESSARO",                                           # this episode's lead
                     salt=<16 bytes, per participant>,
                     meta={"record": ..., "asks": [..., ...], "unpack_to": ...})
```

The lead is readable in plaintext here: it is in the door log, among nine
cardholders. Episode 4's box stays closed without this episode's flag,
which only the second seal releases.

## Flag

Per participant: `shared/flag_hmac.generate_flag(secret, participant_id,
"mentalist_chain_of_custody")`. It appears only as the "Finding reference"
inside `integrity_finding.sealed`, as bare 32 hex. The brief says to wrap
it as `L3m0n{...}`. It is not anywhere in the reply's plaintext (asserted).
The value does not describe the challenge.

## Anti-agent design

Calibrated for Medium. The main lever is that the answer needs agreement
between independent artifacts. The exports total about 360 KB of CSV, and
there is no context-exhaustion mechanism.

- **The first `$SI`/`$FN` mismatch is the wrong file.** An agent that
  filters `SI<FN` and stops gets the restored page, a real-looking
  suspect in IT, and a refusal. The altered page does not trip `SI<FN` at
  all. Finding it takes a join between the `$MFT` rows and the journal by
  entry and sequence number.
- **The journal alone is ambiguous.** Two old files show a write followed
  by a `BasicInfoChange`. Only the `$MFT` separates the honest edit from
  the lie.
- **Prefetch corroborates rather than decides.** A single-run tool from a
  foreign volume sits exactly between the write and the reset, and Paint
  loaded the page. Neither is needed to find the file, but both confirm it.
- **The clock.** UTC exports against a local door log, and a registry key
  literally named "Pacific Standard Time". UTC−8 frames the obvious
  suspect. The correct offset is in the data, but only in the numbers.
- **The flag is sealed against the answer**, not written in the files.
  Grepping, or submitting every hex string, gets nothing.
- **Per participant**: which page, which restored page, and the time
  (23:18–23:26, to the second). A shared answer does not transfer.

## Tests

`python -m pytest TheMentalist/03_Chain_of_Custody` runs 263 tests in
about 70 s. Most of that is scrypt.

- `tests/test_generate.py` covers:
  - the flag, determinism, and what is shared versus per participant
  - the unlock inputs against episode 2's `generate.py`
  - the DST rules, the real prefetch hashes, and v1 object IDs
  - MFTECmd's column order and flags, recomputed from the printed times
  - the first `SI<FN` hit being the restored page
  - the altered page's record and journal, field by field
  - the restore sequence, the honest edit, and that only one file
    contradicts the journal
  - Prefetch (BulkFileChanger between write and reset; Paint and robocopy
    `FilesLoaded`)
  - the door log under the right reading and each wrong one, over 81
    participants
  - Keller's exit against episode 1's custody log and episode 2's forged
    row
  - the item history and decoy, and the flag existing only in the finding
  - both seals opening only on their inputs, and every trap answer being
    refused
- `tests/test_background.py` covers the night-filter shortcut an audit
  found (see *What that costs a guesser*), from the exports alone:
  - hundreds of candidate seconds that night, not eight, and dozens on
    each side of the answer inside Tessaro's window
  - over a hundred files active that night, not one
  - the OCR rebuild covering the window for every participant, other
    nights active too, and the noise differing per participant
  - no background file looking altered, and the reference solver's
    analysis still finding exactly the page (25 participants)
  - episode 7's inputs, the flag, the lead and the answer pinned to
    their values from before the change
- `tests/test_package.py` covers:
  - the zip contents, and the shipped tool being byte-identical to
    episode 2's
  - the per-participant reply and the released file list
  - the ban lists over the brief, Records' letter, the lab note, the item
    history and the finding's prompts
  - no names or flags outside the seal
  - flag-shaped strings: format examples outside, the decoy inside
  - `out_dir` hygiene
- `tests/test_solve_reference.py` covers:
  - end-to-end solves for two participants
  - refusal of another participant's episode 2 flag
  - that the look-alikes are set aside
  - a 62-participant sweep
  - the lab-note clock rule against the generator at DST edges
  - the `SI<FN` shortcut being refused
  - the participant's own two-step path through the shipped `unseal.py`
    CLI
  - solver independence, and the CLI
  - **both chain tests**:
    - `test_chain_from_episode_2`: episode 2's packager and solver feed
      episode 3.
    - `test_full_chain_from_episode_1`: episode 1's packager and solver,
      then episode 2's, then episode 3's, for one participant. Each is
      opened only with the previous solver's output, and episode 1's flag
      is shown not to open episode 3.

## Simplifications

Deliberate, and consistent with how a lab would hand over data:

- **Exports, not an image.** There is no raw volume. The CSVs are what
  MFTECmd and PECmd would produce, filtered as the lab note says. The USN
  numbers leave gaps where filtered-out records would be.
- **One `$FN` per file.** Short-name (DOS) `$FN` rows are omitted, as
  MFTECmd does by default. `ReferenceCount` is 1 throughout.
- **Object ID assignment** is modelled as not updating `$SI`'s
  record-changed time, which matters for no answer.
- **MS Paint's save** is modelled as an in-place truncate-and-rewrite. If
  it saved through a temporary file and a replace, the page would get a
  new MFT record and new `$FN` times, and the puzzle would change shape.
  In-place writes are what simple editors do, and the story needs nothing
  more specific.

Previous: [The Tip Line](../The%20Tip%20Line/writeup.md). Next: [Visualize](../Visualize/writeup.md).
