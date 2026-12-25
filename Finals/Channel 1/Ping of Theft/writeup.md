# 🚩 Wireshark Solution Walkthrough

1. **Open the PCAP:**
   Open `capture.pcap` in Wireshark.

2. **Apply Display Filter:**
   Enter the following display filter to isolate ICMP echo request packets sent to the exfiltrator IP:
   ```wireshark
   icmp.type == 8 && ip.dst == 192.168.1.105
   ```

3. **Inspect the Data Payload:**
   Click on the first matching packet and expand **Internet Control Message Protocol** -> **Data** in the packet details pane.
   - You will observe that each ICMP Echo Request carries a single ASCII character in its data payload field instead of standard ping payload bytes (`abcdefg...`).

4. **Reconstruct the Flag:**
   Concatenate the ASCII values from the payload of each consecutive ICMP Echo Request packet:
   - Packet 1: `L`
   - Packet 2: `3`
   - Packet 3: `m`
   - Packet 4: `0`
   - Packet 5: `n`
   - Packet 6: `{`
   - Packet 7: `1`
   - Packet 8: `4`
   - ...
   
   Full Reconstructed Flag: `L3m0n{146b96f67d3df27fed7f015864555c79}`

---

## 🐍 Automated Python Solution

[`solve.py`](./solve.py) requires Python 3 and `scapy` and reads the bundled [`capture.pcap`](./capture.pcap). Run it from this directory:

```bash
python solve.py
```

Output:
```text
[*] Parsing capture.pcap using Scapy...
[+] Flag found (Scapy): L3m0n{146b96f67d3df27fed7f015864555c79}
[*] Parsing capture.pcap using Raw Bytes...
[+] Flag found (Raw):   L3m0n{146b96f67d3df27fed7f015864555c79}
```

---

## ⚙️ Generator Script

To regenerate or customize the packet capture, execute `generate_pcap.py` from the original challenge sources:

```bash
python generate_pcap.py
```
