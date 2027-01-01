# ECU-27A

**Category** Bus

**Difficulty label in the board export** Medium

UDS unlock: reconstruct the seed/key algorithm from the capture.

  An emulated automotive ECU speaks UDS over CAN/ISO-TP. Its SecurityAccess
  service (0x27) guards a data identifier that holds the flag. A candump
  capture hands you several legitimate unlocks, (seed, key) pairs in the
  clear. The vendor algorithm is a weak linear transform, fully determined by
  2-3 pairs: reconstruct it, unlock the live ECU, then read the flag DID.

  By Espilon.

**Original attachments** `capture-uds.log`, `README.txt`

[Solution](writeup.md).
