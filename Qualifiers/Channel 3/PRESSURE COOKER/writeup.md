# PRESSURE COOKER — Complete Solution Walkthrough

This document outlines both the **Manual Solve Process** (triage and proof-of-concept) and the **Automated Python Solve** (complete 100-level traversal).

---

## 1. Solve Progression Overview

1. Start with the player release package `pressure-cooker.zip`.
2. Extract the outer archive once, yielding `chall.md` and `pressure.zip`.
3. Read `chall.md` to understand the incident scenario.
4. Safely inspect `pressure.zip` without full disk detonation.
5. Identify the discovery marker: ZIP comment `X-Pressure-Chain: active` (and corroborating log in `logs/audit.log`).
6. Identify the next nested ZIP member (e.g. `diagnostics/spool_batch_95fe.zip`).
7. Inspect the next ZIP and observe the repeating recursive pattern.
8. Automate the chain traversal using a Python script.
9. Track recursion depth from 1 to 100.
10. At depth 100, observe the absence of downstream ZIP archives and presence of `final/flag.txt`.
11. Read `final/flag.txt` to recover the flag.

---

## 2. Manual Solve (Triage & First Layers)

### Step 1: Unpack Player Release
```bash
unzip dist/pressure-cooker.zip
cd pressure-cooker
ls -la
```
Members found:
- `chall.md`
- `pressure.zip`

### Step 2: Inspect First Archive (Level 1)
Instead of extracting `pressure.zip`, list its members safely:
```bash
zipinfo pressure.zip
```
Output:
```
Archive:  pressure.zip
Zip file size: 426750 bytes, number of entries: 7
-rw-r--r--  3.0 unx    16927 tx defN 80-Jan-01 00:00 cache/blob_f626.dat
-rw-r--r--  3.0 unx     1557 tx defN 80-Jan-01 00:00 diagnostics/node_diag_a046.log
-rw-r--r--  3.0 unx   422649 bx defN 80-Jan-01 00:00 diagnostics/spool_batch_95fe.zip
-rw-r--r--  3.0 unx      302 tx defN 80-Jan-01 00:00 logs/audit.log
-rw-r--r--  3.0 unx     2965 tx defN 80-Jan-01 00:00 logs/system.log
-rw-r--r--  3.0 unx      936 tx defN 80-Jan-01 00:00 reports/pipeline_status.json
-rw-r--r--  3.0 unx     1703 tx defN 80-Jan-01 00:00 telemetry/metrics.csv
7 files, 447039 bytes uncompressed, 425854 bytes compressed:  4.7%
```
Notice `diagnostics/spool_batch_95fe.zip`.

Inspect the ZIP comment:
```python
import zipfile
zf = zipfile.ZipFile("pressure.zip")
print("Comment:", zf.comment)
# Output: Comment: b'X-Pressure-Chain: active'
```

Inspect `logs/audit.log`:
```python
print(zf.read("logs/audit.log").decode())
```
Output:
```
[INIT] Worker node stage 001 initialized.
[AUDIT] Verified sandbox constraints for container 001.
[AUDIT] Checkpoint validated. Next sub-archive container staged.
[SYSTEM] Pipeline downstream target -> diagnostics/spool_batch_95fe.zip (status=ACTIVE)
[INFO] Storage allocation check: pass (layer 001).
```

### Step 3: Inspect Level 2
Read the bytes of `diagnostics/spool_batch_95fe.zip` in memory:
```python
import io
sub_bytes = zf.read("diagnostics/spool_batch_95fe.zip")
sub_zf = zipfile.ZipFile(io.BytesIO(sub_bytes))
print(sub_zf.namelist())
print("Comment:", sub_zf.comment)
```
Output:
```
['cache/system_export_1222.zip', 'cache/blob_7e0c.dat', 'diagnostics/node_diag_e87f.log', ...]
Comment: b'X-Pressure-Chain: active'
```
Level 2 contains `cache/system_export_1222.zip`! The recursive nested pattern is confirmed.

---

## 3. Automated Python Solve

Since the pattern repeats across 100 levels, we automate the traversal in memory using `io.BytesIO`:

```python
#!/usr/bin/env python3
import io
import sys
import zipfile

CHAIN_COMMENT = b"X-Pressure-Chain: active"

def solve_challenge(zip_path):
    with open(zip_path, "rb") as f:
        data = f.read()

    depth = 0
    while True:
        depth += 1
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            # Check for terminal target
            if "final/flag.txt" in zf.namelist():
                flag = zf.read("final/flag.txt").decode("utf-8").strip()
                print(f"[+] Reached final stage at depth {depth}!")
                print(f"[+] FLAG: {flag}")
                return flag

            # Find next active ZIP
            next_name = None
            next_data = None
            for name in zf.namelist():
                if name.endswith(".zip"):
                    candidate = zf.read(name)
                    try:
                        with zipfile.ZipFile(io.BytesIO(candidate), "r") as sub:
                            if sub.comment == CHAIN_COMMENT:
                                next_name = name
                                next_data = candidate
                                break
                    except Exception:
                        continue

            if not next_data:
                raise RuntimeError(f"Depth {depth}: no downstream active archive found.")

            print(f"Depth {depth:3d} -> extracted next stage: {next_name}")
            data = next_data

if __name__ == "__main__":
    solve_challenge("pressure.zip")
```

Execution output:
```
Depth   1 -> extracted next stage: diagnostics/spool_batch_95fe.zip
Depth   2 -> extracted next stage: cache/system_export_1222.zip
Depth   3 -> extracted next stage: data/spool_batch_2d4c.zip
...
Depth  98 -> extracted next stage: archive/spool_batch_4c0e.zip
Depth  99 -> extracted next stage: reports/spool_batch_a2f4.zip
[+] Reached final stage at depth 100!
[+] FLAG: L3m0n{53bdc987084ccf0ec7747fc9edee1b12}
```

## Solver

- [solve.py](solve.py)
