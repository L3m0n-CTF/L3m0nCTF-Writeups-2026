# Undertow — Forensic Analysis & Solution Writeup

**Challenge Name:** Undertow  
**Category:** Digital Forensics / Filesystem Analysis  
**Difficulty:** Advanced (450 pts)  
**Flag Format:** `L3M0N{...}`  

---

## Executive Summary

`nas-srv01` is a small staging Network Attached Storage (NAS) server running an `ext4` filesystem. An incident occurred where an operations script (`/srv/ops/rotate_keys.sh`) was deleted from disk, and a suspicious backup file (`/srv/ops/rotate_keys.sh.bak`) was left behind. The objective is to recover the key derivation routine used to seal the credential vault (`/srv/ops/vault.bin`) and unseal it to recover the master recovery token (the flag).

Standard undelete tools (`extundelete`, `fls`/`icat`, `ext4magic`) fail because the file's data blocks were reallocated and overwritten with pseudo-random chaff. Furthermore, the plaintext flag does not exist anywhere on the raw disk image and cannot be found with `strings` or `grep`.

However, the filesystem was mounted with the non-default **`data=journal`** mode. In `data=journal` mode, both metadata and file content are committed to the ext4 journal (inode 8) prior to disk commit. By dumping and parsing the journal, analysts can recover all three historical revisions of `rotate_keys.sh`, detect that the `.bak` file was timestomped, select the authoritative revision 3 salt, and unseal `vault.bin`.

---

## Technical Background: ext4 Journaling Internals

### The Three Journaling Modes of ext4

The Linux `ext4` filesystem employs a journal (`jbd2` - Journaling Block Device) to protect filesystem consistency against system crashes. By default, ext4 allocates a dedicated journal file (typically inode 8, sized at 16 MiB or 64 MiB depending on filesystem size).

ext4 supports three journaling modes:

1. **`data=writeback`**: Only filesystem metadata (inodes, directory blocks, block bitmaps) is journalled. Data blocks are written directly to disk without any strict ordering relative to the metadata journal commit.
2. **`data=ordered` (Default)**: Metadata is journalled, and all data blocks are written to the live filesystem before the corresponding metadata transaction commits to the journal. While this prevents uninitialized disk blocks from appearing in files after a crash, **data contents are never logged to the journal**. If a file is deleted and its blocks are overwritten, its contents are irrecoverably gone.
3. **`data=journal`**: **Both metadata and complete file data blocks are written to the journal** before being written to the live filesystem. Every write to a file first logs full data blocks inside a journal transaction.

### Why "Deleted" Files Often Survive in `data=journal`

When a file is deleted (`unlink` / `rm`):
- In the directory entry, the filename is unlinked.
- In the inode table, the file's inode `i_links_count` reaches 0, and the blocks are marked as unallocated in the block allocation bitmap.
- If new writes occur (e.g. chaff or random writes), the filesystem allocator may immediately reuse those blocks for new files, destroying the live blocks.
- **However**, in `data=journal`, every historical revision written while the mode was active was recorded inside the 16 MiB circular journal buffer. As long as subsequent journal activity does not overwrite the circular ring buffer, the complete file contents survive inside inode 8.

---

## Detailed Step-by-Step Walkthrough

### Step 1: Initial Triage and Orienting

We begin by examining the image attributes and filesystem structures without mounting it read-write (read-write mounting would trigger journal replay and potentially alter forensic artifacts):

```bash
# Decompress image
xz -d -k nas-srv01.img.xz

# Inspect filesystem superblock and parameters
debugfs -R "stats" nas-srv01.img
```

Key observations from `stats`:
- Filesystem volume name: `NASOPS`
- Block size: 4096 bytes
- Journal size: 16 MiB (allocated at Inode 8)
- Features: `ext_attr`, `resize_inode`, `dir_index`, `filetype`, `extent`, `flex_bg`, `sparse_super`, `large_file`, `huge_file`, `dir_nlink`, `extra_isize`

Next, inspect the configuration files using `debugfs` or `fls`:

```bash
debugfs -R "cat /etc/fstab" nas-srv01.img
```

Output:
```ini
# nas-srv01 data volume
# full data journalling was enabled after the 2025 power event; do not change
# this without talking to the instrumentation group first.
LABEL=NASOPS   /srv   ext4   defaults,data=journal,errors=remount-ro   0 2
```

> [!IMPORTANT]
> **Forensic Control:** Notice the mount option `data=journal`. This is the fundamental forensic clue indicating that all writes to `/srv` were duplicated into the ext4 journal block device.

Next, read the operations log:

```bash
debugfs -R "cat /var/log/ops.log" nas-srv01.img
```

Output:
```log
2026-01-14 09:02:11 ops: staged rotate_keys.sh (initial)
2026-01-21 16:40:52 ops: rotate_keys.sh updated, salt rotated (revision 2)
2026-02-03 11:18:07 ops: rotate_keys.sh updated, salt rotated (revision 3, current)
2026-02-03 11:19:40 ops: vault.bin resealed against revision 3
2026-03-05 02:11:33 sshd: accepted publickey for ops from 10.42.9.14
2026-03-05 02:12:02 sh: rm -f /srv/ops/rotate_keys.sh
2026-03-05 02:12:49 sh: dd if=/dev/urandom of=/srv/ops/.stage bs=1M
2026-03-05 02:19:05 sh: rm -f /srv/ops/.stage
2026-03-05 02:20:18 ops: (on-call) script missing, unexpected .bak present
```

The timeline reveals:
1. Three distinct script revisions were staged.
2. `vault.bin` was sealed against **revision 3**.
3. An adversary logged in, deleted `rotate_keys.sh`, wrote random chaff (`.stage`), deleted the chaff, and planted a `.bak` file.

---

### Step 2: Evaluating Potential Solutions & Deceptions

#### 1. Why Conventional Undelete Fails
Attempting recovery via `fls -d`, `extundelete`, or `ext4magic`:
- The deleted inode's block pointers were zeroed or reallocated during the `dd if=/dev/urandom of=/srv/ops/.stage` operation.
- Carving unallocated disk blocks yields random chaff bytes.

#### 2. Why `strings` for Flag Fails
Searching for the flag format:
```bash
strings nas-srv01.img | grep "L3M0N{"
```
Returns nothing. The flag is stored inside `vault.bin`, an AES-256-CBC encrypted ciphertext.

#### 3. Analyzing the Planted Decoy (`rotate_keys.sh.bak`)
Looking in `/srv/ops/`:
```bash
debugfs -R "ls -l /srv/ops" nas-srv01.img
```
There is `rotate_keys.sh.bak`. Inspect its inode metadata:
```bash
debugfs -R "stat /srv/ops/rotate_keys.sh.bak" nas-srv01.img
```

Notice the timestamps:
```text
 ctime:  Sun Oct 11 08:10:01 2026
 atime:  Sat Jan 10 08:55:00 2026
 mtime:  Sat Jan 10 08:55:00 2026
crtime:  Sun Oct 11 08:10:01 2026
```

**Timestomping Detection:**
- `mtime` and `atime` claim the file was modified in January 2026.
- `crtime` (file creation birth time) and `ctime` (metadata change time) are from the incident date in October 2026.
- In Linux ext4, the `touch` utility can forge `mtime` and `atime`, but cannot modify `crtime` (which is managed exclusively by the kernel upon inode allocation).
- A file cannot be modified before it was created (`crtime > mtime`). Therefore, `rotate_keys.sh.bak` is a timestomped plant. Furthermore, trying its salt against `vault.bin` fails.

#### 4. The Second Decoy: Asset Tag Ambiguity
Inspecting `/srv/ops/asset_tag.txt`:
```bash
debugfs -R "cat /srv/ops/asset_tag.txt" nas-srv01.img
```
Output:
```text
nas-srv01 asset record
----------------------
Rack-Asset:      ASSET-E80EE6DB
Chassis-Serial:  INSTR-EE2F-2BCFD0
Warranty:        expired
Location:        Instrumentation lab, rack B, U14
```
There are two serial-like identifiers. As seen in the script template, the unseal procedure strictly queries `grep '^Chassis-Serial:'`. Using `Rack-Asset` will produce an invalid key.

---

### Step 3: Journal Recovery & Revision Ordering

To inspect the ext4 journal (inode 8), we can either dump the descriptor and data blocks via `debugfs logdump` or dump inode 8 directly.

#### Method 1: `debugfs logdump`
```bash
debugfs -R "logdump -acO" nas-srv01.img > journal_dump.txt
```
- `-a`: Dump all descriptor blocks.
- `-c`: Print data block contents associated with descriptors.
- `-O`: Display checkpointed transactions (historical transactions already written to disk).

Searching `journal_dump.txt` for `SALT=`:
```bash
grep -C 2 "SALT=" journal_dump.txt
```
We see three successive revisions of the script:
```sh
SALT="f4f93a271a5bb206cb5cee4f"   # Revision 1
SALT="b5f9160cc6b5edd84347f1a4"   # Revision 2
SALT="cb41263a47bf9f9ae3843005"   # Revision 3 (Authoritative)
```

#### Method 2: Direct Inode Dump
We can dump inode 8 directly to extract the raw journal:
```bash
debugfs -R "dump <8> journal.raw" nas-srv01.img
strings journal.raw | grep "SALT="
```
This extracts the exact three salts in chronological order.

---

### Step 4: Key Derivation and Vault Decryption

From the recovered script body:
```sh
HOST="$(cat /etc/hostname | tr -d '\n')"
SERIAL="$(grep '^Chassis-Serial:' /srv/ops/asset_tag.txt | awk '{print $2}')"
SALT="cb41263a47bf9f9ae3843005"

KEY="$(printf '%s:%s:%s' "$HOST" "$SERIAL" "$SALT" | sha256sum | cut -c1-64)"
IV="$(printf '%s' "$SERIAL" | md5sum | cut -c1-32)"

openssl enc -d -aes-256-cbc -K "$KEY" -iv "$IV" \
        -in /srv/ops/vault.bin -out /tmp/vault.txt
```

Extract the host identity:
```bash
debugfs -R "cat /etc/hostname" nas-srv01.img
# nas-srv01.instr.englab
```

Compute the cryptographic parameters:
- `HOST`: `nas-srv01.instr.englab`
- `SERIAL`: `INSTR-EE2F-2BCFD0`
- `SALT`: `cb41263a47bf9f9ae3843005`
- `KEY`: `sha256("nas-srv01.instr.englab:INSTR-EE2F-2BCFD0:cb41263a47bf9f9ae3843005")`
- `IV`: `md5("INSTR-EE2F-2BCFD0")`

Decrypt the vault:
```bash
# Dump vault.bin from image
debugfs -R "dump /srv/ops/vault.bin /tmp/vault.bin" nas-srv01.img

# Perform decryption
KEY=$(printf '%s:%s:%s' "nas-srv01.instr.englab" "INSTR-EE2F-2BCFD0" "cb41263a47bf9f9ae3843005" | sha256sum | awk '{print $1}')
IV=$(printf '%s' "INSTR-EE2F-2BCFD0" | md5sum | awk '{print $1}')

openssl enc -d -aes-256-cbc -K "$KEY" -iv "$IV" -in /tmp/vault.bin
```

Output:
```text
nas-srv01 credential vault
--------------------------
smtp relay ......... relay.instr.englab:587
backup account ..... svc-backup
recovery token ..... L3M0N{the_journal_remembers_what_you_deleted_e6ad3b7f}
```

The recovery token is the flag!

---

## Automated Solve

Run the provided reference solve script in `solution/`:
```bash
python3 solution/solve.py chal/nas-srv01.img
```
Or with bash:
```bash
./solution/solve.sh chal/nas-srv01.img
```

## Included Solver

- [solve.py](solve.py), [solve.sh](solve.sh)
