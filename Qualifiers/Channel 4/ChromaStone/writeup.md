# The Chromastone Investigation

**Category:** Forensics
**Difficulty:** Medium
**Points:** 400–500

## Challenge Description (for players)

> During the intergalactic war triggered by the theft of the Chromastone
> crystal from Petropia, four Plumber investigation teams were deployed.
> Groups 1 and 4 filed their intel safely. Kevin 11 — a traitor inside
> Group 3 — intercepted Group 2's transmission and deleted all of Group 3's
> archived files before being apprehended. The only hope of finding the
> crystal lies in forensic recovery of the backup disk image.

---

## HOW TO CHANGE THE FLAG

Open `build.py` and edit **one line**:

```python
FLAG = "L3m0n{1f8abb7f1a399867dbafb7750bfd787a}"
```

Then rebuild everything:

```bash
python3 build.py
python3 solve.py   # verify the full chain
```

The build script regenerates every file from scratch — the encrypted
`tetrax_shard.dat`, all alien decoy files, `app.log`, `config.json`,
`README.txt`, and the full disk image. You never need to touch anything
else.

---

## Folder Structure

| File | Give to players? | Purpose |
|---|---|---|
| `omnitrix_backup.img` | ✅ Yes | 32MB FAT16 disk image (the backup snapshot) |
| `README.txt` | ✅ Yes | Scenario + instructions |
| `app.log` | ✅ Yes | Full timeline log |
| `config.json` | ✅ Yes | Key derivation info |
| `build.py` | ❌ No | **Single control point — edit FLAG here** |
| `solve.py` | ❌ No | Full reference solution |
| `README_author.md` | ❌ No | This file |
| `tetrax_shard.dat` | ❌ No | Pre-encryption source (for reference) |

Only `omnitrix_backup.img`, `README.txt`, `app.log`, and `config.json`
go to players. The image already contains copies of `app.log` and
`config.json` internally, but providing them as standalone files means
players don't need a tool just to read the logs.

---

## Theme Design — Ben 10 Universe

### The four groups

| Group | Status | Files on Disk |
|---|---|---|
| Group 1 (Heatblast, Four Arms, Ghostfreak, Wildmutt, Stinkfly, Ripjaws, Wildvine, Eye Guy, Grey Matter, XLR8) | SECURED | ✅ Visible |
| Group 2 (Diamondhead, XLR8, Humungousaur, Jetray, Big Chill, Chromastone, Lodestar, Brainstorm, Echo Echo, Goop) | PERMANENTLY LOST | ❌ Never on disk |
| Group 3 (Tetrax Shard, Swampfire, Spidermonkey, Armodrillo, Rath, Cannonbolt, Upgrade, Spitter, Buzzshock, Nanomech, Kevin 11) | DELETED — RECOVERABLE | ⚠️ Deleted, clusters intact |
| Group 4 (Gravattack, Pesky Dust, The Worst, Kickin Hawk, Molestache, Astrodactyl, Atomix, Whampire, Buzzshock G4, Mole-Stache) | SECURED | ✅ Visible |

### Why Group 2 is simply absent

Group 2 was never on this backup disk — Kevin 11 intercepted and
destroyed their transmission before it reached the archive system.
This avoids the complexity of making Group 2's data truly
unrecoverable on-disk (since FAT deletion preserves clusters). The
story justifies the absence cleanly.

### Kevin 11's own file

`kevin_11.dat` is one of the 11 deleted Group 3 files. When recovered
and read, it contains a "confession" that also serves as a hint —
telling players that Tetrax Shard knew the coordinates, and that
filesystem deletion doesn't erase data. This is an intentional
in-universe breadcrumb.

### Why only `tetrax_shard.dat` is encrypted

All other Group 3 files are plain text (readable once recovered).
Only `tetrax_shard.dat` is XOR-encrypted — justified in the story
because Tetrax Shard, a Petrosapien, personally encrypted his own
transmission for maximum security. This makes the decryption step
feel earned and targeted, not arbitrary.

---

## How the Disk Image Was Built

FAT16 filesystem, entirely with `mtools` — no root access needed:

```bash
dd if=/dev/zero of=omnitrix_backup.img bs=1M count=32
mkfs.vfat -F 16 -n PLUMBER01 omnitrix_backup.img

# Group 1 + Group 4 (stay visible)
mcopy -i omnitrix_backup.img <file> ::<file>  # × 20 files

# Group 3 (tetrax_shard.dat first for earliest cluster)
mcopy -i omnitrix_backup.img tetrax_shard.dat ::tetrax_shard.dat
mcopy -i omnitrix_backup.img <other group3 files>

# Evidence files
mcopy -i omnitrix_backup.img app.log ::app.log
mcopy -i omnitrix_backup.img config.json ::config.json

# Kevin 11's sabotage (mdel marks 0xE5, cluster data untouched)
mdel -i omnitrix_backup.img ::tetrax_shard.dat
mdel -i omnitrix_backup.img ::<each group3 file>
```

**Why `tetrax_shard.dat` is copied first in Group 3:** It gets the
earliest cluster number, which makes it the first thing a forensic
scanner finds when it sweeps from the beginning of the data region.
This isn't strictly necessary but is good practice for ensuring the
target file has a clean, uncontested cluster.

**Verified independently:** Sleuth Kit's `fls -r` confirmed all 11
Group 3 files as recoverable (marked `*`), and `icat` extracted
`tetrax_shard.dat` byte-for-byte identical to the pre-deletion
original.

---

## The Key Derivation

`config.json` contains:

```json
"stolen_artifact": "Chromastone-Crystal",
"origin_planet": "Petropia",
"key_derivation": "concat(stolen_artifact, origin_planet) — no separator, no hashing"
```

Key = `"Chromastone-Crystal"` + `"Petropia"` = `"Chromastone-CrystalPetropia"` (27 bytes)

Repeating-key XOR with this 27-byte key decrypts the 1280-byte
`tetrax_shard.dat`. The key is thematically tied to the mission —
the stolen artifact and its home planet — so it feels like a natural
part of the investigation rather than an arbitrary puzzle element.

---

## The Planted Contradiction (`app.log`)

This is the first reasoning puzzle:

```
08:00:27  Group 3 archive complete. Files secured: 11/11
          ← backup finished here

08:05:17  Kevin 11 initiating mass deletion on Group 3 files
          ← sabotage happened here — 5 minutes AFTER backup completed
```

Players who reconstruct this timeline immediately know Group 3's
data was captured before it was deleted, justifying the forensic
recovery step.

The log also contains two explicit hints for players who get stuck:

```
[SECURITY] NOTE: Standard FAT filesystem deletion applied.
[SECURITY] NOTE: Data clusters have NOT been overwritten.
           Forensic recovery may be possible.
```

These hints are in-universe (a security system logging its own
observations), so they don't feel out of place.

---

## Intended Solve Path

```
1. Read README.txt
   → understand the mission: recover tetrax_shard.dat

2. Read app.log → reconstruct timeline
   → Group 3 archived at 08:00:27
   → Kevin 11's deletion at 08:05:17 (5 min later)
   → deletion happened AFTER backup → data IS on the disk

3. Inspect omnitrix_backup.img
   (do NOT double-click on Windows — raw FAT16, not ISO)
   → 20 files visible: Group 1 + Group 4
   → ALL Group 3 files missing from active listing

4. Recover deleted Group 3 files using forensic tool:
   TestDisk → Advanced → Undelete
   OR:
   fls -r omnitrix_backup.img        (shows * for deleted)
   icat omnitrix_backup.img 44 > tetrax_shard_recovered.dat
   OR: Autopsy (GUI front-end for Sleuth Kit)

5. Read the 9 plain-text Group 3 files:
   → most reference Tetrax Shard as holding full intel
   → kevin_11.dat "confession" confirms tetrax_shard.dat is the target

6. Inspect tetrax_shard_recovered.dat
   → raw binary, not readable → must be encrypted

7. Read config.json → find encryption block
   → key = concat(stolen_artifact, origin_planet)
   → key = "Chromastone-Crystal" + "Petropia"
   → key = "Chromastone-CrystalPetropia"

8. XOR-decrypt tetrax_shard.dat with that 27-byte repeating key

9. Read the decrypted message → find RECOVERY AUTHORIZATION CODE

10. FLAG: L3m0n{1f8abb7f1a399867dbafb7750bfd787a}
```

---

## Reference Solution

See `solve.py` for the full automated chain. Condensed:

```python
import json

config = json.load(open("config.json"))
hq  = config["plumber_hq"]
key = (hq["stolen_artifact"] + hq["origin_planet"]).encode()

ciphertext = open("tetrax_shard_recovered.dat", "rb").read()
plaintext  = bytes(b ^ key[i % len(key)] for i, b in enumerate(ciphertext))
print(plaintext.decode())  # flag is inside the message
```

---

## Hint Progression (optional, for scoring tiers)

- **Hint 1 (–25 pts):** "Read the timestamps in `app.log` very carefully.
  When did the backup finish, and when did Kevin 11 start deleting?"
- **Hint 2 (–50 pts):** "Filesystem deletion marks a directory entry —
  it does not erase cluster data. What tools can undelete files from a
  FAT disk image?"
- **Hint 3 (–75 pts):** "Once you recover `tetrax_shard.dat`, it won't be
  plain text. Check `config.json`'s encryption block — it tells you
  exactly how the key was derived."

---

## Flag

```
L3m0n{1f8abb7f1a399867dbafb7750bfd787a}
```

Run the [reference solver](solve.py) with `python solve.py` from a directory containing the original `omnitrix_backup.img`, `app.log`, and `config.json`.
