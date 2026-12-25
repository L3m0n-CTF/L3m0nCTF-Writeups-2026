# im_steve

**Original title:** MC GEO-TRACKER · **Category:** Misc · **Author:** Kenin

## Overview

Players are shown 15 screenshots taken in the **Hermitcraft Season 10** Minecraft world and asked to locate the screenshot positions (`X`, `Z`) in the overworld.

- The web backend (`POST /api/verify`) accepts a guess as correct if both `X` and `Z` are within **±1 block** of the target coordinates.
- Incorrect guesses trigger a per-session **10-second cooldown**.
- Completing **10 unique screenshot locations** unlocks `GET /api/flag`, which returns the configured instance `FLAG` environment variable (reference flag: `L3m0n{m1n3cr4ft_g30gu3ssr_m4st3r}`).

## World references & coordinate key

World and isometric map references are recorded in [link.txt](link.txt):

- Isometric map viewer: `https://maps.hermitcraft.dinip.pt/season10/#world_isometric_day_final/0/19/252/-2456/62`
- World download archive: `https://hermitcraft.fandom.com/wiki/Map_Downloads`

The 15 screenshot timestamps and target `(X, Z)` coordinates from [Herm.txt](Herm.txt):

| Image timestamp | X | Z |
| --- | ---: | ---: |
| `18.50.49` | -204 | 19 |
| `18.56.31` | 184 | -10 |
| `19.04.32` | 1167 | -711 |
| `19.09.34` | 262 | -2584 |
| `19.17.03` | 229 | 262 |
| `19.19.41` | 505 | 481 |
| `19.22.47` | -282 | 402 |
| `19.30.02` | -531 | 306 |
| `19.34.24` | -289 | 643 |
| `19.40.36` | -2187 | -700 |
| `20.07.42` | -841 | -191 |
| `20.10.35` | -909 | -95 |
| `20.14.32` | 652 | -3976 |
| `20.18.40` | 425 | -1241 |
| `20.23.42` | 1595 | -1628 |

## Automated solver

The sibling solver [solve.py](solve.py) uses only the Python standard library, reads the first ten coordinate entries from [Herm.txt](Herm.txt), submits `2026-09-19_<timestamp>.png` guesses to `/api/verify` over an HTTP cookie session, and fetches `/api/flag`:

```sh
python solve.py http://127.0.0.1:5000
```

## Reference flag

```text
L3m0n{m1n3cr4ft_g30gu3ssr_m4st3r}
```
