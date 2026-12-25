# Kill Chain - Writeup

**Category:** Multi-Domain / Master  
**Difficulty:** Insane / Master  
**Attachments:** `capture.pcap`, live checkpoint service (`http://host:8080`)  
**Flag:** `L3m0n{3279053d355c17fca70d53d0126cbaa2}`

---

### Challenge Summary
This is a multi-stage master challenge chaining network forensics, steganography, binary reverse engineering, and web checkpoint verification.

The final flag is formed by concatenating four 8-character hex fragments:
```
FRAG1 + FRAG2 + FRAG3 + FRAG4 = 3279053d + 355c17fc + a70d53d0 + 126cbaa2
=> L3m0n{3279053d355c17fca70d53d0126cbaa2}
```

A big part of this challenge is avoiding rabbit holes: there are **5 decoy flags** intentionally planted at various stages. Only fragments formatted as `FRAG#=...` lead to the real flag.

---

### Stage 1: Network Analysis & DNS Exfiltration (FRAG1)

I opened `capture.pcap` in Wireshark. Looking at the protocol hierarchy and stream list, two things stood out right away:
1. A series of strange DNS queries to subdomains of `.x.l3m0n-corp.net`.
2. An HTTP file download retrieving `badge.jpg`.

#### Analyzing the DNS Traffic
Filtering for DNS queries in Wireshark (`dns`):
```bash
tshark -r capture.pcap -Y 'dns.qry.name contains ".x.l3m0n-corp.net"' -T fields -e dns.qry.name
```
We see sequential queries like:
```
IZVGS4TFON2G...x.l3m0n-corp.net
```
This is a textbook DNS tunneling/exfiltration technique. Strip the domain suffix, concatenate the labels in capture order, and Base32-decode the string:

```bash
tshark -r capture.pcap -Y 'dns.qry.name contains ".x.l3m0n-corp.net"' -T fields -e dns.qry.name \
  | sed 's/\.x\.l3m0n-corp\.net//' | tr -d '\n' \
  | python3 -c "import base64,sys; s=sys.stdin.read().strip(); print(base64.b32decode(s + '=' * ((8 - len(s)%8)%8)).decode())"
```

Output:
```
FRAG1=3279053d;STEGKEY=l3m0n_p0ll1n4t0r
```

- **FRAG1:** `3279053d`
- **Stego Passphrase:** `l3m0n_p0ll1n4t0r`

*(Note: There is also an isolated DNS query to a `telemetry` domain in the pcap. Decoding that gives `L3m0n{dns_b34c0n_d3c0y}` — our first fake decoy flag!)*

---

### Stage 2: HTTP Carving & Steganography (FRAG2)

Next, let's extract the file transferred over HTTP:
In Wireshark: `File` -> `Export Objects` -> `HTTP` -> Save `badge.jpg`.
Or using `tshark`:
```bash
tshark -r capture.pcap --export-objects http,./extracted/
```

*(Checking the HTTP response headers in Wireshark shows an `X-Debug-Flag: L3m0n{h34d3r_h0n3yp0t_ch4ff}` — decoy #2!)*

Let's inspect `badge.jpg`:
- Running `exiftool badge.jpg` reveals a UserComment: `L3m0n{3x1f_1s_th3_f1rst_pl4c3_th3y_l00k}` — decoy #3!
- Remembering our passphrase `l3m0n_p0ll1n4t0r` from Stage 1, let's test `steghide`:
```bash
steghide extract -sf badge.jpg -p "l3m0n_p0ll1n4t0r" -xf note.txt
cat note.txt
```
Contents of `note.txt`:
```
[STAGE 2 COMPLETE]
FRAG2=355c17fc

Notice: An agent utility has been appended directly to badge.jpg.
Carve the archive out and run it with FRAG2 as the unlock argument.
```

- **FRAG2:** `355c17fc`

---

### Stage 3: Binary Reverse Engineering (FRAG3)

The note tells us something is appended to `badge.jpg`.
Running `binwalk` or simply `unzip`:
```bash
unzip badge.jpg
```
It extracts two files:
- `agent` (64-bit ELF binary)
- `agent_note.txt`

If we run `strings agent | grep L3m0n`:
We spot `L3m0n{str1ngs_gr3p_w0nt_s4v3_y0u}` — decoy #4!

The note mentioned feeding `FRAG2` to `agent`:
```bash
chmod +x ./agent
./agent 355c17fc
```
Output:
```
[+] Access Token Verified!
FRAG3=a70d53d0
```

Reversing `agent` in Ghidra confirms it validates `argv[1]` by XORing each character with `(0x2A + i)` and matching against a hardcoded byte array. When correct, it decrypts and prints FRAG3.

- **FRAG3:** `a70d53d0`

---

### Stage 4: Live Checkpoint Service (FRAG4)

Now we head to the live web service running at `http://host:8080`.

Looking at the homepage HTML:
```html
<!-- ops note: strip this before prod -> L3m0n{cl13nt_s1d3_c0mm3nt_d3c0y} -->
```
Decoy #5 in the HTML comment!

The landing page instructions:
```
POST /assemble
Form fields: part1, part2, part3
```

We send our three collected fragments via `curl`:
```bash
curl -X POST http://localhost:8080/assemble \
  -d "part1=3279053d" \
  -d "part2=355c17fc" \
  -d "part3=a70d53d0"
```

Response:
```json
{
  "ok": true,
  "frag4": "126cbaa2",
  "message": "clearance granted - all four fragments assembled",
  "flag": "L3m0n{3279053d355c17fca70d53d0126cbaa2}"
}
```

- **FRAG4:** `126cbaa2`

---

### Final Assembled Flag
Concatenating the 4 parts in order:
```
L3m0n{3279053d355c17fca70d53d0126cbaa2}
```

### Decoy Summary
For reference, here were the 5 trap flags:
1. `L3m0n{dns_b34c0n_d3c0y}` (DNS telemetry query)
2. `L3m0n{h34d3r_h0n3yp0t_ch4ff}` (HTTP X-Debug-Flag header)
3. `L3m0n{3x1f_1s_th3_f1rst_pl4c3_th3y_l00k}` (EXIF tag in badge.jpg)
4. `L3m0n{str1ngs_gr3p_w0nt_s4v3_y0u}` (agent binary plaintext strings)
5. `L3m0n{cl13nt_s1d3_c0mm3nt_d3c0y}` (Checkpoint HTML comment)

## Included Solver

- [solve.py](solve.py)
