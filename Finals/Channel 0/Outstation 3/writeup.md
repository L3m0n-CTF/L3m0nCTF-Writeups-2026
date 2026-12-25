# Writeup - OutStation-3 (outstation-3)

**Category: ot-proto | Difficulty: medium | Author: Espilon - @Eun0us**

## The device

An outdoor RTU "OutStation-3" exposes a **DNP3 (IEEE 1815)** slave on
**TCP/20000**. Link addresses: outstation = 3, master = 1. The handout states it
ships **without Secure Authentication** (neither v2 nor v5): it is a deployment
choice, and it is the whole flaw.

## The intended flaw

DNP3 without Secure Authentication does **not** authenticate the master: the
outstation serves the application layer to anyone who forges valid frames. There
is no aggregate challenge, no Update Key, no authentication function. An
un-enrolled "master" therefore gets a full application read.

The flag is not in the "process" points. It lives in an **Octet String point
(group 110), index 100**, left by the factory as a diagnostic register and
**assigned to no class**. As a result, a Class 0 poll never returns it; it is
reachable only by a read **explicitly targeting group 110**. The vendor datasheet
documents its existence ("factory reserved, outside Class 0") - reserved is not
protected.

## The real difficulty: building the stack by hand

There is no DNP3 library provided. You must stack three layers inside the TCP
segment and, above all, compute the **CRC-DNP** correctly, or every frame is
silently rejected.

### Link layer

```
0x05 0x64 | LEN | CTRL | DEST(2 LE) | SRC(2 LE) | CRC(2 LE)
then user data in BLOCKS of 16 bytes, each block followed by its CRC.
```

- `LEN` = number of bytes after `LEN`, CRCs excluded = 5 (CTRL+DEST+SRC) + size
  of the transport/application data.
- The first CRC covers the 8 header bytes. Then each block of <= 16 data bytes
  carries its own CRC.
- Master request: `CTRL = 0xC4` (DIR=1, PRM=1, FC=4 Unconfirmed User Data).
  Outstation reply: `CTRL = 0x44`.

### CRC-16/DNP

`poly = 0x3D65`, `init = 0x0000`, reflected input/output, `xorout = 0xFFFF`,
transmitted little-endian. In practice: an LSB-first loop with the mirrored
polynomial `0xA6BC`, then complement.

```python
def crc_dnp(data):
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA6BC if (crc & 1) else (crc >> 1)
    return (~crc) & 0xFFFF
# check vector: crc_dnp(b"123456789") == 0xEA82
```

### Transport layer

One byte at the head of the user data: `FIR | FIN | SEQ`. The message fits in a
single segment -> `0xC0` (FIR=1, FIN=1).

### Application layer

```
APP_CTRL | FUNC | object header(s) (GROUP | VAR | QUALIFIER | RANGE)
```

- `FUNC = 0x01` (READ), `APP_CTRL = 0xC0 | seq`.
- Qualifier `0x06` = "all objects" (no range field); `0x00` = 8-bit range
  (start, stop).

## The solve chain

1. **Poll Class 0**: `READ` of a `g60 v1` object, qualifier `0x06`. The device
   replies `0x81` with the benign binaries (g1) and analogs (g30) - **with no
   authentication at all**. That is the proof of the flaw.
2. **Targeted read of group 110**: `READ` of a `g110 v0` object, qualifier
   `0x06` ("all octet-strings"). Since the only g110 point is index 100, it drops
   out. (Equivalent variant: qualifier `0x00`, range 100->100.)
3. **Reassemble**: the response carries `g110 vN`, where `N` (the variation) is
   the exact length of the string. Read N bytes, decode as ASCII:

   ```
   L3m0n{...}
   ```

The content **is** the raw ASCII flag: the difficulty was the DNP3 stack and the
CRC, not any obfuscation.

## Why there is no shortcut

- The g110/100 point is in **no** class: neither the Class 0 poll nor Class
  1/2/3 (g60 v2/3/4) return it.
- **Only READ (0x01)** is served. WRITE, DIRECT OPERATE, RESTART, unsolicited ->
  IIN "function not supported", without ever touching the point.
- The database is a dictionary of indexed points, not raw memory: a wide or
  malformed range on g110 returns at most the single existing point, never an
  arbitrary slice.
- The flag is not on disk, not in an image layer, not in a log: it is supplied at
  run time, loaded once into the g110/100 point, then wiped from the environment.

## Fix

Deploy **Secure Authentication v5** (IEEE 1815-2012, section 7): aggregate
challenge authentication on critical functions, managed Update Keys, and above
all do not expose a cleartext DNP3 outstation on a reachable network. A
"factory reserved" register is only protected if it is truly inaccessible, not
merely undocumented.

---

*Challenge by Espilon.*

## Included Solver

- [solve.py](solve.py)
