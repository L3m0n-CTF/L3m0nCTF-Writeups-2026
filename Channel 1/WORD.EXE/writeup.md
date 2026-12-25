# WORD.EXE — Author Writeup

**Category:** Forensics / USB  **Flag:** `L3m0n{jus7_g4mesens3_br0}`

## Summary
Two captures of the same match: a server-side reference and the player's PC. Both
contain USBPcap (DLT 249) keyboard + mouse traffic and Ethernet noise. The keyboard HID
streams have the same length. At 25 single-key press reports the keycode byte on the
player's PC is shifted by the ASCII value of one flag character:

    player_keycode = (server_keycode + ord(flag[i])) mod 256

Decoding the player's keystrokes with the HID Usage Tables gives garbage (many values
are outside the valid usage range). The solver must diff against the reference.

## Solution
1. **Triage.** Each file has two interfaces: `USBPcap1` (link type 249) and an Ethernet interface.
   The Ethernet side is noise: ARP, DNS, UDP game traffic and a few HTTP requests.
2. **Pick the keyboard.** Enumeration shows two HID devices: a boot keyboard (device 3, endpoint
   `0x81`, 8-byte reports) and a boot mouse (device 4, endpoint `0x82`, 4-byte reports).
   Filter on the keyboard's interrupt IN reports. Both captures have **1216** reports.
3. **Compare position by position.** Byte layout: `[modifiers, reserved, key1..key6]`.
   Compute `(player[2] - server[2]) mod 256` for each report. It is 0 almost everywhere
   and non-zero at 25 positions. Those values are printable ASCII and spell the flag.
4. **Ignore the decoys.**
   - 9 player reports have a phantom LShift in the modifier byte.
   - 6 player reports have junk in the reserved byte.
   - The mouse streams differ on purpose (different lengths and movement).
   - Ethernet contains `cmd=flag&data=TDNtMG57bjB0X3RoM19mbDRnX2gzcjN9` (base64 of the fake flag
     `L3m0n{n0t_th3_fl4g_h3r3}`) and a "w0rd.exe was never here" HTTP body.

## Flag positions (keyboard report index → delta)
| idx | server | player | delta | char |
|---|---|---|---|---|
| 144 | 0x07 | 0x53 | 76 | L |
| 218 | 0x07 | 0x3a | 51 | 3 |
| 294 | 0x1a | 0x87 | 109 | m |
| 304 | 0x16 | 0x46 | 48 | 0 |
| 316 | 0x1a | 0x88 | 110 | n |
| 346 | 0x20 | 0x9b | 123 | { |
| 372 | 0x15 | 0x7f | 106 | j |
| 392 | 0x04 | 0x79 | 117 | u |
| 448 | 0x0a | 0x7d | 115 | s |
| 526 | 0x16 | 0x4d | 55 | 7 |
| 570 | 0x1a | 0x79 | 95 | _ |
| 634 | 0x07 | 0x6e | 103 | g |
| 676 | 0x1a | 0x4e | 52 | 4 |
| 704 | 0x04 | 0x71 | 109 | m |
| 750 | 0x21 | 0x86 | 101 | e |
| 784 | 0x15 | 0x88 | 115 | s |
| 846 | 0x07 | 0x6c | 101 | e |
| 860 | 0x08 | 0x76 | 110 | n |
| 876 | 0x1a | 0x8d | 115 | s |
| 898 | 0x07 | 0x3a | 51 | 3 |
| 1014 | 0x16 | 0x75 | 95 | _ |
| 1028 | 0x2b | 0x8d | 98 | b |
| 1058 | 0x07 | 0x79 | 114 | r |
| 1088 | 0x1a | 0x4a | 48 | 0 |
| 1096 | 0x14 | 0x91 | 125 | } |

## Tooling
Run `python3 solve.py server_recording.pcapng forsaken_pc.pcapng`. With Wireshark/tshark, filter
`usb.endpoint_address == 0x81 && usb.transfer_type == 0x01 && usb.data_len == 8` and export the
HID data (`usb.capdata` or `usbhid.data`, depending on version), then diff in Python.

[Published author writeup](https://github.com/Sarveshwaran-R/CTF-Writeups/blob/main/L3m0nCTF2026/WORD.EXE.md)
