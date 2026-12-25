# pollen-hive (hardware / exotic protocol, difficulty: easy-medium)

**Flag:** `L3m0nCTF{c4se_1ns3ns1t1v3_lookup_c4se_s3ns1t1v3_gu4rd_7c3a0e4b}`
(this is the one flag every instance of this challenge uses)

## Summary
A BLE GATT server (emulated over plain TCP) normalizes characteristic
UUIDs to uppercase for lookup, but checks the raw, un-normalized input
against its protected-characteristic set. Requesting the admin
characteristic in any case other than its canonical uppercase form
resolves to the same characteristic but skips the authorization check
entirely.

## Approach
1. `nc` in, read the device manual's characteristic table — `FEED` is
   "Admin Config", marked as requiring bonding.
2. Try `{"op": "read", "uuid": "FEED"}` → denied (confirms it's
   genuinely gated on *something*).
3. Try `{"op": "read", "uuid": "feed"}` (lowercase, or any other casing)
   → same characteristic, no auth check applied → flag.

## Key insight
```python
char = CHARACTERISTICS.get(uuid_in.upper())      # normalized lookup
if uuid_in in PROTECTED and not session.bonded:  # NOT normalized
```
The lookup was fixed to be case-insensitive (a genuine BLE GATT
requirement — 16-bit UUIDs really are case-insensitive per spec), but the
authorization check against `PROTECTED` still compares the raw input. A
request for `feed` resolves to the exact same characteristic as `FEED`
via the normalized lookup, but `"feed" not in {"FEED"}` lets it sail past
the check that's supposed to gate it.

The bonding PIN flow is a complete red herring — a real random 6-digit
PIN, never leaked anywhere, 3 attempts then disconnect. It's there so
players don't assume "no auth at all" and instead have to notice the
inconsistency between the device manual's (true) claim that UUIDs are
case-insensitive and the fact that case visibly changes behavior on
exactly one characteristic.

## Tools
- Plain TCP + newline-delimited JSON, no special tooling needed —
  `nc HOST PORT` and type JSON lines by hand, or script it with the
  stdlib `socket`/`json` modules (see `solve/solve.py`).

---

### Independent review follow-ups applied
- The device manual originally spelled out "`FEED`, `feed`, and `FeEd`
  all refer to the same characteristic" right next to the admin
  characteristic row — that's the exploit, handed over for free.
  Reworded to a neutral statement that doesn't name case-insensitivity
  explicitly; players now have to notice the UUID-casing angle
  themselves.
- The PIN brute-force path (random 6-digit, 3 tries/connection, but
  unlimited reconnection) is now throttled with a per-source-IP cooldown
  after a connection burns its 3 attempts, so it can't be ground down
  across many short-lived connections against a shared instance. It was
  never actually solvable this way (impractical, ~333k connections on
  average) but the cooldown removes the theoretical concern for free.

## Included Solver

- [solve.py](solve.py)
