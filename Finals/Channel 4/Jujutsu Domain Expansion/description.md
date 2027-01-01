# Jujutsu Domain Expansion

**Category** Rev

**Difficulty label in the board export** Medium

You have been given a compiled verifier (`cursedvm`) and a sealed
binding vow (`program.jujutsu`). `format.md` documents the vow's
container layout and nothing else -- what is inside it is yours to work
out from the verifier.

Run it as:
    ./cursedvm program.jujutsu <candidate, as a 32-character hex string>

Find the candidate that makes it print "Verification succeeded." and pass
it as lowercase hex on the command line (a candidate of 0x41,0x42,... is
passed as "4142..."). The flag is exactly what you passed in:

    L3m0n{<the 32 hex characters you found>}

**Original attachments** `jujutsu_tester.zip`

[Solution](writeup.md).
