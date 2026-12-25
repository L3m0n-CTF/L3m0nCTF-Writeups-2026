# Solution walkthrough 

### Stage 1 — The Photograph
- Download `intercepted_signal.jpg` from the page.
- Inspect its EXIF metadata (`exiftool intercepted_signal.jpg`, or any
  browser-based EXIF viewer).
- `Artist` field → **`n0ctis_relay`**
- `UserComment` field is flavor text, not required for solving.
- Enter `n0ctis_relay` in the Stage 1 box.

### Stage 2 — The Relay Board
- Solving Stage 1 decrypts and injects the Stage 2 forum content into the
  page (this is the part that wasn't in the raw HTML before).
- Among the three forum posts, an HTML comment is now present in the live
  DOM (inspect element, not saved source — it was never in the file):
  ```
  access log — burst capture, static_burst channel
  c3RhdGljX2J1cnN0XzA3
  ```
- Base64-decode `c3RhdGljX2J1cnN0XzA3` → **`static_burst_07`**
- Enter `static_burst_07` in the Stage 2 box.

### Stage 3 — The Vault
- Solving Stage 2 decrypts and injects the Stage 3 section (narrative +
  a second input asking to confirm the phrase again).
- Re-enter `static_burst_07` and click **Unlock**. This derives the same
  key a second time and decrypts the final transmission log, which gets
  appended as an HTML comment inside `#vaultOpen`:
  ```
  TRANSMISSION LOG — final capture, unrendered by design
  GQAgZT57MJEyBGN0AGZ4MzH1BTAwBQZ2BQx3MGNkZGHmZTL5LGu9
  ```
- This string is double-encoded: **ROT13 first, then Base64** (i.e. it was
  Base64-encoded, then the whole result was run through ROT13 — so decoding
  requires reversing in that order).
  - ROT13-decode → `TDNtMG57ZWRlOTA0NTM4ZmU1OGNjODM2ODk3ZTAxMTUzMGY5YTh9`
  - Base64-decode → **`L3m0n{ede904538fe58cc836897e011530f9a8}`**

### Flag
```
L3m0n{ede904538fe58cc836897e011530f9a8}
```
