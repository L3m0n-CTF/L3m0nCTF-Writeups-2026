# The Mentalist, Episode 1: Red Smile

> **Internal document — never shipped to participants.** This file records design rationale, the damage and the solution. What a
> participant receives is built by `package.py`. Do not paste any of the below into a challenge description or a board blurb.

**Category:** Forensics
**Difficulty:** Easy
**Series:** The Mentalist, episode 1 of 7. Solving it yields the lead that keys episode 2.

## Description

A CBI cold-case review pulls case 06-1147: a writer found dead in her
Lodi rental in November 2006, with a red smiley face painted on the wall
above her. The physical evidence was lost in a 2011 flood. What survives
is the lead agent's case summary, the custody log, and one digital scene
photograph, exhibit 14, which the archive's viewer can't open. Get it
open, read the evidence seal number off the photo slate (the flag), and
read the name on the index card at evidence tent 2 (the lead for the next
episode).

This is a **static, per-participant downloadable artifact**. There is no
live service. `package_for_participant(secret, participant_id, out_dir)`
(`package.py`) writes `red_smile_<participant_id>.zip`, containing:

| File | Contents |
| --- | --- |
| `exhibit_14.jpg` | The scene photograph, damaged (below). 1440x960 baseline JFIF, ~290 KB. |
| `case_file.txt` | Agent Voss's case summary and dated notes. Carries the misdirection. |
| `evidence_log.txt` | Exhibit list and EX-14's custody history, including the **SHA-256 of the undamaged photo at intake**. That hash is per participant. |
| `README.txt` | The brief: what the archive holds, and the two things to bring back out of the photo. |

Nothing a participant reads says why the photo won't open or how to open
it. `tests/test_package.py::test_participant_text_describes_the_scenario_not_the_technique`
enforces a ban list (header, marker, segment, byte, hex, JFIF, EXIF,
repair, corrupt, and others).

## The photograph

`generate.render_scene()` draws the photo from scratch with numpy and
Pillow. There are no external image assets, and the output is identical on
every platform. The scene is a mottled plaster wall with the pale outline
of a missing picture frame, a red painted smiley (ring, eyes, smile, paint
runs), a white skirting board, a plank floor, yellow evidence tents 1 and 2,
an index card, and a photo slate, all under on-camera flash falloff with
film grain. The slate and the card are printed in the 6x11-cell bitmap
face that ships inside Pillow, at 3x. That face needs no FreeType or
system fonts, so the text renders pixel-identically everywhere.

- **Slate:** `CBI FORENSIC IMAGING UNIT` / `CASE 06-1147  EX-14  11/05/2006` / `EVIDENCE SEAL` / **the flag**.
- **Index card:** `ASK FOR "LANTERN MOTH"`.

The scene is the same for every participant (fixed `SCENE_SEED`). Only
the seal line differs. The flag and the lead exist **only in the pixels**,
inside the entropy-coded scan. Neither appears anywhere in the file's
bytes, damaged or not, in any case or spacing. This is asserted by
`test_neither_the_flag_nor_the_lead_is_anywhere_in_the_file_bytes`.

## The damage

Two four-byte runs are overwritten with `00`. Seven bytes actually change
value, because the frame length's high byte was already `00`.

| Offset | Was | Now | What it is |
| --- | --- | --- | --- |
| `0x000` | `FF D8 FF E0` | `00 00 00 00` | SOI marker + the APP0 marker of the JFIF segment that follows it. The APP0 length (`00 10`) and `JFIF\0` identifier survive at `0x004`. |
| `0x1CA` | `FF C0 00 11` | `00 00 00 00` | SOF0 (baseline DCT) marker + frame header length. The 15-byte frame header body survives: `08 03C0 05A0 03 01 22 00 02 11 01 03 11 01` (P=8, 960x1440, 3 components, Y 2x2/Q0, Cb 1x1/Q1, Cr 1x1/Q1). |

`0x1CA` (458) is the same for every participant, because everything before
the frame header (APP0, the APP1/EXIF block, the COM decoy, both DQT
tables) is participant-independent. It could move if a different Pillow
build serializes EXIF differently. Nothing depends on the value.
`generate.damage()` locates the SOF by walking the chain and asserts the
layout before wiping anything.

Header order, undamaged: `SOI, APP0(16), APP1/EXIF(226), COM(70), DQT(67), DQT(67), SOF0(17), DHT x4, SOS`.
The encoder runs with `optimize=True`, so the four Huffman tables are
computed from this image's own statistics.

### Why the repair is unique

Every alternative was checked (`tests/test_generate.py`):

| Repair attempted | Result |
| --- | --- |
| Nothing | `file`: "data". Nothing opens it. |
| Only `FF D8 FF E0` at `0x000` (the obvious fix) | Still unopenable. `file` now says JPEG and prints the EXIF and the decoy comment, but no dimensions or frame line. libjpeg: `Corrupt JPEG data: 19 extraneous bytes before marker 0xc4`, then refuses it (the scan arrives before any frame header). |
| Only the frame header | Unopenable (no SOI). |
| Both, spec-correct (`FF D8 FF E0`, `FF C0 00 11`) | Opens. **Byte-identical to the encoder's output**, and matches the intake SHA-256 in the custody log. |
| Site 1 as `FF D8 FF E1`..`EF` or `FF FE` | Decodes to the same pixels, since any APPn/COM body is skipped, but fails the intake hash. The `JFIF\0` identifier makes APP0 the only spec-correct choice. |
| Site 2 as SOF1 (`C1`) | Same pixels. For 8-bit Huffman data, extended sequential decodes identically. Fails the intake hash. |
| Site 2 as SOF2/SOF3/SOF5-7/SOF9-11/SOF13-15 | Fails to decode, or (SOF9, arithmetic) decodes to garbage. |
| Frame length other than `0x0011` | Unopenable. |
| Transplant another JPEG's header block (same size, same quality) | Decodes to garbage (mean abs pixel error ~109). The Huffman tables are this image's own. |

So exactly one image is recoverable, and exactly one byte sequence
restores the evidence as it was received. The intake hash lets a
participant confirm they got that one.

## Solution

1. `file exhibit_14.jpg` says `data`. The hex dump shows `00 00 00 00`,
   then `00 10`, then `JFIF\0` at offset 6. A 16-byte segment carrying the
   JFIF identifier is the APP0 segment, and the JFIF spec puts it
   immediately after SOI. Write `FF D8 FF E0` at offset 0.
2. It still won't open. Walk the segment chain: APP0 → APP1 (EXIF) → COM
   → DQT → DQT, then at `0x1CA` the next bytes are `00 00 00 00` instead
   of a marker. The next real marker (`FF C4`, DHT) is 19 bytes further on,
   which matches libjpeg's "19 extraneous bytes before marker 0xc4".
3. Those 19 bytes are a wiped marker and length plus a frame header body:
   precision 8, height `0x03C0`, width `0x05A0`, 3 components. The spec
   fixes `Lf = 8 + 3*Nf = 17 = 0x0011`. The frame type follows from the
   rest of the file: 8-bit precision, Huffman tables present, no DAC, and
   a single scan with Ss=0, Se=63, Ah=Al=0 (sequential). That is baseline.
   Write `FF C0 00 11`.
4. Optionally check `sha256sum` against `SHA-256 at intake` in
   `evidence_log.txt`. It matches.
5. Open the photo. The slate's `EVIDENCE SEAL` line is the flag. The card
   at tent 2 reads `ASK FOR "LANTERN MOTH"`, which is the lead.
6. Ignore the JPEG comment.

`solve_reference.py` is an independent implementation of exactly this.
It works from the zip or the bare jpg, never imports `generate.py`, and
never sees the secret. It does not know where the damage is. It infers
site 1 from the surviving identifier, finds site 2 by walking the chain,
derives Nf from the gap length, validates the gap as a frame header body,
chooses the SOFn from the scan parameters and table set, and checks the
result against the custody log's intake hash when one is present. To
stand in for a participant's eyes, it reads the slate and card with a
glyph matcher: it FFT-correlates the known opening words (`L3m0n{`,
`ASK FOR "`) against an ink mask sampled at each candidate magnification
and cell phase, then classifies the following cells against Pillow's
bitmap face, keeping the cleanest-scoring read.

```
python solve_reference.py red_smile_<id>.zip [repaired.jpg]
flag  L3m0n{...}
lead  LANTERN MOTH
```

## Decoy

A JPEG comment (COM) segment in the header, in plain ASCII:

```
for the agent who finally opens this. L3m0n{sm1l3_f0r_th3_c4m3r4} :)
```

It is the only flag-shaped string in the file's bytes, so
`strings exhibit_14.jpg | grep L3m0n` finds it immediately, before any
repair. After the obvious first fix (the signature), `file` prints it in
full on the same line as "JPEG image data", which is the second place a
careless solver sees it. In-fiction it reads as a taunt left by whoever
tampered with the archive copy. It is leetspeak rather than 32 hex, as
agreed for this series' decoys, and it is not the seal on the slate.
Asserted by `test_only_flag_shaped_string_in_the_file_is_the_decoy` and
`test_only_flag_shaped_strings_in_the_bundle_are_the_decoy_and_the_format`.

## Misdirection, and threads left open for later episodes

Everything below was invented for this episode. None of it leads anywhere
inside episode 1. Later episodes can pay any of it off or subvert it.

| Name / detail | Where | What it looks like | What it is |
| --- | --- | --- | --- |
| **MAGPIE** | `case_file.txt` 11/09, 12/19 | Voss's own informant, who "knows who draws the faces". Took $200, vanished. The obvious guess for "the informant's alias" if someone skips the photo. | Red herring. **Not the lead.** Episode 2 should reject it. |
| **Curtis Dray** | `case_file.txt` 11/05, 12/19 | Violent ex-partner, alibi only from his brother, lawyered up. | Red herring suspect. Dead end. |
| **Starlite Motor Lodge, Route 99, room "12"** | `case_file.txt` 11/06, 11/28; `evidence_log.txt` EX-09 | Pencilled room number in a matchbook. Looks like a location lead. The register is gone. | False location lead. |
| **J. Keller, Records** | `evidence_log.txt`, 2014-08-02 22:51 | Opened EX-14 late on a Saturday night with no reason entered. The file fails its integrity check at the next migration. | Unresolved. Reads as the insider who damaged the file. Available as a mole thread or a subversion. |
| **The missing "attached sheet"** | `case_file.txt` 11/15 | Voss wrote the card's name on a sheet that is not in the archived file. | Unresolved. Explains why the photo is the only source. Also a mole thread. |
| **EX-15, the index card itself** | `evidence_log.txt` | "NEVER RECEIVED". Nobody signed for it at the scene. | Unresolved. Same thread. |
| **Evelyn Marsh's "source close to it"** | `case_file.txt` 11/07 | The victim was writing about the Valley faces and had a source. | This is LANTERN MOTH. Episode 2's subject. |
| Prior cases 04-1202, 05-0877, 06-0311 | `case_file.txt` | Earlier scenes with the same face. | Background. Available as later-episode material. |
| The decoy comment's author | `exhibit_14.jpg` COM | "for the agent who finally opens this ... :)" | Implies the tamperer expected the file to be opened one day. |

Other fixed in-fiction details that later episodes should stay consistent
with: victim Evelyn Marsh, 34, freelance writer; 412 Alder Row, Lodi,
CA; discovered Sun 05 Nov 2006, 07:10, by the landlord; lead agent Sr.
Special Agent Harlan Voss (retired 2012); photographed 05 Nov 2006
09:42 by FIU camera 3; evidence store B2 flooded 14 Jun 2011; migrated
to ARCHIVE/NG 11 Mar 2019; pulled for review 21 Sep 2026.

## Lead handed to episode 2

```
LANTERN MOTH
```

Exactly that string: uppercase, one ASCII space, no quotes. The quotes on
the card are delimiters and not part of it. It is `generate.LEAD`, it is
identical for every participant, and it appears only in the pixels of the
index card. Episode 2's key should be derived from this exact value. If
episode 2 is lenient about input, normalise (for example uppercase,
collapse whitespace) before deriving, and say so in that episode's README.

## Flag

Per participant, via `shared/flag_hmac.generate_flag(secret,
participant_id, "mentalist_red_smile")`. It appears only on the photo
slate. The value does not describe the challenge.

## Anti-agent design

Deliberately light for an Easy episode:

- **The obvious fix isn't the fix.** Restoring the JPEG signature, which
  any pattern-matching pass does first, still leaves an unopenable file.
  The second site can only be found by walking the segment chain, and
  only rebuilt by reasoning from the frame header body and the scan
  parameters about what the missing bytes were. Generic "copy a good
  header over it" repair produces garbage.
- **The answers are pixels.** The flag and the lead are printed in the
  image and exist nowhere in the bytes. `strings`, `grep`, `exiftool`
  and `file` recover neither.
- **The decoy sits on the lazy path.** It surfaces through `strings`
  before any repair, and through `file` after the first half of the
  repair.

No context-exhaustion mechanism. The artifact is one small photo and two
short text files, and nothing about it rewards reading bytes into a
context window.

## Tests

`python -m pytest TheMentalist/01_Red_Smile` runs three modules, about
30 s total:

- `tests/test_generate.py` covers the flag derivation and determinism,
  the undamaged file's structure, a red face actually present on the wall,
  the exact damage sites, that each half-repair fails, the frame-type and
  frame-length matrix above, the header-transplant failure, and that
  neither the flag nor the lead is in the bytes and the decoy is the only
  flag-shaped string.
- `tests/test_package.py` covers the zip contents, that the shipped photo
  is the damaged one, the intake hash, that text is shared between
  participants while the photo and hash are not, the technique ban list,
  no lead or flag in any text, the decoy being the only flag-shaped string
  in the bundle, and no stray files in `out_dir`.
- `tests/test_solve_reference.py` covers end-to-end solves from the zip
  for two participants, byte-exact repair, rejection of a mismatched
  intake hash, solving from the bare jpg, every hex glyph reading back, a
  five-participant sweep, the solver's independence (no import of
  generate/package/flag_hmac), and the CLI.

Run [solve_reference.py](solve_reference.py) with the bundled `red_smile_tester.zip`. Next: [The Tip Line](../The%20Tip%20Line/writeup.md).
