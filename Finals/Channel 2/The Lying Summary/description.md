# The Lying Summary

**Category** Forensics

**Difficulty label in the board export** Medium

Case OV-IR-2026-031, evidence EV-01. The next analyst has the session store on the same
workstation image. Mira uses SQLite in WAL mode at `~/.local/share/mira/sessions.db`.
The hard power-off left the companion `-wal` file on disk. Keep the files together when
making working copies so you can reproduce what the intake analyst saw.

Mira periodically compacts a session by replacing its raw messages and tool calls with a
summary. The summary for the telemetry session says nothing security-relevant happened.
One analyst pencilled in “close as vendor maintenance” and left the ticket open until
someone could check the original records. We need to know what instructions came back
to Mira during the session. Automations that revise their own records can't be the only
source in our incident report.

Recover the **operator token** Mira was handed.

use the previous chanined challenege file

[Local setup and handout](build/README.md).

[Solution](writeup.md).
