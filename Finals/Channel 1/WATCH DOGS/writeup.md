# WATCH DOGS — Author Writeup

**Category:** OSINT  **Flag:** `L3m0n{The_Foyer_Café}`

## Summary

Players receive a smartwatch GPX trace (`morning_run.gpx`) from the Blume CEO's morning run across downtown Chicago and an internal Blume Corporate Security memo (`desc.txt`). Inside the telemetry, four brief intervals drop to zero cadence while timestamps advance at stationary coordinates. Plotting those four stops and intersecting the diagonals (`P1–P3` and `P2–P4`) lands on `(41.880200, -87.640400)` in the café-dense West Loop / Loop border. Looking up that exact coordinate on Google Maps / OpenStreetMap identifies **The Foyer Café** (`525 W Monroe St, Chicago, IL 60661`), yielding the flag `L3m0n{The_Foyer_Café}`.

## Files players receive

- `Challenge_files/morning_run.gpx` — Smartwatch GPX trackpoints with heart rate and cadence extensions.
- `Challenge_files/desc.txt` — Blume Corporate Security memo explaining the CEO leak context and flag format.

## Step 1 — Telemetry triage

Find where the runner stood still by inspecting `<gpxtpx:cad>0</gpxtpx:cad>` or `<gpxtpx:course>` in `morning_run.gpx`:

```bash
grep -c '<gpxtpx:cad>0</gpxtpx:cad>' morning_run.gpx
# 42
```

Those 42 zero-cadence points cluster into four stationary pauses (27–36 seconds each) at the corners of a wide ~2 km × 1.8 km circuit across River North, Fulton Market, Near West, and South Loop. Crucially, `<gpxtpx:course>` (compass bearing in degrees from true north) is **only** logged during these four pauses, each pointing inward toward the same target:

| Stop | Area | Duration | Mean coordinate | Bearing (`course`) |
|---|---|---|---|---|
| P1 | River North | 30 s | 41.890200, -87.630400 | 216.6° |
| P2 | Fulton Market | 36 s | 41.888600, -87.652400 | 133.2° |
| P3 | Near West | 27 s | 41.872400, -87.648200 | 36.6° |
| P4 | South Loop | 33 s | 41.873060, -87.630200 | 313.3° |

## Step 2 — Bearing / X intersection

Projecting the four compass bearings from `P1–P4` (or equivalently intersecting opposite diagonals `P1–P3` and `P2–P4`) converges at:

```text
X = 41.880200, -87.640400
```

## Step 3 — Chicago GEOINT lookup

The bounding box spans hundreds of cafés across downtown Chicago, making brute-guessing impractical. Searching `(41.880200, -87.640400)` on Google Maps or OpenStreetMap points directly to **525 W Monroe St, Chicago, IL 60661** — **The Foyer Café** (a lower-profile neighborhood café rather than a top-ranked chain/landmark).

Formatting the café name as specified (`L3m0n{Cafe_Name}`):

```text
L3m0n{The_Foyer_Café}
```

## Verification

From `solution/`:

```bash
python3 solve.py ../Challenge_files/morning_run.gpx
```

[Published author writeup](https://github.com/Sarveshwaran-R/CTF-Writeups/blob/main/L3m0nCTF2026/WATCH%20DOGS.md)
