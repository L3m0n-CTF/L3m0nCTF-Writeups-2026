# Solution — 01-flash-forensics: Flash Forensics

> **Spoilers:** this file contains the full solution and the flag.

- **Difficulty:** Medium
- **Weakness:** Data left on flash after deletion; secrets stored XOR-"obfuscated" in a raw partition; data hidden among decoys in NVS.
- **Tools:** `file`, `strings`, `xxd`, `dd`, `gen_esp32part.py`, `nvs_tool.py` (ESP-IDF), CyberChef (or `perl`) for XOR. No custom code needed.

## Flag

```text
L3m0n{fl4sh_f0r3ns1cs_g0t_pwn3d}
```

The flag is split in three pieces, one per storage area.

## Steps

### 1. First look
```bash
file artifact.bin                       # data
strings -t x -n 6 artifact.bin | less   # interesting: nvs, storage, secrets, /flag_part1.txt
binwalk artifact.bin                    # optional: a raw flash dump has no standard container, so little is extracted
```
`strings` already shows the partition names (`nvs`, `storage`, `secrets`) and a file name `/flag_part1.txt`.

### 2. Read the partition table (offset 0x8000)
A partition table is 0xC00 bytes at 0x8000; entries start with `AA 50`.
```bash
dd if=artifact.bin of=pt.bin bs=1 skip=$((0x8000)) count=$((0xC00))
python3 gen_esp32part.py pt.bin         # from ESP-IDF: components/partition_table/
```
Result:
```text
nvs,      data, nvs,     0x9000,   24K
phy_init, data, phy,     0xf000,   4K
factory,  app,  factory, 0x10000,  1M      <- the app: wiped (all 0xFF), nothing here
storage,  data, spiffs,  0x110000, 192K
secrets,  data, 64,      0x140000, 4K      <- custom raw partition (subtype 0x40)
```
(Without ESP-IDF: `xxd -s 0x8000 -l 192 artifact.bin` and decode the entries by hand.)

### 3. Piece 1 — deleted SPIFFS file
SPIFFS marks a deleted file but does not erase its flash pages.
```bash
strings -t x -n 6 artifact.bin | grep L3m0n
# 110304 |L3m0n{fl4sh_
```
Piece 1 = `L3m0n{fl4sh_` (inside the `storage` partition, 0x110000+).

### 4. Piece 2 — raw partition, single-byte XOR
```bash
xxd -s 0x140000 -l 16 artifact.bin
# 3c6a 2869 3429 6b39 2905 ffff ...     (10 data bytes, then erased 0xFF)
```
Apply the single-byte XOR mask `0x5A` to the ten data bytes in the supplied image.
```bash
xxd -s 0x140000 -l 10 -p artifact.bin | xxd -r -p | \
  perl -e 'undef $/; $_=<STDIN>; print $_ ^ ("\x5a" x length($_)), "\n"'
# f0r3ns1cs_
```

### 5. Piece 3 — NVS (offset 0x9000, 24 KB)
```bash
dd if=artifact.bin of=nvs.bin bs=1 skip=$((0x9000)) count=$((0x6000))
python3 nvs_tool.py -d minimal nvs.bin   # from ESP-IDF: components/nvs_flash/nvs_partition_tool/
```
Output (decoys interleaved):
```text
sysconf:c00 = 103      sysconf:retry_cnt = 16
sysconf:c01 = 48       sysconf:boot_mode = 17
sysconf:c02 = 116 ...  (decoys: wifi_ch, tz_off, log_lvl, hb_sec, adc_cal, pwm_duty, sens_id, fw_slot)
sysconf:c09 = 125
```
Keep only keys `c00`..`c09` in order: `103 48 116 95 112 119 110 51 100 125` → CyberChef *From Decimal* → `g0t_pwn3d}`.

### 6. Assemble
`L3m0n{fl4sh_` + `f0r3ns1cs_` + `g0t_pwn3d}` = **`L3m0n{fl4sh_f0r3ns1cs_g0t_pwn3d}`**

## Mitigation
Flash encryption + secure NVS; erase (not just delete) sensitive files; never rely on XOR/obfuscation.
