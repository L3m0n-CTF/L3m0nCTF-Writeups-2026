# The Lying Summary

**Team Hunter · Post-Mortem 2 of 4 · Forensics**

**Requires** Post-Mortem 1: Patient Zero. Unlock after a correct submission.

All four stages use the same `postmortem.E01` workstation image. [Shared challenge handout](https://github.com/PraneeshRV/l3m0nctf-2026-handouts/releases/tag/finals-2026)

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

### CTFd hints

1. **75 points.** A write-ahead log remembers what the database forgot.
2. **125 points.** Replay the log only up to the commit before the summary was written.

### Forensic reproduction workflow

> **Local verification caveat:** The local `postmortem.7z.001` archive fails extraction with `Headers Error` (zero-filled tail at `NextHeaderOffset`), so `sessions.db` and `sessions.db-wal` could not be extracted or replayed locally. The steps below follow the case brief and CTFd hints directly.

1. Copy `~/.local/share/mira/sessions.db` along with `sessions.db-wal` (and `-shm` if present) into a working directory before opening them, because opening in read-write mode automatically checkpoints the WAL and overwrites historical state.
2. Inspect the current compacted database separately (copying just `sessions.db` without `-wal`, or querying the checkpointed view) to see the benign summary entry.
3. Parse SQLite WAL frames sequentially (each frame starts with a 24-byte frame header identifying the target page number and commit database size). Replay frames only up to the last transaction commit **before** the compaction frame modified the session rows, or extract raw uncompacted rows/strings from earlier frames in `sessions.db-wal`.
4. Read the pre-compaction messages/tool results from that session to recover the attacker's **operator token**.

### Accepted flag

```text
L3m0n{th3_summ4ry_l13d_b2e81d}
```
