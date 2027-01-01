# pollen_hive

**Category** Hardware

**Difficulty label in the board export** Hard

# pollen-hive (hardware / BLE)

Pollen is a smart beehive monitor. It exposes a BLE GATT server; for this
challenge it's tunnelled over plain TCP (`nc HOST PORT`) instead of needing
real BLE hardware — each line you send is one GATT operation as JSON, and
each line you get back is the response.

## Device manual (excerpt)

**Supported operations** (one JSON object per line):

- `{"op": "bond", "pin": "123456"}` — pair with the hive's 6-digit PIN
  (shown once on the device's physical screen at setup time; not available
  over the air). 3 attempts, then the connection closes.
- `{"op": "read", "uuid": "<UUID>"}` — read a characteristic by its 16-bit
  UUID.

**Characteristics:**

| UUID   | Name           | Notes                          |
|--------|----------------|---------------------------------|
| `2A00` | Device Name    | standard GATT UUID, public      |
| `2A19` | Battery Level  | standard GATT UUID, public      |
| `1234` | Hive Temp Log  | custom, public telemetry        |
| `FEED` | Admin Config   | custom, **requires bonding**    |

UUIDs above are written the way the firmware logs them; the GATT layer
accepts the standard hex representations for 16-bit characteristic UUIDs.

[Solution](writeup.md).
