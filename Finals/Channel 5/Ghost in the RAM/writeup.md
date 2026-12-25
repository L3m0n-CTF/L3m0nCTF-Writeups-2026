# Ghost in the RAM — Organizer Solution


## 1. What the player receives

| File | What it is |
| --- | --- |
| `capture.pcap` | Genuine `tcpdump -i any` capture of one target TLS 1.2 session |
| `client.core` | Genuine `gcore` ELF core of the live client that made that session |
| `acme_client` | `strip --strip-all` copy of the client ELF |
| `README.txt`, `description.md` | Fair, non-spoiling briefing |

The flag exists only inside the DEFLATE-compressed member `.layer2_notes` of
`recovery.pack`, which is only ever seen as TLS application data on the wire.
It is not in the core, the PCAP, the binary, or any handout text.

## 2. Network triage

```bash
file capture.pcap client.core acme_client
tshark -r capture.pcap -Y "tls.handshake.type == 1" \
       -T fields -e tls.handshake.random
tshark -r capture.pcap -Y "tls.handshake.type == 2" \
       -T fields -e tls.handshake.version -e tls.handshake.ciphersuite
```

Expected observations:

- Exactly **one** unique ClientHello random. WSL's `any` device duplicates
  packets, so tshark may show the same hello more than once; deduplicate the
  `tls.handshake.random` values to one.
- ServerHello version `0x0303` (TLS 1.2) and cipher `0xc02f`
  (`TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256`).
- The key exchange is ECDHE: the ServerKeyExchange carries an ephemeral EC
  point. The server certificate's RSA key is only used to sign that exchange;
  it cannot recover the pre-master or master secret. Supplying `server.key` to
  Wireshark therefore does **not** decrypt the session. Forward secrecy is the
  whole point of the challenge.

TLS 1.3 is not present; the client and server are both pinned to TLS 1.2 and
the single suite above. (A TLS 1.3 `CLIENT_RANDOM` keylog line is not usable
for this session anyway; TLS 1.3 uses per-handshake traffic secrets.)

## 3. Memory triage

The client calls `SSL_CTX_set_keylog_callback()` and, inside the callback,
parses OpenSSL's line:

```
CLIENT_RANDOM <64 hex client_random> <96 hex master_secret>
```

It copies the decoded bytes into a retained, packed heap record and never
frees it. The layout is exactly 100 bytes:

```
offset  size  field
0       8     char magic[8] = "TLSKC001"
8       4     uint32_t session_id      (LE)
12      32    unsigned char client_random[32]
44      48    unsigned char master_secret[48]
92      8     uint64_t timestamp       (LE)
```

Useful commands:

```bash
file client.core                 # ELF core file, x86-64
strings -n 8 client.core | grep -c TLSKC001
xxd client.core | grep -n TLSKC001   # or pgrep offsets
```

A single `strings` pass does not solve it:

- The packed fields are **binary**, so the master secret never appears as a
  neat hex line in the heap.
- The build seeds ~96 KiB of unrelated heap noise containing dozens of fake
  `CLIENT_RANDOM ...` lines and decoy tags. They are structurally distinct
  (wrong/large session ids, implausible timestamps, no matching random).
- The real records are found by locating the ASCII tag and decoding the
  following fields, then correlating `client_random` with the PCAP.

There are **four** structured records: three warm-up sessions plus the target.
Warm-ups ran before `tcpdump` started, so their randoms are absent from the
PCAP. Only the record whose 32-byte `client_random` equals the target
ClientHello random is correct.

## 4. Building the keylog line

```text
CLIENT_RANDOM <client_random from PCAP, 64 lowercase hex> <master_secret from core, 96 lowercase hex>
```

Example shape (values differ per build):

```
CLIENT_RANDOM 1f2e...c3 8a9b...71
```

Save as `session.keys`.

## 5. Decrypting with tshark

```bash
tshark -r capture.pcap \
       -o tls.keylog_file:session.keys \
       -Y http -T fields -e http.request.uri -e http.response.code
```

Expected:

```
/archive/recovery.pack	
/archive/recovery.pack	200
```

Only the target session is in the capture: the first line is the HTTP GET
request (`http.response.code` empty) and the second line is the HTTP 200
response carrying `recovery.pack`.

Export the HTTP objects:

```bash
mkdir -p out
tshark -r capture.pcap \
       -o tls.keylog_file:session.keys \
       --export-objects http,out -q
ls -l out
```

`out/recovery.pack` is the deflated ZIP. Extract and read the hidden member:

```bash
unzip -l out/recovery.pack
unzip -p out/recovery.pack .layer2_notes
```

## 6. Wireshark GUI equivalent

1. **Edit → Preferences → Protocols → TLS**.
2. Set *(Pre)-Master-Secret log filename* to the `session.keys` file.
3. Open `capture.pcap`.
4. The TLS application-data frames turn into `HTTP`; follow the stream for
   `/archive/recovery.pack`.
5. **File → Export Objects → HTTP…**, save `recovery.pack`.
6. Open it as a ZIP and read `.layer2_notes`.

The same Preferences dialog has a *RSA keys list*, which is a deliberate red
herring here — it will not decrypt an ECDHE session.

## 7. Automated solver

```bash
python3 sol/solve/solve.py --pcap dist/capture.pcap --core dist/client.core --verbose
```

The solver:

1. extracts ClientHello randoms with tshark (dedupes; checks the field name
   across tshark versions),
2. byte-scans the core for `TLSKC001`, validates the 100-byte structure
   (session id, non-zero key material, plausible timestamp), and lists all
   candidates,
3. matches the PCAP random,
4. writes the `CLIENT_RANDOM` keylog line,
5. runs tshark with `tls.keylog_file` to prove HTTP decryption,
6. exports HTTP objects and opens `.layer2_notes`,
7. prints the flag.

Useful flags: `--tshark PATH`, `--keylog-out FILE`, `--workdir DIR`,
`--record-index N` (negative test: force a decoy), `--verbose`.

## 8. Negative test (wrong key material)

Pick a decoy record (any warm-up) and build a keylog from it:

```bash
tshark -r capture.pcap -o tls.keylog_file:decoy.keys \
       -Y http -T fields -e http.request.uri
# -> empty: no HTTP can be decrypted
```

or

```bash
python3 sol/solve/solve.py --record-index 0     # should fail, no matching session
```

A wrong `CLIENT_RANDOM`/master-secret pair does not decrypt the target
session: the AEAD tag check fails and Wireshark keeps the records encrypted.
`--export-objects` consequently produces no `recovery.pack`.

## 9. Why the flag cannot leak elsewhere

- `recovery.pack` is built with `ZIP_DEFLATED` (level 9). The flag text is not
  present in the compressed bytes.
- The client reads the response in 512-byte chunks and discards them; the
  plaintext archive is never written to disk and the compressed bytes are
  overwritten/absent from the retained key records.
- The build asserts `L3m0n{` is absent from `client.core`, `capture.pcap`, and
  `acme_client`, and that the recovered flag equals `FLAG`.
- The flag is not in `README.txt` or `description.md`.

## 10. Remediation discussion

- **Key logging is a double-edged sword.** `SSLKEYLOGFILE`/keylog callbacks are
  invaluable for troubleshooting but mean any process that can read the
  keylog — or the process memory — can decrypt all captured traffic.
- **Core dumps are secrets.** Live cores of TLS clients contain master secrets,
  tickets, and plaintext buffers. Restrict `core_pattern`, disable cores on
  production, encrypt crash storage, and treat cores as sensitive evidence.
- **Memory hygiene.** Retaining session keys in a global array is exactly what
  an attacker with a core/`/proc/<pid>/mem` access wants. Minimise lifetime,
  zeroise with `OPENSSL_cleanse`, and avoid debug retention in release builds.
- **Forward secrecy caveat.** ECDHE protects recorded traffic from a later
  server-key compromise, but *not* from endpoint memory compromise or
  keylogging. If the endpoint can be imaged, the session can be decrypted.

## 11. Validation evidence

Environment: WSL2 Kali, kernel 6.6.114.1, gcc 15.2.0, OpenSSL 3.6.2,
Python 3.13.15, tshark 4.6.6. Four full builds (three flags) plus clean-room
runs all passed.

Representative final session:

```text
PCAP   9,784 bytes;  Core 3,314,712 bytes;  binary 23,192 bytes (stripped)
ServerHello: version 0x0303, cipher 0xc02f
Unique ClientHello random: 1
  16d8c390361ffe620a1f910460fd037ebaf460df960d8f50a29b5f6ea5da2df0

Core raw TLSKC001 hits: 10136 (mapped binary), 852280, 924984, 925816, 952952
Structured records (4):
  sid=3 off=0xd0138 random=48d6fac9...
  sid=4 off=0xe1d38 random=16d8c390...  <- matched
  sid=2 off=0xe2078 random=d3280f28...
  sid=1 off=0xe8a78 random=f9a79f19...

Decrypted HTTP:
  /archive/recovery.pack
  /archive/recovery.pack    200

Exported object: recovery.pack (1303 bytes), zip members
  .layer2_notes (171 B), incident_summary.txt, timeline.csv, iocs.txt
Recovered flag: L3m0n{d27bbdb450131a744afc67c63ce9f7c7}
```

`grep -a -c 'L3m0n{'` on core / PCAP / binary returns `0 / 0 / 0`; the exact
flag is absent from every `dist/` file and zip member. A decoy keylog (warm-up
session) yields no `http` frames and exports nothing; `solve.py
--record-index <decoy>` exits non-zero.

`build/checks.py`: 48/48 PASS. `build/validate.py`: 18/18 PASS from a fresh
extraction of `dist/ghost-in-the-ram.zip`. See `Readme.md` for commands,
sizes, and hashes.

## Included Solver

- [solve.py](solve.py)
