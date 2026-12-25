# Solution — 03-timing: Slow Down

> **Spoilers:** this file contains the full solution and the flag.

- **Difficulty:** Medium
- **Weakness:** Early-exit, byte-by-byte password comparison leaks how many leading characters are correct through response time.
- **Tools:** shell (`sort`, `awk`) for exploration; **Python** (`solve.py`) to automate — this is the one challenge where a script is expected.

## Flag

```text
L3m0n{v3ct0r1m3x}
```
Password: `v3ct0r1m3x`

## Steps

### 1. Look at the data
```bash
head timing_capture.csv
wc -l timing_capture.csv                 # 15001 lines = ~15,000 single requests (raw samples, shuffled)
awk -F, 'NR>1{print length($1)}' timing_capture.csv | sort -n | uniq -c
```
Almost every guess is 10 characters; a few dozen have other lengths. Those rows have a time of about 1 µs (the length check fails immediately) — they are decoys, ignore them. Guesses look like `v3ct0r15IW`: a lowercase/digit prefix followed by random uppercase/symbol padding that can never be part of the password.

### 2. Form the hypothesis
```bash
sort -t, -k2 -n -r timing_capture.csv | head -5
# v3ct0r1m3x,14509   v3ct0r1m3x,14400   v3ct0r1m3x,14180 ...
```
The slowest requests all share a long common prefix, and the full string `v3ct0r1m3x` appears many times. The device compares byte by byte and stops at the first mismatch: each correct byte adds about 1 ms, on top of 2–4 ms of random jitter. So **time ≈ baseline + 1 ms × (number of matching leading characters) + jitter**. Single rows overlap too much to read by eye — you must average.

### 3. Recover one character at a time (by hand with awk)
Mean time by first character (rows of length 10 only):
```bash
awk -F, 'NR>1 && length($1)==10{c=substr($1,1,1); s[c]+=$2; n[c]++} END{for(c in s) printf "%s %d %.0f\n", c, n[c], s[c]/n[c]}' timing_capture.csv | sort -k3 -n -r | head -3
# v 13013 ~8010     <- every other first character is ~3000
```
Fix `v`, then restrict to rows starting with `v` and group by the second character (`3` ≈ 8511 µs vs ≈ 4015 µs for any other second character), and so on for all 10 positions.

### 4. Automate
```bash
python3 solve.py ../dist/timing_capture.csv
```
```text
pos 1: 'v' ...
pos 2: '3' ...
...
pos 10: 'x'
PASSWORD: v3ct0r1m3x
```
`solve.py` works on both an averaged CSV and a raw-sample CSV: it keeps rows of length 10, groups them by the next character among rows that match the known prefix, and takes the group with the highest mean time. Characters that never start a guess (random padding symbols) are ignored.

### 5. Flag
`L3m0n{v3ct0r1m3x}`

## Mitigation
Use a constant-time comparison (`memcmp`-style compare over the full length, or compare hashes); add rate limiting and lockouts.

## Included Solver

- [solve.py](solve.py)
