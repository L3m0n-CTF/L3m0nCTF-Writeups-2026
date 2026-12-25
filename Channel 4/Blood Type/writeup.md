# The Mentalist, Episode 6: Blood Type

> **Internal document — never shipped to participants.** This file records design rationale, the ground truth and the solution.
> What a participant receives is built by `package.py`. Do not paste any of the below into a challenge description or a board blurb.

**Category:** Forensics (bloodstain pattern analysis) / Steganography
**Difficulty:** Hard
**Series:** The Mentalist, episode 6 of 7. Opened with episode 5's flag and lead. Solving it yields the lead that keys episode 7.

## Description

Episode 5's certificate gave LANTERN MOTH his real name, ELLIS WARREN, and
said the list marked him OPEN on "his" letter of 14 September 2015. The
review asks the Bureau for anything it holds on him. The Bureau holds
nothing, but San Joaquin County does. Five weeks after that letter Warren
was found dead on the floor of his garage, and the county ruled it an
accident: a fall from a stepladder, his head striking the vise on his
workbench.

At the county's request, the Bureau's Forensic Imaging Unit photographed
and measured the blood. That was PETER LANGLEY, one of episode 5's three
men. Records releases the county's whole file. The participant has to show
the county was wrong, find what the unit really found, and name the man
whose blood was on the side step.

This is a **static, per-participant downloadable artifact**. There is no
live service. `package_for_participant(secret, participant_id, out_dir)`
(`package.py`) writes `blood_type_<participant_id>.zip` (about 5.3 MB),
containing:

| File | Contents |
| --- | --- |
| `README.txt` | The brief: what was asked for, how the reply is released, and the two things to bring back. |
| `RR-2026-1007.sealed` | Records' reply, sealed (below). Per participant. |
| `unseal.py` | Records' release tool. **Episode 2's `unseal.py`, byte for byte**, as in episodes 3–5 (asserted against all four). |

Once opened (`python unseal.py`), it releases `RR-2026-1007/`:

| File | Contents |
| --- | --- |
| `records_response.txt` | Records' letter: what was asked, the name he registered under (LANTERN MOTH, TL-1118), what the county sent, why only the county's copies survive, and the terms of the case opening. Fixed. |
| `SJSO-15-24117_death_investigation.txt` | The county's summary: the first deputy's Sunday notes (the drops on the step, dry), the detective's notes (the Courier notice), the deputy coroner's ruling, and the crime scene unit's bloodstain analysis, which gives a single area of origin. Per participant: the county's figures, and the reference in the notice. |
| `scene_log.csv` | Who came into the garage and when, Sunday and Monday. Fixed. |
| `FIU-15-0381_delivery_note.txt` | Langley's delivery note: the garage, the datum, the measurement conventions, the photographs' scale and frames, "16 bits a channel … everything the unit found at this scene is in them, and none of it is in any one colour on its own", and each master's SHA-256 at delivery. Per participant: the hashes. |
| `FIU-15-0381_bloodstains.csv` | Every stain the unit measured: number, wall, position, ellipse width and length, direction, and type. 41–49 rows. Per participant. |
| `FIU-15-0381_north_wall.png` | The north wall master: 1000×800, **16 bits per channel**, about 2.7 MB. It was **re-saved by the county in 2016** and carries the forgery and two decoys. Per participant. |
| `FIU-15-0381_east_wall.png` | The east wall master, as delivered. It carries the unit's sealed report. Per participant. |
| `SJSO_digital_evidence_manifest.csv` | The county's record of its copies: intake hashes, and the 2016 `RE-SAVED (DAMS 4 MIGRATION)` of the north master by `ncollier`. Per participant: the hashes. |
| `SJSO_elimination_index.csv` | DNA profiles of everyone on the scene log, plus the decedent's reference sample. Fixed. |
| `case_opening.sealed` | The flag seal. It opens on the answer: the laboratory request number followed by both areas of origin, and the name (below). Per participant. |

Nothing a participant reads names or describes the steganography, the
geometry, or the DNA comparison. `tests/test_package.py` enforces four ban
lists:

- **Steganography:** steg, hidden, embed, lsb, least significant, low bit, bit plane, zsteg, payload, encrypt, watermark, and others.
- **Geometry:** arcsin, sine, tangent, trigonometry, convergence, least squares, string method, back-project, trajectory, two areas, cluster, pooled, impact angle, ratio, and others.
- **DNA:** allele, locus, DNA, profile, compare, match, side by side.
- **For the brief and Records' letter:** these are written by people who know none of the above, so they also may not say bit, pixel, 16, depth, convert, hash, SHA, tamper, forge, decoy, spatter, impact, area of origin, elimination, swab.

The first three lists apply to the brief, Records' letter, the county's
report, the delivery note, and every sealed-file prompt. The delivery note
does say "16 bits a channel. Do not convert them, and do not take them
apart: everything the unit found at this scene is in them, and none of it
is in any one colour on its own." It is the in-fiction nudge, written in
Langley's own voice, and it is intended.

## Opening the reply

The same pattern and the same tool as episodes 2–5. The reply is sealed
against **both** things episode 5 hands over:

- the name the certificate gives, `ELLIS WARREN` (fixed), and
- the certificate's reference, which is episode 5's flag,
  `generate_flag(secret, participant_id, "mentalist_the_list")` (per participant).

The prompts are "Reference of the certificate that named him" and "His
name, as the certificate gives it". Episode 5's certificate ends "Quote the
reference in anything that follows from this certificate". The parameters
are episodes 2–5's exactly: `scrypt(n=2^17, r=8, p=1, dklen=64)` over
`seal + "\n" + name`, a SHAKE-256 stream, and an HMAC-SHA256 tag. The salt
is `HMAC-SHA256(secret, "<pid>:mentalist_blood_type:salt")[:16]`.
`ELLIS WARREN` appears in episode 5's certificate, so the 128-bit
per-participant flag has to be part of the key.

### Three more seals, all in the same format, all opened with the same tool

| Sealed file | Where | Key (`seal` / `name`) | Cost | Holds |
| --- | --- | --- | --- | --- |
| **The unit's report** | East master, 16-bit samples, **bit 0 of blue XOR bit 0 of red**, pixel by pixel, **column by column**, from the top-left, MSB first. **In no single bit plane** (see "The steganography"). It was also in the north master as delivered. | the **two areas of origin**, each to the nearest 10 cm, three figures each, highest first, e.g. `530 100 140 560 120 030` / `LANTERN MOTH` | n=2^18 | Langley's report: both points, the laboratory request number for the drops, the drops' STR profile, his confession. |
| **The forgery** | Bit 0 of the north master's 16-bit **red** samples, **row by row**, plainly (one plane). | **the county's single area of origin**, as its report prints it / `LANTERN MOTH` | n=2^18 | A fake report "by P. Langley": one point, "the county has it right", a fake request number, **Langley's own profile**, and decoy flag 3. |
| **The case opening** (flag seal) | `case_opening.sealed` in the reply. | the **laboratory request number**, as written, **followed by both areas of origin** written as for the unit's report (e.g. `L15-98941 530 100 140 560 120 030`; whitespace is ignored, order is not) / `DOUGLAS REEVE` | n=2^18 | The flag, as "Case reference". |

The two sealed files in the masters use Records' format with **one extra
header field, `"length"`**: the number of bytes after the header line (the
sealed contents plus the tag). A file written into an image has no end of
its own. The release tool ignores header fields it does not use, so
`unseal.py` stays byte-identical. A participant who reads on past `length`
and feeds the tool the whole bit plane is refused even with the right
answer (asserted). The forgery copies the real report's `record` and
`asks` exactly, so the headers alone don't say which is genuine.

**Two-layer scheme, unchanged from episodes 3–5.** The chain's seal is
keyed on the previous flag and lead at 2^17. The flag seal is keyed on this
episode's own answer (request number + both points + name) at 2^18, which is episode 3's
`FINDING_KDF_N`, episode 4's `REFERRAL_KDF_N` and episode 5's
`CERTIFICATE_KDF_N` (asserted). The unit's report and the forgery are also
keyed on answers, not flags, so they also get 2^18. Measured on the dev
machine: 0.49 s per 2^17 attempt and 1.01 s per 2^18 attempt.

**What brute force costs.**

- **The unit's report.** The key is two points in a 600 × 640 × 260 cm
  garage at 10 cm resolution, about 10^5 cells each and about 10^10 pairs.
  The per-participant ranges in `generate.py` are server-side. Even someone
  who had them would face 280 × 150 = 42,000 pairs at 1 s each, about 12
  CPU-hours. Someone with a rough but structurally right analysis, within
  ±10 cm everywhere, faces 3^6 = 729 neighbours, about 12 minutes. That is
  a near-solve paying off, as in episode 3.
- **The case opening.** It is keyed on the request number **and both
  points**, then the name. (Until the November 2026 audit it was keyed on
  the request number and name only. `L15-` + 5 digits is ~90,000 values, and
  the file carries its own HMAC check, so it could be brute-forced on its
  own: ~35 CPU-hours for DOUGLAS REEVE alone, ~35 minutes on a 64-core box,
  without ever touching the masters or the stains. Closed.) Without the
  geometry an attacker now faces ~90,000 requests × ~5.7·10^9 unordered
  pairs of 10 cm cells (61 × 65 × 27 ≈ 107,000 cells in the garage) ≈
  5·10^14 attempts at ~1 s and 256 MiB each: ~1.6·10^7 CPU-years. Even an
  attacker who somehow had the server-side per-participant ranges (42,000
  pairs) would face 90,000 × 42,000 ≈ 3.8·10^9 attempts, ~120 CPU-years.
  A legitimate solver pays nothing extra: they derived both points to open
  the unit's report, which is the only place the request number is. With
  the request and the points, the name is one of the ten people in the
  index, so about 10 seconds of trying skips the DNA comparison. It does
  not skip the geometry or the steganography. This is the same trade
  episodes 3–5 made, and it is documented here deliberately.

## What happened (ground truth)

All local times are Pacific daylight time.

- **Sat 1 Aug 2015.** Ellis Warren, who calls himself L.M., places a notice
  in the Central Valley Courier's personal column: "TO THE AGENT ON THE
  MARSH CASE. REFERENCE `<his 2006 reference>`. WRITE TO BOX 23,
  WOODBRIDGE." The reference is the one he dictated in TL-1131, which is
  **the participant's own episode 2 flag body**. IRENE PASCOE (episode 5's
  list: "sends on anything in the personal column that quotes a
  reference") sends it on. The list says he was "found through the personal
  column, August 2015".
- **Mon 14 Sep 2015.** His letter puts Warren on the list, OPEN (episode 5).
- **Sat 17 Oct 2015, evening.** Warren goes into his garage with a new
  bulb. He is struck on the head while on his feet (origin 1, 140–180 cm up),
  falls, and is struck again on the floor (origin 2, 10–50 cm up), near the
  north-east corner just east of the bench. The assailant cuts his hand on
  the broken bulb, and four drops fall straight down onto the step outside
  the side door as he stands there. The stepladder is knocked over and the
  bulb glass left under the light, to stage a fall.
- **Sun 18 Oct, 18:52.** A neighbour, MARGARET OYELARAN, sees him through
  the window. Deputy ALAN BRODIE arrives at 19:04 and notes "four round
  drops of blood on the concrete step outside it, dry". Paramedics
  DRISCOLL and MERCER pronounce death at 19:14. Det. ANDREA FONTAINE walks
  through 20:22–20:58. The scene is held overnight.
- **Mon 19 Oct, daylight.**
  - Deputy coroner DOUGLAS REEVE: 08:41–09:52.
  - Crime scene unit, NATHAN COLLIER and LUCAS WEIR: 09:03–11:36.
  - PETER LANGLEY, FIU camera 3: 09:14–12:22. Langley swabs the drops.
  - Coroner's transport, EMIL STRAND: 09:30–09:47.
- **Mon 9 Nov.** The Bureau laboratory's result on Langley's swabs, request
  `L15-NNNNN` (per participant): a single male profile, FGA failed, not Warren.
- **Thu 12 Nov, late.** Langley writes his report, seals it with the
  Bureau's release tool on the two areas of origin and "LANTERN MOTH" (the
  name the source registered under, per Records' rule), and writes it into
  the low bits of both masters: blue bit 0, XORed with red bit 0, so that
  it is in no one colour on its own.
- **Fri 13 Nov.** The masters and measurements are delivered to the
  county, with their SHA-256s.
- **Mon 23 Nov.** The county closes the file as an accident. Collier's
  analysis took every impact stain as one event and got a point "at the
  height of the vise". Reeve ruled the death an accident. The drops are
  written off as "scene personnel on Monday (contamination)".
- **Fri 4 Mar 2016, 14:22.** The account `ncollier` re-saves the north
  master during a "DAMS 4 migration":
  - The 16-bit samples are rebuilt from the picture, which destroys
    Langley's copy.
  - A taunt goes into the eight-bit least significant bits.
  - A forgery, keyed on the county's figures, goes into red bit 0.
  - A comment goes into the PNG.

  The east master is copied byte for byte and still matches its delivery
  hash.
- **Nov 2018.** The unit destroys its own copies (three-year retention).
  Langley left the Bureau in 2017.
- **Wed 7 Oct 2026.** Records releases the county's file to the review.

## The forensics (bloodstain pattern analysis)

### The garage and the measurements

The datum is the north-west corner at floor level.

- **Axes.** E runs east, S runs south, H runs up.
- **Walls.** The north wall is the plane S=0. The east wall is E=600.
- **Bench and vise.** The bench occupies E 360–540, S 0–65, H 0–92. The
  vise is E 528–546, S 45–82, H 92–106.
- **Masters.** Each master is square-on at 3 mm/px. The north frame covers
  E 300–600 × H 0–240; the east frame covers S 0–300 × H 0–240.

Each row of the measurement table gives:

- **`across_cm`.** On the north wall, cm east of the NW corner. On the east
  wall, cm south of the NE corner. Either way, facing the wall from inside,
  that is to the right.
- **`up_cm`.** Height above the floor.
- **`width_mm` and `length_mm`.** The ellipse fitted to the stain.
- **`direction_deg`.** The way the tail points (the direction of travel),
  clockwise from straight up as seen facing that wall.
- **`type`.** `IMPACT`, `CAST-OFF` or `SATELLITE`.

### The method, and that it is the real one

The standard method:

1. Impact angle **α = asin(W/L)**.
2. The drop's velocity at impact is `cos α · ĝ − sin α · n̂`, where ĝ is
   the in-wall unit vector at the direction angle and n̂ is the wall's
   inward normal.
3. Back-project: the line from the stain along the reverse of that
   velocity.
4. Each event's area of origin is the point nearest all its lines, by
   least squares (HemoSpat and BackTrack do this). The manual "string" or
   "tangent" method is the single-surface version: find where the
   directions meet on the wall, then for each stain take the
   distance-to-that-point × tan α to get the distance out from the wall.

The generator produces stains on the straight-line model those methods
assume. It adds measurement noise of σ=0.6° on direction and σ=0.6% on
W/L, then rounds to 0.1 cm, 0.01 mm and 0.1°. Real stains fly on
parabolas, so real straight-line estimates run high; see Simplifications.
It keeps only "well-formed" stains (each line passes within 5 cm of its
own origin and at least 25 cm from the other), α 18–62°, length 3–8.5 mm,
and no path through the bench or vise.

### Every stain set is checked before it is accepted (`check_stains`)

Every sound reading must give **both** cells:

- 3D least squares on each group (the groups found automatically).
- The single-wall string/tangent method on the north wall alone and on the
  east wall alone, each with a mean and with a median.
- Both walls averaged.

Every unsound reading must **not** give them. Those are listed in the next
subsection. Additionally:

- The county's pooled point must land within about 20 cm of the vise top
  (85–125 cm). That keeps its story plausible.

If a set fails, it is redrawn deterministically. 88% pass first time; the
worst case measured is 5 attempts.

Over 100 participants (`measure-secret`), the reference solver gets 100/100.
Its worst error in any coordinate is **0.95 cm**, against 5 cm of slack.
The county's point lands 41–100 cm from the nearer true point.

### Wrong readings, each refused

Each wrong reading gives a wrong cell, asserted per participant:

- **Pooling.** All impact stains taken as one event: the county's reading.
- **Pooling everything,** cast-off and satellites included.
- **`acos`** in place of `asin`.
- **Reversed tail.** The tail taken to point back at the source.
- **Mirrored direction.** The direction read anticlockwise.
- **Frame mix-up.** The east wall's "across" read as if on the north wall.

Each of these is refused by the unit's report (asserted in
`test_generate.py::test_the_units_report_refuses_every_wrong_reading`).

### Grounding

- **Impact angle.** α = asin(W/L) is the standard relationship (Balthazard,
  1939, and every BPA text since). So are the directionality from the tail
  and back-projection to an area of origin.
- **Precision.** Single-surface tangent-method estimates are less precise
  than multi-surface least squares, especially at steep angles. That is why
  the generator verifies them separately.
- **Pooling.** Pooling stains from two impacts into one area of origin is a
  recognised error. The convergence of distinct groups of stains to
  distinct areas is how analysts show more than one blow.
- **Cast-off and satellites.** Cast-off (stains flung from a swinging
  weapon) and satellite stains are excluded from area-of-origin work. Here
  their classification is given in the table.
- **Three wounds.** The deputy coroner records three lacerations, which is
  inconsistent with a single fall. Langley says so too.

## The steganography

### How the masters are built

The 16-bit masters are built as `v = 257·h + d`:

- **`h`** is the rendered eight-bit picture.
- **`d`** is a small per-participant deviation, drawn from −4 … 3 (an even
  number of values, so its parity is a fair coin), kept inside
  `1 − h … 254 − h` by steps of two (so clamping never changes its parity,
  even where the picture is saturated; asserted).

Both ways software brings 16 bits down to 8 then give `h` back exactly:

- keeping the high byte (Pillow, which does this silently; libpng's strip);
- scaling by 255/65535 and rounding (ImageMagick, libpng's scale).

Both are asserted. Bit 0 of `v` is bit 0 of `h + d`, which looks like
noise (ones at 47–53%, asserted). It can be flipped either way without
touching `h`.

### What is where

| What | Channel / bits / order | Found by |
| --- | --- | --- |
| Decoy 1: `L3m0n{wh4t_th3_c4m3r4_s4w}` | A PNG `tEXt` "Comment" chunk in the north master: "for the one who reads what the camera saw". | `strings`, `exiftool`, `grep`. The only flag-shaped string in any released file's bytes (asserted). |
| Decoy 2: `L3m0n{h3_f3ll_0ff_th3_l4dd3r}` | North master, **eight-bit view**: the LSB of R, G and B in turn, row by row: "for whoever looks under the paint: he fell off the ladder and hit his head. nothing else happened in that garage." | stegsolve, Aperi'Solve, or any Pillow script (anything that brings the file down to eight bits first, then reads `b1,rgb,lsb,xy`). **Not zsteg** on these files: zsteg reads the 16-bit values, where the taunt is bit 8, outside its `b1`–`b8` masks (checked with zsteg 0.2.14). |
| The forgery (decoy 3 inside) | North master, 16-bit, red, bit 0, row by row. | **zsteg's default run** (`zsteg file.png` reports `b1,r,lsb,xy .. text: "CBI-RECORDS-SEALED/1…"`), or any 16-bit-aware sweep of bit planes. It opens on the county's figures. |
| The unit's report | East master, 16-bit, **blue bit 0 XOR red bit 0**, column by column. | **Only** a search that combines two planes. No one-plane tool (zsteg `-a`, stegsolve, a bit-plane sweep) sees it. It opens only on the true two points. |

An exhaustive search over channel × row/column × bit 0–15 × bit order finds
**exactly one** sealed file, the forgery, and nothing in the east master
(asserted). The same search over **every two planes XORed together** finds
the unit's report at exactly one place, red bit 0 ⊕ blue bit 0, column by
column, MSB first (asserted). At eight bits a channel, neither search finds
anything (asserted; Pillow's view included). OpenCV's `IMREAD_UNCHANGED`
reads the same 16-bit samples (asserted when cv2 is present; note that it
returns BGR).

### Why one plane is not enough (the zsteg fix, November 2026)

The audit found that `zsteg -a` (zsteg 0.2.14, zpng 0.4.6) on the old
east master reported the real sealed report directly at `b1,b,lsb,yx`, and
`zsteg -E b1,b,lsb,yx` cut it out cleanly, with no geometry at all. It was
right, and it is reproduced in `tests/test_shortcuts_closed.py`. zsteg reads
these PNGs' samples as 16-bit values, so its `b1` *is* bit 0 of 16, and
"Pillow drops the low byte" was never a defence against it.

How zsteg works (from its source, `checker.rb` and
`extractor/{color,byte}_extractor.rb`): for each channel set (r, g, b, rgb,
bgr), each mask (`bN` = bits N−1…0 of each sample, N = 1…8), each packing
(`lsb`/`msb`), each of eight scan orders (xy, yx, XY, YX, Xy, yX, xY, Yx),
with and without "prime" pixel subsets, plus byte mode over the raw
scanlines, it pulls bits out **of each sample on its own** and looks at the
bytes. It never combines two planes arithmetically. Stegsolve's bit-plane
view and every common "sweep the planes" script are the same.

So the unit's report is now written as **blue bit 0 = report bit XOR red
bit 0**, pixel by pixel, column by column. Red bit 0 is left exactly as the
camera made it: bit 0 of `h + d`, which, with `d`'s parity a fair coin, is a
fair coin per pixel. That makes blue bit 0 the report under a one-time pad:
on its own it is statistically flat (agreement with the report 48–52%,
asserted) and holds no recoverable byte of it; red bit 0 holds nothing at
all. Every stream zsteg `-a` produces is therefore noise where the report is
(asserted against a faithful numpy replica of zsteg's sweep, 672 streams,
and, when zsteg is installed, against the real `zsteg -a`). The two planes
zsteg itself extracts, `zsteg -E b1,b,lsb,yx` and `zsteg -E b1,r,lsb,yx`,
XORed byte by byte, give the sealed report back exactly (asserted).

The forgery stays plain in red bit 0. It is where a naive sweep lands, and
it should be: it is the trap. That it is in one plane, against Langley's
note ("none of it is in any one colour on its own"), is one more tell that
it is not his. In-fiction, Collier was given the heading to copy (episode 7's
garage letter), not the unit's way of writing it.

The delivery note gains one clause in Langley's voice: "Do not convert
them, and do not take them apart: everything the unit found at this scene
is in them, and none of it is in any one colour on its own." That is the
nudge towards combining channels; it uses no banned word.

### Provenance

The delivery note's SHA-256 matches the east master and not the north
master. The county's manifest shows the north master `RE-SAVED (DAMS 4
MIGRATION)` by `ncollier` on 2016-03-04, with its current hash. The north
master's `Software` reads `SJSO DAMS 4.2` and its `tIME` reads 2016-03-04.
The solver keeps only sealed files found in masters that match their
delivery hash.

### Why 16-bit LSB, rather than DCT or a keyed scatter

- **Real tool behaviour.** Hiding in the low byte of 16-bit samples
  exploits genuine, widespread behaviour: Pillow and every eight-bit tool
  silently drop it. (zsteg does not; that is why the report is also split
  across two planes.)
- **Discoverable without a spec.** The data starts at the top-left of two
  ordinary bit planes XORed together, so it can be found by search (every
  plane, then every pair of planes: 48 planes, 1,128 pairs, a fraction of a
  second) rather than by guessing an undocumented keyed permutation. The
  forgery shows exactly what format to look for, and the delivery note says
  it is in no one colour on its own.
- **The gate is the key, not the location.** The gating is cryptographic:
  the sealed file is visible but opens only on the geometry.
- **The decoy channel exists for a real reason.** It sits exactly where
  eight-bit tools look first.

## The DNA ("blood type")

The laboratory profile in the unit's report is DOUGLAS REEVE's elimination
profile, with FGA failed ("no result"). It covers the 16 Identifiler
locations including Amelogenin, so 15 can be compared. Every other index
entry agrees at 0–4 of them. The comparison has two traps:

- **Locus order.** The laboratory lists loci in the kit's order (D8S1179,
  D21S11, D7S820, CSF1PO, D3S1358, TH01, …, AMEL, D5S818, FGA). The index
  lists them alphabetically. Comparing column by column finds nobody
  (asserted).
- **Notation.** The laboratory writes `13, 15` and a homozygote once
  (`12`). The index writes `13/15` and `12/12`.

Allele frequencies are rough US figures. Profiles are fixed for all
participants.

The scene log puts Reeve's first entry at Mon 08:41. The county's own
report has Deputy Brodie noting the drops, dry, at 19:04 on the Sunday. So
the drops predate his official presence: not contamination.

## Solution

1. `python unseal.py` → reference `L3m0n{<episode 5 flag>}`, name
   `ELLIS WARREN`.
2. Read everything.
   - The county says there was one impact, at vise height.
   - The coroner counted **three** wounds.
   - The Sunday deputy saw the drops **dry**, before anyone from Monday
     came.
   - The unit's note says the masters are 16-bit, "do not convert them",
     and "everything the unit found … is in them".
3. `strings` finds decoy 1, stegsolve or a Pillow script finds decoy 2,
   and zsteg finds the forgery's header in red bit 0. All three are on the
   north master. zsteg finds nothing on the east master.
4. Read the masters at 16 bits (numpy with your own unfilter, pypng,
   OpenCV `IMREAD_UNCHANGED`, or just `zsteg -E`, …). Search the bit planes,
   then pairs of planes XORed together ("none of it is in any one colour on
   its own"). There are two sealed files: red/row/bit 0 in the north master,
   and blue bit 0 ⊕ red bit 0, column by column, in the east master (e.g.
   `zsteg -E b1,b,lsb,yx` and `zsteg -E b1,r,lsb,yx`, XORed). Read the
   header's `length` and cut each file there. Both have the same prompts.
5. Provenance: only the east master matches the delivery note's SHA-256.
   The manifest shows the north master re-saved by `ncollier` in 2016.
6. The bloodstains.
   - Take the `IMPACT` stains and back-project them.
   - The lines meet at **two** points, one at standing height and one near
     the floor.
   - Least squares on each group, rounded to 10 cm, highest first:
     `EEE SSS HHH EEE SSS HHH`.
   - The county's figure is the two pooled, which is wrong.
7. `python unseal.py east.sealed` → those figures and `LANTERN MOTH`. Langley's report:
   - the two points;
   - **laboratory request `L15-NNNNN`**;
   - the drops' profile;
   - "I have not had it compared with anyone. The county keeps an index of
     everyone who came into that garage. Put them side by side";
   - all three of the list's men stood in all four rooms;
   - he took EX-15 on a letter's instruction.
8. Compare the profile with the elimination index, locus by locus by name.
   One entry agrees at every typed locus: **DOUGLAS REEVE**.
9. `python unseal.py RR-2026-1007/case_opening.sealed` →
   `L15-NNNNN EEE SSS HHH EEE SSS HHH` (the request, then the same six
   figures as step 7), `DOUGLAS REEVE`. The case reference, wrapped as
   `L3m0n{...}`, is the flag. The name is the lead.

`solve_reference.py` does exactly this, and contains no answer (asserted:
no names, request prefix, magic or wall position in its source). Its
properties:

- **Inputs.** It works from the zip plus episode 5's flag and name. It runs
  the `unseal.py` shipped in the zip, and never imports `generate.py`,
  `package.py`, `flag_hmac` or the source-tree tool.
- **PNG reading.** It has its own PNG reader that handles all five filter
  types, at the stored depth.
- **Search.** It searches every channel, order, bit (0–15) and bit order,
  and then every two such planes XORed together (skipping pairs where
  either plane already holds a file on its own), for anything the shipped
  tool's `MAGIC` starts, and cuts each file at its header's `length`.
- **Case key.** It opens the case opening on the request number followed by
  the same six figures that opened the unit's report.
- **Provenance.** It keeps only files in masters that match the delivery
  note's SHA-256.
- **Geometry.** It reads the east wall's position from the delivery note.
  It groups the back-projected lines by exhaustive pairwise consensus
  (10 cm tolerance) and refines each group by least squares. It refuses if
  any impact stain belongs to no group.
- **Answer format.** It formats the answer from the sealed file's own
  prompt ("to the nearest ten", "three figures each").
- **Alias.** It reads "LANTERN MOTH" from Records' letter.
- **DNA.** It compares profiles by locus name and requires exactly one full
  match.

```
python solve_reference.py blood_type_<id>.zip --seal 'L3m0n{<episode 5 flag>}' [--name 'ELLIS WARREN']
flag  L3m0n{...}
lead  DOUGLAS REEVE
```

## Decoys and traps

Each trap sits on a shortcut and gives an answer that looks finished. Every
one is refused (`test_every_wrong_reading_is_refused`,
`test_the_units_report_refuses_every_wrong_reading`, and the
`test_solve_reference.py` shortcut tests).

| Shortcut | What it gives | Why it is wrong |
| --- | --- | --- |
| `strings`/`exiftool` on the masters | `L3m0n{wh4t_th3_c4m3r4_s4w}` | It is a comment added when the county re-saved the file in 2016. It is leetspeak, not 32 hex. |
| stegsolve / a Pillow LSB script | `L3m0n{h3_f3ll_0ff_th3_l4dd3r}` and "he fell off the ladder" | It sits in the eight-bit view of the altered master. |
| zsteg (`zsteg file.png`, `zsteg -a`) | The forgery's header in the north master at `b1,r,lsb,xy`; nothing at all in the east master | The forgery is the trap (below). The real report is in no single plane: blue bit 0 is it XORed with red bit 0. |
| Reading the masters with Pillow (or anything 8-bit) | Nothing sealed at all | Pillow silently drops the low byte. The data is in bit 0 of 16. |
| Trying request numbers against `case_opening.sealed` directly | Nothing | It is keyed on the request **and both points**: ~5·10^14 attempts at 2^18 scrypt without the geometry. |
| Taking the county's area of origin | It **opens the forgery**, which holds `L3m0n{sm1l3_4g41n_f0r_th3_c4m3r4}` (echoing episode 1's camera taunt), a fake request number, and a profile that is **PETER LANGLEY's** | The forgery is in the master whose hash no longer matches. The county pooled two events into one. (forged request, PETER LANGLEY) is refused. |
| Pooling all impact stains yourself | The same wrong cell, or close to it | There are two events. |
| Including cast-off and satellites, or `acos`, a reversed tail, a mirrored direction, or a mixed-up frame | A wrong cell | See the forensics section. |
| One point only, lowest first, unpadded figures | — | The prompt asks for one set per time, highest first, three figures each. |
| Reading the whole bit plane into `unseal.py` | Refused, even with the right answer | The header's `length` says where the file ends. |
| Comparing profiles column by column | Nobody, or a wrong person | The locus orders differ. |
| "He ruled it an accident" (Reeve), "he wrote the false report and re-saved the master" (Collier), or "the FIU photographer from episode 1" (Langley) | Any of the three | The roles point everywhere. Only the drops decide. |
| The index id, surname only, the alias, the decedent, anyone else in the index | — | Refused. |

## Misdirection, and threads

### New in this episode

| Name / detail | Where | What it is |
| --- | --- | --- |
| **ELLIS WARREN's death** (Sat 17 Oct 2015) | the county file | Ruled an accident. Opened as a homicide. |
| **The county's single area of origin** | county report | The pooled point at vise height. It is the trap, and the key to the forgery. |
| **NATHAN COLLIER** | county report, manifest | He wrote the pooled analysis, and his account re-saved the north master and planted the forgery and the taunts. He is complicit, **not "him"**. He is a strong red herring. |
| **PETER LANGLEY** | everywhere | The honest-turned recruit. He wrote the real report, sealed it in the masters, and confesses to taking EX-15. The forgery frames him with his own profile. Episode 1's "FIU camera 3" and the `sm1l3_f0r_th3_c4m3r4` taunt point at him too. **Cleared by the DNA.** |
| **DOUGLAS REEVE** | ruling, scene log, index | The deputy coroner who ruled it an accident. His blood was on the step before he officially arrived. He fits the list's rule: "stood in the room … afterwards, in daylight, and nobody wondered at it". **The lead for episode 7.** |
| **GORDON PELL** (landlord, rent arrears, a key) | county report | A motive red herring. He had an alibi in Reno. He is not in the index. |
| **The Courier notice** (1 Aug 2015) | county report | Warren reaching out by quoting his 2006 reference, which is the participant's own episode 2 flag. That is how the network found him (Pascoe). |
| Side characters | scene log, index | Deputy ALAN BRODIE; paramedics PAUL DRISCOLL and JOANNE MERCER; Det. ANDREA FONTAINE; criminalist LUCAS WEIR; transport EMIL STRAND; neighbour MARGARET OYELARAN. |

### From episodes 1–5

| Thread | Here |
| --- | --- |
| **Who "he" is** (ep5: Collier, Reeve or Langley) | **Resolved to DOUGLAS REEVE** by physical evidence. Langley says all three stood in all four rooms the morning after, so the list's rule alone could never decide. |
| **EX-15, the index card** (ep1: "NEVER RECEIVED … Nobody signed for it") | **Paid off.** Langley took it from beside tent 2 on a letter's instruction and left it on his car seat. By evening it was gone. |
| **FIU camera 3 / "smile for the camera"** (ep1) | **Subverted.** The obvious pointer at Langley is the frame. He is a recruit, not "him". |
| **The personal column, Irene Pascoe, "found through the personal column, August 2015"** (ep2, ep5) | **Paid off** by Warren's notice quoting his own reference. |
| **"Whether he is alive is not known"** (ep5 certificate) | **Resolved:** he died on 17 Oct 2015, five weeks after the letter. |
| **Carol Wynn, DOJ latent prints** (ep5) | Echoed: the garage's latent lifts went to DOJ, "no identifications". |
| **"Imaged instead of wiped" / kept copies** (ep3–5) | Echoed again: the county keeps masters for ever. The unit's own copies went in 2018, but the east master survived intact. |
| Tessaro, Cairns, Keller, Vivian Ashe, Voss | Not used. Ashe's fate and Voss remain open. |

Fixed facts this episode adds, for episode 7 to stay consistent with:

- **The scene.** 7 Tamarack Lane, Woodbridge (unincorporated San Joaquin
  County), a garage, 600 × 640 cm. Warren was 51, blood group O+.
- **Case numbers.** County case SJSO-15-24117, coroner SJC-15-1496, unit
  exhibit FIU-15-0381 (-01 north, -02 east).
- **The search.** Records reply RR-2026-1007 (Wed 7 Oct 2026). Case opening
  MC-2026-0226.
- **People.** The index entries and roles are as in `generate.PEOPLE`.
  Reeve is SJ-E-0141. Langley left the Bureau in 2017.
- **Dates.** The timeline above (Sun 18 – Mon 19 Oct 2015; delivery 13 Nov;
  closed 23 Nov; north master re-saved 4 Mar 2016).

## Lead handed to episode 7

```
DOUGLAS REEVE
```

Exactly that string: uppercase, one ASCII space. It is `generate.LEAD`,
identical for every participant, and is how the county's elimination index
prints the name (entry SJ-E-0141). It is one of episode 5's
`CANDIDATES`. It appears in plain text in the index and scene log, as it
must, but nothing outside the case opening says he is the one. The unit's
report never names him (asserted). To open episode 7 the same way, use the
same `unseal.py`:

```python
unseal.seal_contents(contents_zip,
                     seal=generate_flag(secret, pid, "mentalist_blood_type"),  # this episode's flag
                     name="DOUGLAS REEVE",                                      # this episode's lead
                     salt=<16 bytes, per participant>,
                     meta={"record": ..., "asks": [..., ...], "unpack_to": ...})
```

The case opening ends "Quote the reference in anything that follows from
this case". Episode 7's first prompt can be "Reference of the case opened
on Ellis Warren's death".

The series' six leads are: LANTERN MOTH, CLARA HOLLOWAY, MIRIAM TESSARO,
JUDITH CAIRNS, ELLIS WARREN, DOUGLAS REEVE.

## Flag

Per participant: `shared/flag_hmac.generate_flag(secret, participant_id,
"mentalist_blood_type")`. It appears only as the "Case reference" inside
`case_opening.sealed`, as bare 32 hex. The brief says to wrap it as
`L3m0n{...}`. It is not in the reply's plaintext, the masters (in any byte),
or the unit's or forged reports (asserted).

## Anti-agent design

Calibrated for Hard, a step above episode 5. Each stage has a shortcut
that produces a finished-looking answer:

- **Every first look lands on a decoy.** `strings` finds decoy 1,
  stegsolve finds decoy 2, zsteg finds the forgery, and Pillow sees
  nothing at all. The real data needs a 16-bit read **and** two planes
  combined, which no standard tool's automatic sweep does (checked against
  the real zsteg 0.2.14 `-a`).
- **The obvious key opens the wrong door.** The county's own figures open a
  forgery that hands over a fake request number and a profile that frames
  the man episode 1 pointed at. Telling the two sealed files apart needs
  either the provenance (hashes, the manifest) or the real answer.
- **The geometry has to be done, and done right.** It needs the classified
  impact stains only, asin not acos, the tail's direction, two walls in one
  frame, and **two** events. The pooled answer is the county's lie.
  Brute force against 2^18 scrypt is impractical without a near-correct
  analysis.
- **The DNA has to be compared properly.** That means by locus name across
  two notations, with one locus failed.
- **The flag is sealed against the answer.** Nothing is grep-able.
- **Per participant:** both areas of origin, every stain, the county's
  figure, the masters' bits and hashes, the request numbers, the salts, and
  the Courier reference. A shared answer transfers only the lead.

## Tests

`python -m pytest TheMentalist/06_Blood_Type` runs 200 tests in about 4
minutes. Most of that is scrypt, rendering the masters, and the full chain.

- **`tests/test_generate.py`** (144) covers:
  - the flag, determinism, shared vs per participant, and the unlock inputs
    against episode 5's `generate.py`;
  - the lead being one of episode 5's candidates, and the Courier reference
    being the participant's episode 2 flag;
  - the table matching the geometry (asin(W/L) against the true angle,
    direction against the true path);
  - two events on both walls;
  - **every sound reading giving both cells over 26 participants**, and
    **every wrong reading landing elsewhere** (pooling, acos, reverse,
    mirror, frame) over 12 participants;
  - the county's figure being the pooled one at vise height;
  - cast-off and satellites, nothing through the bench, and the table's
    numbering;
  - the masters: 16-bit RGB PNG, Pillow and both down-conversions seeing
    exactly the picture, OpenCV agreeing, every stain visible where the
    table puts it, an exhaustive one-plane search finding only the forgery
    (nothing in the east master), an exhaustive two-plane XOR search
    finding the report at exactly red 0 ⊕ blue 0, column by column, and
    eight-bit searches finding none, blue bit 0 alone being flat against
    the report (a one-time pad), `d`'s parity fair and kept by clamping, the
    north master having held the report as delivered and holding the
    forgery now, the eight-bit taunt, noise-like low bits, the comment,
    and the hashes against the delivery note and manifest;
  - the sealed files: opening under any typing, the `length` field, reading
    past the end being refused, the forgery opening on the county's figures
    and framing Langley, and every wrong reading refused;
  - the DNA: only Reeve agrees, the notations differ, comparing by
    position finds nobody, and the drops were there before he came;
  - the story against episodes 1, 2 and 5, name collisions, what is
    readable where, and every seal's input, cost and salt, with every wrong
    answer refused, including the request number without the points.
- **`tests/test_package.py`** (15) covers:
  - the zip contents;
  - the tool being identical to episodes 2–5;
  - the four ban lists over the brief, letter, county report, delivery note
    and every prompt;
  - no names or flags outside the seal;
  - flag-shaped strings;
  - `out_dir` hygiene.
- **`tests/test_solve_reference.py`** (35) covers:
  - end-to-end solves for two participants;
  - refusal of another participant's episode 5 flag;
  - the solver taking exactly the intended path (provenance, blob
    locations, groups matching the truth, the DNA scores);
  - an 18-participant sweep of the geometry and the DNA (including the
    forgery's profile resolving to Langley);
  - each shortcut failing: eight-bit reading finds nothing, the first looks
    find only decoys, the county's figures open only the forgery and the
    forgery leads nowhere, the true points don't open the forgery, pooling,
    column-position comparison, a one-plane-at-a-time search finding only
    the forgery, and the true request alone not opening the case;
  - **the participant's own path through the shipped `unseal.py` CLI**:
    reply, then the east sealed file cut out of red 0 ⊕ blue 0, then the
    case opening (refused on the request alone, opened on request + points);
  - solver independence, and the CLI;
  - **both chain tests:**
    - `test_chain_from_episode_5`: episode 5's packager and solver feed
      episode 6.
    - `test_full_chain_from_episode_1`: episodes 1 → 2 → 3 → 4 → 5 → 6,
      each opened only with the previous solver's output. It also checks
      that episode 2's flag reappears in the Courier notice, and that
      episodes 1–4's flags don't open episode 6.
- **`tests/test_shortcuts_closed.py`** (6) encodes the November 2026
  audit's two shortcuts as closed:
  - a numpy replica of zsteg 0.2.14's `-a` sweep (672 streams: 5 channel
    sets × `b1`–`b8` × 2 packings × 8 scan orders, plus byte mode), which
    on the **old** construction reproduces the audit's `b1,b,lsb,yx` hit,
    and on the new east master finds no 16-byte run of the report in any
    stream; zsteg's own `b1,b,lsb,yx` and `b1,r,lsb,yx`, XORed, give it back;
  - the north master: the replica lands on the forgery at `b1,r,lsb,xy`
    and nowhere else, and on none of the real report's body;
  - **the real `zsteg -a`** on the east master (skipped if zsteg is not
    installed; about 30 s): sweeps `b1,b,lsb,yx`, finds no `CBI-RECORDS`
    anywhere; plain `zsteg` on the north master finds the forgery;
  - the case opening refusing the true request number with every name in
    the index, the request with the county's figure or a 10 cm near miss,
    and opening only on request + both points + name; and the keyspace
    arithmetic (> 10^14 attempts, > 10^6 CPU-years at 2^18).

## Simplifications

- **Straight-line trajectories.** Real drops fly on parabolas, so
  straight-line area-of-origin estimates sit above the true source. Here
  the data is generated on the straight-line model the standard method
  assumes. That keeps one correct answer per method.
- **Generous, clean measurements.** The noise is light (0.6° / 0.6%). Only
  well-formed stains appear, every stain set is checked so that all sound
  methods agree, and the answer cells are 10 cm wide.
- **The pictures are illustrations.** Stains are drawn about 2.4× life size
  so that a 3 mm pixel can show them. The geometry lives in the table.
- **The 16-bit masters are built from an eight-bit render.** The low byte
  is `h + d` with small d: real sensor data would carry more noise in more
  bits.
- **ABO typing.** The title's "blood type" is served by STR typing
  (Identifiler, as a 2015 laboratory would use) and the stain types in the
  table. ABO only appears as Warren's group.
- **Rebuild portability.** The masters' bytes depend on numpy's generator,
  Pillow's resampling and zlib. A rebuild on different versions may give
  different bytes and hashes, but every build is internally consistent: the
  delivery note's hashes come from the same build.

## Unsure about (story commitments that compound)

- **Episode 6 names Red John.** The DNA puts DOUGLAS REEVE at the scene of
  Warren's death before he officially arrived, and he fits the list's rule.
  That is a strong identification. Episode 7 has to be about proving it,
  finding him, or a final twist, not about "who". If episode 7 wants a
  twist (for example Reeve being used, or a fourth man), the drops are
  hard physical evidence it will have to explain.
- **Collier is complicit, and Langley is a confessed accomplice.** Both
  are on the list as Reeve's recruits. Langley's whereabouts after 2017
  are open.
- **The network read TL-1131.** Warren's notice quoted his 2006 reference.
  For the network to recognise it via Pascoe, someone had to know that
  reference. That implies TL-1131 was eventually read, after episode 2's
  "nobody ever read them" (2006). Not stated in the participant files.
- **How Collier knew the sealed format.** Episode 7's garage letter has
  him told to "seal it on your figure, with the heading copied exactly from
  his": he was handed the heading, not Langley's way of writing it, so he
  wrote the forgery plainly into one plane. (Before the November 2026 fix
  the story was that the header was visible in a bit plane; with the XOR
  pairing it no longer is.) Not stated in episode 6's participant files.
- **Vivian Ashe** and **Harlan Voss** remain untouched.

## Included Solver

- [solve_reference.py](solve_reference.py)
