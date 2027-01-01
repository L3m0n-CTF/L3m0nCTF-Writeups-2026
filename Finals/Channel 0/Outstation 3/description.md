# Outstation 3

**Category** ESP32

**Difficulty label in the board export** Medium

== OutStation-3 - DNP3 (IEEE 1815) over TCP ==

An outstation RTU "OutStation-3" is deployed on the network and speaks DNP3
(IEEE 1815) in the clear. Your mission: talk to it and recover the flag.

Access
------
  Host             : <provided by the platform>
  Port             : 20000/tcp        (standard DNP3 over TCP)
  Link addresses   : outstation = 3, master = 1
  Security         : NO Secure Authentication (neither v5 nor aggressive-mode)

What you know about the device
------------------------------
  - It speaks standard DNP3: three stacked layers inside the TCP segment.
      * Link layer        : start 0x05 0x64, length, control, DEST/SRC,
                            then data in 16-byte BLOCKS, each block followed
                            by its own CRC-DNP (CRC-16/DNP, 2 bytes).
      * Transport layer   : 1 byte FIR/FIN/SEQ.
      * Application layer : application control + function + object headers
                            (group / variation / qualifier / range).
  - It serves the READ function (0x01). A Class 0 poll is a read of object
    group 60 variation 1 (qualifier "all objects", 0x06).
  - The map of the "official" (Class 0) points is described in the attached
    vendor datasheet: OutStation-3_DNP3_points.md.

No DNP3 client handy? The protocol is documented (IEEE 1815); a few dozen lines
of standard library are enough to forge the frames by hand -- mind the per-block
CRC-DNP, that is where it bites.

Flag format: L3m0n{...}

-- Challenge by Espilon --

[Solution](writeup.md).
