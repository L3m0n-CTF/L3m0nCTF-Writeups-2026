# Short and Cubed

**Category** Crypto

**Difficulty label in the board export** Hard

Somewhere on the wire, someone encrypted a short message in a hurry.
Everything else on this network runs textbook-correct RSA — sane key
sizes, sane exponents, plaintext wrapped the way the standard says it
should be before it ever gets raised to a power. This one message
didn't get the same treatment. Whoever sent it reached for the
smallest exponent in the book, and nothing was padded first.

The modulus is enormous. The message was not.

Ask yourself what happens to `c = m^e mod N` when `m^e` never has to
"wrap around" `N` in the first place — and whether you need the
private key at all to undo that.

**Original attachments** `output.txt`

[Solution](writeup.md).
